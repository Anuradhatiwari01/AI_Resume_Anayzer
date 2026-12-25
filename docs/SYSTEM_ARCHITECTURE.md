# System architecture

A **modular monolith**: one frontend, one backend service, one database. There is one user flow and a small load, so separate services would add work without benefit.

```
Browser (React, on Vercel)
    |  HTTPS, JSON and multipart, X-Owner-Token
    v
FastAPI (one Docker container, on Render)
    api  ->  pipeline  ->  parsing, extraction, jobs, matching, scoring
                      ->  llm  ->  Groq
                      ->  db   ->  Postgres (Neon)
```

## Folder layout

```
backend/
  app/
    main.py, config.py
    api/          routes, request and response schemas, errors
    pipeline.py   runs the stages in order
    parsing/      PDF and DOCX to clean text
    extraction/   sections, contact, skills, experience, education
    jobs/         job description analysis
    matching/     exact, alias and semantic matching
    scoring/      scores and rule-based recommendations
    llm/          redaction, prompt, client, response checking
    db/           models, session, queries
    data/         skills.json
  migrations/
  tests/
  serve.py        start-up in the container: migrate, then serve
frontend/
  src/
    api/          typed client, generated types
    components/   shared UI
    features/     upload, report, history, landing, server
    pages/
  e2e/            Playwright run
docs/
```

## Responsibilities

| Module | Does | Does not |
|---|---|---|
| `api` | Validate requests, check ownership, map errors | Hold business rules |
| `pipeline` | Call stages, handle partial failure | Parse or score itself |
| `parsing`, `extraction`, `jobs`, `matching`, `scoring` | Pure logic on plain data objects | Import FastAPI, the database or the network |
| `llm` | All calls to the provider | Produce or change a score |
| `db` | All SQL | Contain business rules |
| `frontend` | Display and collect input | Calculate scores |

Dependencies point one way: `api → pipeline → domain modules`. This keeps the domain logic testable without a server.

## Request flow

The analysis runs **inside the upload request** and returns the finished report. It should take seconds, so a job queue is not justified. If measured time passes 30 s, revisit (see [Decisions](DECISIONS.md)).

The work is CPU-bound, so the route is a plain `def` function. FastAPI then runs it in a thread and other requests are not blocked. The embedding model handles one analysis at a time to stay inside the memory limit.

## Ownership without login

The browser creates a random 32-byte token once, keeps it in `localStorage` and sends it as `X-Owner-Token`. The server stores only its SHA-256 hash. A report is visible only to the matching token. Clearing browser data loses access; the report then expires on its own.

## Security

| Risk | Control |
|---|---|
| Huge or hostile file | Stop reading at 5 MB; check file signature; limit PDF pages and objects, unzipped DOCX and XML size and amount of text; read one file at a time |
| Prompt injection in resume or job text | Treat as data; validate the reply against a schema; LLM cannot set scores; show as plain text |
| Personal data leaking to the LLM | Remove email, phone, links and name before the call (best effort) |
| Reading another person's report | Every query filters by owner hash; a miss returns 404 |
| Abuse of the free quota | 20 new reports a day for each address (IPv6: each /64), and a daily LLM budget. Saved reports, history and health are not limited |
| Secrets | Environment variables only; `.env` ignored by Git |
| Error leaks | Fixed error messages; details only in logs |

## Logging

One line per request with request id, method, path, status and duration, and one warning when something fails. Never log file content, extracted text, names, addresses or tokens: errors are logged by type and code location, without their message, and the server's access log is off.
