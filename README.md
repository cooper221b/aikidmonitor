# AikidMonitor - Daycare Safety Monitoring System

An AI-powered safety monitoring system for daycare facilities that provides real-time child detection, tracking, and danger alerting.

## Features

### 1. Child Detection & Tracking
- Real-time detection of children in camera feeds
- Bounding boxes around each detected child
- Individual child tracking across frames
- Parent portal to locate their child

### 2. Danger Detection
- **Fall Detection**: Identifies when a child falls and hits their head
- **Choking Detection**: Detects choking gestures and distress signals
- **Head Injury Detection**: Monitors for sudden impacts and concerning behaviors
- **Unsupervised Area Detection**: Alerts when children are in restricted areas

### 3. Alert System
- Real-time alerts to administrators via WebSocket
- Severity-based alert classification (Low, Medium, High, Critical)
- False positive reduction through confidence thresholds and temporal analysis
- Alert history and logging

## System Architecture

```
┌─────────────────┐
│  Camera Feeds   │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│ Video Processor │
│   (OpenCV)      │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│ Child Detector  │
│   (YOLOv8)      │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│ Danger Detector │
│ (Pose + Action) │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│ Alert Manager   │
│  (WebSocket)    │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│ Administrators  │
│    & Parents    │
└─────────────────┘
```

## Installation

### Prerequisites
- Python 3.9+
- CUDA-capable GPU (recommended for real-time processing)
- Webcam or IP camera access

### Setup

1. Clone the repository:
```bash
git clone <repository-url>
cd aikidmonitor
```

2. Create a virtual environment:
```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

3. Install dependencies:
```bash
pip install -r requirements.txt
```

4. Configure the system:
```bash
cp config/settings.example.py config/settings.py
# Edit config/settings.py with your camera URLs and settings
```

5. Run the application:
```bash
python -m src.api.app
```

## Usage

### Starting the Monitoring System

```bash
# Start the API server
uvicorn src.api.app:app --host 0.0.0.0 --port 8000 --reload
```

### Processing a Single Image

```python
from src.detection.child_detector import ChildDetector
from src.detection.danger_detector import DangerDetector
import cv2

# Initialize detectors
child_detector = ChildDetector()
danger_detector = DangerDetector()

# Load image
image = cv2.imread("daycare_image.jpg")

# Detect children
children = child_detector.detect(image)

# Check for dangers
dangers = danger_detector.analyze(image, children)

# Draw bounding boxes
annotated_image = child_detector.draw_boxes(image, children)
```

### WebSocket API for Real-time Alerts

```javascript
// Connect to alert stream
const ws = new WebSocket('ws://localhost:8000/ws/alerts');

ws.onmessage = (event) => {
    const alert = JSON.parse(event.data);
    console.log('Alert:', alert);
    // Handle alert based on severity
    if (alert.severity === 'CRITICAL') {
        // Immediate action required
    }
};
```

## Configuration

Edit `config/settings.py` to configure:

- Camera URLs and sources
- Detection thresholds
- Alert sensitivity
- Database connection
- Administrator contacts

## Safety Considerations

### False Positive Reduction

The system implements multiple strategies to minimize false alarms:

1. **Confidence Thresholds**: Only triggers alerts above configurable confidence levels
2. **Temporal Smoothing**: Requires sustained detection over multiple frames
3. **Context Analysis**: Considers environmental factors and normal behavior patterns
4. **Multi-signal Verification**: Combines multiple detection signals before alerting

### Privacy & Security

- All video processing occurs on-premises
- No video data is stored unless an incident is detected
- Parent access is restricted to their own child's location
- Administrator authentication required for all alert access

## API Endpoints

### REST API

- `GET /api/cameras` - List all cameras
- `GET /api/cameras/{camera_id}/status` - Get camera status
- `GET /api/children` - List detected children
- `GET /api/children/{child_id}/location` - Get child's current location
- `GET /api/alerts` - Get alert history
- `GET /api/alerts/{alert_id}` - Get specific alert details

### WebSocket

- `ws://localhost:8000/ws/alerts` - Real-time alert stream
- `ws://localhost:8000/ws/video/{camera_id}` - Real-time video with annotations

## Testing

Run tests with:
```bash
pytest tests/
```

## Performance Optimization

For best performance:

1. Use a GPU with CUDA support
2. Adjust detection resolution in config (lower = faster)
3. Limit simultaneous camera feeds based on hardware
4. Use hardware-accelerated video decoding

## Monitoring and Logging

Logs are stored in `logs/` directory:
- `app.log` - General application logs
- `detections.log` - Detection events
- `alerts.log` - Alert history

## License

[Your License Here]

## Support

For issues and questions, please contact: [Your Contact Info]

## Acknowledgments

- YOLOv8 by Ultralytics for object detection
- OpenCV for video processing
- FastAPI for the web framework
