"""OCR for asset tags, nameplates, gauge readings, and signage via EasyOCR."""
import logging

import numpy as np

logger = logging.getLogger(__name__)

_reader = None


def get_ocr_reader():
    global _reader
    if _reader is None:
        try:
            import easyocr

            _reader = easyocr.Reader(["en"], gpu=False)
        except Exception:
            logger.exception("EasyOCR unavailable, OCR features disabled")
            _reader = False
    return _reader


def read_text(image: np.ndarray) -> list[dict]:
    """Returns [{text, confidence, bbox}] for any text found in the image."""
    reader = get_ocr_reader()
    if not reader:
        return []
    results = reader.readtext(image)
    return [
        {"text": text, "confidence": float(conf), "bbox": [[float(x), float(y)] for x, y in box]}
        for box, text, conf in results
    ]
