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
there are a few things that don't work out of the box yet.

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

Every agent node is wrapped in its own try/except: if a call fails, that node
logs the error and the pipeline continues with a sensible fallback rather than
losing the run. That resilience mechanism is real and was verified directly —
see [What actually works](#what-actually-works) below. Right now, though, it's
papering over a real bug (see [Known issues](#known-issues-read-before-you-demo-this)),
not just a missing API key — so "the pipeline completes" is not proof the AI
agents are producing real output yet.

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
  Vision Agent's own multimodal reasoning over the raw frame (which itself
  doesn't work right now — see Known issues).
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
JSON-schema-validated output. **This currently cannot succeed even with a
valid API key** — see [Known issues](#known-issues-read-before-you-demo-this).
The graph, prompts, and JSON schemas are otherwise real and reasonably
well-designed; it's a dependency-pin bug away from working.

## RAG (engineering standards Q&A)

Upload engineering manuals, inspection standards, OSHA docs, ASTM standards,
bridge manuals, building codes, or maintenance procedures (PDF or text) in the
**Knowledge Base** page. Documents are chunked and queued for embedding
(`text-embedding-3-large` by default) into pgvector. The Compliance Agent and
the standalone Q&A chat retrieve against this store. Chunking works today;
embedding requires a valid `OPENAI_API_KEY` (the embeddings call is a separate,
unaffected SDK method from the Responses API bug above).

## Getting started

### Option A — Docker for the backend, native for the frontend

**There is no `frontend/Dockerfile`.** `docker compose up --build` will fail
trying to build the `frontend` service. Bring up everything except the
frontend with Docker, then run the frontend with `npm` directly:

```bash
cp .env.example .env   # fill in OPENAI_API_KEY if you want to test the AI agents (see Known issues)
docker compose up --build db redis minio backend worker
```

This brings up Postgres+pgvector, Redis, MinIO, and the FastAPI backend
(which runs `scripts/init_db.py` on boot to create the schema and storage
bucket) and a Celery worker.

Seed demo data (an org, one user per role, and six sample assets):

```bash
docker compose exec backend python scripts/seed_demo.py
```

Then, in a separate terminal:

```bash
cd frontend
npm install
npm run dev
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
- Backend: all 14 `pytest` unit tests pass (detection, measurement, tracking,
  PDF rendering, embeddings chunking, health check).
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

Found during a pre-publish end-to-end check. None of these are subtle — a
reviewer clicking around will hit at least one of them quickly.

1. **No `frontend/Dockerfile`.** `docker compose up --build` fails outright
   trying to build the `frontend` service. Run the frontend with `npm run dev`
   / `npm run build && npm start` instead (see Getting Started above).

2. **The AI agents cannot call OpenAI at all right now, even with a valid
   `OPENAI_API_KEY`.** `backend/requirements.txt` pins `openai==1.51.0`
   (September 2024), which predates the Responses API
   (`client.responses.create(...)`) that every agent node in
   `app/agents/llm.py` calls. Every node hits
   `AttributeError: 'OpenAI' object has no attribute 'responses'`, not an
   auth error. The per-node fallback handling means the pipeline still
   completes and produces a result (confirmed by testing), but the AI
   classification/risk/recommendation/report content is placeholder-quality
   fallback text, not real model output. Fix: bump `openai` to a version
   with Responses API support and re-verify the request/response shapes in
   `app/agents/llm.py` still match.

3. **Every image and PDF link shown in the browser is broken under the
   documented Docker setup.** Presigned S3/MinIO URLs
   (`app/services/storage.py`) are generated using `S3_ENDPOINT_URL`
   (`http://minio:9000` — a Docker-internal hostname), which a browser
   running on the host machine cannot resolve. `S3_PUBLIC_URL` exists in
   `app/core/config.py` specifically for this purpose but is never actually
   used anywhere in `storage.py`. Practical effect: the frame explorer's
   raw/annotated/heatmap images and the "Download PDF Report" button all
   fail to load in a real browser, even though the underlying files are
   generated correctly and exist in the bucket (verified directly — the
   files are there, the API returns 200s, only the presigned URL's hostname
   is wrong). Fix: use `S3_PUBLIC_URL` (with a separate boto3 client
   configured with that endpoint) when generating any presigned GET URL that
   a browser will load directly.

4. **Alembic is scaffolded but not the source of truth.** `scripts/init_db.py`
   calls `Base.metadata.create_all()` for a working dev/demo setup out of the
   box; `backend/alembic/versions/` is empty. Fine for a demo, not fine for
   a real deployment — generate a real migration history before using this
   against production data.

5. **`npm audit` flags a Next.js Server-Function-disclosure advisory** that's
   only fully patched in Next 16. This app has zero Server Actions/Server
   Functions (the frontend only talks to the FastAPI backend over plain
   `fetch`), so the disclosed attack surface doesn't apply — but a Next 16
   upgrade is reasonable hygiene before anything security-sensitive.

## Roles & permissions

Five roles, ranked `inspector < engineer < manager < executive < administrator`.
Most write actions require a minimum role (e.g. creating an asset requires
Engineer+, deleting one requires Manager+, inviting users and managing API
keys/webhooks requires Administrator). See `app/core/deps.py` and each
router's `require_min_role(...)` dependency. Not exhaustively tested, but the
mechanism is straightforward dependency-injection and the demo login flow for
each role works.

## Enterprise features

Audit logs, per-user notifications, scheduled (cron) recurring inspections,
API keys (bcrypt-hashed, shown once), webhooks (`inspection.completed`,
`defect.critical`, etc.), and CSV export of defects — all under **Search** and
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
