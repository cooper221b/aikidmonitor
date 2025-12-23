# AikidMonitor - Usage Examples

Comprehensive examples for using AikidMonitor in various scenarios.

## Table of Contents

1. [Image Analysis](#image-analysis)
2. [Real-time Camera Monitoring](#real-time-camera-monitoring)
3. [Alert Integration](#alert-integration)
4. [Parent Portal Integration](#parent-portal-integration)
5. [Advanced Configuration](#advanced-configuration)

---

## Image Analysis

### Example 1: Analyze a Single Daycare Photo

```python
from src.detection.child_detector import ChildDetector
from src.detection.danger_detector import DangerDetector
import cv2

# Load your daycare image
image = cv2.imread("daycare_classroom.jpg")

# Initialize detectors
child_detector = ChildDetector()
danger_detector = DangerDetector()

# Detect children
children = child_detector.detect(image)
print(f"Found {len(children)} children")

for child in children:
    print(f"  Child #{child.id}: {child.confidence:.2%} confidence")
    print(f"  Location: {child.center}")

# Check for dangers
dangers = danger_detector.analyze(image, children)

if dangers:
    print(f"\n⚠️  {len(dangers)} potential danger(s) detected:")
    for danger in dangers:
        print(f"  - {danger.danger_type}: {danger.description}")
        print(f"    Severity: {danger.severity}, Confidence: {danger.confidence:.2%}")
else:
    print("\n✓ No immediate dangers detected")

# Create annotated image
annotated = child_detector.draw_boxes(image, children)
cv2.imwrite("output_annotated.jpg", annotated)
```

### Example 2: Batch Process Multiple Images

```python
import glob
import cv2
from pathlib import Path
from src.detection.child_detector import ChildDetector
from src.detection.danger_detector import DangerDetector

# Initialize detectors
child_detector = ChildDetector()
danger_detector = DangerDetector()

# Process all images in a directory
image_paths = glob.glob("classroom_photos/*.jpg")

results = []
for image_path in image_paths:
    image = cv2.imread(image_path)
    children = child_detector.detect(image)
    dangers = danger_detector.analyze(image, children)

    results.append({
        "filename": Path(image_path).name,
        "children_count": len(children),
        "dangers": len(dangers),
        "danger_types": [d.danger_type for d in dangers]
    })

    # Save annotated image
    annotated = child_detector.draw_boxes(image, children)
    output_path = f"annotated/{Path(image_path).name}"
    cv2.imwrite(output_path, annotated)

# Print summary
print("\nBatch Processing Results:")
print("-" * 60)
for result in results:
    print(f"{result['filename']}: {result['children_count']} children, "
          f"{result['dangers']} danger(s)")
```

### Example 3: Using the REST API

```python
import requests

# Upload and analyze an image
with open("daycare_photo.jpg", "rb") as f:
    response = requests.post(
        "http://localhost:8000/api/analyze-image",
        files={"file": f}
    )

result = response.json()
print(f"Children detected: {result['children_detected']}")
print(f"Dangers detected: {result['dangers_detected']}")

for danger in result['dangers']:
    print(f"\n⚠️  {danger['type']}")
    print(f"   Severity: {danger['severity']}")
    print(f"   Confidence: {danger['confidence']:.2%}")
    print(f"   {danger['description']}")
```

---

## Real-time Camera Monitoring

### Example 4: Monitor Single Camera

```python
import asyncio
from src.video.video_processor import VideoProcessor
from src.alerts.alert_manager import AlertManager

async def monitor_camera():
    # Initialize alert manager
    alert_manager = AlertManager()

    # Create video processor
    processor = VideoProcessor(
        camera_id="cam_001",
        source="0",  # Webcam, or RTSP URL
        alert_manager=alert_manager
    )

    # Start monitoring
    await processor.start()

# Run
asyncio.run(monitor_camera())
```

### Example 5: Monitor Multiple Cameras

```python
import asyncio
from src.video.video_processor import VideoProcessor
from src.alerts.alert_manager import alert_manager

async def monitor_multiple_cameras():
    cameras = [
        {"id": "cam_001", "source": "0"},
        {"id": "cam_002", "source": "rtsp://192.168.1.100/stream"},
        {"id": "cam_003", "source": "rtsp://192.168.1.101/stream"},
    ]

    processors = []
    tasks = []

    for camera in cameras:
        processor = VideoProcessor(
            camera_id=camera["id"],
            source=camera["source"],
            alert_manager=alert_manager
        )
        processors.append(processor)
        tasks.append(asyncio.create_task(processor.start()))

    # Run all processors concurrently
    await asyncio.gather(*tasks)

asyncio.run(monitor_multiple_cameras())
```

---

## Alert Integration

### Example 6: WebSocket Alert Listener

```javascript
// Connect to alert stream
const alertSocket = new WebSocket('ws://localhost:8000/ws/alerts');

alertSocket.onmessage = (event) => {
    const alert = JSON.parse(event.data);

    console.log('Alert received:', alert);

    // Handle based on severity
    switch (alert.severity) {
        case 'CRITICAL':
            handleCriticalAlert(alert);
            break;
        case 'HIGH':
            handleHighAlert(alert);
            break;
        case 'MEDIUM':
            handleMediumAlert(alert);
            break;
        default:
            handleLowAlert(alert);
    }
};

function handleCriticalAlert(alert) {
    // Immediate notification
    playAlarmSound();
    sendSMS(alert);
    sendEmail(alert);
    displayFullscreenWarning(alert);
}

function handleHighAlert(alert) {
    // Urgent notification
    showNotification(alert);
    logToDatabase(alert);
}
```

### Example 7: Python Alert Handler

```python
import asyncio
import websockets
import json

async def handle_alerts():
    uri = "ws://localhost:8000/ws/alerts"

    async with websockets.connect(uri) as websocket:
        print("Connected to alert stream")

        while True:
            message = await websocket.recv()
            alert = json.loads(message)

            if alert.get('type') == 'danger_alert':
                print(f"\n⚠️  ALERT: {alert['danger_type']}")
                print(f"   Child: #{alert['child_id']}")
                print(f"   Severity: {alert['severity']}")
                print(f"   Description: {alert['description']}")

                # Take action based on severity
                if alert['severity'] == 'CRITICAL':
                    await send_emergency_notification(alert)

asyncio.run(handle_alerts())
```

### Example 8: Email Alert Integration

```python
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart

def send_alert_email(alert, recipients):
    """Send email alert to administrators"""

    # Email configuration
    smtp_server = "smtp.gmail.com"
    smtp_port = 587
    sender_email = "alerts@daycare.com"
    sender_password = "your_password"

    # Create message
    msg = MIMEMultipart()
    msg['From'] = sender_email
    msg['To'] = ", ".join(recipients)
    msg['Subject'] = f"[{alert['severity']}] Daycare Safety Alert - {alert['danger_type']}"

    # Email body
    body = f"""
    Safety Alert from AikidMonitor

    Type: {alert['danger_type']}
    Severity: {alert['severity']}
    Child ID: #{alert['child_id']}
    Time: {alert['timestamp']}
    Location: {alert['location']}

    Description: {alert['description']}

    Confidence: {alert['confidence']:.0%}

    Please check the camera feed immediately and take appropriate action.
    """

    msg.attach(MIMEText(body, 'plain'))

    # Send email
    try:
        with smtplib.SMTP(smtp_server, smtp_port) as server:
            server.starttls()
            server.login(sender_email, sender_password)
            server.send_message(msg)
        print(f"Alert email sent to {len(recipients)} recipient(s)")
    except Exception as e:
        print(f"Failed to send email: {e}")
```

---

## Parent Portal Integration

### Example 9: Find Specific Child

```python
import requests

def find_my_child(child_id):
    """Find a specific child in the camera feeds"""

    # Get all cameras
    response = requests.get("http://localhost:8000/api/cameras")
    cameras = response.json()["cameras"]

    # Check each camera
    for camera in cameras:
        # Get current snapshot
        snapshot_url = f"http://localhost:8000/api/cameras/{camera['camera_id']}/snapshot"
        response = requests.get(snapshot_url)

        # You would need to track which child_id belongs to which actual child
        # This is a simplified example

        print(f"Checking {camera['camera_name']}...")

    return None

# Usage
child_location = find_my_child(child_id=123)
```

### Example 10: Child Location Tracking

```javascript
// React component for parent portal
import React, { useEffect, useState } from 'react';

function ChildLocationTracker({ childId }) {
    const [location, setLocation] = useState(null);
    const [snapshot, setSnapshot] = useState(null);

    useEffect(() => {
        // Connect to alert stream
        const ws = new WebSocket('ws://localhost:8000/ws/alerts');

        ws.onmessage = (event) => {
            const data = JSON.parse(event.data);

            // Update location if it's our child
            if (data.child_id === childId) {
                setLocation({
                    camera: data.camera_id,
                    position: data.location,
                    timestamp: data.timestamp
                });
            }
        };

        // Fetch current snapshot
        const fetchSnapshot = async () => {
            const response = await fetch(
                `http://localhost:8000/api/cameras/cam_001/snapshot`
            );
            const blob = await response.blob();
            setSnapshot(URL.createObjectURL(blob));
        };

        fetchSnapshot();
        const interval = setInterval(fetchSnapshot, 5000);

        return () => {
            ws.close();
            clearInterval(interval);
        };
    }, [childId]);

    return (
        <div>
            <h2>My Child's Location</h2>
            {location && (
                <div>
                    <p>Camera: {location.camera}</p>
                    <p>Last seen: {new Date(location.timestamp).toLocaleTimeString()}</p>
                </div>
            )}
            {snapshot && <img src={snapshot} alt="Camera view" />}
        </div>
    );
}
```

---

## Advanced Configuration

### Example 11: Custom Danger Detector

```python
from src.detection.danger_detector import DangerDetector, DangerEvent
from datetime import datetime

