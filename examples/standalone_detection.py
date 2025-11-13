#!/usr/bin/env python3
"""Quick test harness for the FaceDetectionService."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import cv2

from services.face_detection import FaceDetectionService


def annotate_frame(frame, boxes):
    annotated = frame.copy()
    for (x1, y1, x2, y2) in boxes:
        cv2.rectangle(annotated, (x1, y1), (x2, y2), (0, 255, 0), 2)
    return annotated


def main() -> None:
    parser = argparse.ArgumentParser(description="Run YOLO face detection on a single image.")
    parser.add_argument("image", help="Path to an image file")
    parser.add_argument("--confidence", type=float, default=0.3, help="Confidence threshold (default: 0.3)")
    parser.add_argument("--fast", action="store_true", help="Enable fast mode (lower accuracy, higher speed)")
    parser.add_argument("--save", metavar="PATH", help="Optional output path for annotated image")
    args = parser.parse_args()

    image_path = Path(args.image)
    if not image_path.exists():
        raise SystemExit(f"Image not found: {image_path}")

    frame = cv2.imread(str(image_path))
    if frame is None:
        raise SystemExit(f"Failed to read image: {image_path}")

    detector = FaceDetectionService()
    result = detector.detect(
        frame,
        fast_mode=args.fast,
        confidence_threshold=args.confidence,
    )

    faces = result.get("faces", [])
    boxes = []
    for face in faces:
        x, y, w, h = face["bbox"]
        boxes.append((x, y, x + w, y + h))

    print(json.dumps({"faces": faces}, indent=2))

    if args.save and boxes:
        annotated = annotate_frame(frame, boxes)
        cv2.imwrite(args.save, annotated)
        print(f"Annotated image saved to {args.save}")


if __name__ == "__main__":
    main()
