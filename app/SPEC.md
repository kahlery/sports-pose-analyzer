# Carve — build spec & API contract

**Carve** is a ski technique analysis web app (a personal, ski-focused project in the
spirit of Sprongo — NOT affiliated with or branded as Sprongo). Upload a ski clip →
server runs 2D pose analysis → derives ski-specific biomechanics → shows an annotated
video plus metrics. This file is the single source of truth both the backend/worker
build and the frontend build must follow exactly, so the pieces integrate.

## Stack & layout (monorepo under `app/`, branch `carve-app`)

```
app/
  docker-compose.yml        # postgres + worker + backend + frontend
  .env.example
  README.md                 # app-level: what it is, one-command run
  SPEC.md                   # this file
  backend/                  # Go API (chi + pgx)
  worker/                   # Python FastAPI analysis service (reuses ../../src/analyzer)
  frontend/                 # SvelteKit app, ski-themed
media/ (shared volume)      # uploaded + annotated videos, mounted into backend & worker
```

The Python worker REUSES the existing `analyzer` package at repo root (`src/analyzer`,
installable via the root `pyproject.toml`). Do not duplicate the pose code.

## Theme

Alpine/snow aesthetic. Palette: deep alpine blue `#0B3D5B`, glacier/accent cyan
`#2EA6C9`, snow `#F7FAFC`, slate text `#1B2A33`, warning amber `#E8A33D`.
Light, clean, lots of whitespace; a subtle mountain/slope motif in the header is fine.
UI copy in English. Name shown as **Carve**, tagline "Ski technique analysis".

## Data model (PostgreSQL)

- `users(id uuid pk default gen_random_uuid(), email citext unique not null, password_hash text not null, created_at timestamptz default now())`
- `videos(id uuid pk, user_id uuid fk->users, original_name text, stored_name text, status text not null default 'uploaded' check in ('uploaded','processing','done','error'), error text, created_at timestamptz default now())`
- `analyses(id uuid pk, video_id uuid fk->videos unique, summary jsonb not null, annotated_name text, fps double precision, frames int, created_at timestamptz default now())`

Use `pgcrypto` (gen_random_uuid) and `citext`. Provide SQL migrations the backend runs
on startup (embedded via `embed` + a tiny migrator, or golang-migrate). Keep it simple.

## Worker HTTP API (Python FastAPI, internal)

- `GET /health` → `{"status":"ok"}`
- `POST /analyze` JSON `{ "input_path": "<abs path in shared media>", "output_dir": "<abs path>" }`
  Runs the pipeline on `input_path`, writes `<output_dir>/annotated.mp4`, returns:
  ```json
  {
    "fps": 30.0, "frames": 300,
    "annotated_name": "annotated.mp4",
    "summary": {
      "joints": { "left_knee": {"min_deg":..,"max_deg":..,"mean_deg":..,"range_of_motion_deg":..,"reps":..,"cadence_per_min":..}, ... },
      "ski": {
        "edge_angle": {"min_deg":..,"max_deg":..,"mean_deg":..},   // lateral inclination proxy
        "knee_flexion_mean_deg": .., "hip_flexion_mean_deg": ..,
        "symmetry_index": ..,        // 0..1, 1 = perfectly symmetric L/R knee angle
        "stance_width_px_mean": .., "balance_offset_px_mean": ..,
        "turns": ..                  // oscillation count of edge_angle
      }
    }
  }
  ```
  The worker extends the existing analyzer: per frame it already has 17 COCO keypoints
  and 8 joint angles. Add ski-derived signals:
  - **edge_angle**: angle between the hip-center→ankle-center vector and the image
    vertical (lateral inclination / edging proxy), in degrees.
  - **symmetry_index**: `1 - mean(|L_knee - R_knee|)/180` over valid frames.
  - **stance_width_px**: horizontal distance between ankles.
  - **balance_offset_px**: signed horizontal offset of nose from ankle midpoint.
  - **turns**: rep count of the edge_angle signal (reuse metrics rep detector).
  Keep NaNs handled (skip low-confidence frames), never fabricate numbers.

## Backend HTTP API (Go, public; prefix `/api`)

Auth = JWT (HS256, secret from env), `Authorization: Bearer <token>`.
All `/api/videos*` require a valid token; the user only ever sees their own rows.

