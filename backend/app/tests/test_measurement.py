import numpy as np

from app.vision.measurement import MeasurementContext, measure_detection
from app.vision.types import BBox, RawDetection


def test_measure_crack_without_mask_uses_bbox_and_default_scale():
    det = RawDetection(
        damage_type="concrete_crack",
        confidence=0.8,
        bbox=BBox(0.1, 0.1, 0.3, 0.12),
        model_source="classical_cv",
    )
    result = measure_detection(det, image_shape=(1000, 1000), ctx=MeasurementContext())
    assert result["calibrated"] is False
    assert result["length_mm"] > 0
    assert result["width_mm"] > 0
    # Length should be along the longer bbox dimension (x-span here).
    assert result["length_mm"] >= result["width_mm"]


def test_measure_uses_explicit_calibration_scale():
    det = RawDetection(damage_type="concrete_crack", confidence=0.9, bbox=BBox(0, 0, 0.1, 0.01), model_source="classical_cv")
    ctx = MeasurementContext(mm_per_pixel=0.5)
    result = measure_detection(det, image_shape=(100, 100), ctx=ctx)
    assert result["calibrated"] is True
    assert result["scale_mm_per_pixel"] == 0.5


def test_measure_corrosion_with_mask_computes_area_and_coverage():
    mask = np.zeros((100, 100), dtype=bool)
    mask[20:40, 20:60] = True  # 20 x 40 = 800 px area
    det = RawDetection(
        damage_type="corrosion",
        confidence=0.7,
        bbox=BBox(0.2, 0.2, 0.6, 0.4),
        model_source="classical_cv",
        mask=mask,
    )
    result = measure_detection(det, image_shape=(100, 100), ctx=MeasurementContext(mm_per_pixel=1.0))
    assert result["area_mm2"] == 800.0
    assert 0 < result["surface_coverage_pct"] <= 100
