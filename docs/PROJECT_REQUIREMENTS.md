# Project requirements

## Goal

Help a job seeker see how well a resume fits a job, why, and what to change.

## User

A student or job seeker with a text-based PDF or DOCX resume in English. No login.

## Main workflow

1. Open the app and choose a resume.
2. Paste a job description (optional) and a job title (optional).
3. Read the report: score, breakdown, matched and missing skills, checks, recommendations.
4. Come back later in the same browser to open or delete past reports.

## Functional requirements

| ID | Requirement |
|---|---|
| FR-1 | Accept PDF and DOCX up to 5 MB; reject anything else with a clear message |
| FR-2 | Extract text, including DOCX tables; say so when a file has no readable text |
| FR-3 | Find sections, contact details, skills, experience and education |
| FR-4 | Find required skills, preferred skills and years of experience in a job description |
| FR-5 | Match skills exactly, by alias, and by meaning |
| FR-6 | Give a score made of named parts, each with evidence |
| FR-7 | Without a job description, score resume quality only and label it that way |
| FR-8 | Recommend specific changes, each with a reason |
| FR-9 | List, open and delete past reports |
| FR-10 | Still produce a report when the LLM is unavailable, and say what is missing |

## Non-functional requirements

| Area | Target |
|---|---|
| Honesty | Never show sample or made-up data as a result |
| Repeatability | Same input and scoring version give the same score |
| Speed | Under 30 s on a warm server; show a "waking up" message on a cold start |
| Memory | Backend stays under 512 MB |
| Privacy | Resume file and raw text are never stored; contact details are removed before any LLM call |
| Retention | Reports are deleted after 30 days, or earlier by the user |
| Accessibility | Keyboard usable, readable contrast, works at phone and desktop width |
| Cost | Free tiers only |

## Out of scope for version 1

Login, resume editor or rewriting, cover letters, OCR of scanned files, other languages, recruiter ranking of many resumes, payments, light theme.

## Version 1 is done when

- The main workflow works on the public URL, checked by a real request.
- A strong, a medium and a weak resume for the same job score in that order.
- Every score part shows its evidence.
- With the LLM switched off, a report is still produced and labelled.
- Tests and lint pass in CI.
- No key or personal data is in the repository.
