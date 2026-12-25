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

## Spike A: embedding model (partly measured)

`bge-small-en-v1.5` with fastembed, one thread, on the development laptop (Windows), 2026-12-25:

| Measure | Result |
|---|---|
| Peak memory, with server libraries imported | 258 to 275 MB |
| Load time after download | 0.6 s |
| Embedding 60 lines | 2.5 to 5.0 s |
| Similarity: paraphrase / related / unrelated | 0.79 / 0.50 / 0.41 (one pair each) |

**Not yet measured:** the same under 512 MB and 0.1 CPU in Docker. Scaling the laptop time to 0.1 CPU suggests 25 to 50 s, over the 30 s target. That is an estimate, not a result. If Docker confirms it, the options are: embed fewer lines, or ship without semantic matching.

## Spike B: Groq call (not run)

The script is `backend/spikes/llm.py`. It needs a Groq key.

## Open

- Result of spike A in Docker, and of spike B.
- Does Groq's retention and training policy suit public use? (read before Phase 8)
