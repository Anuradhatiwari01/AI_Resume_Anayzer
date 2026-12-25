# Development guide

## Needed

Python 3.13, Node.js 22.12+ (22.18+ avoids an install warning), Docker Desktop, Git. A free Groq key is needed only for AI features.

## First-time setup

From the project root, in PowerShell:

```powershell
Copy-Item backend\.env.example backend\.env
```

Skip that line if `backend\.env` already exists, and copy the missing settings by hand.

```powershell
docker compose up -d db
```

```powershell
cd backend; python -m venv .venv; .venv\Scripts\activate; pip install -r requirements-dev.txt
```

```powershell
cd frontend; npm ci
```

Create the database tables, from `backend/` with the virtual environment active:

```powershell
alembic upgrade head
```

Run it again after pulling new migrations.

The database uses port 5434, so it does not clash with other local Postgres containers.

Never put a real key in `.env.example`: that file is committed.

## Run

Backend, from `backend/`:

```powershell
.venv\Scripts\activate; uvicorn app.main:app --reload --port 8000
```

Check http://localhost:8000/api/v1/health.

The first start downloads the embedding model (about 70 MB). Without it the app still works, but leaves out relevant experience.

The server image, with the model inside, from `backend/`:

```powershell
docker build -t resumelens-backend .
```

The image needs `DATABASE_URL`: it updates the tables before it starts serving.

Frontend, from `frontend/`:

```powershell
npm run dev
```

In development, Vite forwards `/api` to port 8000, so the frontend works on whichever port it gets.

## After changing the API

From `backend/`, then from `frontend/`:

```powershell
python export_openapi.py
```

```powershell
npm run gen:api
```

Commit both results. CI fails if they are out of date.

## Check before a pull request

Backend:

```powershell
ruff check .; ruff format --check .; pytest
```

Tests need the local database (`docker compose up -d db`). Set `TEST_DATABASE_URL` to use another one.

Frontend:

```powershell
npm run lint; npm test; npm run build
```

End to end, also from `frontend/`, with the database running and the backend virtual environment set up:

```powershell
npm run e2e
```

It starts its own backend (port 8765) and frontend (port 5176) with AI off. On Windows it uses the installed Edge. On other systems run `npx playwright install chromium` once.

## Settings (`backend/.env`, never committed)

| Name | Purpose |
|---|---|
| `DATABASE_URL` | Postgres connection |
| `ALLOWED_ORIGINS` | Frontend addresses, comma separated |
| `GROQ_API_KEY` | Optional. Without it the report has no AI part |
| `LLM_ENABLED` | `false` switches the AI part off (default `true`) |
| `LLM_DAILY_LIMIT` | Requests to Groq a day (default 90) |
| `UPLOADS_PER_DAY` | New reports one address can make a day (default 20) |
| `CLIENT_IP_HEADER` | Header a trusted proxy puts the visitor's address in. Leave empty locally |

The hosted frontend also needs `VITE_API_URL`: see [Deployment](DEPLOYMENT.md). `API_URL` changes where the local Vite servers forward `/api`.

## Risk tests (Phase 0)

Embedding model on a small server, from `backend/spikes/`:

```powershell
docker build -t resume-spike .
```

```powershell
docker run --rm --memory=512m --memory-swap=512m --cpus=0.1 resume-spike
```

One Groq call, from `backend/`, after adding `GROQ_API_KEY` to `.env`:

```powershell
pip install -r spikes/requirements-llm.txt; python spikes/llm.py
```

## Workflow

- Branch: `<type>/<short-task-name>`, for example `feat/parsing`.
- Small commits; stage files by name.
- A change to behaviour updates its document in the same pull request.
- A new technical choice goes in [Decisions](DECISIONS.md).

## Code rules

- Domain modules do not import FastAPI, database or network code.
- Errors use the codes in [API documentation](API_DOCUMENTATION.md).
- Never log resume content.
- Log messages use plain ASCII.
