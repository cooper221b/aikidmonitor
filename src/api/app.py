"""
FastAPI Application for AikidMonitor
Provides REST API and WebSocket endpoints for daycare safety monitoring
"""
import asyncio
import cv2
import numpy as np
from typing import List, Optional
from fastapi import FastAPI, WebSocket, WebSocketDisconnect, HTTPException, UploadFile, File
from fastapi.responses import StreamingResponse, JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
from loguru import logger
import io

from config.settings import settings
from src.video.video_processor import VideoProcessor
from src.alerts.alert_manager import alert_manager
from src.detection.child_detector import ChildDetector
from src.detection.danger_detector import DangerDetector


# Global state
video_processors: dict = {}
processing_tasks: dict = {}


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Application lifespan manager
    Starts video processors on startup, cleans up on shutdown
    """
    logger.info("Starting AikidMonitor application...")

    # Initialize video processors for configured cameras
    for camera_config in settings.CAMERAS:
        camera_id = camera_config["camera_id"]
        source = camera_config["url"]

        try:
            processor = VideoProcessor(
                camera_id=camera_id,
                source=source,
                alert_manager=alert_manager
            )
            video_processors[camera_id] = processor

            # Start processing in background
            task = asyncio.create_task(processor.start())
            processing_tasks[camera_id] = task

            logger.success(f"Started processor for camera {camera_id}")
        except Exception as e:
            logger.error(f"Failed to start processor for camera {camera_id}: {e}")

    logger.success("AikidMonitor application started successfully")

    yield

    # Cleanup
    logger.info("Shutting down AikidMonitor application...")

    for camera_id, processor in video_processors.items():
        await processor.stop()

    for camera_id, task in processing_tasks.items():
        task.cancel()
        try:
            await task
        except asyncio.CancelledError:
            pass

    logger.success("AikidMonitor application shut down successfully")


# Create FastAPI app
app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="AI-powered daycare safety monitoring system",
    lifespan=lifespan
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure appropriately for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ============================================================================
# REST API Endpoints
# ============================================================================

@app.get("/")
async def root():
    """Root endpoint"""
    return {
        "name": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "status": "operational",
        "cameras": len(video_processors),
        "active_alerts": len(alert_manager.active_connections)
    }


@app.get("/api/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "cameras": {
            camera_id: {
                "running": processor.is_running,
                "frames_processed": processor.stats.frames_processed,
                "fps": processor.stats.fps
            }
            for camera_id, processor in video_processors.items()
        }
    }


@app.get("/api/cameras")
async def list_cameras():
    """List all configured cameras"""
    cameras = []
    for config in settings.CAMERAS:
        camera_id = config["camera_id"]
        processor = video_processors.get(camera_id)

        camera_info = {
            **config,
            "status": "running" if processor and processor.is_running else "stopped",
            "stats": processor.get_stats() if processor else None
        }
        cameras.append(camera_info)

    return {"cameras": cameras}


@app.get("/api/cameras/{camera_id}/status")
async def get_camera_status(camera_id: str):
    """Get status of a specific camera"""
    processor = video_processors.get(camera_id)

    if not processor:
        raise HTTPException(status_code=404, detail="Camera not found")

    return {
        "camera_id": camera_id,
        "running": processor.is_running,
        "stats": processor.get_stats(),
        "detector_stats": processor.child_detector.get_statistics()
    }


@app.get("/api/alerts")
async def get_alerts(
    limit: int = 100,
    severity: Optional[str] = None,
    danger_type: Optional[str] = None
):
    """Get alert history"""
    alerts = alert_manager.get_alert_history(
        limit=limit,
        severity=severity,
        danger_type=danger_type
    )

    return {
        "total": len(alerts),
        "alerts": alerts
    }


@app.get("/api/alerts/stats")
async def get_alert_stats():
    """Get alert statistics"""
    return alert_manager.get_statistics()


@app.post("/api/alerts/clear")
async def clear_alerts():
    """Clear alert history"""
    alert_manager.clear_history()
    return {"message": "Alert history cleared"}


@app.post("/api/analyze-image")
async def analyze_image(file: UploadFile = File(...)):
    """
    Analyze a single image for children and dangers

    Upload an image to detect children and check for potential dangers
    """
    try:
        # Read image
        contents = await file.read()
        nparr = np.frombuffer(contents, np.uint8)
        image = cv2.imdecode(nparr, cv2.IMREAD_COLOR)

        if image is None:
            raise HTTPException(status_code=400, detail="Invalid image file")

        # Initialize detectors
        child_detector = ChildDetector()
        danger_detector = DangerDetector()

        # Detect children
        detections = child_detector.detect(image)

        # Analyze for dangers
        danger_events = danger_detector.analyze(image, detections)

        # Draw annotations
        annotated_image = child_detector.draw_boxes(image, detections)

        # Encode annotated image
        _, buffer = cv2.imencode('.jpg', annotated_image)
        annotated_bytes = buffer.tobytes()

        # Format results
        results = {
            "children_detected": len(detections),
            "children": [
                {
                    "id": det.id,
                    "bbox": det.bbox,
                    "confidence": det.confidence,
                    "center": det.center
                }
                for det in detections
            ],
            "dangers_detected": len(danger_events),
            "dangers": [
                {
                    "event_id": event.event_id,
                    "type": event.danger_type,
                    "child_id": event.child_id,
                    "severity": event.severity,
                    "confidence": event.confidence,
                    "description": event.description
                }
                for event in danger_events
            ]
        }

        return JSONResponse(content=results)

    except Exception as e:
        logger.error(f"Error analyzing image: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/cameras/{camera_id}/snapshot")
async def get_snapshot(camera_id: str, annotated: bool = True):
    """Get current snapshot from camera"""
    processor = video_processors.get(camera_id)

    if not processor:
        raise HTTPException(status_code=404, detail="Camera not found")

    frame = processor.get_latest_frame(annotated=annotated)

    if frame is None:
        raise HTTPException(status_code=503, detail="No frame available")

    # Encode frame as JPEG
    _, buffer = cv2.imencode('.jpg', frame)

    return StreamingResponse(
        io.BytesIO(buffer.tobytes()),
        media_type="image/jpeg"
    )


# ============================================================================
# WebSocket Endpoints
# ============================================================================

@app.websocket("/ws/alerts")
async def websocket_alerts(websocket: WebSocket):
    """
    WebSocket endpoint for real-time alerts

    Connect to receive real-time safety alerts
    """
    await websocket.accept()
    await alert_manager.register_connection(websocket)

    try:
        while True:
            # Keep connection alive
            await websocket.receive_text()
    except WebSocketDisconnect:
        await alert_manager.unregister_connection(websocket)
        logger.info("Alert WebSocket client disconnected")
    except Exception as e:
        logger.error(f"WebSocket error: {e}")
        await alert_manager.unregister_connection(websocket)


@app.websocket("/ws/video/{camera_id}")
async def websocket_video(websocket: WebSocket, camera_id: str):
    """
    WebSocket endpoint for real-time video stream

    Connect to receive real-time annotated video frames
    """
    processor = video_processors.get(camera_id)

    if not processor:
        await websocket.close(code=1008, reason="Camera not found")
        return

    await websocket.accept()
    logger.info(f"Video stream WebSocket client connected for camera {camera_id}")

    try:
        while True:
            frame = processor.get_latest_frame(annotated=True)

            if frame is not None:
                # Encode frame as JPEG
                _, buffer = cv2.imencode('.jpg', frame, [cv2.IMWRITE_JPEG_QUALITY, 80])

                # Send frame
                await websocket.send_bytes(buffer.tobytes())

            # Wait before sending next frame (30 FPS)
            await asyncio.sleep(1/30)

    except WebSocketDisconnect:
        logger.info(f"Video stream WebSocket client disconnected for camera {camera_id}")
    except Exception as e:
        logger.error(f"WebSocket error: {e}")


# ============================================================================
# Main entry point
# ============================================================================

if __name__ == "__main__":
    import uvicorn

    logger.info(f"Starting {settings.APP_NAME} v{settings.APP_VERSION}")

    uvicorn.run(
        "src.api.app:app",
        host=settings.API_HOST,
        port=settings.API_PORT,
        reload=settings.DEBUG,
        log_level=settings.LOG_LEVEL.lower()
    )
