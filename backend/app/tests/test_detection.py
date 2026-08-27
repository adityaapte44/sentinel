import numpy as np

from app.vision.detection import ClassicalDefectDetector


def test_classical_detector_finds_rust_colored_region():
    image = np.full((200, 200, 3), (200, 200, 200), dtype=np.uint8)  # light gray background (BGR)
    image[60:140, 60:140] = (20, 90, 180)  # a rust/orange-brown patch in BGR

    detector = ClassicalDefectDetector()
    detections = detector.detect(image)

    corrosion_hits = [d for d in detections if d.damage_type == "corrosion"]
    assert len(corrosion_hits) >= 1
    assert corrosion_hits[0].confidence > 0
    assert corrosion_hits[0].mask is not None


def test_classical_detector_returns_no_detections_on_uniform_image():
    image = np.full((100, 100, 3), (128, 128, 128), dtype=np.uint8)
    detector = ClassicalDefectDetector()
    detections = detector.detect(image)
    assert detections == []
