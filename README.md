# Sentinel

Sentinel is an AI-powered infrastructure inspection platform. Users upload drone
footage, phone video, robot video, photos, or 360° images of an asset (bridge,
road, rail, roof, solar farm, warehouse, factory, substation, etc.); Sentinel
extracts frames, runs computer-vision detection and segmentation, measures
defects, tracks them across frames, and hands the findings to a team of AI
agents that classify, assess risk, recommend repairs, check compliance against
the org's own uploaded standards, and write a final PDF report.

This is a portfolio/demo project, not a production deployment. See
[Known issues](#known-issues-read-before-you-demo-this) before you run it —
several features are only partly built.

## Tech stack

- **Frontend**: Next.js 14 (App Router), TypeScript, Tailwind, hand-built shadcn-style UI, React Query
- **Backend**: FastAPI, SQLAlchemy 2.0, Alembic, Celery
- **AI agents**: LangGraph `StateGraph` over the OpenAI API
- **Data**: Postgres 16 + pgvector (RAG embeddings), Redis (Celery broker/results), S3-compatible object storage (MinIO locally)
- **Vision**: OpenCV-based classical CV pipeline today; adapters wired for YOLOv11/SAM/Grounding DINO/Depth Anything on a GPU host

## Architecture

```
frontend/   Next.js 14 (App Router) + TypeScript + Tailwind + hand-built shadcn-style UI
backend/    FastAPI + SQLAlchemy 2.0 + Celery + LangGraph agent team
            ├── app/models      SQLAlchemy models (org, user, asset, inspection, media,
            │                   frame, detection, defect, report, document/RAG, audit,
            │                   notifications, scheduled inspections, API keys, webhooks)
            ├── app/api/v1      REST endpoints, JWT auth, role-based access control
            ├── app/vision      Pluggable CV pipeline (detection/segmentation/measurement/
            │                   tracking/OCR/depth) — see "Vision pipeline" below
            ├── app/agents      LangGraph coordinator + 7 agent nodes on the OpenAI API
            ├── app/workers     Celery tasks: frame extraction, full analysis pipeline,
            │                   RAG document ingestion
            └── app/services    S3 storage, PDF report rendering, embeddings, audit log
```

Postgres (+pgvector for RAG embeddings) is the system of record. Redis backs
Celery. S3 (or MinIO locally) stores raw media, extracted frames, annotated/
heatmap overlays, reference documents, and generated PDF reports.

## Pipeline

```
Upload (video/photo/360°)
  → extract_frames (OpenCV, sampled at FRAME_SAMPLE_FPS)
  → per frame: detect → segment → measure → annotate + heatmap  (app/vision)
  → cross-frame IOU tracking groups raw detections into defect candidates
  → LangGraph coordinator (app/agents/graph.py):
        Vision Agent → Damage Classifier → Measurement Agent → Risk Assessor
        → Recommendation Agent → Compliance Agent (RAG) → Report Writer
  → Defect + Report rows persisted, PDF rendered, notifications fired
```

Every agent node is wrapped in its own try/except: if a call fails (or there is
no `OPENAI_API_KEY`), that node logs the error and the pipeline continues with
fallback text rather than losing the run. So "the pipeline completes" is not
proof the AI agents produced real output.

## Vision pipeline: real today, GPU-ready for tomorrow

`YOLOv11`, `Segment Anything`, `Grounding DINO`, and `Depth Anything` need GPU
hardware and multi-GB weight downloads that don't belong baked into a
container image. Each is wired up behind a small adapter interface
(`app/vision/detection.py`, `segmentation.py`, `grounding.py`, `depth.py`) that
loads the real model when `ENABLE_GPU_MODELS=true` and weight paths are
configured, and otherwise falls back to a working classical-CV implementation:

- **Detection** — Canny edge + contour analysis for cracks, HSV color
  thresholding for rust/corrosion. The crack rule only accepts long, thin,
  roughly horizontal or vertical shapes, so diagonal or winding cracks are missed.
- **Segmentation** — GrabCut refinement of each detection's bounding box.
- **Grounding (open-vocabulary)** — disabled by default; falls back to the
  Vision Agent's own multimodal reasoning over the detected region.
- **Depth** — disabled by default; measurement falls back to a configured
  `mm_per_pixel` scale or flags results as uncalibrated (pixel-only).
- **OCR** — EasyOCR for asset tags/nameplates/gauge readings, lazily imported
  so the app boots without it installed.

The classical-CV fallback is genuinely functional, not a stub — see below.

## AI agents

Built as a [LangGraph](https://github.com/langchain-ai/langgraph) `StateGraph`
(`app/agents/graph.py`): **Vision Agent**, **Damage Classifier**, **Measurement
Agent**, **Risk Assessor**, **Recommendation Agent**, **Compliance Agent**
(retrieves from your uploaded standards via pgvector), **Report Writer**, and
the **Coordinator** that sequences them. Each node calls
`client.responses.create(...)` (the OpenAI Responses API) for structured,
JSON-schema-validated output. The request format has been checked against a mock
of the API, but not yet with a real key.

## RAG (engineering standards Q&A)

Upload engineering manuals, inspection standards, OSHA docs, ASTM standards,
bridge manuals, building codes, or maintenance procedures (PDF or text) in the
**Knowledge Base** page. Documents are chunked and queued for embedding
(`text-embedding-3-large` by default) into pgvector. The Compliance Agent and
the standalone Q&A chat retrieve against this store. Chunking works today;
embedding requires a valid `OPENAI_API_KEY`.

## Getting started

### Option A — Docker

```bash
cp .env.example .env   # fill in OPENAI_API_KEY to use the AI agents
docker compose up --build
```

This brings up Postgres+pgvector, Redis, MinIO, and the FastAPI backend
(which runs `scripts/init_db.py` on boot to create the schema and storage
bucket), a Celery worker, and the frontend. All ports
are bound to `127.0.0.1`, because the bundled passwords are public.

Before exposing this anywhere, set `ENV=production` and a real `SECRET_KEY`
(`openssl rand -hex 32`); the API refuses to start with the placeholder key
outside development.

Seed demo data (an org, one user per role, and six sample assets):

```bash
docker compose exec backend python scripts/seed_demo.py
```

Visit `http://localhost:3000`. Demo login: any of `admin@sentinel.demo`,
`exec@sentinel.demo`, `manager@sentinel.demo`, `engineer@sentinel.demo`,
`inspector@sentinel.demo` — password `Sentinel123!`.

If you change which port the frontend runs on, update `CORS_ORIGINS` in `.env`
to match and recreate the backend container
(`docker compose up -d --force-recreate backend`) — a plain `restart` does
not re-read `.env`.

### Option B — Run everything natively

Backend:

```bash
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
export DATABASE_URL=postgresql://sentinel:sentinel@localhost:5432/sentinel
export S3_ENDPOINT_URL=http://localhost:9000 S3_ACCESS_KEY=sentinel S3_SECRET_KEY=sentinel123
python scripts/init_db.py
python scripts/seed_demo.py
uvicorn app.main:app --reload
celery -A app.workers.celery_app worker --loglevel=info   # separate terminal; on macOS add --pool=solo
```

Frontend:

```bash
cd frontend
npm install
npm run dev
```

The frontend calls `http://localhost:8000/api/v1` unless `NEXT_PUBLIC_API_URL`
(for example in `frontend/.env.local`) says otherwise.

You'll need Postgres 16+ with the `pgvector` extension, Redis, and an
S3-compatible store (MinIO works well locally) reachable at the URLs above.

### Running tests

```bash
cd backend && pytest app/tests/ -v   # set TEST_DATABASE_URL to an empty pgvector database to include the database tests
cd frontend && npm run typecheck && npm run lint && npm run build
```

## What actually works

This isn't just scaffolding — the following was verified directly, end to
end, against real Postgres+pgvector, Redis, MinIO, and a Celery worker,
driven through the real REST API and the real UI (no `OPENAI_API_KEY`
configured):

- Org signup, login, JWT auth, and role-based access control all work.
- Created an asset and an inspection, uploaded a real image through the
  actual presigned-URL flow (request URL → PUT to MinIO → mark complete),
  which correctly triggers the Celery pipeline.
- The classical-CV detector correctly found a painted crack and a
  rust-colored patch in a synthetic test image, with real measurements
  (length/width/area in mm, based on the configured scale) — not mocked
  output.
- The cross-frame tracker, the LangGraph pipeline's error-handling/fallback
  behavior, and the final inspection status (`completed`, with an aggregate
  risk score) all worked as designed.
- A real PDF report was rendered and stored (verified as valid PDF bytes,
  not just a DB row).
- The audit log correctly recorded every action taken, with resource IDs and
  timestamps, visible via the API and the Audit Log page.
- Document upload for RAG correctly chunked a sample standard and marked
  itself `failed` (rather than hanging or crashing) when embeddings couldn't
  be generated without an API key.
- Backend: all 40 `pytest` tests pass (vision, PDF rendering, the extraction and
  analysis tasks, and isolation between organizations).
- Frontend: `tsc --noEmit`, `next lint`, and `next build` all pass clean; the
  dashboard, assets list, and inspection detail pages render real API data
  correctly in the browser.

Two historical bugs were found and fixed earlier in development (kept here
for context, not as an unresolved issue):

1. **`passlib` + modern `bcrypt` are incompatible** — passlib 1.7.4 (its last
   release) runs a self-test against bcrypt's internals at import time that
   raises on `bcrypt>=4.1`. Fixed by calling `bcrypt` directly
   (`app/core/security.py`) instead of going through passlib's `CryptContext`.
2. **PDF report download button used `window.open` after an `await`** — by
   the time the presigned URL resolved, the call was outside the click's
   user-gesture context and popup blockers silently dropped it in real
   browsers. Fixed by opening the tab synchronously and setting its
   `location` once the URL resolves.

## Known issues (read before you demo this)

1. **The AI agents have not been run against the live OpenAI API.** Only the
   request and response handling has been tested, against a mock.

2. **Some enterprise features only store their settings.** Scheduled inspections
   never run, webhooks are never sent, and API keys can't be used to
   authenticate. Inviting a user sends no email.

3. **Measurements in mm assume a fixed scale** (2 mm per pixel) unless calibrated,
   and are marked `calibrated: false`.

4. **Adding media to a finished inspection re-analyzes all of it** and replaces its
   defects, including any status changes made to them.

5. **Alembic is scaffolded but not the source of truth.** `scripts/init_db.py`
   calls `Base.metadata.create_all()`; `backend/alembic/versions/` is empty. The
   first autogenerated migration needs `CREATE EXTENSION IF NOT EXISTS vector`.

6. **Next.js 14 has published advisories that are only fixed in 15.5+/16.** This app
   uses no Server Actions, middleware or image optimization, but upgrade before
   exposing it publicly.

7. **No login rate limiting, and no size limit on media uploads.**

## Roles & permissions

Five roles, ranked `inspector < engineer < manager < executive < administrator`.
Most write actions require a minimum role (e.g. creating an asset requires
Engineer+, deleting one requires Manager+, inviting users and managing API
keys/webhooks requires Administrator). See `app/core/deps.py` and each
router's `require_min_role(...)` dependency. Not exhaustively tested, but the
mechanism is straightforward dependency-injection and the demo login flow for
each role works.

## Enterprise features

Working: audit logs, per-user notifications, and CSV export of defects.
Settings only so far (see Known issues): scheduled (cron) recurring inspections,
API keys (bcrypt-hashed, shown once), webhooks (`inspection.completed`,
`defect.critical`, etc.). All under **Search** and
the **Administration** section of the sidebar. Audit logging was directly
verified; the rest were reviewed in code but not individually exercised in
this pass.

## Future extensions (intentionally out of scope)

Live drone integration, ROS2/Boston Dynamics/Spot/DJI, thermal cameras,
LiDAR, digital twin integration, predictive maintenance, and autonomous
inspection planning are not implemented. The `Media`/`Frame`/`Detection`
schema and the `app/vision` adapter pattern are designed so a live drone feed
or a ROS2 topic could be added as a new ingestion path without touching the
analysis pipeline, but that's a design intent, not a built feature.

## Development

Built with AI-assisted development using Claude Code, with a human directing
architecture decisions, requirements, and scope. Claude Code was also used to
run this pre-publish review (secrets scan, `.gitignore` audit, and the
end-to-end functional check that surfaced the issues listed above).
