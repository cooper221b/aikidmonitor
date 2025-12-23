"""
Child Detection Module
Uses YOLOv8 to detect children in video frames
"""
import cv2
import numpy as np
from typing import List, Tuple, Dict, Optional
from dataclasses import dataclass
from ultralytics import YOLO
from loguru import logger

from config.settings import settings, PERSON_CLASS_ID


@dataclass
class ChildDetection:
    """Represents a detected child"""
    id: int
    bbox: Tuple[int, int, int, int]  # (x1, y1, x2, y2)
    confidence: float
    center: Tuple[int, int]
    area: int

    def __post_init__(self):
        """Calculate center and area if not provided"""
        x1, y1, x2, y2 = self.bbox
        if not hasattr(self, 'center') or self.center is None:
            self.center = (int((x1 + x2) / 2), int((y1 + y2) / 2))
        if not hasattr(self, 'area') or self.area is None:
            self.area = (x2 - x1) * (y2 - y1)


class ChildDetector:
    """
    Detects children in video frames using YOLOv8
    """

    def __init__(self, model_path: Optional[str] = None):
        """
        Initialize the child detector

        Args:
            model_path: Path to YOLO model, uses default if None
        """
        self.model_path = model_path or settings.YOLO_MODEL
        self.device = settings.YOLO_DEVICE
        self.confidence_threshold = settings.CHILD_DETECTION_CONFIDENCE

        logger.info(f"Loading YOLO model: {self.model_path} on {self.device}")
        try:
            self.model = YOLO(self.model_path)
            self.model.to(self.device)
            logger.success("YOLO model loaded successfully")
        except Exception as e:
            logger.error(f"Failed to load YOLO model: {e}")
            raise

        self.detection_count = 0
        self.colors = self._generate_colors()

    def _generate_colors(self, n: int = 20) -> List[Tuple[int, int, int]]:
        """Generate distinct colors for bounding boxes"""
        np.random.seed(42)
        return [(int(r), int(g), int(b))
                for r, g, b in np.random.randint(0, 255, size=(n, 3))]

    def detect(self, frame: np.ndarray) -> List[ChildDetection]:
        """
        Detect children in a frame

        Args:
            frame: Input image as numpy array (BGR format)

        Returns:
            List of ChildDetection objects
        """
        if frame is None or frame.size == 0:
            logger.warning("Empty frame received")
            return []

        try:
            # Run YOLOv8 inference
            results = self.model(
                frame,
                conf=self.confidence_threshold,
                classes=[PERSON_CLASS_ID],  # Only detect persons
                verbose=False
            )

            detections = []

            # Process results
            for result in results:
                boxes = result.boxes
                for i, box in enumerate(boxes):
                    # Get bounding box coordinates
                    x1, y1, x2, y2 = box.xyxy[0].cpu().numpy()
                    confidence = float(box.conf[0].cpu().numpy())

                    # Create detection object
                    detection = ChildDetection(
                        id=i,
                        bbox=(int(x1), int(y1), int(x2), int(y2)),
                        confidence=confidence,
                        center=(int((x1 + x2) / 2), int((y1 + y2) / 2)),
                        area=int((x2 - x1) * (y2 - y1))
                    )
                    detections.append(detection)

            self.detection_count += len(detections)

            if detections:
                logger.debug(f"Detected {len(detections)} children in frame")

            return detections

        except Exception as e:
            logger.error(f"Error during detection: {e}")
            return []

    def draw_boxes(
        self,
        frame: np.ndarray,
        detections: List[ChildDetection],
        show_confidence: bool = True,
        show_id: bool = True
    ) -> np.ndarray:
        """
        Draw bounding boxes on the frame

        Args:
            frame: Input image
            detections: List of detections to draw
            show_confidence: Whether to show confidence scores
            show_id: Whether to show detection IDs

        Returns:
            Annotated frame
        """
        annotated_frame = frame.copy()

        for detection in detections:
            x1, y1, x2, y2 = detection.bbox
            color = self.colors[detection.id % len(self.colors)]

            # Draw bounding box
            cv2.rectangle(annotated_frame, (x1, y1), (x2, y2), color, 2)

            # Prepare label
            label_parts = []
            if show_id:
                label_parts.append(f"Child #{detection.id}")
            if show_confidence:
                label_parts.append(f"{detection.confidence:.2f}")

            label = " - ".join(label_parts)

            # Calculate label size and position
            (label_width, label_height), baseline = cv2.getTextSize(
                label, cv2.FONT_HERSHEY_SIMPLEX, 0.5, 2
            )

            # Draw label background
            cv2.rectangle(
                annotated_frame,
                (x1, y1 - label_height - baseline - 5),
                (x1 + label_width, y1),
                color,
                -1
            )

            # Draw label text
            cv2.putText(
                annotated_frame,
                label,
                (x1, y1 - baseline - 5),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.5,
                (255, 255, 255),
                2
            )

            # Draw center point
            cv2.circle(annotated_frame, detection.center, 4, color, -1)

        # Add detection count
        info_text = f"Children Detected: {len(detections)}"
        cv2.putText(
            annotated_frame,
            info_text,
            (10, 30),
            cv2.FONT_HERSHEY_SIMPLEX,
            1,
            (0, 255, 0),
            2
        )

        return annotated_frame

    def get_statistics(self) -> Dict:
        """Get detection statistics"""
        return {
            "total_detections": self.detection_count,
            "model": self.model_path,
            "device": self.device,
            "confidence_threshold": self.confidence_threshold
        }