class CustomDangerDetector(DangerDetector):
    """Extended danger detector with custom rules"""

    def _detect_unsupervised_area(self, frame, detections):
        """Detect children in unsupervised areas"""
        events = []

        # Define restricted areas (x1, y1, x2, y2)
        restricted_areas = [
            (0, 0, 100, 480),  # Left corner
            (1180, 0, 1280, 480),  # Right corner
        ]

        for detection in detections:
            x, y = detection.center

            for area in restricted_areas:
                x1, y1, x2, y2 = area
                if x1 <= x <= x2 and y1 <= y <= y2:
                    event = DangerEvent(
                        event_id=self._generate_event_id(),
                        danger_type="UNSUPERVISED_AREA",
                        child_id=detection.id,
                        confidence=0.9,
                        severity="MEDIUM",
                        timestamp=datetime.now(),
                        location=detection.center,
                        description="Child in unsupervised area",
                        frame_number=self.frame_number,
                        metadata={"area": area}
                    )
                    events.append(event)

        return events
```

### Example 12: Custom Alert Actions

```python
from src.alerts.alert_manager import AlertManager

class CustomAlertManager(AlertManager):
    """Extended alert manager with custom actions"""

    async def send_alert(self, event):
        # Call parent method
        await super().send_alert(event)

        # Custom actions based on danger type
        if event.danger_type == "CHOKING":
            await self._dispatch_nurse(event)
        elif event.danger_type == "FALL":
            await self._check_for_injury(event)

    async def _dispatch_nurse(self, event):
        """Send immediate notification to nurse"""
        print(f"🏥 Nurse dispatched to {event.location}")
        # Implement actual dispatch logic

    async def _check_for_injury(self, event):
        """Monitor child after fall"""
        print(f"📋 Monitoring child #{event.child_id} for injury signs")
        # Implement monitoring logic
