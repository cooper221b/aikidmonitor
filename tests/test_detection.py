"""
Unit tests for detection modules
"""
import pytest
import numpy as np
import cv2
from src.detection.child_detector import ChildDetector, ChildDetection
from src.detection.danger_detector import DangerDetector, DangerEvent


def create_test_image(width=640, height=480):
    """Create a test image"""
    return np.zeros((height, width, 3), dtype=np.uint8)


def test_child_detector_initialization():
    """Test ChildDetector initialization"""
    detector = ChildDetector()
    assert detector is not None
    assert detector.model is not None
    assert detector.detection_count == 0


def test_child_detector_empty_frame():
    """Test detection with empty frame"""
    detector = ChildDetector()
    detections = detector.detect(None)
    assert detections == []


def test_child_detector_statistics():
    """Test getting detector statistics"""
    detector = ChildDetector()
    stats = detector.get_statistics()
    assert "total_detections" in stats
    assert "model" in stats
    assert "device" in stats


def test_child_detection_dataclass():
    """Test ChildDetection dataclass"""
    detection = ChildDetection(
        id=0,
        bbox=(10, 20, 100, 200),
        confidence=0.95,
        center=(55, 110),
        area=16200
    )
    assert detection.id == 0
    assert detection.bbox == (10, 20, 100, 200)
    assert detection.confidence == 0.95
    assert detection.center == (55, 110)


def test_danger_detector_initialization():
    """Test DangerDetector initialization"""
    detector = DangerDetector()
    assert detector is not None
    assert detector.frame_number == 0
    assert len(detector.child_history) == 0


def test_danger_detector_empty_detections():
    """Test danger detection with no children"""
    detector = DangerDetector()
    image = create_test_image()
    events = detector.analyze(image, [])
    assert events == []


def test_danger_detector_reset():
    """Test resetting danger detector"""
    detector = DangerDetector()
    detector.frame_number = 100
    detector.reset()
    assert detector.frame_number == 0
    assert len(detector.child_history) == 0


def test_child_detector_draw_boxes():
    """Test drawing bounding boxes"""
    detector = ChildDetector()
    image = create_test_image()

    detection = ChildDetection(
        id=0,
        bbox=(50, 50, 150, 200),
        confidence=0.90,
        center=(100, 125),
        area=15000
    )

    annotated = detector.draw_boxes(image, [detection])
    assert annotated is not None
    assert annotated.shape == image.shape


def test_danger_event_creation():
    """Test DangerEvent dataclass"""
    from datetime import datetime
    from config.settings import DangerType

    event = DangerEvent(
        event_id="TEST001",
        danger_type=DangerType.FALL,
        child_id=1,
        confidence=0.85,
        severity="HIGH",
        timestamp=datetime.now(),
        location=(100, 200),
        description="Test fall event",
        frame_number=10,
        metadata={"test": "data"}
    )

    assert event.event_id == "TEST001"
    assert event.danger_type == DangerType.FALL
    assert event.severity == "HIGH"
    assert event.metadata["test"] == "data"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
