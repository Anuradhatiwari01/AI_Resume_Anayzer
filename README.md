# ResumeLens AI

[![CI](https://github.com/Anuradhatiwari01/AI_Resume_Anayzer/actions/workflows/ci.yml/badge.svg)](https://github.com/Anuradhatiwari01/AI_Resume_Anayzer/actions/workflows/ci.yml)

An AI resume analyzer that compares a resume with a job description and explains the result: a score, how it was built, the resume lines that prove it, and what is missing.

**Live demo: <https://ai-resume-anayzer.vercel.app>**
It runs on free hosting, so the first visit after a quiet spell takes about a minute.

## Features

- **Upload** a PDF or DOCX resume, with or without a job description.
- **Explainable score:** every part shows its weight and its evidence.
- **Skill matching** with a dictionary of 195 skills, their aliases and implied skills (PostgreSQL proves SQL).
- **Matching by meaning:** job duties are compared with experience lines using a local embedding model.
- **AI suggestions** from an LLM. They never change the score.
- **History** without sign-up: reopen or delete reports for 30 days.
- **Works without AI:** if the model or the LLM is unavailable, you still get a report and are told what is missing.
- Phone and desktop layouts, keyboard friendly, automated accessibility checks.

## Architecture

A modular monolith: one frontend, one backend service, one database.

```mermaid
flowchart LR
    U["Browser<br/>React + TypeScript<br/>(Vercel)"] -->|"HTTPS: JSON and file upload"| A["FastAPI<br/>Docker container<br/>(Render)"]
    A --> P["Analysis pipeline"]
    A --> D[("PostgreSQL<br/>(Neon)")]
    P --> E["Embedding model<br/>bge-small, runs locally"]
    P -.->|"redacted text, optional"| G["Groq LLM"]
```

| Module | Job |
|---|---|
| `api` | Validate requests, check ownership, map errors |
| `parsing`, `extraction` | PDF and DOCX to text, then sections, contact, skills, experience, education |
| `jobs` | Required and preferred skills, years and duties from the job description |
| `matching`, `scoring` | Skill and meaning matching, weighted score, rule-based advice |
| `llm` | Redaction, the Groq call and checking its reply |
| `db` | All database queries |

## How a resume becomes a report

```mermaid
flowchart LR
    V["Validate file"] --> T["Extract text"] --> F["Resume facts"] --> M["Match"] --> S["Score"] --> R["Recommend"] --> DB[("Save report")]
    J["Job description"] --> M
    T -.->|"redacted"| L["LLM notes"] -.-> R
```

The resume file and its full text are discarded after analysis. Only the report is saved.

## How the score works

| Part | Weight | Measure |
|---|---|---|
| Required skills | 40 | Share of required skills found ("A or B" counts once) |
| Relevant experience | 25 | Share of job duties with a resume line close in meaning |
| Resume quality | 15 | Contact details, sections, bullet points with measured results, length |
| Preferred skills | 10 | Share of preferred skills found |
| Years of experience | 10 | Found years against required years |

A part that does not apply is dropped and the other weights are scaled to 100. Without a job description, the score is resume quality only. This is not a real ATS score; no standard one exists.

## Tech stack

| Layer | Tools |
|---|---|
| Frontend | React 19, TypeScript, Vite, Tailwind CSS 4, React Router |
| Backend | Python 3.13, FastAPI, Pydantic |
| AI and NLP | fastembed (`BAAI/bge-small-en-v1.5`, ONNX), Groq (`openai/gpt-oss-120b`) |
| Documents | pdfplumber, python-docx |
| Database | PostgreSQL, SQLAlchemy 2, Alembic |
| Testing | pytest, Vitest, Testing Library, Playwright, axe |
| DevOps | Docker, GitHub Actions, Vercel, Render, Neon |

## Engineering highlights

| Problem | Solution |
|---|---|
| An LLM score cannot be explained or repeated | Scores come from versioned rules in code; the LLM only adds notes |
| Resumes hold personal data | Name, email, phone and links are removed before the LLM call (best effort) |
| Resume text can carry prompt injection | The reply must fit a fixed schema, and skills and advice are checked against the resume |
| The free host has 512 MB of memory | A small local model, one file read at a time, and limits on what is inside a file. Peak 323 MB in a stress test |
| The free LLM quota is small | One call per analysis, caching, a daily budget and a limit on new reports per address |
| No accounts, but reports must stay private | A random browser token; the server stores only its hash |
| Frontend and backend can drift apart | TypeScript types are generated from the API schema and checked in CI |

The matching cut-off was chosen from hand-labelled pairs: on pairs held out from tuning it found 9 of 12 matches and wrongly matched 1 of 14.

## API

Base path `/api/v1`. Report requests carry an `X-Owner-Token` header.

| Method and path | Purpose |
|---|---|
| `POST /analyses` | Upload and analyze a resume |
| `GET /analyses` | List your reports |
| `GET /analyses/{id}` | Read one report |
| `DELETE /analyses/{id}` | Delete one report |
| `GET /health` | Server, database and model status |
| `GET /ready` | 503 when the database is down |

## Testing

| Suite | Tests | Covers |
|---|---|---|
| Backend (pytest) | 311 | Parsing, matching, scoring, history, limits, LLM failures |
| Frontend (Vitest) | 20 | Pages and states |
| End to end (Playwright) | 2 | Upload to delete on desktop and phone, with accessibility checks |

All three run on every pull request.

## Run locally

You need Python 3.13, Node.js 22.12+ and Docker. A free [Groq key](https://console.groq.com/) is only needed for AI notes. Commands are for PowerShell.

1. Settings and database, from the project root:

```powershell
Copy-Item backend\.env.example backend\.env
```

```powershell
docker compose up -d db
```

2. Backend:

```powershell
cd backend; python -m venv .venv; .venv\Scripts\activate; pip install -r requirements-dev.txt
```

```powershell
alembic upgrade head; uvicorn app.main:app --reload --port 8000
```

3. Frontend, in a second terminal:

```powershell
cd frontend; npm ci; npm run dev
```

Open the address that Vite prints. More in the [Development guide](docs/DEVELOPMENT_GUIDE.md).

## Project structure

```
backend/
  app/          api, parsing, extraction, jobs, matching, scoring, llm, db
  migrations/   database changes
  tests/
frontend/
  src/          api, components, features, pages
  e2e/          Playwright tests
docs/           design and decisions
```

## Known limits

- Scanned (image-only) resumes cannot be read.
- Two-column PDFs can be read out of order, and Word text boxes are skipped.
- Matching by meaning can be fooled by a shared word, such as sales "accounts" and user "accounts".
- A file built on purpose to unpack to something huge may still crash the server.

## Documentation

| Document | What it answers |
|---|---|
| [Project requirements](docs/PROJECT_REQUIREMENTS.md) | What is built and what "done" means |
| [System architecture](docs/SYSTEM_ARCHITECTURE.md) | How the parts fit together |
| [Tech stack](docs/TECH_STACK.md) | Which tools and why |
| [Processing pipeline](docs/PROCESSING_PIPELINE.md) | How a resume becomes a report |
| [API documentation](docs/API_DOCUMENTATION.md) | Frontend and backend contract |
| [Database schema](docs/DATABASE_SCHEMA.md) | What is stored |
| [Testing strategy](docs/TESTING_STRATEGY.md) | How it is checked |
| [Development guide](docs/DEVELOPMENT_GUIDE.md) | Setup and daily workflow |
| [Deployment](docs/DEPLOYMENT.md) | Putting it online |
| [Decisions](docs/DECISIONS.md) | Choices and measurements |
| [Implementation plan](docs/IMPLEMENTATION_PLAN.md) | Phases and progress |
| [Codebase audit](docs/CODEBASE_AUDIT.md) | The old prototype this rebuild replaced |
