"""A user in one organization must never reach another organization's records."""
import pytest

from app.tests.conftest import make_org


@pytest.fixture
def queued(monkeypatch):
    calls = []
    monkeypatch.setattr("app.api.v1.endpoints.inspections.extract_frames_task.delay", lambda *a: calls.append(a))
    return calls


def requests_for(t):
    i = f"/api/v1/inspections/{t['inspection'].id}"
    return [
        ("GET", f"/api/v1/defects/{t['defect'].id}", None),
        ("PATCH", f"/api/v1/defects/{t['defect'].id}", {"status": "repaired"}),
        ("POST", f"{i}/uploads/{t['media'].id}/complete", None),
        ("GET", f"{i}/media", None),
        ("GET", f"{i}/frames", None),
        ("GET", f"/api/v1/reports/{t['report'].id}/download-url", None),
        ("POST", "/api/v1/inspections", {"asset_id": str(t["asset"].id), "title": "x"}),
        ("POST", "/api/v1/scheduled-inspections", {
            "asset_id": str(t["asset"].id), "cron_expression": "0 9 * * 1", "assigned_to": str(t["user"].id)}),
    ]


@pytest.mark.parametrize("index", range(8))
def test_other_organizations_records_are_not_found(db, queued, index):
    owner, stranger = make_org(db), make_org(db)
    method, url, body = requests_for(owner)[index]

    assert stranger["client"].request(method, url, json=body).status_code == 404
    assert queued == []
    assert owner["client"].request(method, url, json=body).status_code in (200, 201)


def test_schedule_cannot_be_assigned_to_another_organizations_user(db):
    owner, stranger = make_org(db), make_org(db)
    body = {"asset_id": str(stranger["asset"].id), "cron_expression": "0 9 * * 1", "assigned_to": str(owner["user"].id)}
    assert stranger["client"].post("/api/v1/scheduled-inspections", json=body).status_code == 404
