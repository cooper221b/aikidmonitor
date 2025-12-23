"""
Demo script to test AikidMonitor with a single image
"""
import cv2
import sys
from pathlib import Path

from src.detection.child_detector import ChildDetector
from src.detection.danger_detector import DangerDetector
from loguru import logger


def analyze_image(image_path: str, output_path: str = "output_annotated.jpg"):
    """
    Analyze a single image for child detection and dangers

    Args:
        image_path: Path to input image
        output_path: Path to save annotated output image
    """
    logger.info(f"Analyzing image: {image_path}")

    # Check if image exists
    if not Path(image_path).exists():
        logger.error(f"Image not found: {image_path}")
        return

    # Load image
    image = cv2.imread(image_path)
    if image is None:
        logger.error(f"Failed to load image: {image_path}")
        return

    logger.info(f"Image loaded: {image.shape[1]}x{image.shape[0]}")

    # Initialize detectors
    logger.info("Initializing detectors...")
    child_detector = ChildDetector()
    danger_detector = DangerDetector()

    # Detect children
    logger.info("Detecting children...")
    detections = child_detector.detect(image)
    logger.success(f"Detected {len(detections)} children")

    # Print detection details
    for i, detection in enumerate(detections):
        logger.info(
            f"  Child #{detection.id}: "
            f"bbox={detection.bbox}, "
            f"confidence={detection.confidence:.2f}, "
            f"center={detection.center}"
        )

    # Analyze for dangers
    logger.info("Analyzing for potential dangers...")
    danger_events = danger_detector.analyze(image, detections)

    if danger_events:
        logger.warning(f"Detected {len(danger_events)} potential danger(s)")
        for event in danger_events:
            logger.warning(
                f"  {event.danger_type}: "
                f"Child #{event.child_id}, "
                f"Severity={event.severity}, "
                f"Confidence={event.confidence:.2f} - "
                f"{event.description}"
            )
    else:
        logger.success("No immediate dangers detected")

    # Draw annotations
    logger.info("Creating annotated image...")
    annotated_image = child_detector.draw_boxes(image, detections, show_confidence=True, show_id=True)

    # Draw danger indicators
    for event in danger_events:
        x, y = event.location

        # Color based on severity
        if event.severity == "CRITICAL":
            color = (0, 0, 255)  # Red
        elif event.severity == "HIGH":
            color = (0, 140, 255)  # Orange
        elif event.severity == "MEDIUM":
            color = (0, 255, 255)  # Yellow
        else:
            color = (0, 255, 0)  # Green

        # Draw warning indicator
        cv2.circle(annotated_image, (x, y), 40, color, 4)
        cv2.putText(
            annotated_image,
            f"! {event.danger_type} !",
            (x - 80, y - 50),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.7,
            color,
            2
        )

    # Save annotated image
    cv2.imwrite(output_path, annotated_image)
    logger.success(f"Annotated image saved to: {output_path}")

    # Display statistics
    print("\n" + "="*80)
    print("ANALYSIS SUMMARY")
    print("="*80)
    print(f"Children Detected: {len(detections)}")
    print(f"Danger Events: {len(danger_events)}")
    if danger_events:
        print("\nDanger Details:")
        for event in danger_events:
            print(f"  - {event.danger_type} (Child #{event.child_id})")
            print(f"    Severity: {event.severity}")
            print(f"    Confidence: {event.confidence:.2%}")
            print(f"    Description: {event.description}")
    print("="*80)

    # Try to display the image
    try:
        logger.info("Displaying annotated image (press any key to close)...")
        cv2.imshow("AikidMonitor - Child Detection", annotated_image)
        cv2.waitKey(0)
        cv2.destroyAllWindows()
    except:
        logger.info("Could not display image (headless environment)")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python demo.py <image_path> [output_path]")
        print("\nExample:")
        print("  python demo.py daycare_image.jpg")
        print("  python demo.py daycare_image.jpg annotated_output.jpg")
        sys.exit(1)

    image_path = sys.argv[1]
    output_path = sys.argv[2] if len(sys.argv) > 2 else "output_annotated.jpg"

    analyze_image(image_path, output_path)
