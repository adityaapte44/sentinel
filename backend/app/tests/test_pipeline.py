"""Extraction and analysis tasks against a real database, with in-memory storage and no AI key."""
import cv2
import numpy as np
import pytest

from app.models.asset import Asset
from app.models.defect import Defect
from app.models.document import Document
from app.models.frame import Frame
from app.models.inspection import Inspection
from app.models.media import Media
from app.models.report import Report
from app.services import storage
from app.tests.conftest import make_org, make_session
from app.workers import tasks


def rust_photo() -> bytes:
    image = np.full((360, 640, 3), 185, np.uint8)
    cv2.rectangle(image, (400, 200), (540, 300), (20, 70, 160), -1)
    return cv2.imencode(".jpg", image)[1].tobytes()


@pytest.fixture
def files(monkeypatch):
    stored = {}

    def download(key, path):
        with open(path, "wb") as f:
            f.write(stored[key])

    monkeypatch.setattr(storage, "upload_bytes", lambda key, data, *a: stored.__setitem__(key, data))
    monkeypatch.setattr(storage, "download_bytes", stored.__getitem__)
    monkeypatch.setattr(storage, "download_to_file", download)
    return stored


@pytest.fixture
def queue(db, monkeypatch):
    """Runs tasks on the test connection and records the analyses they queue."""
    monkeypatch.setattr(tasks, "SessionLocal", lambda: make_session(db.connection()))
    monkeypatch.setattr("app.core.config.settings.OPENAI_API_KEY", "")
    queued = []
    monkeypatch.setattr(tasks.analyze_inspection_task, "delay", queued.append)
    return queued


@pytest.fixture
def survey(db, files, queue):
    """An empty inspection, plus a helper to add completed uploads to it."""
    org = make_org(db)
    inspection = Inspection(org_id=org["user"].org_id, asset_id=org["asset"].id, inspector_id=org["user"].id,
                            title="Deck <b> & <img src='http://x/'>", status="processing")
    db.add(inspection)
    db.commit()

    def add(name, data, status="processing"):
        media = Media(inspection_id=inspection.id, media_type="photo", original_filename=name, s3_key=name, status=status)
        db.add(media)
        db.commit()
        if data is not None:
            files[name] = data
        return media

    return inspection, add


def extract(media):
    tasks.extract_frames_task.apply(args=[str(media.id)])


def analyze(inspection):
    return tasks.analyze_inspection_task.apply(args=[str(inspection.id)])


def count(db, model, inspection):
    return db.query(model).filter(model.inspection_id == inspection.id).count()


def test_photo_becomes_defect_and_report(db, survey, queue):
    inspection, add = survey
    extract(add("site/a.jpg", rust_photo()))
    assert queue == [str(inspection.id)]
    analyze(inspection)
    db.refresh(inspection)
    assert inspection.status.value == "completed"
    assert count(db, Defect, inspection) == 1
    assert count(db, Report, inspection) == 1


def test_unreadable_photo_fails_instead_of_reporting_no_defects(db, survey, queue):
    inspection, add = survey
    media = add("a.heic", b"not an image")
    extract(media)
    db.refresh(inspection)
    db.refresh(media)
    assert media.status.value == "failed"
    assert inspection.status.value == "failed"
    assert "a.heic" in inspection.error_message
    assert queue == []


def test_unreadable_or_abandoned_file_does_not_block_the_others(db, survey, queue):
    inspection, add = survey
    good, bad = add("a.jpg", rust_photo()), add("b.jpg", b"broken")
    add("never-uploaded.jpg", None, status="uploaded")
    extract(good)
    assert queue == []
    extract(bad)
    assert queue == [str(inspection.id)]


def test_files_finishing_together_queue_one_analysis(db, survey, queue):
    inspection, add = survey
    a, b = add("a.jpg", rust_photo()), add("b.jpg", rust_photo())
    extract(a)
    extract(b)
    tasks._maybe_start_analysis(inspection.id)
    assert queue == [str(inspection.id)]


def test_file_arriving_during_analysis_is_analyzed_afterwards_without_duplicates(db, survey, queue, monkeypatch):
    inspection, add = survey
    extract(add("a.jpg", rust_photo()))
    late = add("late.jpg", rust_photo())
    real_render = tasks.render_report_pdf

    def render_while_late_file_arrives(**kwargs):
        extract(late)
        return real_render(**kwargs)

    monkeypatch.setattr(tasks, "render_report_pdf", render_while_late_file_arrives)
    analyze(inspection)
    assert len(queue) == 2
    monkeypatch.setattr(tasks, "render_report_pdf", real_render)
    analyze(inspection)
    db.refresh(inspection)
    assert inspection.status.value == "completed"
    assert count(db, Defect, inspection) == 2
    assert count(db, Report, inspection) == 1


