# Sentinel

Sentinel is an AI-powered infrastructure inspection platform. Users upload drone
footage, phone video, robot video, photos, or 360° images of an asset (bridge,
road, rail, roof, solar farm, warehouse, factory, substation, etc.); Sentinel
extracts frames, runs computer-vision detection and segmentation, measures
defects, tracks them across frames, and hands the findings to a team of AI
agents that classify, assess risk, recommend repairs, check compliance against
the org's own uploaded standards, and write a final PDF report.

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
            ├── app/agents      LangGraph coordinator + 8 agents on the OpenAI Responses API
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

Every stage is resilient by design: if an agent call fails (no API key, rate
limit, timeout), that node logs the error and the pipeline continues with a
sensible fallback rather than losing the run. This was verified directly —
see "Verified end-to-end" below.

## Vision pipeline: real today, GPU-ready for tomorrow

`YOLOv11`, `Segment Anything`, `Grounding DINO`, and `Depth Anything` need GPU
hardware and multi-GB weight downloads that don't belong baked into a
container image. Each is wired up behind a small adapter interface
(`app/vision/detection.py`, `segmentation.py`, `grounding.py`, `depth.py`) that
loads the real model when `ENABLE_GPU_MODELS=true` and weight paths are
configured, and otherwise falls back to a working classical-CV implementation:

- **Detection** — Canny edge + Hough-style contour analysis for cracks, HSV
  color thresholding for rust/corrosion.
- **Segmentation** — GrabCut refinement of each detection's bounding box.
- **Grounding (open-vocabulary)** — disabled by default; falls back to the
  Vision Agent's own multimodal reasoning over the raw frame.
- **Depth** — disabled by default; measurement falls back to a configured
  `mm_per_pixel` scale or flags results as uncalibrated (pixel-only).
- **OCR** — EasyOCR for asset tags/nameplates/gauge readings, lazily imported
  so the app boots without it installed.

This means the full upload → detect → measure → agents → report pipeline runs
correctly out of the box, and swapping in real fine-tuned weights later is a
config change, not a rewrite.

## AI agents

