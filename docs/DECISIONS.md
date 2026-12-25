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

## Open

- Does Groq's retention and training policy suit public use? (read before Phase 8)
