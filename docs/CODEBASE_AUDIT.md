# Codebase audit

Audited on 2026-12-25 at `origin/main` (`c54bd0c`). The rebuild removes this code; it stays on `main`. The app was installed, built, linted and run from a temporary copy. No AI key was available, so real AI output was **not** tested.

## What exists

- React 19, Vite, Tailwind 4 frontend: landing page, upload, dashboard, history, 404 (about 1,700 lines).
- FastAPI backend in two files: `POST /analyze`, PDF and DOCX text extraction, Groq → Gemini → OpenAI → fixed sample data.
- No database, tests or CI.

## Bugs

| # | Problem | Cause |
|---|---|---|
| 1 | Sample scores are shown as real results | Every AI failure falls back to fixed data, with no label |
| 2 | Dashboard shows 0 after a refresh | Current result lives only in React state |
| 3 | Button stays on "Analyzing..." when a request fails | No `try/catch` around the call |
| 4 | Backend returns 500 on Windows when output is redirected | Log messages print `✓`, which the default encoding cannot write |
| 5 | DOCX table text is ignored; empty text still gets a score | Only paragraphs are read; empty text is not rejected |
| 6 | Theme button does nothing | No click handler |
| 7 | Lint fails with 4 errors | Unused imports and variables, mixed exports |

## Design problems

- "Job Match" has no job description to compare against.
- Scores come straight from an LLM: they vary between runs and cannot be explained.
- The file is read fully into memory with no server-side size limit.
- A blocking AI call runs inside an `async` route.
- Internal error text is returned to the client.
- The API address is hardcoded to `localhost:8000`.
- Full extracted resume text is saved in the browser's `localStorage`.
- Resume text is sent to the AI provider with contact details included.

## Repository problems

- `backend/.env` is tracked by Git. The keys are empty in every commit, so nothing leaked.
- `__pycache__` files are committed.
- Six component files are empty. `recharts` and `react-pdf` are installed but never imported.
- The landing page shows user statistics ("10K+", "4.9/5") that nothing supports.

## Reuse or replace

| Reuse (port to TypeScript) | Replace |
|---|---|
| `Button`, `Container`, `GlassCard`, `Card`, navbar layout, dark theme | `ResumeContext` and `localStorage` history |
| Upload dropzone, selected file row, client validation | `analysisService.js` |
| Score cards and section bars | `openai_service.py` and the fallback data |
| PDF and DOCX extraction idea (`pdfplumber`, `python-docx`) | `main.py` |
| Landing page layout | Fake statistics, demo data, unused packages |

## Unmerged work

The folder `ai-resume-analyzer.worktrees/critical-codebase-review-react` (branch `agents/critical-codebase-review-react`) has uncommitted fixes for bug 3 and safer history loading. The rebuild replaces that code. It was left untouched.
