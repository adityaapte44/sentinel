"""Celery tasks implementing the Sentinel pipeline:

  upload -> extract_frames -> analyze_inspection (vision + agents) -> report

and the independent RAG document ingestion pipeline.
"""
import base64
import logging
import tempfile
import uuid
from datetime import datetime, timezone
from pathlib import Path

import cv2
import numpy as np
from sqlalchemy import delete, select

from app.core.config import settings
from app.db.session import SessionLocal
from app.models.asset import Asset
from app.models.defect import Defect
from app.models.detection import Detection
from app.models.document import Document, DocumentChunk
from app.models.enterprise import Notification
from app.models.enums import (
    MediaStatus, InspectionStatus, NotificationType, DefectStatus,
)
from app.models.frame import Frame
from app.models.inspection import Inspection
from app.models.media import Media
from app.models.report import Report
from app.services import storage
from app.services.embeddings import chunk_text, embed_texts
from app.services.pdf import render_report_pdf
from app.vision.pipeline import FramePipeline
from app.vision.tracking import IOUTracker
from app.workers.celery_app import celery_app

logger = logging.getLogger(__name__)


class UnreadableMediaError(Exception):
    """The file downloaded fine but can't be decoded, so retrying won't help."""


@celery_app.task(name="sentinel.extract_frames", bind=True, max_retries=2)
def extract_frames_task(self, media_id: str):
    db = SessionLocal()
    try:
        media = db.get(Media, uuid.UUID(media_id))
        if media is None or media.status == MediaStatus.PROCESSED:
            return
        inspection_id = media.inspection_id
        media.status = MediaStatus.PROCESSING
        # A previous attempt may have saved some frames before failing.
        db.execute(delete(Frame).where(Frame.media_id == media.id))
        db.commit()

        with tempfile.NamedTemporaryFile(suffix=Path(media.original_filename).suffix) as tmp:
            storage.download_to_file(media.s3_key, tmp.name)

            if media.media_type.value in ("photo", "image_360"):
                image = cv2.imread(tmp.name)
                if image is None:
                    raise UnreadableMediaError(f"Could not read {media.original_filename} as an image")
                _save_frame(db, media, frame_index=0, timestamp_seconds=0.0, image=image)
            elif _extract_video_frames(db, media, tmp.name) == 0:
                raise UnreadableMediaError(f"Could not read any frames from {media.original_filename}")

        media.status = MediaStatus.PROCESSED
        db.commit()
    except Exception as exc:
        logger.exception("extract_frames_task failed for media %s", media_id)
        db.rollback()
        if not isinstance(exc, UnreadableMediaError) and self.request.retries < self.max_retries:
            raise self.retry(exc=exc, countdown=30)
        media = db.get(Media, uuid.UUID(media_id))
        if media is None:
            return
        inspection_id = media.inspection_id
        media.status = MediaStatus.FAILED
        media.error_message = str(exc)[:2000]
        db.commit()
    finally:
        db.close()

    _maybe_start_analysis(inspection_id)


def _extract_video_frames(db, media: Media, local_path: str) -> int:
    """Saves sampled frames and returns how many there were."""
    cap = cv2.VideoCapture(local_path)
    fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
    sample_every_n = max(1, round(fps / settings.FRAME_SAMPLE_FPS))

    frame_index = 0
    saved_index = 0
    while True:
        ok, frame = cap.read()
        if not ok:
            break
        if frame_index % sample_every_n == 0:
            timestamp = frame_index / fps
            _save_frame(db, media, frame_index=saved_index, timestamp_seconds=timestamp, image=frame)
            saved_index += 1
        frame_index += 1
    cap.release()

    media.duration_seconds = frame_index / fps if fps else None
    return saved_index


def _save_frame(db, media: Media, *, frame_index: int, timestamp_seconds: float, image: np.ndarray) -> Frame:
    h, w = image.shape[:2]
    ok, buf = cv2.imencode(".jpg", image, [cv2.IMWRITE_JPEG_QUALITY, 90])
    key = storage.build_key("frames", str(media.inspection_id), str(media.id), f"{frame_index:06d}.jpg")
    storage.upload_bytes(key, buf.tobytes(), "image/jpeg")

    frame = Frame(
        media_id=media.id,
        frame_index=frame_index,
        timestamp_seconds=timestamp_seconds,
        s3_key=key,
        width=w,
        height=h,
        gps_lat=media.gps_lat,
        gps_lng=media.gps_lng,
    )
    db.add(frame)
    db.commit()
    return frame


