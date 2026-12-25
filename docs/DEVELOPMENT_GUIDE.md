# Development guide

To run the current prototype, see the [README](../README.md). The setup below **does not work yet**; Phase 0 creates it and updates this page.

## Needed

Python 3.13, Node.js 22.12+, Docker Desktop, Git. A free Groq key is needed only for AI features.

## Planned setup

```powershell
docker compose up -d db
```

```powershell
cd backend; python -m venv .venv; .venv\Scripts\activate; pip install -r requirements-dev.txt; alembic upgrade head; uvicorn app.main:app --reload --port 8000
```

```powershell
cd frontend; npm ci; npm run dev
```

## Planned settings (`backend/.env`, never committed)

| Name | Purpose |
|---|---|
| `DATABASE_URL` | Postgres connection |
| `ALLOWED_ORIGINS` | Frontend addresses |
| `GROQ_API_KEY` | Optional |
| `LLM_ENABLED` | Turn AI features on or off |
| `LLM_DAILY_LIMIT` | Daily request budget |

Frontend: `VITE_API_URL`.

## Workflow

- Branch: `<type>/<short-task-name>`, for example `feat/parsing`.
- Small commits; stage files by name.
- Before a pull request: lint, tests, build.
- A change to behaviour updates its document in the same pull request.
- A new technical choice goes in [Decisions](DECISIONS.md).

## Code rules

- Domain modules do not import FastAPI, database or network code.
- Errors use the codes in [API documentation](API_DOCUMENTATION.md).
- Never log resume content.
- Log messages use plain ASCII.
