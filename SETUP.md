# AikidMonitor Setup Guide

Complete guide to setting up and running the AikidMonitor daycare safety monitoring system.

## Quick Start

### Prerequisites

- Python 3.9 or higher
- (Optional) NVIDIA GPU with CUDA for faster processing
- Webcam or IP camera access

### Installation Steps

1. **Clone the repository**
```bash
git clone <repository-url>
cd aikidmonitor
```

2. **Create virtual environment**
```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

3. **Install dependencies**
```bash
pip install -r requirements.txt
```

4. **Configure the system**
```bash
cp .env.example .env
# Edit .env with your settings
```

5. **Test with demo image**
```bash
python demo.py your_daycare_image.jpg
```

6. **Start the API server**
```bash
python -m uvicorn src.api.app:app --host 0.0.0.0 --port 8000 --reload
```

7. **Access the API**
- Open browser to `http://localhost:8000/docs` for interactive API documentation
- WebSocket alerts: `ws://localhost:8000/ws/alerts`

## Docker Setup (Recommended for Production)

1. **Build and run with Docker Compose**
```bash
docker-compose up -d
```

2. **View logs**
```bash
docker-compose logs -f
```

3. **Stop the service**
```bash
docker-compose down
```

## Configuration

### Camera Setup

Edit `config/settings.py` to add your cameras:

```python
CAMERAS: List[Dict[str, str]] = [
    {
        "camera_id": "cam_001",
        "camera_name": "Sophomore A - Main",
        "url": "0",  # 0 for webcam, or "rtsp://camera-ip/stream"
        "classroom": "Sophomore A"
    },
    {
        "camera_id": "cam_002",
        "camera_name": "Junior B - Corner",
        "url": "rtsp://192.168.1.100/stream1",
        "classroom": "Junior B"
    }
]
```

### Detection Tuning

Adjust detection sensitivity in `.env`:

```bash
# Lower = more detections (more false positives)
# Higher = fewer detections (may miss some events)
CHILD_DETECTION_CONFIDENCE=0.6
DANGER_DETECTION_CONFIDENCE=0.7

# Reduce false alerts
ALERT_COOLDOWN_SECONDS=30
TEMPORAL_SMOOTHING_FRAMES=5
```

### GPU Configuration

For CUDA-enabled GPU:

```bash
# In .env
YOLO_DEVICE=cuda

# Verify CUDA is available
python -c "import torch; print(torch.cuda.is_available())"
```

For CPU-only:

```bash
YOLO_DEVICE=cpu
```

## API Usage

### REST Endpoints

**Health Check**
```bash
curl http://localhost:8000/api/health
```

**List Cameras**
```bash
curl http://localhost:8000/api/cameras
```

**Get Alerts**
```bash
curl http://localhost:8000/api/alerts?limit=50
```

**Analyze Image**
```bash
curl -X POST -F "file=@daycare_image.jpg" http://localhost:8000/api/analyze-image
```

**Get Camera Snapshot**
```bash
curl http://localhost:8000/api/cameras/cam_001/snapshot --output snapshot.jpg
```

### WebSocket Connections

**Real-time Alerts (JavaScript)**
```javascript
const ws = new WebSocket('ws://localhost:8000/ws/alerts');

ws.onmessage = (event) => {
    const alert = JSON.parse(event.data);
    console.log('Alert received:', alert);

    if (alert.severity === 'CRITICAL') {
        // Handle critical alert
        notifyAdministrators(alert);
    }
};
```

**Video Stream (JavaScript)**
```javascript
const ws = new WebSocket('ws://localhost:8000/ws/video/cam_001');

ws.onmessage = (event) => {
    const blob = new Blob([event.data], {type: 'image/jpeg'});
    const imageUrl = URL.createObjectURL(blob);
    document.getElementById('video-feed').src = imageUrl;
};
```

## Testing

### Test Image Analysis

```bash
# Basic test
python demo.py test_image.jpg

# Save to specific output
python demo.py daycare_photo.jpg annotated_result.jpg
```

### Run API Tests

```bash
pytest tests/
```

## Performance Optimization

### For Real-time Processing

1. **Use GPU if available**
   - 10-20x faster than CPU
   - Set `YOLO_DEVICE=cuda`

2. **Adjust frame processing rate**
   ```bash
   PROCESS_EVERY_N_FRAMES=2  # Process every 2nd frame
   ```

3. **Use smaller YOLO model**
   ```bash
   YOLO_MODEL=yolov8n.pt  # Fastest (recommended)
   # YOLO_MODEL=yolov8s.pt  # Balanced
   # YOLO_MODEL=yolov8m.pt  # More accurate but slower
   ```

4. **Reduce video resolution**
   ```bash
   VIDEO_FRAME_WIDTH=640
   VIDEO_FRAME_HEIGHT=480
   ```

### Expected Performance

- **YOLOv8n + GPU**: 30-60 FPS (real-time)
- **YOLOv8n + CPU**: 5-15 FPS
- **YOLOv8s + GPU**: 20-40 FPS
- **YOLOv8s + CPU**: 2-8 FPS

## Troubleshooting

### Camera Connection Issues

**Problem**: Camera fails to connect

**Solution**:
```bash
# Test camera access
python -c "import cv2; cap = cv2.VideoCapture(0); print('Success' if cap.isOpened() else 'Failed')"

# For RTSP streams, verify URL format:
# rtsp://username:password@camera-ip:port/stream
```

### CUDA/GPU Issues

**Problem**: GPU not detected

**Solution**:
```bash
# Install CUDA-compatible PyTorch
pip install torch torchvision --index-url https://download.pytorch.org/whl/cu118

# Verify CUDA
python -c "import torch; print(f'CUDA available: {torch.cuda.is_available()}')"
```

### High False Positive Rate

**Problem**: Too many false alerts

**Solution**:
1. Increase confidence thresholds
   ```bash
   DANGER_DETECTION_CONFIDENCE=0.8
   ```

2. Increase temporal smoothing
   ```bash
   TEMPORAL_SMOOTHING_FRAMES=7
   ```

3. Increase cooldown period
   ```bash
   ALERT_COOLDOWN_SECONDS=60
   ```

### Memory Issues

**Problem**: Out of memory errors

**Solution**:
1. Use smaller model: `YOLO_MODEL=yolov8n.pt`
2. Reduce frame size: `VIDEO_FRAME_WIDTH=640`
3. Process fewer frames: `PROCESS_EVERY_N_FRAMES=3`
4. Limit camera count

## Production Deployment

### Security Considerations

1. **Enable authentication**
   - Add API key authentication
   - Use HTTPS/WSS instead of HTTP/WS
   - Restrict CORS origins

2. **Network security**
   - Deploy behind firewall
   - Use VPN for remote access
   - Isolate camera network

3. **Privacy compliance**
   - Obtain parent consent
   - Limit video retention
   - Encrypt stored data
   - Restrict access to authorized personnel

### Monitoring

1. **Set up logging**
   ```bash
   # Logs are stored in logs/
   tail -f logs/app.log
   tail -f logs/alerts.log
   ```

2. **Health monitoring**
   ```bash
   # Check system health
   curl http://localhost:8000/api/health
   ```

3. **Alert statistics**
   ```bash
   # View alert stats
   curl http://localhost:8000/api/alerts/stats
   ```

## Support

For issues or questions:
- Check the [README.md](README.md)
- Review error logs in `logs/`
- Open an issue on GitHub

## License

[Your License Here]
