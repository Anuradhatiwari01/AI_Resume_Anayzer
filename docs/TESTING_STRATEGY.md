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
| Accuracy | `python -m eval` | How often skills, sections and years are read wrongly |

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

## Accuracy benchmark

Made-up jobs and resumes with hand-written labels, in `backend/eval/`. In `backend/`:

```
python -m eval
```

It needs no database and no model. It prints the mistakes in the tune cases and the totals for both parts, and fails if any number is below `eval/baseline.json`.

- `tune.json`: its mistakes may be read and fixed.
- `held_out.json`: do not tune on it or add its wording to the code. Its mistakes are never printed. It was written by an author who had not seen the reading code.
- Precision: of what was read, the share that is right. Recall: of what is labelled, the share that was read.
- Resume sections are counted line by line: a line counts only under the right section.
- Every case is labelled from its text before the code is run on it. A label changes only if it was wrong by the rules below, never to match the code.
- The benchmark starts from text, so it does not cover reading PDF or DOCX files.

### Label rules

Jobs:

- `required`: each technology, tool, method or named skill the applicant is expected to have or use, including those named in duties.
- `preferred`: asked for but optional ("nice to have", "a plus"). A skill in both lists is required.
- Not labelled: skills that only describe the company or its product, that the job says are not needed, or that are taught on the job.
- "Either will do" is one entry: `"Python | Java"`.
- Official names (`PostgreSQL`, not `Postgres`). Of soft skills only Communication, Leadership and Teamwork.
- `min_years`: the fewest years the applicant must have, or `null`.

Resumes:

- `headings`: every section heading as written (the part before a colon), with its section, or `null` for a section that is not one of the seven.
- `skills`: each technology, tool, method or named skill the person says they have, studied or have used, anywhere in the resume (coursework counts, the name of a degree does not). Not labelled: skills they say they have not used. Official names and soft skills as for jobs.
- `experience_years`: time in jobs and internships, overlaps counted once, both end months counted, "Present" is December 2026. It is right if within 0.1 years.

### Baseline

Recorded on 2026-12-30, after the skills dictionary grew from 116 to 195 skills (scoring version 8). 34 tune and 16 held-out cases.

| Measure (%) | Tune | Held out |
|---|---|---|
| Required skills precision | 95.2 | 84.3 |
| Required skills recall | 96.7 | 86.8 |
| Preferred skills precision | 100.0 | 60.0 |
| Preferred skills recall | 100.0 | 30.0 |
| Resume skills precision | 98.2 | 94.7 |
| Resume skills recall | 100.0 | 82.8 |
| Resume sections precision | 100.0 | 62.7 |
| Resume sections recall | 100.0 | 75.8 |
| Job years right | 88.2 | 100.0 |
| Resume years right | 100.0 | 75.0 |

Held-out precision for job skills fell with version 7: required from 85.1 to 84.3, preferred from 62.5 to 60.0. In totals, two newly recognised skills that a job lists as preferred are read as required, and one more preferred skill read does not match its label. The first is a limit of how preferred wording is read, not of the dictionary.

Held-out precision for job skills fell with version 8: required from 85.1 to 84.3, preferred from 62.5 to 60.0. In totals, two newly recognised skills that a job lists as preferred are read as required, and one more preferred skill read does not match its label. The first is a limit of how preferred wording is read, not of the dictionary.

The cases are few, so one of them can move a number by several points. To change the baseline, run `python -m eval --record` and paste the printed table here. A test checks that the two agree.

## CI

On each pull request: ruff, pytest with Postgres, the accuracy benchmark, ESLint, type check, Vitest, build. Playwright runs as its own job, with the model switched off.
