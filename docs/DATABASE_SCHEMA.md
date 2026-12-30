# Database schema

PostgreSQL, changed only through Alembic migrations (LF line endings). No files are stored.

## analyses

| Column | Type | Rules |
|---|---|---|
| `id` | uuid | primary key |
| `owner_hash` | char(64) | not null, SHA-256 of the browser token |
| `input_hash` | char(64) | not null, hash of the file, job text, job title and scoring version |
| `file_name` | text | not null, max 255 |
| `job_title` | text | null, max 120 |
| `overall_score` | smallint | not null, 0 to 100 |
| `score_type` | text | `job_match` or `resume_quality` |
| `scoring_version` | text | not null |
| `report` | jsonb | not null, shape in [API documentation](API_DOCUMENTATION.md) |
| `created_at` | timestamptz | not null, default `now()` |
| `expires_at` | timestamptz | not null, `created_at` + 30 days |

Indexes:

- `(owner_hash, created_at desc)` for history.
- Unique `(owner_hash, input_hash)`, for reuse. Saving the same input again (an expired row, a report made without the embedding model or the LLM, or an identical upload at the same time) replaces the row but keeps its `id`, in the column and in `report`.
- `(expires_at)` for cleanup.

## llm_usage

Added in Phase 6.

| Column | Type | Rules |
|---|---|---|
| `day` | date | primary key (UTC) |
| `requests` | integer | not null, default 0 |

Holds the daily LLM budget so a server restart does not reset it. Every request sent counts, a retry included. One small row a day, so old rows are kept.

## upload_usage

Added in Phase 8.

| Column | Type | Rules |
|---|---|---|
| `day` | date | primary key with `client_hash` (UTC) |
| `client_hash` | char(64) | keyed hash (HMAC-SHA256) of the visitor's network address |
| `requests` | integer | not null, default 0 |

Limits how many new reports one address can make in a day. A second row for the same address, under its own hash, counts the rejected files that were not charged. The address itself is never stored, and rows from earlier days are deleted by cleanup.

## Why one JSON column

A report is always written and read as a whole. Separate skill and suggestion tables would add joins with nothing using them. Fields needed for lists and limits are real columns.

## Not stored

Resume file, raw text, job description text, name, email, phone, network address, the raw token.

Note: the report contains short evidence snippets from the resume and the job description, and the file name, which can still identify a person. That is why it expires and can be deleted.

## Cleanup

Free hosting has no scheduler, so expired rows are deleted at server start and at most once an hour during requests. Queries also ignore expired rows.