def _maybe_start_analysis(inspection_id: uuid.UUID) -> None:
    """Queues analysis once no completed upload is still being extracted.

    Media still in UPLOADED never had its upload completed, so it is not waited
    for. If it does complete later, the inspection is simply analyzed again.
    """
    db = SessionLocal()
    try:
        # Lock the row so that files finishing together queue one analysis, not two.
        inspection = db.get(Inspection, inspection_id, with_for_update=True)
        if inspection is None or inspection.status == InspectionStatus.ANALYZING:
            return  # a running analysis checks for late files before it completes

        media = db.execute(select(Media).where(Media.inspection_id == inspection_id)).scalars().all()
        if any(m.status == MediaStatus.PROCESSING for m in media):
            return

        if any(m.status == MediaStatus.PROCESSED for m in media):
            inspection.status = InspectionStatus.ANALYZING
            db.commit()
            analyze_inspection_task.delay(str(inspection_id))
        else:
            errors = [m.error_message for m in media if m.status == MediaStatus.FAILED and m.error_message]
            inspection.status = InspectionStatus.FAILED
            inspection.error_message = "; ".join(errors)[:2000]
            db.commit()
    finally:
        db.close()


def _clear_previous_results(db, inspection_id: uuid.UUID) -> None:
    """Analysis covers all of an inspection's media, so a re-run replaces earlier results."""
    frame_ids = select(Frame.id).join(Media, Media.id == Frame.media_id).where(Media.inspection_id == inspection_id)
    db.execute(delete(Detection).where(Detection.frame_id.in_(frame_ids)).execution_options(synchronize_session=False))
    db.execute(delete(Defect).where(Defect.inspection_id == inspection_id))
    db.execute(delete(Report).where(Report.inspection_id == inspection_id))
    db.commit()


def _fit(text: str | None, max_chars: int) -> str | None:
    """Model output has no length limit but the columns do."""
    return text[:max_chars] if text else text


