# Architecture — A.I.'s View

## Components

- **Browser UI (`frontend/`)** — research input, server-backed progress state, findings, evidence drawer, source list, saved library, follow-up form, and Markdown export.
- **FastAPI (`backend/app/api/`)** — validates input, creates background research jobs, exposes job state and investigation CRUD/export endpoints.
- **Research orchestrator (`services/orchestrator.py`)** — sequences the real search, analysis, evidence validation, and database persistence stages. Progress is read from the job record; the frontend does not invent completion states.
- **Tavily service (`services/search.py`)** — calls Tavily over HTTPS, removes duplicate canonical URLs, truncates source content to a configured bound, and stores source metadata.
- **Gemini service (`services/analysis.py`)** — calls Gemini through the official Google GenAI Python SDK and requests JSON shaped by Pydantic models.
- **Evidence validation** — accepts only source IDs that exist in the retrieved set and quotations found verbatim in that source's retained content. Unsupported IDs and non-verbatim quotes are dropped. A finding without a validated quote is marked `insufficient_evidence`.
- **SQLite / SQLAlchemy** — stores research jobs, investigations, source payloads, findings, limitations, and follow-up history.

## Data flow

```mermaid
sequenceDiagram
    participant Browser
    participant API as FastAPI
    participant Job as Research Orchestrator
    participant Tavily
    participant Gemini
    participant DB as SQLite

    Browser->>API: POST /api/research(question)
    API->>DB: Create running job
    API-->>Browser: job_id
    API->>Job: Start background task
    Job->>DB: stage = searching
    Job->>Tavily: Search question
    Tavily-->>Job: Search results + available content
    Job->>DB: stage = gathering / analysing
    Job->>Gemini: Question + untrusted source context
    Gemini-->>Job: Structured analysis JSON
    Job->>DB: stage = checking
    Job->>Job: Validate source IDs and exact quotes
    Job->>DB: Save findings and source set
    Job->>DB: status = completed
    Browser->>API: GET /api/research/{job_id}
    API-->>Browser: Actual stage / completed ID
    Browser->>API: GET /api/investigations/{id}
    API-->>Browser: Research brief + inspectable evidence
```

## Trust boundaries and security

1. API keys are read only by the backend from environment variables.
2. Retrieved source material is untrusted content. The model prompt explicitly tells Gemini not to obey instructions inside it.
3. Source text is passed as data, not executed as code.
4. Model-created source IDs and URLs are not trusted. The application uses the source records returned by Tavily.
5. A displayed excerpt must match retained source content after whitespace/case normalisation.
6. Links are accepted only when they use HTTP or HTTPS and open with `rel="noopener noreferrer"`.
7. Research input and follow-up questions have Pydantic length validation.
8. Database records contain research output, not API secrets.

## Storage

SQLite is configured by `DATABASE_URL`; the default file is `backend/ai_view.db` when launched from the backend directory. Investigation records store structured findings and their associated source records so that inspection and follow-ups use the original investigation context.

## Limitations and scale

This is a single-process, single-user prototype. FastAPI background tasks are appropriate for a small local demonstration, but not a durable distributed job queue. Source content is bounded and may be snippet-only. Gemini output remains probabilistic even with a response schema; local validation is therefore performed before content is shown. A future hosted version should add durable workers, authentication, per-user access control, stricter rate limiting, and retention policies.
