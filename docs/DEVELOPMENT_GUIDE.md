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

The database uses port 5434, so it does not clash with other local Postgres containers.

Never put a real key in `.env.example`: that file is committed.

## Run

Backend, from `backend/`:

```powershell
.venv\Scripts\activate; uvicorn app.main:app --reload --port 8000
```

Check http://localhost:8000/api/v1/health.

Frontend, from `frontend/`:

```powershell
npm run dev
```

## Check before a pull request

Backend:

```powershell
ruff check .; ruff format --check .; pytest
```

The database test is skipped unless `TEST_DATABASE_URL` is set:

```powershell
$env:TEST_DATABASE_URL="postgresql://resume:resume@localhost:5434/resume"
```

Frontend:

```powershell
npm run lint; npm test; npm run build
```

## Settings (`backend/.env`, never committed)

| Name | Purpose |
|---|---|
| `DATABASE_URL` | Postgres connection |
| `ALLOWED_ORIGINS` | Frontend addresses, comma separated |
| `GROQ_API_KEY` | Optional until Phase 6 |

Later phases add `LLM_ENABLED`, `LLM_DAILY_LIMIT` and the frontend's `VITE_API_URL`.

**Note:** `main` still tracks an empty `backend/.env`. Until this branch is merged, switching to `main` overwrites your local file, so copy your key somewhere safe first.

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
