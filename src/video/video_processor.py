"""
Video Processing Module
Handles video stream processing and coordinates detection pipeline
"""
import cv2
import numpy as np
import asyncio
from typing import Optional, Callable, List
from dataclasses import dataclass
from datetime import datetime
from loguru import logger

from src.detection.child_detector import ChildDetector, ChildDetection
from src.detection.danger_detector import DangerDetector, DangerEvent
from src.alerts.alert_manager import AlertManager
from config.settings import settings


@dataclass
class ProcessingStats:
    """Statistics for video processing"""
    frames_processed: int = 0
    children_detected: int = 0
    alerts_triggered: int = 0
    fps: float = 0.0
    processing_time_ms: float = 0.0


class VideoProcessor:
    """
    Processes video streams and coordinates the detection pipeline
    """

    def __init__(
        self,
        camera_id: str,
        source: str,
        alert_manager: Optional[AlertManager] = None
    ):
        """
        Initialize video processor

        Args:
            camera_id: Unique camera identifier
            source: Video source (camera index, file path, or RTSP URL)
            alert_manager: Alert manager instance
        """
        self.camera_id = camera_id
        self.source = source
        self.alert_manager = alert_manager

        # Initialize detectors
        self.child_detector = ChildDetector()
        self.danger_detector = DangerDetector()

        # Video capture
        self.cap: Optional[cv2.VideoCapture] = None
        self.is_running = False

        # Processing state
        self.frame_count = 0
        self.previous_detections: Optional[List[ChildDetection]] = None
        self.stats = ProcessingStats()

        # Frame buffer for streaming
        self.latest_frame: Optional[np.ndarray] = None
        self.latest_annotated_frame: Optional[np.ndarray] = None

        logger.info(f"Video processor initialized for camera {camera_id}")

    async def start(self):
        """Start video processing"""
        logger.info(f"Starting video processor for camera {self.camera_id}")

        # Open video source
        if isinstance(self.source, str) and self.source.isdigit():
            self.cap = cv2.VideoCapture(int(self.source))
        else:
            self.cap = cv2.VideoCapture(self.source)

        if not self.cap.isOpened():
            logger.error(f"Failed to open video source: {self.source}")
            raise RuntimeError(f"Cannot open video source: {self.source}")

        # Set video properties
        self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, settings.VIDEO_FRAME_WIDTH)
        self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, settings.VIDEO_FRAME_HEIGHT)

        self.is_running = True
        logger.success(f"Video processor started for camera {self.camera_id}")

        # Start processing loop
        await self.process_stream()

    async def process_stream(self):
        """Main processing loop"""
        import time

        while self.is_running:
            start_time = time.time()

            # Read frame
            ret, frame = self.cap.read()

            if not ret:
                logger.warning("Failed to read frame, attempting to reconnect...")
                await asyncio.sleep(1)
                continue

            self.frame_count += 1
            self.latest_frame = frame.copy()

            # Process every Nth frame to improve performance
            if self.frame_count % settings.PROCESS_EVERY_N_FRAMES != 0:
                await asyncio.sleep(0.01)  # Small delay to prevent CPU overuse
                continue

            # Process frame
            await self.process_frame(frame)

            # Calculate FPS
            processing_time = (time.time() - start_time) * 1000  # Convert to ms
            self.stats.processing_time_ms = processing_time
            self.stats.fps = 1000 / processing_time if processing_time > 0 else 0

            # Small delay to prevent CPU overuse
            await asyncio.sleep(0.01)

    async def process_frame(self, frame: np.ndarray):
        """
        Process a single frame

        Args:
            frame: Input frame from video stream
        """
        self.stats.frames_processed += 1

        # Detect children
        detections = self.child_detector.detect(frame)
        self.stats.children_detected += len(detections)

        # Analyze for dangers
        danger_events = self.danger_detector.analyze(
            frame,
            detections,
            self.previous_detections
        )

        # Send alerts
        if danger_events and self.alert_manager:
            for event in danger_events:
                await self.alert_manager.send_alert(event)
                self.stats.alerts_triggered += 1

        # Draw annotations
        annotated_frame = self.child_detector.draw_boxes(frame, detections)
        annotated_frame = self._draw_danger_indicators(annotated_frame, danger_events)
        annotated_frame = self._draw_stats(annotated_frame)

        self.latest_annotated_frame = annotated_frame

        # Update state
        self.previous_detections = detections

    def _draw_danger_indicators(
        self,
        frame: np.ndarray,
        events: List[DangerEvent]
    ) -> np.ndarray:
        """
        Draw danger indicators on frame

        Args:
            frame: Frame to annotate
            events: List of danger events

        Returns:
            Annotated frame
        """
        for event in events:
            x, y = event.location

            # Determine color based on severity
            if event.severity == settings.SEVERITY_CRITICAL:
                color = (0, 0, 255)  # Red
            elif event.severity == settings.SEVERITY_HIGH:
                color = (0, 140, 255)  # Orange
            elif event.severity == settings.SEVERITY_MEDIUM:
                color = (0, 255, 255)  # Yellow
            else:
                color = (0, 255, 0)  # Green

            # Draw warning circle
            cv2.circle(frame, (x, y), 30, color, 3)
            cv2.circle(frame, (x, y), 25, color, -1)

            # Draw warning text
            warning_text = f"! {event.danger_type} !"
            cv2.putText(
                frame,
                warning_text,
                (x - 60, y - 40),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.6,
                color,
                2
            )

            # Draw severity
            cv2.putText(
                frame,
                event.severity,
                (x - 40, y + 50),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.5,
                color,
                2
            )

        return frame

    def _draw_stats(self, frame: np.ndarray) -> np.ndarray:
        """
        Draw processing statistics on frame

        Args:
            frame: Frame to annotate

        Returns:
            Annotated frame
        """
        # Create stats overlay
        stats_text = [
            f"Camera: {self.camera_id}",
            f"FPS: {self.stats.fps:.1f}",
            f"Frames: {self.stats.frames_processed}",
            f"Processing: {self.stats.processing_time_ms:.1f}ms",
            f"Alerts: {self.stats.alerts_triggered}"
        ]

        # Draw background
        overlay = frame.copy()
        cv2.rectangle(overlay, (10, 50), (300, 50 + len(stats_text) * 25 + 10), (0, 0, 0), -1)
        frame = cv2.addWeighted(overlay, 0.5, frame, 0.5, 0)

        # Draw text
        y_offset = 70
        for text in stats_text:
            cv2.putText(
                frame,
                text,
                (20, y_offset),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.5,
                (255, 255, 255),
                1
            )
            y_offset += 25

        # Draw timestamp
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        cv2.putText(
            frame,
            timestamp,
            (frame.shape[1] - 250, 30),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.6,
            (255, 255, 255),
            2
        )

        return frame

    def get_latest_frame(self, annotated: bool = True) -> Optional[np.ndarray]:
        """
        Get the latest processed frame

        Args:
            annotated: Whether to return annotated frame

        Returns:
            Latest frame or None
        """
        if annotated:
            return self.latest_annotated_frame
        return self.latest_frame

    def get_stats(self) -> ProcessingStats:
        """Get processing statistics"""
        return self.stats

    async def stop(self):
        """Stop video processing"""
        logger.info(f"Stopping video processor for camera {self.camera_id}")
        self.is_running = False

        if self.cap:
            self.cap.release()

        logger.success(f"Video processor stopped for camera {self.camera_id}")

    def __del__(self):
        """Cleanup on deletion"""
        if self.cap:
            self.cap.release()
