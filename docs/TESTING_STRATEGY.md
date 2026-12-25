# Testing strategy

## Levels

| Level | Tool | Covers |
|---|---|---|
| Unit | pytest | Parsing, extraction, job analysis, matching, scoring, redaction |
| API | pytest, FastAPI test client | Status codes, error format, ownership, limits |
| Database | pytest with Postgres in Docker | Migrations, constraints, caching, expiry |
| Frontend | Vitest, Testing Library | Upload form, report states, errors |
| End to end | Playwright | Upload → report → refresh → delete, at desktop and phone width, with accessibility (axe) and no sideways scrolling |
| Quality | pytest over fixture pairs | Ranking and semantic cut-offs |

## Rules

- All resume fixtures are made up. No real person's data in the repository.
- The LLM is faked in automated tests. A live check is run by hand.
- Each fixed bug gets a test that failed before the fix.
- Run `docker info` before database tests.

## Cases that must exist

The old bugs: no sample data presented as real; a failed request shows an error; DOCX tables are read; empty text is rejected; a report survives refresh; logging cannot crash a request on Windows.

Security: oversized file, wrong signature, DOCX zip bomb, far too much text, small files that are costly to read, other owner's report, instructions hidden in a resume, daily limit per address, forged address header, a crash logged without its message.

## Quality set

At least 10 resume and job pairs, each labelled strong, medium or weak by hand before running. Required: strong > medium > weak for the same job. Keep a few pairs aside and do not tune on them.

`semantic_pairs.json` holds job and resume lines labelled as matching or unrelated, also with a held-out half. Add new pairs with their label before measuring them. These tests use the real model, about 70 MB, downloaded once.

## CI

On each pull request: ruff, pytest with Postgres, ESLint, type check, Vitest, build. Playwright runs as its own job, with the model switched off.
