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
- **frontend** (SvelteKit, Node adapter): the ski-themed UI — auth, dashboard,
  upload, and the annotated player with metric cards and charts. Talks to the
  backend from the browser at `PUBLIC_API_URL`; the JWT lives in `localStorage`.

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

To bring up only the backend stack (without the frontend), run
`docker compose up --build postgres worker backend`.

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
| POST   | `/api/videos/sample`          | seed a server-side sample clip (if configured)   |
| GET    | `/api/videos/{id}/annotated`  | streams `video/mp4` (`?token=` or Bearer)        |

Video JSON uses camelCase: `id`, `originalName`, `status`, `createdAt`,
`hasAnalysis`, `analysis: { summary, fps, frames, annotatedName }`.

See `SPEC.md` for the full contract (field-by-field, including the worker
`summary` shape with `joints` and `ski` blocks).

## Demo mode (no login)

For demos the whole auth flow can be disabled with a pair of env flags, both
default off (normal JWT auth):

- Backend `CARVE_AUTH_DISABLED=true` — no token is required; every `/api/*`
  request (including `/api/videos/{id}/annotated`, which a `<video>` tag can't
  send a header for) is resolved to a single shared demo user
  (`demo@carve.local`, created on startup with a random password). `/api/me`
  returns the demo user, and `/api/auth/login` / `/api/auth/register` return the
  demo user with a dummy token so the frontend flow never breaks. JWT_SECRET is
  optional in this mode.
- Frontend `PUBLIC_AUTH_DISABLED=true` — skips the login/register guard (hitting
  `/login` or `/register` redirects to `/`), sends no `Authorization` header,
  loads the annotated video without a token param, and shows a "Demo mode" tag
  instead of Sign out.

Keep the two flags in sync. Everything maps to the one demo user, so demo mode
is effectively a single shared workspace. Set both back to `false` (or unset) to
restore normal per-user JWT auth — nothing about the authenticated path changes.

### Sample clips

Set `CARVE_SAMPLE_DIR` (e.g. `/samples`, bind-mounted from `app/samples` in
docker-compose) and drop one or more `*.mp4`/`*.mov`/`*.webm` files there. The
upload page then shows a "Use a sample ski clip" button that `POST`s to
`/api/videos/sample`, copies the first clip into the normal pipeline, and opens
its detail page. If the dir is unset or empty the endpoint returns 404 and the
button hides itself.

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

### Frontend

SvelteKit (Svelte 5 + TypeScript, Vite), using `@sveltejs/adapter-node`. It
reads `PUBLIC_API_URL` (default `http://localhost:8080`) and stores the JWT in
`localStorage`.

```bash
cd app/frontend
npm install
npm run dev        # dev server on http://localhost:5173
```

Other scripts: `npm run build` (production build), `npm run preview` (serve the
build locally), `npm run check` (svelte-check / type check).

In production the `frontend` service builds the app and serves it with
`node build` on port 5173 — brought up as part of `docker compose up`.
