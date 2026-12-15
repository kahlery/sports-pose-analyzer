# Carve — ski technique analysis

**Carve** is a personal, ski-focused technique-analysis web app. Upload a ski
clip, the server runs 2D pose estimation, derives ski-specific biomechanics
(edge angle, left/right symmetry, stance width, balance, turn count), and shows
you an annotated video alongside the metrics.

It is a monorepo under `app/`, built on top of the repo-root `analyzer`
package (YOLO-pose + joint-angle geometry).

## Architecture

```
            ┌────────────┐      multipart       ┌─────────────┐
 browser ──▶│  frontend  │ ───── upload ──────▶ │   backend   │
 (SvelteKit)│  :5173     │◀──── JSON / mp4 ─────│  Go  :8080  │
            └────────────┘                      └──────┬──────┘
                                                       │ POST /analyze
                                   shared `media`      ▼
                                   volume        ┌─────────────┐
                                   (uploads +     │   worker    │
                                    annotated) ──▶│ FastAPI     │
                                                  │ :9000       │
                                                  └──────┬──────┘
                                                         │ reuses
                                                         ▼
                                                  repo-root `analyzer`
                                                  (YOLO-pose, angles, render)
                      ┌──────────────┐
                      │  postgres:16 │  users / videos / analyses
                      └──────────────┘
```

- **backend** (Go, chi + pgx): auth (JWT HS256 + bcrypt), uploads, and
  orchestration. On upload it stores the file in the shared `media` volume,
  then asynchronously calls the worker and persists the result.
- **worker** (Python, FastAPI): runs the pose + ski pipeline, writes
  `annotated.mp4`, returns the summary JSON. Reuses the existing `analyzer`
  package — the pose code is not duplicated.
- **postgres**: `users`, `videos`, `analyses` (migrations run on backend
  startup; `pgcrypto` + `citext` enabled).
- **frontend** (SvelteKit): built separately; talks to the backend at
  `PUBLIC_API_URL`.

## Run the whole stack

```bash
cd app
cp .env.example .env        # edit JWT_SECRET etc.
docker compose up --build
```

- Frontend: http://localhost:5173
- Backend API: http://localhost:8080 (health: `GET /health`)
- Worker (internal): http://localhost:9000 (health: `GET /health`)

The worker image downloads the `yolo11n-pose.pt` model at runtime and runs on
CPU inside the container. The first analysis of a session is therefore slower.

> The `frontend` service is finalized by the frontend effort; if its image is
> not ready yet, bring the rest up with
> `docker compose up --build postgres worker backend`.

## API (summary)

Base: `http://localhost:8080`, prefix `/api`. JWT in `Authorization: Bearer`.

| Method | Path                          | Notes                                            |
|--------|-------------------------------|--------------------------------------------------|
| GET    | `/health`                     | `{"status":"ok"}`                                |
| POST   | `/api/auth/register`          | `{email,password}` → `{token,user}` (201)        |
| POST   | `/api/auth/login`             | `{email,password}` → `{token,user}`              |
| GET    | `/api/me`                     | `{id,email}`                                     |
| POST   | `/api/videos`                 | multipart `file` (mp4/mov/webm) → video JSON     |
| GET    | `/api/videos`                 | list (newest first, `hasAnalysis`)               |
| GET    | `/api/videos/{id}`            | detail incl. `analysis` or `null`                |
| GET    | `/api/videos/{id}/annotated`  | streams `video/mp4` (`?token=` or Bearer)        |

Video JSON uses camelCase: `id`, `originalName`, `status`, `createdAt`,
`hasAnalysis`, `analysis: { summary, fps, frames, annotatedName }`.

See `SPEC.md` for the full contract (field-by-field, including the worker
`summary` shape with `joints` and `ski` blocks).

## Local development (without Docker)

Requires Go 1.24, Python (the repo's `uv`/`.venv`), and a Postgres instance.

**Worker** (from the repo root, so `analyzer` is importable):

```bash
PYTHONPATH=src uv run uvicorn main:app --app-dir app/worker --port 9000
```

**Backend**:

```bash
cd app/backend
export DATABASE_URL="postgres://carve:carve@localhost:5432/carve?sslmode=disable"
export JWT_SECRET="dev-secret"
export WORKER_URL="http://localhost:9000"
export MEDIA_DIR="$(mktemp -d)"
export FRONTEND_ORIGIN="http://localhost:5173"
go run .
```

Migrations are applied automatically on startup.
