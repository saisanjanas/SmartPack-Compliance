
import cv2
import numpy as np


def preprocess_image(image_bytes: bytes) -> dict:
    """
    Validate an uploaded image and generate OCR-friendly versions.
    The original uploaded image is never modified.
    """

    if not image_bytes:
        raise ValueError("Uploaded image is empty.")

    # Convert uploaded bytes into an OpenCV image
    image_array = np.frombuffer(image_bytes, dtype=np.uint8)
    image = cv2.imdecode(image_array, cv2.IMREAD_COLOR)

    if image is None:
        raise ValueError("Invalid or unsupported image.")

    height, width = image.shape[:2]

    if width < 100 or height < 100:
        raise ValueError("Image resolution is too small.")

    if width * height > 40_000_000:
        raise ValueError("Image dimensions are too large.")

    # Convert to grayscale
    grayscale = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)

    # Improve local contrast
    clahe = cv2.createCLAHE(
        clipLimit=2.0,
        tileGridSize=(8, 8)
    )
    enhanced = clahe.apply(grayscale)

    # Reduce noise while preserving text edges
    denoised = cv2.fastNlMeansDenoising(
        enhanced,
        None,
        h=10,
        templateWindowSize=7,
        searchWindowSize=21
    )

    # Encode processed images into PNG bytes
    success_gray, gray_encoded = cv2.imencode(".png", grayscale)
    success_enhanced, enhanced_encoded = cv2.imencode(".png", denoised)

    if not success_gray or not success_enhanced:
        raise ValueError("Could not encode the processed image.")

    return {
        "width": width,
        "height": height,
        "original": image_bytes,
        "grayscale": gray_encoded.tobytes(),
        "enhanced": enhanced_encoded.tobytes()
    }
