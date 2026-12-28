# Local test report

**Date:** 28 December 2026  
**Environment:** Linux build sandbox, Python 3.13, FastAPI, SQLite

## Automated checks

Command executed from `backend/`:

```bash
python -m compileall -q app tests
python -m pytest -q
node --check ../frontend/app.js
```

Result: **11 tests passed**. Coverage includes:

- URL canonicalisation, tracking-parameter removal, and duplicate removal.
- Tavily request construction, Bearer authentication, and source normalisation with a mocked provider response.
- Evidence quote validation against retained source content.
- Rejection of unknown source IDs and non-verbatim quotations.
- Evidence-status correction when one or both sides of an alleged conflict do not have a validated passage.
- API health response and invalid research question rejection.
- Frontend HTML serving.
- Investigation save, list, export, and delete routes.
- Graceful background-job failure when Tavily is not configured.

## Local runtime smoke check

- FastAPI/Uvicorn started successfully.
- `GET /api/health` returned HTTP 200.
- `GET /` returned HTTP 200 and the A.I.'s View HTML.
- `GET /app.js` returned HTTP 200.
- A research job with no API key was accepted and then moved to a failed state with an actionable Tavily configuration message.

## Not live-verified

No real Tavily or Gemini request was made. The build environment had no API credentials, the Google GenAI SDK was not installed in this runtime, and outbound package-registry access was unavailable. The SDK is listed in `backend/requirements.txt`; install the requirements and configure keys before judging a live investigation.

The headless browser used for screenshots was blocked by the build environment's browser policy. No fake screenshots were added. Capture the requested screenshots from your local running app and place them in `screenshots/` before submission.