def test_retried_extraction_does_not_duplicate_frames(db, survey):
    _, add = survey
    media = add("a.jpg", rust_photo())
    db.add(Frame(media_id=media.id, frame_index=0, s3_key="partial"))
    db.commit()
    extract(media)
    assert db.query(Frame).filter(Frame.media_id == media.id).count() == 1


def fake_analysis(**changes):
    def run(db, state):
        for c in state["candidates"]:
            c.update({"severity": "low", **changes})
        return {**state, "overall_risk_score": 10.0, "executive_summary": "ok"}
    return run


def test_unexpected_ai_output_is_stored_safely(db, survey, monkeypatch):
    inspection, add = survey
    extract(add("a.jpg", rust_photo()))
    monkeypatch.setattr("app.agents.graph.run_inspection_analysis", fake_analysis(
        damage_type="Surface rust staining", title="t" * 400, recommended_action="r" * 3000))
    analyze(inspection)
    defect = db.query(Defect).filter(Defect.inspection_id == inspection.id).one()
    assert defect.damage_type.value == "other"
    assert len(defect.title) == 255


def test_database_error_marks_inspection_failed(db, survey, monkeypatch):
    inspection, add = survey
    extract(add("a.jpg", rust_photo()))
    monkeypatch.setattr("app.agents.graph.run_inspection_analysis", fake_analysis(severity="not-a-severity"))
    analyze(inspection)
    db.expire_all()
    assert inspection.status.value == "failed"
    assert inspection.error_message


def test_findings_the_vision_agent_rejects_are_dropped(monkeypatch):
    from app.agents import nodes

    monkeypatch.setattr(nodes, "run_structured", lambda **k: {
        "is_genuine_defect": k["image_urls"] == ["real"], "confirmed_damage_type": "rust",
        "description": "d", "visual_confidence": 0.9})
    state = {"candidates": [{"representative_image_url": u, "confidence": 0.5} for u in ("shadow", "real")]}
    assert [c["representative_image_url"] for c in nodes.vision_agent_node(state)["candidates"]] == ["real"]


def test_document_without_text_is_not_marked_indexed(db, survey, files, monkeypatch):
    monkeypatch.setattr(tasks, "embed_texts", lambda chunks: [[0.0] * 3072 for _ in chunks])
    inspection, _ = survey
    files["blank.txt"] = b"  \x00 "
    document = Document(org_id=inspection.org_id, title="Blank", doc_type="osha", s3_key="blank.txt")
    db.add(document)
    db.commit()
    tasks.ingest_document_task.apply(args=[str(document.id)])
    db.refresh(document)
    assert document.status == "failed"


def test_api_edge_cases(db, queue, monkeypatch):
    org = make_org(db)
    client = org["client"]
    calls = []
    monkeypatch.setattr("app.api.v1.endpoints.inspections.extract_frames_task.delay", calls.append)

    url = f"/api/v1/inspections/{org['inspection'].id}/uploads/{org['media'].id}/complete"
    assert client.post(url).status_code == client.post(url).status_code == 200
    assert len(calls) == 1

    assert client.delete(f"/api/v1/assets/{org['asset'].id}").status_code == 409
    spare = Asset(org_id=org["user"].org_id, name="Spare", asset_type="bridge", latitude=1.0)
    db.add(spare)
    db.commit()
    assert client.delete(f"/api/v1/assets/{spare.id}").status_code == 204

    assert client.patch(f"/api/v1/assets/{org['asset'].id}", json={"name": None}).status_code == 422
    assert client.patch(f"/api/v1/defects/{org['defect'].id}", json={"status": None}).status_code == 422
    assert client.get("/api/v1/assets?asset_type=nonsense").status_code == 422
    org["asset"].latitude = 1.0
    db.commit()
    assert client.get("/api/v1/search/defects?near_lat=1&near_lng=1").status_code == 200

    assert client.get("/api/v1/dashboard/summary").json()["open_defects"] == 1
    assert client.patch(f"/api/v1/defects/{org['defect'].id}", json={"status": "dismissed"}).status_code == 200
    assert client.get("/api/v1/dashboard/summary").json()["open_defects"] == 0
    assert client.get("/api/v1/assets").json()[0]["open_defect_count"] == 0

    assert client.post("/api/v1/documents/query", json={"question": "limit?"}).status_code == 503
