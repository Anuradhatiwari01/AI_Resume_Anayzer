# Implementation plan

One branch and one pull request per phase. A phase starts only when the one before has no open critical issue. Each ends with tests run, documents updated and a short summary.

| Phase | Name | Needs | Status |
|---|---|---|---|
| 0 | Foundations and risk checks | Plan approved | In progress |
| 1 | End-to-end skeleton | 0 | Not started |
| 2 | Parsing and extraction | 1 | Not started |
| 3 | Job analysis, matching, scoring | 2 | Not started |
| 4 | Saving and history | 3 | Not started |
| 5 | Semantic matching | 3, spike A | Not started |
| 6 | LLM enrichment | 3, 4, spike B | Not started |
| 7 | Frontend completion | 4 to 6 | Not started |
| 8 | Hardening and deployment | 7 | Not started |

## Phase 0: Foundations and risk checks

**Objective:** a clean repository and proof that the risky choices work.

- Move to `backend/` and `frontend/`; set up TypeScript, ruff, ESLint, pytest, Vitest.
- Stop tracking `backend/.env` and `__pycache__`; add `.env.example`; extend `.gitignore`.
- Add Docker Compose Postgres, CI workflow and `GET /health`.
- **Spike A:** run the embedding model in a container limited to 512 MB and 0.1 CPU; record memory and time.
- **Spike B:** one Groq structured-output call with a made-up resume; record tokens and time.

**Done:** CI passes; both spike results are written in [Decisions](DECISIONS.md).

**Left:** first CI run (needs a pull request). Both spikes passed and the local database works.

## Phase 1: End-to-end skeleton

**Objective:** a real upload produces a real, if small, report on screen.

- Validate the upload, extract text, run a few quality checks.
- `POST /analyses` with the error format; no database yet.
- Upload page and report page with loading and error states.
- Generate frontend types from OpenAPI.

**Tests:** API success and each error code; upload form. **Done:** a PDF and a DOCX work in the browser.

## Phase 2: Parsing and extraction

**Objective:** reliable facts from a resume.

- DOCX tables, headers, footers; cleanup; file limits.
- Sections, contact, skills dictionary, experience years, education.

**Tests:** unit tests on made-up fixture files, including two-column, table-only, scanned and corrupt. **Done:** fixtures give the expected facts.

## Phase 3: Job analysis, matching, scoring

**Objective:** an explainable score without any AI service.

- Job description analysis, exact and alias matching.
- Score parts, evidence, checks, rule recommendations.
- Job description input and breakdown view.

**Tests:** scoring math, renormalised weights, resume and job pairs. **Done:** strong, medium and weak resumes rank correctly.

## Phase 4: Saving and history

**Objective:** reports survive a refresh.

- Models, first migration, owner token, caching, expiry.
- List, open, delete endpoints and history page.

**Tests:** against real Postgres, including access to another owner's report. **Done:** refresh and reopen work.

## Phase 5: Semantic matching

**Objective:** match meaning, not only words.

- Embed requirements and bullets; set cut-offs from test pairs; model built into the image.

**Tests:** paraphrase pairs match, unrelated pairs do not. **Done:** ranking still holds and limits are met. Skipped if spike A failed.

## Phase 6: LLM enrichment

**Objective:** better skill finding and written advice, safely.

- Redaction, prompt, schema check, grounding, daily budget, fallback.

**Tests:** fake provider for timeout, bad JSON, rate limit, invented skill and injected instructions. **Done:** the app works with the LLM on and off.

## Phase 7: Frontend completion

**Objective:** a finished interface.

- Landing page with honest content, empty states, "server waking up", accessibility, phone and desktop layout.

**Tests:** component tests and one Playwright run of the main workflow. **Done:** checked in a browser at both widths.

## Phase 8: Hardening and deployment

**Objective:** a public version that is safe to share.

- Rate limiting, logging review, privacy note on the upload page.
- Deploy to Vercel, Render and Neon.

**Done:** every "done" item in [Project requirements](PROJECT_REQUIREMENTS.md) is met on the public URL.

## Later

Login, resume rewriting, OCR, more languages, export of the report as PDF.
