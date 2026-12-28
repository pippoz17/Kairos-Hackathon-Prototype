# A.I.'s View

**See beyond the answer.**  
*Ping it. Prompt it. Solve it.*

A.I.'s View is an evidence-first AI research assistant created by **Ping Prompterz** for the KAIROS 2027 online selection round. It searches the web, asks Gemini to analyse retrieved source material, and connects findings to inspectable passages so users can see what supports a claim—and where the evidence is limited or conflicting.

> **Prototype honesty:** Evidence labels are AI-assisted assessments of retrieved material, not guarantees of factual truth. A source being listed does not make every statement on that page verified. Sample mode is a fictional interface preview and is never represented as live research.

## The problem

Researching a question often means opening many tabs, reading long pages, comparing claims, checking sources, and organising findings manually. A conventional AI response can make this faster, but it may not show which source supports a particular claim or whether sources disagree.

## Our approach

A.I.'s View uses an **Evidence Lens**. It breaks a research brief into findings labelled Supported, Partially supported, Conflicting evidence, or Insufficient evidence. Each finding can expose the relevant source passage and open the original page. The backend checks that source IDs belong to the search response and that displayed quotations are verbatim excerpts from the retrieved content. Quotes that fail those checks are not displayed as evidence.

## Target users

- College students and project teams
- Researchers and presentation makers
- People comparing information before making a decision

## Core features

1. **Research home** — one focused question input, example prompts, recent saved work, and a sample preview.
2. **Live web research** — Tavily search, source metadata, duplicate URL removal, bounded source content, and retrieval timestamps.
3. **AI analysis** — Gemini structured JSON analysis, Pydantic validation, and claim-to-source associations.
4. **Evidence Lens** — finding cards, evidence-status labels, supporting/contrasting excerpts, and a source inspector.
5. **Contextual follow-ups** — ask about the current investigation using its existing sources; follow-up does not silently start another web search.
6. **Research library** — save, reopen, and delete investigations using SQLite.
7. **Export** — download a Markdown research brief.
8. **Sample investigation** — explore the UI without API credentials; all sample content is explicitly labelled illustrative.

## Screenshots

The `screenshots/` folder is reserved for screenshots captured from the running application. No illustrative mockups are presented as application screenshots. Capture genuine screenshots after running the project locally and add them here before the final KAIROS repository review.

## Architecture

```mermaid
flowchart TD
    U[User] --> F[Browser UI]
    F --> API[FastAPI API]
    API --> O[Research Orchestrator]
    O --> T[Tavily Search Service]
    T --> S[Source Processing and Deduplication]
    S --> G[Gemini Analysis Service]
    G --> V[Claim and Evidence Validation]
    V --> DB[(SQLite)]
    DB --> API
    API --> F
    F --> E[Evidence Lens and Source Inspector]
```

See [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) for the detailed flow and trust boundaries.

## Technology stack

| Layer | Implementation |
|---|---|
| Browser UI | HTML, CSS, vanilla JavaScript (no frontend build step) |
| API | Python, FastAPI |
| Data validation | Pydantic v2 |
| Persistence | SQLAlchemy + SQLite |
| Search | Tavily Search API over HTTPS |
| AI | Google Gemini through the official `google-genai` SDK |
| Tests | Pytest + FastAPI TestClient |

**Frontend implementation note:** The target specification suggested React, TypeScript, Vite, and Tailwind. The npm registry was unreachable in the build environment, so this working prototype uses a dependency-free browser client served by FastAPI rather than leaving an unbuilt React project. The UI is responsive and functional, but migrating it to the suggested React/Vite stack remains a future implementation task. No npm installation is needed to run this version.

## Application workflow

1. A user enters a research question.
2. FastAPI validates it and creates a research job.
3. The orchestrator requests live search results from Tavily.
4. Source URLs are normalised and duplicates removed; source title, URL, domain, excerpt/content, publication date when available, and retrieval time are retained.
5. Gemini receives bounded source context as untrusted data and returns structured analysis.
6. Pydantic validates the response. The evidence validator removes unknown source IDs and any quotation that is not found verbatim in the retrieved content.
7. Findings and sources are stored in SQLite.
8. The browser displays the brief and lets users inspect evidence, save the investigation, ask follow-ups, and export Markdown.

## Setup — Windows 11 / PowerShell

### 1. Requirements

- Python 3.10 or newer (Python 3.11+ recommended)
- Internet access for installing Python requirements and calling the configured APIs
- A Tavily API key for live web search
- A Google Gemini API key for AI analysis

Node.js is **not required** for this current dependency-free frontend implementation.

### 2. Create a virtual environment

