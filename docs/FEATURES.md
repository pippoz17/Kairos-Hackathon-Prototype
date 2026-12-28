# Feature status

| Capability | Implementation status | Verification status |
|---|---|---|
| Research home and responsive dark UI | Implemented | Browser assets and API static serving checked locally |
| Clearly labelled sample investigation | Implemented | UI data is separate from the live API path |
| Tavily web search | Implemented | Not live-verified here; requires a valid Tavily key and network |
| Source metadata and duplicate URL removal | Implemented | Unit-tested URL normalisation/deduplication |
| Gemini structured analysis | Implemented | Not live-verified here; requires a valid Gemini key and installed SDK |
| Source ID and exact quotation checks | Implemented | Unit-tested with valid/invalid evidence cases |
| Server-backed research progress stages | Implemented | API job lifecycle is implemented; live stage timings depend on providers |
| Evidence Lens and source drawer | Implemented | Uses backend-validated quote/source associations |
| Follow-up questions using existing sources | Implemented | Not live-verified here; requires Gemini credentials |
| SQLite storage | Implemented | Local create/read/save/delete flows tested through API |
| Markdown export | Implemented | Route tested locally |
| Automated tests | Implemented | Run `python -m pytest -q` in `backend/` |
| React + TypeScript + Vite frontend | Planned | Current frontend is dependency-free HTML/CSS/JS due npm registry access failure in build environment |
| PDF document RAG, auth, collaboration, hosted deployment | Planned | Not part of this MVP |

## Definitions

- **Implemented** means the code path exists.
- **Tested** means a local automated test or manual local check was performed.
- **Live-verified** means a successful call to the real external provider was made with working credentials. No Tavily or Gemini live verification is claimed for this build.
- **Planned** means it is not implemented in this version.
