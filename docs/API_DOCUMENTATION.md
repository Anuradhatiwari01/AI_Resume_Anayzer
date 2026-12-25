# API documentation

Base path `/api/v1`. The exact source is `frontend/openapi.json`, exported from FastAPI; the frontend types are generated from it.

**Built so far (Phase 5):** every endpoint below. The report has no `ai` field yet (Phase 6).

All `analyses` requests need the header `X-Owner-Token` (32 random bytes, URL-safe).

## Endpoints

| Method and path | Purpose | Success |
|---|---|---|
| `GET /health` | Server, database and model status: `{"status":"ok","database":"ok","model":"loaded"}`. Database can also be `unavailable` or `not_configured`; model `not_loaded` or `unavailable` | 200 |
| `POST /analyses` | Upload and analyze | 201, or 200 for a cached report |
| `GET /analyses?limit=20` | Own reports, newest first | 200 |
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
  "scoring_version": "3",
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
  "ai": { "status": "ok", "summary": "..." },
  "warnings": [],
  "resume": { "skills": ["Python"], "experience_years": 2.0, "degrees": [] },
  "semantic_status": "ok"
}
```

`match_type` is `exact`, `alias` or `implied` (a specific tool proves the general skill).

`semantic_status` is `ok`, `not_used` (no job match, or the job lists no duties) or `unavailable` (the model failed: there is a warning, and the next identical upload replaces the report).

The numbers above only illustrate the shape. `source` is `rule` or `ai`. When `ai.status` is `unavailable`, `summary` is `null`.

List items contain `id`, `created_at`, `file_name`, `job_title`, `score_type` and `overall_score`.

## Errors

```json
{ "error": { "code": "FILE_TOO_LARGE", "message": "The file is larger than 5 MB.", "request_id": "..." } }
```

| Status | Code |
|---|---|
| 401 | `MISSING_OWNER_TOKEN` |
| 404 | `NOT_FOUND` (also for another owner's report) |
| 413 | `FILE_TOO_LARGE` (over 5 MB, 10 pages or 20 MB unpacked) |
| 415 | `INVALID_FILE_TYPE` |
| 422 | `VALIDATION_ERROR`, `UNREADABLE_FILE`, `NO_TEXT_FOUND` |
| 429 | `RATE_LIMITED` (sends `Retry-After`) |
| 500 | `INTERNAL` |

An unavailable LLM is not an error.

## CORS

Only the configured frontend origins, methods `GET`, `POST`, `DELETE`, headers `Content-Type` and `X-Owner-Token`. No cookies.
