"""
Configuration settings for AikidMonitor
"""
import os
from pathlib import Path
from typing import List, Dict
from pydantic_settings import BaseSettings


# Base directory
BASE_DIR = Path(__file__).parent.parent


class Settings(BaseSettings):
    """Application settings"""

    # Application
    APP_NAME: str = "AikidMonitor"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = True

    # API
    API_HOST: str = "0.0.0.0"
    API_PORT: int = 8000

    # Database
    DATABASE_URL: str = "sqlite+aiosqlite:///./aikidmonitor.db"

    # Detection Settings
    CHILD_DETECTION_CONFIDENCE: float = 0.6  # Confidence threshold for child detection
    DANGER_DETECTION_CONFIDENCE: float = 0.7  # Higher threshold for danger detection

    # YOLOv8 Model
    YOLO_MODEL: str = "yolov8n.pt"  # Options: yolov8n, yolov8s, yolov8m, yolov8l, yolov8x
    YOLO_DEVICE: str = "cuda"  # "cuda" or "cpu"

    # Video Processing
    VIDEO_FRAME_WIDTH: int = 1280
    VIDEO_FRAME_HEIGHT: int = 720
    PROCESS_EVERY_N_FRAMES: int = 2  # Process every Nth frame to improve performance

    # Alert Settings
    ALERT_COOLDOWN_SECONDS: int = 30  # Minimum seconds between same-type alerts
    TEMPORAL_SMOOTHING_FRAMES: int = 5  # Number of consecutive frames needed to trigger alert

    # Danger Detection Thresholds
    FALL_VELOCITY_THRESHOLD: float = 50.0  # Pixels per frame
    FALL_DURATION_THRESHOLD: int = 3  # Frames
    HEAD_IMPACT_CONFIDENCE: float = 0.75
    CHOKING_GESTURE_CONFIDENCE: float = 0.7

    # Alert Severity Levels
    SEVERITY_LOW: str = "LOW"
    SEVERITY_MEDIUM: str = "MEDIUM"
    SEVERITY_HIGH: str = "HIGH"
    SEVERITY_CRITICAL: str = "CRITICAL"

    # Camera Configuration
    # Format: {"camera_id": "camera_name", "url": "rtsp://...", "classroom": "Sophomore A"}
    CAMERAS: List[Dict[str, str]] = [
        {
            "camera_id": "cam_001",
            "camera_name": "Sophomore A - Main",
            "url": "0",  # 0 for default webcam, or RTSP URL
            "classroom": "Sophomore A"
        }
    ]

    # Logging
    LOG_LEVEL: str = "INFO"
    LOG_FILE: str = str(BASE_DIR / "logs" / "app.log")
    DETECTION_LOG_FILE: str = str(BASE_DIR / "logs" / "detections.log")
    ALERT_LOG_FILE: str = str(BASE_DIR / "logs" / "alerts.log")

    # File Paths
    MODEL_DIR: Path = BASE_DIR / "models"
    OUTPUT_DIR: Path = BASE_DIR / "output"

    # Administrator Contacts (for critical alerts)
    ADMIN_EMAILS: List[str] = [
        "admin@daycare.com"
    ]

    # Feature Flags
    ENABLE_FALL_DETECTION: bool = True
    ENABLE_CHOKING_DETECTION: bool = True
    ENABLE_HEAD_INJURY_DETECTION: bool = True
    ENABLE_UNSUPERVISED_AREA_DETECTION: bool = False

    class Config:
        env_file = ".env"
        case_sensitive = True


# Singleton instance
settings = Settings()


# Danger types
class DangerType:
    FALL = "FALL"
    CHOKING = "CHOKING"
    HEAD_INJURY = "HEAD_INJURY"
    UNSUPERVISED_AREA = "UNSUPERVISED_AREA"
    UNKNOWN = "UNKNOWN"


# Detection classes
PERSON_CLASS_ID = 0  # COCO dataset person class
