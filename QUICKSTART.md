# AikidMonitor - Quick Start Guide

Get up and running with AikidMonitor in 5 minutes!

## What is AikidMonitor?

AikidMonitor is an AI-powered safety monitoring system for daycare facilities that:
- ✅ Detects and tracks children in camera feeds with bounding boxes
- ✅ Identifies potential dangers (falls, choking, head injuries)
- ✅ Sends real-time alerts to administrators
- ✅ Minimizes false positives with smart detection algorithms
- ✅ Provides a web dashboard for monitoring

## Installation

### Option 1: Quick Start Script (Recommended)

**Linux/Mac:**
```bash
chmod +x run.sh
./run.sh
```

**Windows:**
```cmd
run.bat
```

This will automatically:
1. Create a virtual environment
2. Install all dependencies
3. Set up configuration
4. Start the API server

### Option 2: Manual Installation

```bash
# Create virtual environment
python3 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Copy configuration
cp .env.example .env

# Start the server
python -m uvicorn src.api.app:app --host 0.0.0.0 --port 8000
```

## Testing with Your Daycare Image

### 1. Analyze a Single Image

```bash
# Activate virtual environment
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Run the demo script with your image
python demo.py path/to/your/daycare_image.jpg

# Example with the provided image
python demo.py daycare_screenshot.jpg output_annotated.jpg
```

This will:
- Detect all children in the image
- Draw bounding boxes around each child
- Check for potential dangers
- Save an annotated image
- Display the results

### 2. Use the REST API

Start the server:
```bash
python -m uvicorn src.api.app:app --host 0.0.0.0 --port 8000
```

Analyze an image via API:
```bash
curl -X POST -F "file=@your_image.jpg" http://localhost:8000/api/analyze-image
```

### 3. View the Dashboard

1. Start the server (see above)
2. Open `web/dashboard.html` in your browser
3. Connect to your camera or view snapshots

## Accessing the System

Once running, you can access:

- **API Documentation**: http://localhost:8000/docs
- **Health Check**: http://localhost:8000/api/health
- **WebSocket Alerts**: ws://localhost:8000/ws/alerts
- **Dashboard**: Open `web/dashboard.html` in browser

## Configuring Your Cameras

Edit `config/settings.py`:

```python
CAMERAS: List[Dict[str, str]] = [
    {
        "camera_id": "cam_001",
        "camera_name": "Sophomore A - Main",
        "url": "0",  # Use "0" for webcam, or RTSP URL for IP camera
        "classroom": "Sophomore A"
    }
]
```

### Camera URL Examples

**Webcam:**
```python
"url": "0"  # Default webcam
```

**IP Camera (RTSP):**
```python
"url": "rtsp://192.168.1.100/stream1"
```

**IP Camera with Authentication:**
```python
"url": "rtsp://username:password@192.168.1.100:554/stream"
```

**Video File (for testing):**
```python
"url": "/path/to/video.mp4"
```

## Key Features

### 1. Child Detection
Every child in the camera view is:
- Automatically detected using YOLOv8 AI
- Surrounded by a colored bounding box
- Tracked with a unique ID
- Visible to parents in the dashboard

### 2. Danger Detection

**Fall Detection:**
- Detects rapid downward movement
- Identifies when a child hits the floor
- Checks for head impacts

**Choking Detection:**
- Monitors for distress postures
- Detects hands-to-throat gestures
- Identifies unusual stillness

**Head Injury Detection:**
- Tracks sudden impacts
- Monitors rapid movement followed by stillness
- High-priority alerts for potential injuries

### 3. Alert System

Alerts are categorized by severity:
- 🔴 **CRITICAL**: Immediate action required (head injury, severe fall)
- 🟠 **HIGH**: Urgent attention needed (potential choking)
- 🟡 **MEDIUM**: Monitor closely
- 🟢 **LOW**: Informational

### 4. False Positive Reduction

