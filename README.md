# AI Resume Analyzer

Upload a resume (PDF or DOCX, up to 5 MB) and get AI feedback: ATS and job match scores, section scores, missing skills and suggestions. Past results are kept in the browser.

- **Frontend:** React, Vite, Tailwind CSS
- **Backend:** FastAPI, in [`backend/`](backend/)
- **AI:** Groq, with OpenAI as a fallback

## Run it

You need Python 3 and Node.js 20.19+ or 22.12+. Run both parts in separate terminals.

### 1. Backend (port 8000)

```bash
cd backend
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
export GROQ_API_KEY=your_key    # PowerShell: $env:GROQ_API_KEY="your_key"
uvicorn main:app --port 8000
```

You can set `OPENAI_API_KEY` instead. **Without a working key the app still runs, but it shows fixed sample results, not an analysis of your resume.**

### 2. Frontend (port 5173)

From the project root:

```bash
npm install
npm run dev
```

Open http://localhost:5173/upload and choose a resume.
