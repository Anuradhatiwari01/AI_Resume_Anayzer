# Tech stack

Exact versions are pinned in the lock files when each part is added.

## Choices

| Part | Choice | Why | Not chosen |
|---|---|---|---|
| Frontend | React 19, Vite, Tailwind 4 | Already known and reusable | Next.js: server rendering not needed |
| Frontend language | TypeScript 6.0 | API types generated from the backend, so the contract cannot drift | JavaScript: mismatches appear only at run time |
| Backend | Python 3.13, FastAPI, Pydantic | Best parsing and NLP libraries, automatic API schema | Node: weaker document and NLP tooling |
| PDF | pdfplumber | Works today, permissive licence | PyMuPDF: AGPL licence |
| DOCX | python-docx | Standard | |
| Skill matching | Own skills dictionary, rapidfuzz | Explainable and cheap | spaCy: more memory, little gain for skills |
| Semantic matching | fastembed with `bge-small-en-v1.5` (ONNX) | Runs locally without PyTorch | sentence-transformers: too large for 512 MB |
| LLM | Groq, `openai/gpt-oss-120b`, one call per analysis | Free tier, structured output | Gemini free tier: may use inputs to improve Google products. OpenAI: paid |
| Database | PostgreSQL, SQLAlchemy 2, Alembic, psycopg 3 | Real constraints and migrations; same engine locally and live | SQLite: Render's free disk is wiped |
| Tests | pytest, Vitest, Testing Library, Playwright | Standard | |
| Lint and format | ruff, ESLint, Prettier | Fast, standard | |
| CI | GitHub Actions | Free for this repo | |
| Hosting | Vercel, Render (Docker), Neon | Free tiers | |

Packages removed from the old app: `recharts`, `react-pdf`, `framer-motion`, `openai`, `google-generativeai`.

## Free tier limits

Checked by web search on 2026-12-25. Confirm in each dashboard before deploying.

| Service | Limit | Effect on design |
|---|---|---|
| [Render free](https://render.com/docs/free) | 512 MB RAM, 0.1 CPU, sleeps after 15 min, about 1 min to wake, files are not kept | Small model, "waking up" message, no file storage |
| [Neon free](https://neon.com/docs/introduction/free-plan) | 1 GB per project, sleeps after 5 min | Ample for reports |
| [Groq free](https://console.groq.com/docs/rate-limits) | About 10 requests/min, 100/day, 8K tokens/min | One call per analysis, caching, input trimmed, works without it |
| [Gemini free](https://ai.google.dev/gemini-api/docs/logs-policy) | Unpaid inputs may be used and reviewed by Google | Not used for resumes |

Groq's [data page](https://console.groq.com/docs/your-data) is unclear on default retention and does not mention training. Turn on Zero Data Retention in Groq's Data Controls and read its terms before going public.

## Biggest risk

The embedding model may be too slow or too large on 0.1 CPU and 512 MB. Phase 0 measures this first. If it fails, version 1 ships with exact and alias matching only, and semantic matching waits.
