# Decisions

**Accepted** means the owner confirmed it. **Proposed** waits for review.

| # | Decision | Trade-off | Status |
|---|---|---|---|
| 1 | No login; anonymous browser token | No access from other devices | Accepted |
| 2 | Scores from our own rules and local embeddings; LLM only extracts and advises | More code than asking an LLM for a score | Accepted |
| 3 | Free hosting | Slow first request, tight memory | Accepted |
| 4 | Rebuild the app from scratch | Working pieces must be ported again | Accepted |
| 5 | Modular monolith | Scales as one unit | Accepted |
| 6 | TypeScript frontend | Some learning effort | Accepted |
| 7 | Analysis inside the request, no job queue | A long analysis holds the connection | Accepted |
| 8 | Do not store resume files or text | Comparing a new job needs a new upload | Accepted |
| 9 | Postgres with one JSON report column | Harder to query across skills | Accepted |
| 10 | Groq only; no Gemini free tier for resumes | One provider; report is smaller if it is down | Accepted |
| 11 | Reports expire after 30 days | Old history disappears | Accepted |
| 12 | English only, no OCR | Scanned resumes are rejected | Accepted |
| 13 | Dark theme only in version 1 | No light mode | Accepted |
| 14 | Same repository; port the useful UI pieces from `main` | Old history stays | Accepted |
| 15 | TypeScript 6.0, not 7 | `typescript-eslint` does not support 7 yet | Accepted |
| 16 | Keep semantic matching, but embed at most 30 lines per analysis | Very long resumes are only partly compared by meaning | Proposed (built in Phase 5) |
| 17 | Match duties by meaning, never skill names | A paraphrased skill is missed until the LLM step | Proposed (built in Phase 5) |
| 18 | Skills the LLM finds are shown, never scored | A paraphrased skill still counts as missing; the report shows the line that may prove it | Proposed (built in Phase 6) |
| 19 | LLM call runs beside matching by meaning: 8 s a try, 15 s in all, one retry (was 20 s a try) | A slow reply is dropped and the report has no AI part | Proposed (built in Phase 6) |
| 20 | Call Groq with `httpx2`, which the server already has, not its SDK | Errors are mapped by hand | Proposed (built in Phase 6) |

## Spike A: embedding model (passed, with a limit)

`bge-small-en-v1.5` with fastembed, one thread, 2026-12-25. Docker was limited to 512 MB and 0.1 CPU.

| Measure | Docker limits | Laptop, no limits |
|---|---|---|
| Peak memory, with server libraries imported | 305 MB | 258 to 275 MB |
| Load time after download | 5.6 s | 0.6 s |
| Embedding 60 lines | 20.7 s | 2.5 to 5.0 s |

Similarity: paraphrase 0.79, related 0.50, unrelated 0.41 (one pair each, so only a first sign).

Memory fits. 60 lines is too slow to leave room for parsing and the LLM within 30 s, so decision 16 caps it at 30 lines (about 10 s, estimated). Render's processor may differ, so measure again after deployment.

## Phase 5 measurement

The real server in Docker at 512 MB and 0.1 CPU, 2026-12-25, with 10 job requirements and 20 resume lines:

| Case | Upload time | Peak memory |
|---|---|---|
| Typical DOCX | 13.5 s | 374 MB |
| Two-page PDF | 16.8 s | 384 MB |
| Very long lines (worst case) | 23.4 s | 382 MB |
| Model unavailable | 16.4 s | 164 MB |

The server answers after about 33 s and has the model loaded after about 53 s. An upload before that waits. With 40 lines the worst case took 47 s, which is why decision 16 counts job and resume lines together.

**For Phase 6:** the worst case leaves about 6 s of the 30 s target, so a 20 s LLM timeout with a retry does not fit.

## Spike B: Groq call (passed)

One call with a made-up resume and job: 2.0 s, 362 tokens in, 280 out. Response headers gave limits of 100 requests and 8,000 tokens.

Two things to fix in the Phase 6 prompt: it listed "2+ years experience" as a skill, and it suggested adding skills the person may not have. Advice must never tell someone to claim a skill they lack.

## Phase 6 measurement

The real server in Docker at 512 MB and 0.1 CPU, 2026-12-25, made-up resumes:

| Case | Upload time | Peak memory |
|---|---|---|
| Real Groq call, short resume and job | 5.7 s | 288 MB |
| Groq unreachable, very long lines, with job | 18.7 s | not measured |
| Groq unreachable, no job | 17.1 s | not measured |

The call runs while the server compares lines, so an upload waits for the slower of the two, not both.

## Groq data terms

Read on 2026-12-25. Groq's [services agreement](https://console.groq.com/docs/legal/services-agreement) (section 4.2) does not allow training on inputs or outputs without permission. Its [data page](https://console.groq.com/docs/your-data) says inputs are not kept by default, but may be logged for up to 30 days to fix errors or check abuse. Zero Data Retention turns that off.

## Open

- Turn on Zero Data Retention in Groq's Data Controls before going public (Phase 8), and say on the upload page that text goes to Groq.