```

---

## Testing and Development

### Example 13: Unit Testing

```python
import pytest
from src.detection.child_detector import ChildDetector
import cv2
import numpy as np

def test_detection_accuracy():
    """Test detection with known image"""
    detector = ChildDetector()

    # Load test image with known number of people
    image = cv2.imread("tests/fixtures/classroom_5_children.jpg")

    detections = detector.detect(image)

    # Assert we detected the right number
    assert len(detections) == 5, f"Expected 5 children, found {len(detections)}"

    # Assert confidence is above threshold
    for det in detections:
        assert det.confidence >= 0.6, f"Detection confidence too low: {det.confidence}"
```

### Example 14: Performance Benchmarking

```python
import time
import cv2
from src.detection.child_detector import ChildDetector

def benchmark_detection():
    """Benchmark detection performance"""
    detector = ChildDetector()
    image = cv2.imread("test_image.jpg")

    # Warm up
    for _ in range(5):
        detector.detect(image)

    # Benchmark
    iterations = 100
    start_time = time.time()

    for _ in range(iterations):
        detections = detector.detect(image)

    end_time = time.time()
    elapsed = end_time - start_time

    fps = iterations / elapsed
    avg_time = (elapsed / iterations) * 1000  # ms

    print(f"Performance Benchmark:")
    print(f"  FPS: {fps:.2f}")
    print(f"  Avg time per frame: {avg_time:.2f} ms")
    print(f"  Total time: {elapsed:.2f} seconds")

