# AI Resume Analyzer

Upload a resume, add a job description, and get an explainable compatibility report: a score with its breakdown, the evidence behind it, missing skills and recommendations.

> **Status: being rebuilt.** The code in this repo is still the old prototype. The documents below describe the new version. Nothing in them is built yet.

## Documents

| Document | What it answers |
|---|---|
| [Codebase audit](docs/CODEBASE_AUDIT.md) | What is in the old code and what is broken |
| [Project requirements](docs/PROJECT_REQUIREMENTS.md) | What we are building and what "done" means |
| [System architecture](docs/SYSTEM_ARCHITECTURE.md) | How the parts fit together |
| [Tech stack](docs/TECH_STACK.md) | Which tools and why |
| [Processing pipeline](docs/PROCESSING_PIPELINE.md) | How a resume becomes a report |
| [Database schema](docs/DATABASE_SCHEMA.md) | What is stored |
| [API documentation](docs/API_DOCUMENTATION.md) | Frontend and backend contract |
| [Implementation plan](docs/IMPLEMENTATION_PLAN.md) | Phases and progress |
| [Testing strategy](docs/TESTING_STRATEGY.md) | How we check it works |
| [Development guide](docs/DEVELOPMENT_GUIDE.md) | Setup and daily workflow |
| [Decisions](docs/DECISIONS.md) | Choices made and still open |

## Run the old prototype

You need Python 3 and Node.js 20.19+ or 22.12+. Use two terminals (PowerShell).

Backend (port 8000):

```powershell
cd backend
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
$env:GROQ_API_KEY="your_key"
uvicorn main:app --port 8000
```

Frontend (port 5173), from the project root:

```powershell
npm install
npm run dev
```

Open http://localhost:5173/upload. **Without a working AI key the prototype shows fixed sample results, not an analysis of your resume.**
