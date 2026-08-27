"""Lightweight cross-frame IOU tracker, used to follow the same physical
defect across consecutive video frames so the agent pipeline can aggregate
many raw detections into one tracked Defect and measure damage progression.
"""
import uuid

from app.vision.types import RawDetection


def _iou(a, b) -> float:
    ax1, ay1, ax2, ay2 = a.x1, a.y1, a.x2, a.y2
    bx1, by1, bx2, by2 = b.x1, b.y1, b.x2, b.y2
    ix1, iy1 = max(ax1, bx1), max(ay1, by1)
    ix2, iy2 = min(ax2, bx2), min(ay2, by2)
    inter = max(0.0, ix2 - ix1) * max(0.0, iy2 - iy1)
    if inter <= 0:
        return 0.0
    area_a = max(0.0, ax2 - ax1) * max(0.0, ay2 - ay1)
    area_b = max(0.0, bx2 - bx1) * max(0.0, by2 - by1)
    union = area_a + area_b - inter
    return inter / union if union > 0 else 0.0


class IOUTracker:
    """Stateful tracker: call `update` once per frame, in order, with that frame's detections."""

    def __init__(self, iou_threshold: float = 0.3, max_missed_frames: int = 5):
        self.iou_threshold = iou_threshold
        self.max_missed_frames = max_missed_frames
        self._active: dict[str, dict] = {}  # tracking_id -> {last_bbox, damage_type, missed}

    def update(self, detections: list[RawDetection]) -> list[RawDetection]:
        unmatched_track_ids = set(self._active.keys())

        for det in detections:
            best_id, best_iou = None, 0.0
            for track_id, state in self._active.items():
                if state["damage_type"] != det.damage_type:
                    continue
                score = _iou(state["last_bbox"], det.bbox)
                if score > best_iou:
                    best_id, best_iou = track_id, score

            if best_id is not None and best_iou >= self.iou_threshold:
                det.tracking_id = best_id
                self._active[best_id] = {"last_bbox": det.bbox, "damage_type": det.damage_type, "missed": 0}
                unmatched_track_ids.discard(best_id)
            else:
                new_id = str(uuid.uuid4())
                det.tracking_id = new_id
                self._active[new_id] = {"last_bbox": det.bbox, "damage_type": det.damage_type, "missed": 0}

        for track_id in unmatched_track_ids:
            self._active[track_id]["missed"] += 1
            if self._active[track_id]["missed"] > self.max_missed_frames:
                del self._active[track_id]

        return detections