The system uses multiple strategies to avoid false alarms:
- **Confidence Thresholds**: Only alerts when AI is confident
- **Temporal Smoothing**: Requires sustained detection over multiple frames
- **Cooldown Periods**: Prevents duplicate alerts
- **Multi-signal Verification**: Combines multiple indicators

## Common Use Cases

### For Administrators

**Monitor all classrooms:**
```bash
# Start the system
./run.sh

# Open dashboard
# Open web/dashboard.html in your browser
```

**Receive real-time alerts:**
- Alerts appear in the dashboard instantly
- Critical alerts include visual and audio notifications
- Full alert history is maintained

### For Parents

**Find your child:**
- View the camera feed in the parent portal
- Your child is highlighted with a bounding box
- See their current location in the classroom

### For Safety Teams

**Review incidents:**
```bash
# Get all critical alerts
curl http://localhost:8000/api/alerts?severity=CRITICAL

# Get fall incidents
curl http://localhost:8000/api/alerts?danger_type=FALL
```

## Tuning Detection Sensitivity

Edit `.env` to adjust sensitivity:

**More Sensitive (more alerts, more false positives):**
```bash
CHILD_DETECTION_CONFIDENCE=0.4
DANGER_DETECTION_CONFIDENCE=0.5
ALERT_COOLDOWN_SECONDS=15
```

**Less Sensitive (fewer alerts, may miss some events):**
```bash
CHILD_DETECTION_CONFIDENCE=0.7
DANGER_DETECTION_CONFIDENCE=0.8
ALERT_COOLDOWN_SECONDS=60
```

**Balanced (recommended):**
```bash
CHILD_DETECTION_CONFIDENCE=0.6
DANGER_DETECTION_CONFIDENCE=0.7
ALERT_COOLDOWN_SECONDS=30
```

## Performance Tips

### For Real-time Processing

1. **Use a GPU** (10-20x faster):
   ```bash
   YOLO_DEVICE=cuda
   ```

2. **Process fewer frames**:
   ```bash
   PROCESS_EVERY_N_FRAMES=3  # Process every 3rd frame
   ```

3. **Use smaller resolution**:
   ```bash
   VIDEO_FRAME_WIDTH=640
   VIDEO_FRAME_HEIGHT=480
   ```

### Expected Performance

| Configuration | FPS | Use Case |
|--------------|-----|----------|
| YOLOv8n + GPU | 30-60 | Real-time, multiple cameras |
| YOLOv8n + CPU | 5-15 | Single camera, acceptable |
| YOLOv8s + GPU | 20-40 | Higher accuracy needed |
| YOLOv8s + CPU | 2-8 | Testing only |

## Troubleshooting

**Camera won't connect:**
```bash
# Test camera access
python -c "import cv2; cap = cv2.VideoCapture(0); print('OK' if cap.isOpened() else 'FAIL')"
```

**Too many false alerts:**
- Increase `DANGER_DETECTION_CONFIDENCE` in `.env`
- Increase `ALERT_COOLDOWN_SECONDS`
- Increase `TEMPORAL_SMOOTHING_FRAMES`

**System is slow:**
- Set `YOLO_DEVICE=cpu` if no GPU
- Increase `PROCESS_EVERY_N_FRAMES`
- Use `YOLO_MODEL=yolov8n.pt` (fastest)

**No alerts appearing:**
- Check if features are enabled in `.env`
- Lower `DANGER_DETECTION_CONFIDENCE`
- Check logs in `logs/app.log`

## Next Steps

1. **Read the full documentation**: See [README.md](README.md)
2. **Detailed setup guide**: See [SETUP.md](SETUP.md)
3. **Configure cameras**: Edit `config/settings.py`
4. **Test with your images**: Run `python demo.py your_image.jpg`
5. **Deploy to production**: See SETUP.md for deployment guide

## Support

- Check logs: `logs/app.log`, `logs/alerts.log`
- API documentation: http://localhost:8000/docs
- GitHub issues: [Report a bug](https://github.com/your-repo/issues)

---

**Safety First**: AikidMonitor is designed to assist, not replace, human supervision. Always maintain proper staff-to-child ratios and use this system as an additional safety layer.
