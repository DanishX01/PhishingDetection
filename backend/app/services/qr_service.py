"""
QR Code Extraction Service (Module 5)

Extracts embedded URLs from uploaded QR code images using OpenCV and Pillow.
SECURITY: Never automatically visits, fetches, or executes the extracted URL.
"""

from __future__ import annotations

import io

import cv2
import numpy as np
from PIL import Image

MAX_IMAGE_BYTES = 5 * 1024 * 1024  # 5 MB


def extract_url_from_qr_bytes(image_bytes: bytes) -> str:
    """
    Decode a QR code from raw image bytes and return the embedded string.
    Raises ValueError if the image is invalid or contains no readable QR code.
    """
    if not image_bytes:
        raise ValueError("Uploaded file is empty.")
    if len(image_bytes) > MAX_IMAGE_BYTES:
        raise ValueError("Image file exceeds the 5 MB size limit.")

    try:
        pil_image = Image.open(io.BytesIO(image_bytes)).convert("RGB")
    except Exception as exc:
        raise ValueError("Invalid image file. Please upload a valid PNG, JPG, or WEBP image.") from exc

    np_image = np.array(pil_image, dtype=np.uint8)
    bgr_image = cv2.cvtColor(np_image, cv2.COLOR_RGB2BGR)

    # Strategy 1: QRCodeDetectorAruco (best for high-density / generated QR codes)
    try:
        decoded_text, _, _ = cv2.QRCodeDetectorAruco().detectAndDecode(bgr_image)
    except Exception:
        decoded_text = ""

    if not decoded_text:
        # Strategy 2: Classic ZXing-based detector with Otsu binarisation + padding
        detector = cv2.QRCodeDetector()
        gray = cv2.cvtColor(bgr_image, cv2.COLOR_BGR2GRAY)
        _, binary = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY | cv2.THRESH_OTSU)
        padded = cv2.copyMakeBorder(binary, 24, 24, 24, 24, cv2.BORDER_CONSTANT, value=255)
        decoded_text, _, _ = detector.detectAndDecode(padded)

    if not decoded_text:
        # Strategy 3: 2× nearest-neighbour upscale of padded binary image
        scaled = cv2.resize(padded, None, fx=2.0, fy=2.0, interpolation=cv2.INTER_NEAREST)
        decoded_text, _, _ = cv2.QRCodeDetector().detectAndDecode(scaled)

    if not decoded_text or not decoded_text.strip():
        raise ValueError("No readable QR code was detected in the uploaded image.")

    return decoded_text.strip()
