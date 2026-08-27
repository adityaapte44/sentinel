"""Dev convenience: enables pgvector and creates all tables directly from the
SQLAlchemy models. In a real deployment, use `alembic upgrade head` against a
generated migration instead — this script exists so the stack is usable
immediately after `docker compose up` without a manual migration step.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from sqlalchemy import text

import app.models  # noqa: F401
from app.db.session import Base, engine
from app.services.storage import ensure_bucket


def main():
    with engine.connect() as conn:
        conn.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))
        conn.commit()

    Base.metadata.create_all(bind=engine)
    print("Database schema created.")

    try:
        ensure_bucket()
        print("Storage bucket ready.")
    except Exception as exc:
        print(f"Warning: could not verify/create S3 bucket ({exc}). Ensure MinIO/S3 is reachable.")


if __name__ == "__main__":
    main()
