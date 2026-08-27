from app.vision.tracking import IOUTracker
from app.vision.types import BBox, RawDetection


def _det(damage_type, x1, y1, x2, y2):
    return RawDetection(damage_type=damage_type, confidence=0.9, bbox=BBox(x1, y1, x2, y2), model_source="test")


def test_tracker_assigns_same_id_to_overlapping_boxes_across_frames():
    tracker = IOUTracker(iou_threshold=0.3)

    frame1 = [_det("corrosion", 0.1, 0.1, 0.3, 0.3)]
    frame2 = [_det("corrosion", 0.11, 0.11, 0.31, 0.31)]  # nearly identical box, next frame

    tracker.update(frame1)
    tracker.update(frame2)

    assert frame1[0].tracking_id == frame2[0].tracking_id


def test_tracker_assigns_new_id_to_non_overlapping_detection():
    tracker = IOUTracker(iou_threshold=0.3)

    frame1 = [_det("corrosion", 0.1, 0.1, 0.3, 0.3)]
    frame2 = [_det("corrosion", 0.7, 0.7, 0.9, 0.9)]

    tracker.update(frame1)
    tracker.update(frame2)

    assert frame1[0].tracking_id != frame2[0].tracking_id


def test_tracker_does_not_merge_different_damage_types_in_same_location():
    tracker = IOUTracker(iou_threshold=0.3)

    frame1 = [_det("corrosion", 0.1, 0.1, 0.3, 0.3)]
    frame2 = [_det("concrete_crack", 0.1, 0.1, 0.3, 0.3)]

    tracker.update(frame1)
    tracker.update(frame2)

    assert frame1[0].tracking_id != frame2[0].tracking_id