if __name__ == "__main__":
    benchmark_detection()
```

---

## Production Deployment

### Example 15: Docker Deployment

```bash
# Build the image
docker build -t aikidmonitor:latest .

# Run with GPU support
docker run -d \
  --name aikidmonitor \
  --gpus all \
  -p 8000:8000 \
  -v $(pwd)/logs:/app/logs \
  -v $(pwd)/models:/app/models \
  -e YOLO_DEVICE=cuda \
  aikidmonitor:latest

# View logs
docker logs -f aikidmonitor
```

### Example 16: Kubernetes Deployment

```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: aikidmonitor
spec:
  replicas: 1
  selector:
    matchLabels:
      app: aikidmonitor
  template:
    metadata:
      labels:
        app: aikidmonitor
    spec:
      containers:
      - name: aikidmonitor
        image: aikidmonitor:latest
        ports:
        - containerPort: 8000
        env:
        - name: YOLO_DEVICE
          value: "cuda"
        resources:
          limits:
            nvidia.com/gpu: 1
---
apiVersion: v1
kind: Service
metadata:
  name: aikidmonitor-service
spec:
  selector:
    app: aikidmonitor
  ports:
  - port: 8000
    targetPort: 8000
  type: LoadBalancer
```

---

## Integration Examples

### Example 17: Slack Integration

```python
import requests

def send_slack_alert(alert, webhook_url):
    """Send alert to Slack channel"""

    color = {
        "CRITICAL": "#ff0000",
        "HIGH": "#ff8800",
        "MEDIUM": "#ffcc00",
        "LOW": "#00ff00"
    }.get(alert['severity'], "#cccccc")

    payload = {
        "attachments": [{
            "color": color,
            "title": f"Safety Alert: {alert['danger_type']}",
            "text": alert['description'],
            "fields": [
                {"title": "Severity", "value": alert['severity'], "short": True},
                {"title": "Child ID", "value": str(alert['child_id']), "short": True},
                {"title": "Confidence", "value": f"{alert['confidence']:.0%}", "short": True},
                {"title": "Time", "value": alert['timestamp'], "short": True}
            ]
        }]
    }

    response = requests.post(webhook_url, json=payload)
    return response.status_code == 200
```

---

These examples should help you get started with AikidMonitor. For more information, see the [README.md](README.md) and [SETUP.md](SETUP.md).
