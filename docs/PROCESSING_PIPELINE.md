# Processing pipeline

```
upload -> validate -> extract text -> clean -> sections -> resume facts
                                                             |
job description -> job facts ---------------------------------+
                                                             v
                            LLM (optional) -> match -> score -> recommend -> save
```

## Stages

| # | Stage | Work | Failure |
|---|---|---|---|
| 1 | Validate | Extension, file signature, 5 MB, 10 PDF pages, unzipped DOCX size | Reject request |
| 2 | Extract text | PDF pages; DOCX paragraphs, tables, header and footer | `UNREADABLE_FILE` |
| 3 | Clean | Fix spacing, hyphenation and bullets; require about 200 characters | `NO_TEXT_FOUND` (often a scanned file) |
| 4 | Sections | Match headings and their aliases | Warning, treat as one block |
| 5 | Resume facts | Contact by pattern; skills from dictionary; date ranges to total years, overlaps merged; degrees | Missing values stay empty, never guessed |
| 6 | Job facts | Split required and preferred; skills; minimum years | No job text: skip 6 and matching |
| 7 | LLM | One call, see below | `ai.status = unavailable`, continue |
| 8 | Match | Exact, alias or implied (PostgreSQL proves SQL), then meaning for what is left | Semantic off: keep exact and alias |
| 9 | Score | Weighted parts, see below | |
| 10 | Recommend | Rules from failed checks and missing skills, plus LLM suggestions marked as AI | |
| 11 | Save | Report only; file and text are discarded | `INTERNAL` |

## The LLM call

- **Input:** redacted resume text and job text, trimmed to fit the token limit (the report warns if trimmed).
- **Output (fixed JSON schema):** extra resume skills, extra required and preferred job skills, short summary, suggestions.
- **Grounding:** an extra skill is kept only if it literally appears in the source text.
- **Settings:** temperature 0, 20 s timeout, one retry.
- **Never:** it does not output a score.

## Limits from the Phase 0 tests

- At most 30 lines (job requirements and resume bullets together) are embedded per analysis.
- Suggestions never tell the user to claim a skill or experience the resume does not show.
- Years of experience are a number, not a skill.

## Scoring (version 1)

| Part | Weight | Measure |
|---|---|---|
| Required skills | 40 | Share of required skills matched |
| Relevant experience | 25 | How close resume bullets are in meaning to each job requirement |
| Resume quality | 15 | Checks below |
| Preferred skills | 10 | Share of preferred skills matched |
| Years of experience | 10 | Found years against required years, capped at full marks |

- A part that does not apply (no preferred skills listed, no years stated, semantic off) is dropped and the other weights are scaled to 100.
- Without a job description, the score is resume quality only.
- The semantic cut-off values are set from the test pairs in [Testing strategy](TESTING_STRATEGY.md), not guessed.
- Any change to weights, dictionary or cut-offs raises `scoring_version`.

## Resume quality checks

Contact details present; experience, education and skills sections present; bullets used; bullets containing numbers; bullets starting with an action verb; sensible length; no very long paragraphs.

This is **not** a real ATS result. No standard ATS score exists, so the app calls it "resume quality".

## Caching

The same owner sending the same file, job description, job title and scoring version gets the stored report back without re-reading it. From Phase 6, a report made while the LLM was unavailable is replaced, not reused. A cached report keeps its original years of experience, even if a current job has since grown longer.

## Known limits

Two-column PDFs can be read out of order. Text inside Word text boxes is not read. Scanned images cannot be read. Skills missing from the dictionary are found only with the LLM.