Open PowerShell in the repository root:

```powershell
cd .\backend
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

If `py` is not available, use `python -m venv .venv` instead. These commands invoke the venv's Python directly, so activating the environment is optional.

### 3. Configure API keys

Still inside the `backend` folder:

```powershell
Copy-Item .env.example .env
notepad .env
```

Add your own values:

```dotenv
GEMINI_API_KEY=your_gemini_key_here
GEMINI_MODEL=gemini-3.8-flash
TAVILY_API_KEY=your_tavily_key_here
DATABASE_URL=sqlite:///./ai_view.db
APP_ENV=development
MAX_SEARCH_RESULTS=5
MAX_SOURCE_CONTENT_LENGTH=6000
FRONTEND_ORIGIN=http://localhost:8000
```

Keep the keys in `backend/.env` only. Never paste them into frontend code or commit `.env` to GitHub. The app can start without keys, and the sample preview remains available; live investigations will show a configuration error until both keys are present.

### 4. Run the application

From the `backend` folder:

```powershell
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

Open:

- App: <http://127.0.0.1:8000>
- API health: <http://127.0.0.1:8000/api/health>
- Interactive API docs: <http://127.0.0.1:8000/docs>

Stop the server with `Ctrl+C` in the same terminal.

## Testing

From the `backend` folder:

```powershell
.\.venv\Scripts\python.exe -m pytest -q
```

The automated tests cover health/config status, request validation, URL deduplication, Tavily request construction, evidence quote/source-ID validation, saved investigation CRUD, Markdown export, and the missing-key failure path. They do not call credentialed services. See [`docs/TEST_RESULTS.md`](docs/TEST_RESULTS.md) for the exact local checks.

### Manual live end-to-end check

1. Add valid Tavily and Gemini keys to `backend/.env`.
2. Restart the backend.
3. Confirm `/api/health` returns `research_ready: true`.
4. Submit a question in the UI.
5. Confirm the progress stage labels change as the backend performs search and analysis.
6. Inspect at least one finding and verify its passage against the original source page.
7. Save the investigation and confirm it appears in My research.
8. Export the Markdown brief.
9. Ask a follow-up and confirm it refers only to the existing investigation sources.

A successful local test without credentials does **not** verify Tavily or Gemini connectivity.

## Publish to GitHub

Create an empty public or private repository named `ai-s-view` under the team's chosen GitHub account. From the project root, run:

```powershell
git init
git add .
git commit -m "Build A.I.'s View research prototype"
git branch -M main
git remote add origin https://github.com/pippoz17/ai-s-view.git
git push -u origin main
```

If the repository uses another owner or name, replace the remote URL. Review `git status` before committing and confirm that no `.env`, API key, SQLite database, `.venv`, or generated cache is staged. Each teammate should make their own genuine contributions under their own GitHub identity; do not invent commit history.

## Current implementation status

See [`docs/FEATURES.md`](docs/FEATURES.md) for the implemented/tested/live-verified/planned split. Live API calls were not verified in this build environment because no user API keys were supplied and external network access was unavailable here.

## Known limitations

- The current UI is vanilla JavaScript, not the originally suggested React/TypeScript/Vite implementation.
- Tavily and Gemini credentials are required for the genuine live research path.
- Source content depends on what Tavily can retrieve. Some results may provide search snippets instead of full page text.
- Exact quote validation is intentionally conservative; a useful paraphrase from the model will not be shown as a quotation unless it matches retrieved content verbatim.
- Evidence labels are AI-assisted interpretations, not authoritative truth or calibrated confidence scores.
- The prototype is single-user and local; there is no authentication, collaboration, hosted database, or production deployment configuration.
- Follow-up answers are constrained to the sources saved with the investigation, but remain AI-generated and should be reviewed.

## Future roadmap

1. Move the browser UI to React + TypeScript + Vite and add component-level tests.
2. Add a reviewer workflow for inspecting and correcting claim-to-source relationships.
3. Add PDF/document RAG after the web-research prototype has been validated.
4. Add optional team collaboration and account support.
5. Add deployment hardening, observability, and controlled rate limits.

## Team

**Ping Prompterz** — SRM, Chennai

- Afeef Adil Aleem — Team lead
- Nithin
- Jyothsana
- Elakiya

GitHub account: [`pippoz17`](https://github.com/pippoz17)

## Development tools and acknowledgements

Built with Python, FastAPI, SQLAlchemy, Pydantic, Tavily, Google Gemini, HTML, CSS, JavaScript, and SQLite. AI coding assistance may be used during development; team members should review, understand, test, and take responsibility for the submitted code.

## License

See [`LICENSE`](LICENSE).
