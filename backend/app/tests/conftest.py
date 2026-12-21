"""Database fixtures. Tests using them need a throwaway Postgres with pgvector:
set TEST_DATABASE_URL to run them, otherwise they are skipped. Each test rolls
back, so nothing is left behind.
"""
import os
import uuid

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session

import app.models  # noqa: F401
from app.core.security import create_access_token
from app.db.session import Base, get_db
from app.main import app as fastapi_app
from app.models.asset import Asset
from app.models.defect import Defect
from app.models.inspection import Inspection
from app.models.media import Media
from app.models.org import Organization
from app.models.report import Report
from app.models.user import User

TEST_DATABASE_URL = os.getenv("TEST_DATABASE_URL")

@pytest.fixture(scope="session")
def engine():
    if not TEST_DATABASE_URL:
        pytest.skip("TEST_DATABASE_URL not set")
    engine = create_engine(TEST_DATABASE_URL)
    with engine.begin() as conn:
        conn.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))
    Base.metadata.create_all(engine)
    yield engine
    engine.dispose()


def make_session(conn):
    # Commits and rollbacks inside the code under test only touch a savepoint.
    return Session(bind=conn, join_transaction_mode="create_savepoint")


@pytest.fixture
def db(engine):
    conn = engine.connect()
    outer = conn.begin()
    session = make_session(conn)
    fastapi_app.dependency_overrides[get_db] = lambda: session
    yield session
    fastapi_app.dependency_overrides.pop(get_db)
    session.close()
    outer.rollback()
    conn.close()


def make_org(db):
    tag = uuid.uuid4().hex
    org = Organization(name=tag, slug=tag)
    db.add(org)
    db.flush()
    user = User(org_id=org.id, email=f"{tag}@example.com", hashed_password="x", full_name="T", role="administrator")
    db.add(user)
    asset = Asset(org_id=org.id, name="Bridge", asset_type="bridge")
    db.add(asset)
    db.flush()
    inspection = Inspection(org_id=org.id, asset_id=asset.id, inspector_id=user.id, title="Survey")
    db.add(inspection)
    db.flush()
    media = Media(
        inspection_id=inspection.id, uploaded_by=user.id, media_type="photo",
        original_filename="a.jpg", s3_key="k", content_type="image/jpeg",
    )
    defect = Defect(
        inspection_id=inspection.id, asset_id=asset.id, damage_type="rust", severity="high", title="Rust",
    )
    report = Report(inspection_id=inspection.id, executive_summary="s", pdf_s3_key="k.pdf")
    db.add_all([media, defect, report])
    db.commit()
    client = TestClient(fastapi_app, headers={"Authorization": f"Bearer {create_access_token(user.id)}"})
    return {"client": client, "user": user, "asset": asset, "inspection": inspection,
            "media": media, "defect": defect, "report": report}