- `GET  /health` → 200 `{"status":"ok"}`
- `POST /api/auth/register` `{email,password}` → 201 `{token, user:{id,email}}` (hash with bcrypt; 400 on dup/invalid)
- `POST /api/auth/login` `{email,password}` → 200 `{token, user:{id,email}}` (401 on bad creds)
- `GET  /api/me` → `{id,email}`
- `POST /api/videos` multipart form, field `file` (mp4/mov/webm) → 201 video JSON, status `uploaded`.
  Stores the file under shared media as `<uuid>.<ext>`, inserts the row, then
  **asynchronously** (goroutine) sets status `processing`, calls the worker
  `POST /analyze` with the stored path + a per-video output dir, on success inserts the
  `analyses` row + sets status `done`, on failure sets status `error` + `error` text.
- `GET  /api/videos` → `[{id,original_name,status,created_at, hasAnalysis}]` (newest first, this user only)
- `GET  /api/videos/{id}` → `{id,original_name,status,created_at, analysis: {summary,fps,frames,annotated_name} | null}` (404 if not owner)
- `GET  /api/videos/{id}/annotated` → streams the annotated mp4 (`video/mp4`); 404 if not ready/owner. (Token via `Authorization` header OR `?token=` query so a <video> tag can load it.)

Video JSON shape (consistent everywhere):
`{ "id":"uuid", "originalName":"str", "status":"uploaded|processing|done|error", "createdAt":"RFC3339", "analysis": null | { "summary":{...}, "fps":..,"frames":..,"annotatedName":"annotated.mp4" } }`

CORS: allow the frontend origin (env `FRONTEND_ORIGIN`, default `http://localhost:5173`),
methods GET/POST/OPTIONS, Authorization header, credentials not required (token in header).

## Frontend (SvelteKit)

Reads `PUBLIC_API_URL` (default `http://localhost:8080`). Store JWT in `localStorage`,
attach as `Authorization: Bearer`. Pages:
- `/login`, `/register` — email+password, on success store token → redirect to dashboard.
- `/` (dashboard, auth-guarded) — list of the user's videos with status badges
  (uploaded/processing/done/error), poll processing ones every few seconds, link to detail;
  prominent "Upload clip" button.
- `/upload` — file picker + submit (multipart to `POST /api/videos`), then go to the new
  video's detail page.
- `/videos/[id]` — the annotated `<video>` player (src = `.../annotated?token=...`), plus
  metric cards & simple charts: edge angle (min/max/mean + turns), knee/hip flexion,
  symmetry index (as a 0–100% gauge), stance width, balance. If status != done, show a
  processing/pending state and poll.
Keep a small API client module; handle 401 by clearing token → redirect to /login.
Ski-themed, responsive, clean. No secret keys in the frontend.

## docker-compose

Services (one network, named volume `media` mounted at `/media` in backend & worker):
- `postgres:16` (POSTGRES_USER/PASSWORD/DB from env), healthcheck.
- `worker` build context = **repo root** (so it can `pip install .` for the analyzer),
  dockerfile `app/worker/Dockerfile`; installs analyzer + fastapi/uvicorn + torch/ultralytics/opencv; exposes 9000; mounts `media`.
- `backend` build context `app/backend`; env DATABASE_URL, JWT_SECRET, WORKER_URL=http://worker:9000, MEDIA_DIR=/media, FRONTEND_ORIGIN; depends_on postgres (healthy) + worker; exposes 8080; mounts `media`.
- `frontend` build context `app/frontend`; env PUBLIC_API_URL=http://localhost:8080; exposes 5173 (dev) or served build.
Provide `.env.example` with every variable. `docker compose up` should bring the whole
thing up; document it in app/README.md.

## Rules for the build

- **Commits:** clean, conventional, human-looking. Git identity is
  `kahlery <berkay.aslan.dev@gmail.com>`. **Never** put "Claude"/"Anthropic"/AI-assistant
  anywhere in commit messages, code comments, authors, or trailers; no Co-Authored-By /
  Generated-with lines. (Standing instruction for this repo.)
- Do not commit: node_modules, .svelte-kit, build output, media files, __pycache__,
  model weights, any real .env. `.env.example` only. (See repo .gitignore.)
- Everything on branch `carve-app`.
- Verify before declaring done (see each agent's brief). Be honest about what was and
  wasn't verified; never fake output or metrics.
