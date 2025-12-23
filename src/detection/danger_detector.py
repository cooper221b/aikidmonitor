"""
Danger Detection Module
Analyzes video frames to detect dangerous situations for children
"""
import cv2
import numpy as np
from typing import List, Dict, Optional, Tuple
from dataclasses import dataclass, field
from datetime import datetime
from collections import deque
from loguru import logger

from config.settings import settings, DangerType
from src.detection.child_detector import ChildDetection


@dataclass
class DangerEvent:
    """Represents a detected danger event"""
    event_id: str
    danger_type: str
    child_id: int
    confidence: float
    severity: str
    timestamp: datetime
    location: Tuple[int, int]
    description: str
    frame_number: int
    metadata: Dict = field(default_factory=dict)


class DangerDetector:
    """
    Detects dangerous situations for children including:
    - Falls and head injuries
    - Choking gestures
    - Rapid movements indicating distress
    """

    def __init__(self):
        """Initialize the danger detector"""
        self.fall_threshold = settings.FALL_VELOCITY_THRESHOLD
        self.fall_duration = settings.FALL_DURATION_THRESHOLD
        self.temporal_smoothing = settings.TEMPORAL_SMOOTHING_FRAMES

        # History tracking for temporal analysis
        self.child_history: Dict[int, deque] = {}
        self.event_counter = 0
        self.frame_number = 0

        # Detected events (for cooldown management)
        self.recent_events: List[DangerEvent] = []

        logger.info("Danger detector initialized")

    def analyze(
        self,
        frame: np.ndarray,
        detections: List[ChildDetection],
        previous_detections: Optional[List[ChildDetection]] = None
    ) -> List[DangerEvent]:
        """
        Analyze frame for dangerous situations

        Args:
            frame: Current video frame
            detections: List of child detections in current frame
            previous_detections: List of detections from previous frame

        Returns:
            List of detected danger events
        """
        self.frame_number += 1
        events = []

        if not detections:
            return events

        # Update child history
        self._update_history(detections)

        # Fall detection
        if settings.ENABLE_FALL_DETECTION:
            fall_events = self._detect_falls(frame, detections, previous_detections)
            events.extend(fall_events)

        # Choking detection
        if settings.ENABLE_CHOKING_DETECTION:
            choking_events = self._detect_choking(frame, detections)
            events.extend(choking_events)

        # Head injury detection (based on rapid downward movement)
        if settings.ENABLE_HEAD_INJURY_DETECTION:
            head_injury_events = self._detect_head_injury(frame, detections, previous_detections)
            events.extend(head_injury_events)

        # Filter events using temporal smoothing and cooldown
        filtered_events = self._filter_events(events)

        return filtered_events

    def _update_history(self, detections: List[ChildDetection]):
        """Update tracking history for each child"""
        for detection in detections:
            if detection.id not in self.child_history:
                self.child_history[detection.id] = deque(maxlen=self.temporal_smoothing * 2)

            self.child_history[detection.id].append({
                'bbox': detection.bbox,
                'center': detection.center,
                'area': detection.area,
                'frame': self.frame_number,
                'confidence': detection.confidence
            })

    def _detect_falls(
        self,
        frame: np.ndarray,
        detections: List[ChildDetection],
        previous_detections: Optional[List[ChildDetection]]
    ) -> List[DangerEvent]:
        """
        Detect falls based on rapid downward movement and aspect ratio change

        A fall is characterized by:
        - Rapid vertical movement (high Y velocity)
        - Change in bounding box aspect ratio (standing -> lying down)
        - Sudden expansion of bounding box width
        """
        events = []

        if not previous_detections:
            return events

        # Match current detections with previous ones (simple distance-based matching)
        matches = self._match_detections(detections, previous_detections)

        for curr_det, prev_det in matches:
            if prev_det is None:
                continue

            # Calculate vertical velocity
            curr_y = curr_det.center[1]
            prev_y = prev_det.center[1]
            y_velocity = curr_y - prev_y

            # Calculate aspect ratio change
            curr_h = curr_det.bbox[3] - curr_det.bbox[1]
            curr_w = curr_det.bbox[2] - curr_det.bbox[0]
            prev_h = prev_det.bbox[3] - prev_det.bbox[1]
            prev_w = prev_det.bbox[2] - prev_det.bbox[0]

            if prev_h == 0:
                continue

            curr_aspect = curr_h / curr_w if curr_w > 0 else 0
            prev_aspect = prev_h / prev_w if prev_w > 0 else 0

            # Fall detection logic
            is_falling = False
            confidence = 0.0
            reason = []

            # Check for rapid downward movement
            if y_velocity > self.fall_threshold:
                is_falling = True
                confidence += 0.4
                reason.append(f"rapid_downward_movement (velocity: {y_velocity:.1f})")

            # Check for aspect ratio change (person falling/lying down)
            if prev_aspect > 0 and curr_aspect < prev_aspect * 0.7:
                is_falling = True
                confidence += 0.3
                reason.append("aspect_ratio_change")

            # Check for sudden position change
            if y_velocity > self.fall_threshold / 2 and curr_det.area > prev_det.area * 1.2:
                confidence += 0.3
                reason.append("position_change_with_expansion")

            # Verify with history
            if is_falling and curr_det.id in self.child_history:
                history = list(self.child_history[curr_det.id])
                if len(history) >= 3:
                    # Check if sustained downward movement
                    recent_y = [h['center'][1] for h in history[-3:]]
                    if all(recent_y[i] < recent_y[i+1] for i in range(len(recent_y)-1)):
                        confidence += 0.2
                        reason.append("sustained_movement")

            if is_falling and confidence >= settings.FALL_DETECTION_CONFIDENCE:
                # Determine severity
                severity = self._calculate_severity(confidence, y_velocity / self.fall_threshold)

                event = DangerEvent(
                    event_id=self._generate_event_id(),
                    danger_type=DangerType.FALL,
                    child_id=curr_det.id,
                    confidence=min(confidence, 1.0),
                    severity=severity,
                    timestamp=datetime.now(),
                    location=curr_det.center,
                    description=f"Potential fall detected: {', '.join(reason)}",
                    frame_number=self.frame_number,
                    metadata={
                        'y_velocity': y_velocity,
                        'aspect_ratio_change': prev_aspect - curr_aspect if prev_aspect > 0 else 0,
                        'reasons': reason
                    }
                )
                events.append(event)
                logger.warning(f"Fall detected: Child #{curr_det.id}, Confidence: {confidence:.2f}")

        return events

    def _detect_choking(
        self,
        frame: np.ndarray,
        detections: List[ChildDetection]
    ) -> List[DangerEvent]:
        """
        Detect potential choking based on pose and position

        Choking indicators:
        - Hands near throat/face region
        - Hunched posture (detected through bbox shape)
        - Stationary position with unusual posture
        """
        events = []

        for detection in detections:
            confidence = 0.0
            reasons = []

            # Analyze bounding box shape
            x1, y1, x2, y2 = detection.bbox
            width = x2 - x1
            height = y2 - y1

            if height == 0:
                continue

            aspect_ratio = height / width

            # Check for hunched posture (lower aspect ratio than standing)
            if 0.8 < aspect_ratio < 1.5:  # Sitting/hunched position
                confidence += 0.3
                reasons.append("hunched_posture")

            # Check child history for abnormal stillness
            if detection.id in self.child_history:
                history = list(self.child_history[detection.id])
                if len(history) >= self.temporal_smoothing:
                    # Calculate movement variation
                    recent_centers = [h['center'] for h in history[-self.temporal_smoothing:]]
                    movement = np.std([c[0] for c in recent_centers] + [c[1] for c in recent_centers])

                    # Unusual stillness in a child
                    if movement < 5.0:  # Very little movement
                        confidence += 0.3
                        reasons.append("unusual_stillness")

            # Use pose estimation on the child's region
            child_region = frame[y1:y2, x1:x2]
            if child_region.size > 0:
                # Simple color-based hand detection (looking for skin tones near upper region)
                upper_region = child_region[:int(height * 0.4), :]
                if upper_region.size > 0:
                    # Convert to HSV for skin tone detection
                    hsv = cv2.cvtColor(upper_region, cv2.COLOR_BGR2HSV)
                    # Skin tone range (simplified)
                    lower_skin = np.array([0, 20, 70], dtype=np.uint8)
                    upper_skin = np.array([20, 255, 255], dtype=np.uint8)
                    skin_mask = cv2.inRange(hsv, lower_skin, upper_skin)

                    skin_percentage = np.sum(skin_mask > 0) / skin_mask.size

                    if skin_percentage > 0.15:  # Significant skin tone in upper region
                        confidence += 0.2
                        reasons.append("hands_near_face")

            if confidence >= settings.CHOKING_GESTURE_CONFIDENCE:
                severity = self._calculate_severity(confidence, 1.5)

                event = DangerEvent(
                    event_id=self._generate_event_id(),
                    danger_type=DangerType.CHOKING,
                    child_id=detection.id,
                    confidence=min(confidence, 1.0),
                    severity=severity,
                    timestamp=datetime.now(),
                    location=detection.center,
                    description=f"Potential choking detected: {', '.join(reasons)}",
                    frame_number=self.frame_number,
                    metadata={
                        'aspect_ratio': aspect_ratio,
                        'reasons': reasons
                    }
                )
                events.append(event)
                logger.warning(f"Choking detected: Child #{detection.id}, Confidence: {confidence:.2f}")

        return events

    def _detect_head_injury(
        self,
        frame: np.ndarray,
        detections: List[ChildDetection],
        previous_detections: Optional[List[ChildDetection]]
    ) -> List[DangerEvent]:
        """
        Detect potential head injuries based on rapid movement followed by stillness
        """
        events = []

        if not previous_detections:
            return events

        matches = self._match_detections(detections, previous_detections)

        for curr_det, prev_det in matches:
            if prev_det is None or curr_det.id not in self.child_history:
                continue

            history = list(self.child_history[curr_det.id])
            if len(history) < self.temporal_smoothing:
                continue

            # Look for pattern: rapid movement -> sudden stop
            recent_movement = []
            for i in range(len(history) - 1):
                dx = history[i+1]['center'][0] - history[i]['center'][0]
                dy = history[i+1]['center'][1] - history[i]['center'][1]
                movement = np.sqrt(dx**2 + dy**2)
                recent_movement.append(movement)

            if len(recent_movement) < 3:
                continue

            # Check for rapid movement followed by stillness
            avg_early_movement = np.mean(recent_movement[:2])
            avg_recent_movement = np.mean(recent_movement[-2:])

            if avg_early_movement > 30 and avg_recent_movement < 5:
                confidence = settings.HEAD_IMPACT_CONFIDENCE
                severity = settings.SEVERITY_HIGH

                event = DangerEvent(
                    event_id=self._generate_event_id(),
                    danger_type=DangerType.HEAD_INJURY,
                    child_id=curr_det.id,
                    confidence=confidence,
                    severity=severity,
                    timestamp=datetime.now(),
                    location=curr_det.center,
                    description="Potential head injury: rapid movement followed by stillness",
                    frame_number=self.frame_number,
                    metadata={
                        'early_movement': avg_early_movement,
                        'recent_movement': avg_recent_movement
                    }
                )
                events.append(event)
                logger.warning(f"Head injury detected: Child #{curr_det.id}")

        return events

    def _match_detections(
        self,
        current: List[ChildDetection],
        previous: List[ChildDetection]
    ) -> List[Tuple[ChildDetection, Optional[ChildDetection]]]:
        """
        Match current detections with previous ones based on position

        Returns:
            List of (current_detection, previous_detection) tuples
        """
        matches = []

        for curr_det in current:
            best_match = None
            min_distance = float('inf')

            for prev_det in previous:
                # Calculate center distance
                dx = curr_det.center[0] - prev_det.center[0]
                dy = curr_det.center[1] - prev_det.center[1]
                distance = np.sqrt(dx**2 + dy**2)

                if distance < min_distance and distance < 100:  # Max matching distance
                    min_distance = distance
                    best_match = prev_det

            matches.append((curr_det, best_match))

        return matches

    def _calculate_severity(self, confidence: float, intensity: float) -> str:
        """
        Calculate severity level based on confidence and intensity

        Args:
            confidence: Detection confidence (0-1)
            intensity: Event intensity factor (0-2+)

        Returns:
            Severity level string
        """
        score = confidence * intensity

        if score >= 1.5:
            return settings.SEVERITY_CRITICAL
        elif score >= 1.0:
            return settings.SEVERITY_HIGH
        elif score >= 0.6:
            return settings.SEVERITY_MEDIUM
        else:
            return settings.SEVERITY_LOW

    def _filter_events(self, events: List[DangerEvent]) -> List[DangerEvent]:
        """
        Filter events to reduce false positives using:
        - Temporal smoothing (multiple consecutive detections)
        - Cooldown period (avoid duplicate alerts)
        """
        filtered = []

        for event in events:
            # Check cooldown period
            if self._is_in_cooldown(event):
                logger.debug(f"Event filtered (cooldown): {event.danger_type} for child #{event.child_id}")
                continue

            # Temporal smoothing check would require state management
            # For now, accept high-confidence events
            if event.confidence >= 0.7:
                filtered.append(event)
                self.recent_events.append(event)

        # Clean old events
        current_time = datetime.now()
        self.recent_events = [
            e for e in self.recent_events
            if (current_time - e.timestamp).total_seconds() < settings.ALERT_COOLDOWN_SECONDS
        ]

        return filtered

    def _is_in_cooldown(self, event: DangerEvent) -> bool:
        """Check if similar event is in cooldown period"""
        current_time = datetime.now()

        for recent_event in self.recent_events:
            if (recent_event.danger_type == event.danger_type and
                recent_event.child_id == event.child_id and
                (current_time - recent_event.timestamp).total_seconds() < settings.ALERT_COOLDOWN_SECONDS):
                return True

        return False

    def _generate_event_id(self) -> str:
        """Generate unique event ID"""
        self.event_counter += 1
        timestamp = datetime.now().strftime("%Y%m%d%H%M%S")
        return f"EVT_{timestamp}_{self.event_counter:04d}"

    def reset(self):
        """Reset detector state"""
        self.child_history.clear()
        self.recent_events.clear()
        self.frame_number = 0
        logger.info("Danger detector reset")