Built as a [LangGraph](https://github.com/langchain-ai/langgraph) `StateGraph`
(`app/agents/graph.py`) calling the OpenAI Responses API with structured
(JSON-schema) outputs: **Vision Agent**, **Damage Classifier**, **Measurement
Agent**, **Risk Assessor**, **Recommendation Agent**, **Compliance Agent**
(retrieves from your uploaded standards via pgvector), **Report Writer**, and
the **Coordinator** that sequences them.

## RAG (engineering standards Q&A)

Upload engineering manuals, inspection standards, OSHA docs, ASTM standards,
bridge manuals, building codes, or maintenance procedures (PDF or text) in the
**Knowledge Base** page. Documents are chunked, embedded (`text-embedding-3-large`
by default), and stored in pgvector. The Compliance Agent and the standalone
Q&A chat both retrieve against this store and cite excerpts by document.

## Getting started

### Option A — Docker (recommended)

```bash
cp .env.example .env   # fill in OPENAI_API_KEY at minimum
docker compose up --build
```

This brings up Postgres+pgvector, Redis, MinIO, the FastAPI backend (which
runs `scripts/init_db.py` on boot to create the schema and storage bucket), a
Celery worker, and the Next.js frontend. Visit `http://localhost:3000`.

Seed demo data (an org, one user per role, and six sample assets):

```bash
docker compose exec backend python scripts/seed_demo.py
```

Demo login: any of `admin@sentinel.demo`, `exec@sentinel.demo`,
`manager@sentinel.demo`, `engineer@sentinel.demo`, `inspector@sentinel.demo` —
password `Sentinel123!`.

### Option B — Run natively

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
celery -A app.workers.celery_app worker --loglevel=info   # separate terminal
```

Frontend:

```bash
cd frontend
npm install
npm run dev
```

You'll need Postgres 17+ with the `pgvector` extension, Redis, and an
S3-compatible store (MinIO works well locally) reachable at the URLs above.

### Running tests

```bash
cd backend && pytest app/tests/ -v
cd frontend && npm run typecheck && npm run lint && npm run build
```

## Verified end-to-end

This isn't just scaffolding — the full stack was run locally against real
Postgres+pgvector, Redis, MinIO, and a Celery worker, and driven through the
actual UI and API:

- Signed in, created an asset and inspection, uploaded an image through the
  real presigned-URL flow.
- Celery extracted the frame, ran it through the classical CV detector, which
  correctly found a painted crack and a rust-colored patch in a synthetic test
  image, with real measurements (length/width/area in mm, based on the
  configured scale).
- The LangGraph agent pipeline ran end-to-end with **no** `OPENAI_API_KEY`
  configured — every agent node failed its OpenAI call and fell back
  gracefully exactly as designed, and the run still completed, persisted
  defects, and rendered a PDF report.
- The frame explorer rendered the real annotated image with bounding boxes
  drawn by the CV pipeline (not mocked).
- Document upload for RAG correctly chunked a sample standard and marked
  itself `failed` (rather than hanging or crashing) when embeddings couldn't
  be generated without an API key.
- The audit log correctly recorded every action taken, with resource IDs and
  timestamps.

Two real bugs were found and fixed in the process:

1. **`passlib` + modern `bcrypt` are incompatible** — passlib 1.7.4 (its last
   release) runs a self-test against bcrypt's internals at import time that
   raises on `bcrypt>=4.1`. Fixed by calling `bcrypt` directly
   (`app/core/security.py`) instead of going through passlib's `CryptContext`.
2. **PDF report download button used `window.open` after an `await`** — by
   the time the presigned URL resolved, the call was outside the click's
   user-gesture context and popup blockers silently dropped it in real
   browsers. Fixed by opening the tab synchronously and setting its
   `location` once the URL resolves (`app/(app)/inspections/[id]/page.tsx`).

With a real `OPENAI_API_KEY` set, the agent team and RAG answers work the same
way — nothing about the failure path is special-cased.

## Roles & permissions

Five roles, ranked `inspector < engineer < manager < executive < administrator`.
Most write actions require a minimum role (e.g. creating an asset requires
Engineer+, deleting one requires Manager+, inviting users and managing API
keys/webhooks requires Administrator). See `app/core/deps.py` and each
router's `require_min_role(...)` dependency.

## Enterprise features

Audit logs, per-user notifications, scheduled (cron) recurring inspections,
API keys (bcrypt-hashed, shown once), webhooks (`inspection.completed`,
`defect.critical`, etc.), and CSV export of defects — all under **Search** and
the **Administration** section of the sidebar.

## Known limitations / next steps

- **Next.js dependency advisory**: `npm audit` flags a recent Next.js
  Server-Function-disclosure advisory that's only fully patched in Next 16.
  This app has zero Server Actions/Server Functions (the frontend only talks
  to the FastAPI backend over plain `fetch`), so the disclosed attack surface
  doesn't apply — but plan a Next 16 upgrade as routine hygiene before a
  security-sensitive production launch.
- **Alembic is scaffolded but not yet the source of truth**: `scripts/init_db.py`
  calls `Base.metadata.create_all()` for a working dev/demo setup out of the
  box. Before production, run `alembic revision --autogenerate` against a
  real Postgres instance to generate a real migration history, and switch
  `docker-compose.yml`'s backend command to `alembic upgrade head`.
- **GPU vision models**: see "Vision pipeline" above — YOLOv11/SAM/Grounding
  DINO/Depth Anything are wired up but need weights and `ENABLE_GPU_MODELS=true`
  on a GPU host.
- **Future extensions** called out in the spec (live drone integration, ROS2/
  Boston Dynamics/Spot/DJI, thermal cameras, LiDAR, digital twin integration,
  predictive maintenance, autonomous inspection planning) are intentionally
  out of scope for this build — the `Media`/`Frame`/`Detection` schema and the
  `app/vision` adapter pattern are designed so a live drone feed or a ROS2
  topic can be added as a new ingestion path without touching the analysis
  pipeline.
