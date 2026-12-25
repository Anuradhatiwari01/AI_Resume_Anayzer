# Decisions

**Accepted** means the owner confirmed it. **Proposed** waits for review.

| # | Decision | Trade-off | Status |
|---|---|---|---|
| 1 | No login; anonymous browser token | No access from other devices | Accepted |
| 2 | Scores from our own rules and local embeddings; LLM only extracts and advises | More code than asking an LLM for a score | Accepted |
| 3 | Free hosting | Slow first request, tight memory | Accepted |
| 4 | Rebuild the app from scratch | Working pieces must be ported again | Accepted |
| 14 | Same repository; port the useful UI pieces | Old history stays | Proposed |
| 5 | Modular monolith | Scales as one unit | Proposed |
| 6 | TypeScript frontend | Some learning effort | Proposed |
| 7 | Analysis inside the request, no job queue | A long analysis holds the connection | Proposed |
| 8 | Do not store resume files or text | Comparing a new job needs a new upload | Proposed |
| 9 | Postgres with one JSON report column | Harder to query across skills | Proposed |
| 10 | Groq only; no Gemini free tier for resumes | One provider; report is smaller if it is down | Proposed |
| 11 | Reports expire after 30 days | Old history disappears | Proposed |
| 12 | English only, no OCR | Scanned resumes are rejected | Proposed |
| 13 | Dark theme only in version 1; remove the dead theme button | No light mode | Proposed |

## Open until measured

- Does the embedding model fit and run fast enough? (spike A, Phase 0)
- Real token use and time per Groq call? (spike B, Phase 0)
- Does Groq's retention and training policy suit public use? (read before Phase 8)