def _crop(image: np.ndarray, bbox) -> np.ndarray:
    """The detection plus some surroundings, so the Vision Agent knows which finding it is judging."""
    h, w = image.shape[:2]
    x1, y1, x2, y2 = bbox.to_pixels(w, h)
    pad = max(64, (x2 - x1) // 4, (y2 - y1) // 4)
    return image[max(0, y1 - pad):y2 + pad, max(0, x1 - pad):x2 + pad]


@celery_app.task(name="sentinel.analyze_inspection", bind=True, max_retries=1)
def analyze_inspection_task(self, inspection_id: str):
    from app.agents.graph import run_inspection_analysis

    db = SessionLocal()
    try:
        inspection = db.get(Inspection, uuid.UUID(inspection_id))
        if inspection is None:
            return
        inspection.status = InspectionStatus.ANALYZING
        inspection.started_at = inspection.started_at or datetime.now(timezone.utc)
        inspection.error_message = None
        db.commit()
        _clear_previous_results(db, inspection.id)

        asset = db.get(Asset, inspection.asset_id)
        pipeline = FramePipeline()

        media_items = db.execute(
            select(Media).where(Media.inspection_id == inspection.id, Media.status == MediaStatus.PROCESSED)
        ).scalars().all()
        analyzed_media_ids = {m.id for m in media_items}

        candidates: dict[str, dict] = {}
        for media in media_items:
            frames = db.execute(
                select(Frame).where(Frame.media_id == media.id).order_by(Frame.frame_index)
            ).scalars().all()
            tracker = IOUTracker()

            for frame in frames:
                image_bytes = storage.download_bytes(frame.s3_key)
                image = cv2.imdecode(np.frombuffer(image_bytes, np.uint8), cv2.IMREAD_COLOR)
                if image is None:
                    continue

                detections = pipeline.process(image)
                detections = tracker.update(detections)

                annotated = pipeline.annotate(image, detections)
                heatmap = pipeline.heatmap(image, detections) if detections else None
                frame.annotated_s3_key = _upload_derived(frame, "annotated", annotated)
                if heatmap is not None:
                    frame.heatmap_s3_key = _upload_derived(frame, "heatmap", heatmap)
                db.commit()

                for det in detections:
                    db.add(
                        Detection(
                            frame_id=frame.id,
                            damage_type=det.damage_type if det.damage_type in _DAMAGE_TYPE_VALUES else "other",
                            confidence=det.confidence,
                            bbox=det.bbox.to_dict(),
                            tracking_id=det.tracking_id,
                            measurements=det.measurements,
                            model_source=det.model_source,
                        )
                    )

                    key = det.tracking_id or str(uuid.uuid4())
                    entry = candidates.setdefault(
                        key,
                        {
                            "tracking_id": key,
                            "damage_type": det.damage_type,
                            "confidence": det.confidence,
                            "measurements": det.measurements,
                            "frame_ids": [],
                            "representative_frame_id": str(frame.id),
                            "representative_confidence": det.confidence,
                        },
                    )
                    entry["frame_ids"].append(str(frame.id))
                    if det.confidence >= entry["representative_confidence"]:
                        entry["representative_confidence"] = det.confidence
                        entry["representative_frame_id"] = str(frame.id)
                        entry["measurements"] = det.measurements
                        _, buf = cv2.imencode(
                            ".jpg", _crop(image, det.bbox), [cv2.IMWRITE_JPEG_QUALITY, 85]
                        )
                        entry["representative_image_url"] = (
                            "data:image/jpeg;base64," + base64.b64encode(buf.tobytes()).decode()
                        )
                db.commit()

        initial_state = {
            "inspection_id": str(inspection.id),
            "asset_id": str(inspection.asset_id),
            "asset_type": asset.asset_type.value if asset else "other",
            "asset_name": asset.name if asset else "Unknown Asset",
            "org_id": str(inspection.org_id),
            "candidates": list(candidates.values()),
            "errors": [],
        }

        result_state = run_inspection_analysis(db, initial_state) if candidates else {
            **initial_state, "overall_risk_score": 0.0, "executive_summary": "No defects detected.", "report_sections": {},
        }

        defect_rows: list[Defect] = []
        for c in result_state.get("candidates", []):
            defect = Defect(
                inspection_id=inspection.id,
                asset_id=inspection.asset_id,
                damage_type=c["damage_type"] if c.get("damage_type") in _DAMAGE_TYPE_VALUES else "other",
                severity=c.get("severity", "medium"),
                status=DefectStatus.OPEN,
                title=_fit(c.get("title") or c.get("damage_type", "Defect").replace("_", " ").title(), 255),
                description=_fit(c.get("description"), 4000),
                recommended_action=_fit(c.get("recommended_action"), 2000),
                compliance_notes=_fit(c.get("compliance_notes"), 2000),
                estimated_repair_cost_usd=c.get("estimated_repair_cost_usd"),
                priority_rank=c.get("priority_rank"),
                confidence=c.get("confidence"),
                measurements=c.get("measurements", {}),
                location={"frame_id": c.get("representative_frame_id")},
                representative_frame_id=uuid.UUID(c["representative_frame_id"]) if c.get("representative_frame_id") else None,
            )
            db.add(defect)
            db.flush()
            db.execute(
                Detection.__table__.update()
                .where(Detection.tracking_id == c.get("tracking_id"))
                .values(defect_id=defect.id)
            )
            defect_rows.append(defect)
        db.commit()

        inspection.completed_at = datetime.now(timezone.utc)
        inspection.overall_risk_score = result_state.get("overall_risk_score", 0.0)
        inspection.summary = {
            "executive_summary": result_state.get("executive_summary", ""),
            "defect_count": len(defect_rows),
            "critical_count": sum(1 for d in defect_rows if d.severity.value == "critical"),
        }

        pdf_bytes = render_report_pdf(
            asset_name=asset.name if asset else "Unknown Asset",
            inspection_title=inspection.title,
            inspected_at=inspection.completed_at.strftime("%Y-%m-%d"),
            executive_summary=result_state.get("executive_summary", ""),
            risk_score=inspection.overall_risk_score,
            defects=[
                {
                    "damage_type": d.damage_type.value,
                    "severity": d.severity.value,
                    "confidence": d.confidence,
                    "estimated_repair_cost_usd": d.estimated_repair_cost_usd,
                    "recommended_action": d.recommended_action,
                    "title": d.title,
                    "description": d.description,
                    "measurements": d.measurements,
                    "compliance_notes": d.compliance_notes,
                }
                for d in sorted(defect_rows, key=lambda d: d.priority_rank or 999)
            ],
        )
        pdf_key = storage.build_key("reports", str(inspection.id), "report.pdf")
        storage.upload_bytes(pdf_key, pdf_bytes, "application/pdf")

        report = Report(
            inspection_id=inspection.id,
            executive_summary=_fit(result_state.get("executive_summary", ""), 8000),
            risk_score=inspection.overall_risk_score,
            sections=result_state.get("report_sections", {}),
            pdf_s3_key=pdf_key,
        )
        db.add(report)

        # The results only become visible as COMPLETED together with their report. Files
        # that finished extracting in the meantime need another pass over everything.
        db.flush()
        db.refresh(inspection, attribute_names=["status"], with_for_update=True)
        late_media = db.execute(
            select(Media.id).where(
                Media.inspection_id == inspection.id,
                Media.status == MediaStatus.PROCESSED,
                Media.id.not_in(analyzed_media_ids),
            )
        ).first()
        if late_media:
            db.commit()
            analyze_inspection_task.delay(str(inspection.id))
            return
        inspection.status = InspectionStatus.COMPLETED

        if inspection.inspector_id:
            db.add(
                Notification(
                    org_id=inspection.org_id,
                    user_id=inspection.inspector_id,
                    type=NotificationType.INSPECTION_COMPLETE,
                    title=f"Inspection complete: {inspection.title}",
                    body=result_state.get("executive_summary", "")[:500],
                    link=f"/inspections/{inspection.id}",
                )
            )
        if any(d.severity.value == "critical" for d in defect_rows) and inspection.inspector_id:
            db.add(
                Notification(
                    org_id=inspection.org_id,
                    user_id=inspection.inspector_id,
                    type=NotificationType.CRITICAL_DEFECT,
                    title=f"Critical defect found on {asset.name if asset else 'asset'}",
                    body="One or more critical-severity defects were detected. Review immediately.",
                    link=f"/inspections/{inspection.id}",
                )
            )
        db.commit()

    except Exception as exc:
        logger.exception("analyze_inspection_task failed for inspection %s", inspection_id)
        db.rollback()
        inspection = db.get(Inspection, uuid.UUID(inspection_id))
        if inspection:
            inspection.status = InspectionStatus.FAILED
            inspection.error_message = str(exc)[:2000]
            db.commit()
        raise
    finally:
        db.close()


_DAMAGE_TYPE_VALUES = {
    "concrete_crack", "corrosion", "rust", "leak", "broken_weld", "loose_bolt",
    "surface_defect", "water_intrusion", "electrical_hotspot", "solar_panel_defect",
    "roof_damage", "bridge_damage", "road_deterioration", "rail_defect",
    "missing_material", "other",
}


def _upload_derived(frame: Frame, kind: str, image: np.ndarray) -> str:
    ok, buf = cv2.imencode(".jpg", image, [cv2.IMWRITE_JPEG_QUALITY, 88])
    key = storage.build_key("frames", kind, str(frame.media_id), f"{frame.frame_index:06d}.jpg")
    storage.upload_bytes(key, buf.tobytes(), "image/jpeg")
    return key


@celery_app.task(name="sentinel.ingest_document")
def ingest_document_task(document_id: str):
    db = SessionLocal()
    try:
        document = db.get(Document, uuid.UUID(document_id))
        if document is None:
            return
        raw = storage.download_bytes(document.s3_key)

        text = _extract_text(document.s3_key, raw).replace("\x00", "")  # Postgres rejects NUL in text
        chunks = chunk_text(text)
        if not chunks:
            raise ValueError("No text found in document (scanned PDFs need OCR first)")
        embeddings = embed_texts(chunks)

        for i, (content, embedding) in enumerate(zip(chunks, embeddings)):
            db.add(DocumentChunk(document_id=document.id, chunk_index=i, content=content, embedding=embedding))

        document.status = "indexed"
        db.commit()
    except Exception as exc:
        logger.exception("ingest_document_task failed for document %s", document_id)
        db.rollback()
        document = db.get(Document, uuid.UUID(document_id))
        if document:
            document.status = "failed"
            db.commit()
        raise
    finally:
        db.close()


def _extract_text(key: str, raw: bytes) -> str:
    if key.lower().endswith(".pdf"):
        import io

        from pypdf import PdfReader

        reader = PdfReader(io.BytesIO(raw))
        return "\n\n".join(page.extract_text() or "" for page in reader.pages)
    return raw.decode("utf-8", errors="ignore")
