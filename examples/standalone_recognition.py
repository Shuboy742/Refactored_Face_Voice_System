#!/usr/bin/env python3
"""Standalone face recognition test using FaceRecognitionModel."""

from __future__ import annotations

import argparse
import os
from pathlib import Path

import cv2

from model3 import FaceRecognitionModel


def _ensure_key(explicit: str | None) -> str:
    key = explicit or os.environ.get("PINECONE_API_KEY")
    if not key:
        raise SystemExit("PINECONE_API_KEY not provided. Pass --pinecone-key or set the env var.")
    return key


def main() -> None:
    parser = argparse.ArgumentParser(description="Recognize faces in a still image using Pinecone.")
    parser.add_argument("image", help="Path to the image file")
    parser.add_argument("--pinecone-key", help="Override Pinecone API key (otherwise uses env var)")
    parser.add_argument("--pinecone-env", default="us-east-1", help="Pinecone environment (default: us-east-1)")
    parser.add_argument("--confidence", type=float, default=0.3, help="Detection confidence threshold")
    args = parser.parse_args()

    image_path = Path(args.image)
    if not image_path.exists():
        raise SystemExit(f"Image not found: {image_path}")

    key = _ensure_key(args.pinecone_key)
    model = FaceRecognitionModel(pinecone_api_key=key, pinecone_env=args.pinecone_env)

    frame = cv2.imread(str(image_path))
    if frame is None:
        raise SystemExit(f"Failed to load image: {image_path}")

    boxes = model.detect_faces(frame, confidence_threshold=args.confidence, fast_mode=False)
    if boxes is None or len(boxes) == 0:
        print("No faces detected.")
        return

    for idx, (x1, y1, x2, y2) in enumerate(boxes, start=1):
        crop = frame[int(y1):int(y2), int(x1):int(x2)]
        embedding = model.get_embedding(crop)
        if embedding is None:
            print(f"Face {idx}: embedding failed")
            continue
        name, score, face_id = model.recognize_face(embedding)
        print(f"Face {idx}: name={name}, score={score:.3f}, face_id={face_id}")


if __name__ == "__main__":
    main()
