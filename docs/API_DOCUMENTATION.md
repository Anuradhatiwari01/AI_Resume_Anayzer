# API documentation

Base path `/api/v1`. The exact source is `frontend/openapi.json`, exported from FastAPI; the frontend types are generated from it.

**Built:** every endpoint below. The frontend calls `/health` when it opens, to wake a sleeping server and to say so.

All `analyses` requests need the header `X-Owner-Token` (32 random bytes, URL-safe).

## Endpoints

| Method and path | Purpose | Success |
|---|---|---|
| `GET /health` | Server, database and model status: `{"status":"ok","database":"ok","model":"loaded"}`. Database can also be `unavailable` or `not_configured`; model `not_loaded` or `unavailable`. A database that has not answered in 3 seconds is `unavailable`, so a silent database does not fail the host's health check | 200 |
| `GET /ready` | Whether the database answers: `{"status":"ok","database":"ok"}`. Otherwise `status` is `unavailable` and `database` is `unavailable` or `not_configured` | 200, else 503 |
| `POST /analyses` | Upload and analyze | 201, or 200 for a cached report |
| `GET /analyses?limit=20` | Own unexpired reports, newest first. `limit` 1 to 100. For the next page, add `before` and `before_id`: the `created_at` and `id` of the last item received. An empty list means there are no more | 200 |
| `GET /analyses/{id}` | One report | 200 |
| `DELETE /analyses/{id}` | Delete it | 204 |

## POST /analyses

`multipart/form-data`:

| Field | Required | Rules |
|---|---|---|
| `file` | yes | PDF or DOCX, up to 5 MB |
| `job_description` | no | 100 to 10,000 characters |
| `job_title` | no | up to 120 characters |

## Report

```json
{
  "id": "uuid",
  "created_at": "ISO 8601 time",
  "file_name": "resume.pdf",
  "job_title": "Backend Developer",
  "score_type": "job_match",
  "scoring_version": "10",
  "overall_score": 68,
  "components": [
    {
      "key": "required_skills",
      "label": "Required skills",
      "score": 60,
      "weight": 40,
      "explanation": "3 of 5 required skills found",
      "evidence": ["Built REST APIs with FastAPI"]
    }
  ],
  "skills": {
    "matched": [{ "name": "Python", "importance": "required", "match_type": "exact", "evidence": "..." }],
    "missing": [{ "name": "Docker", "importance": "required" }]
  },
  "checks": [{ "id": "quantified_bullets", "passed": false, "message": "..." }],
  "recommendations": [{ "id": "r1", "priority": "high", "message": "...", "reason": "...", "source": "rule" }],
  "ai": {
    "status": "ok",
    "summary": "...",
    "resume_skills": ["Temporal"],
    "job_skills": [{ "name": "ClickHouse", "importance": "preferred", "in_resume": false }],
    "shown_skills": [{ "name": "REST APIs", "evidence": "Built HTTP endpoints with FastAPI" }]
  },
  "warnings": [],
  "resume": { "skills": ["Python"], "experience_years": 2.0, "degrees": [] },
  "semantic_status": "ok"
}
```

`match_type` is `exact`, `alias` or `implied` (a specific tool proves the general skill).

When the job accepts either of several skills, `matched` names the one the resume shows, and `missing` has one entry for all of them, such as `"AWS, GCP or Azure"`.

`semantic_status` is `ok`, `not_used` (no job match, or the job lists no duties) or `unavailable` (the model failed: there is a warning, and the next identical upload replaces the report).

The numbers above only illustrate the shape. `source` is `rule` or `ai`; AI suggestions come last, with priority `low`.

`ai` never affects `overall_score`, `components` or `skills`. Its `status` is:

- `ok`: the model answered. `summary` can still be `null`.
- `unavailable`: the call failed, was too slow or the daily budget was used up. The rest of `ai` is empty, and the next identical upload replaces the report.
- `off`: no call was made (no key, or `LLM_ENABLED=false`).

`ai.resume_skills` and `ai.job_skills` are skills outside the dictionary. `ai.shown_skills` are missing skills that a resume line may show in other words.

List items contain `id`, `created_at`, `file_name`, `job_title`, `score_type` and `overall_score`.

## Errors

```json
{ "error": { "code": "FILE_TOO_LARGE", "message": "The file is larger than 5 MB.", "request_id": "..." } }
```

| Status | Code |
|---|---|
| 401 | `MISSING_OWNER_TOKEN` |
| 404 | `NOT_FOUND` (also for another owner's report) |
| 413 | `FILE_TOO_LARGE` (over 5 MB, 10 pages, 50,000 characters of text, 20,000 objects in a PDF, or a DOCX over 20 MB unpacked or 3 MB of XML) |
| 415 | `INVALID_FILE_TYPE` |
| 422 | `VALIDATION_ERROR`, `UNREADABLE_FILE`, `NO_TEXT_FOUND` |
| 429 | `RATE_LIMITED`: `POST /analyses` only, over 20 new reports a day from one address (`Retry-After` gives the seconds to midnight UTC). A saved report does not count. Nor does a rejected file: a wrong type or size never, a file rejected after reading (damaged, no text, too long) for the first 20 a day |
| 500 | `INTERNAL` |

An unavailable LLM is not an error: the upload succeeds with `ai.status` `unavailable`.

## CORS

Only the configured frontend origins, methods `GET`, `POST`, `DELETE`, headers `Content-Type` and `X-Owner-Token`. No cookies.
