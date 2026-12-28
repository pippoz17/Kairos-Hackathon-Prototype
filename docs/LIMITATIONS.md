# Current limitations

- Live investigations need valid Tavily and Gemini API keys. The app intentionally starts without them so judges can inspect the UI and sample preview.
- External provider calls could not be live-tested in the build environment because no credentials were supplied and outbound network access was unavailable.
- Tavily may return snippets without full page text. The app labels those sources as search-excerpt-only and avoids claiming it read the full page.
- Exact quotation validation is conservative. Model-generated paraphrases are not shown as direct quotations.
- Evidence status is an AI-assisted judgement of retrieved text and can be wrong. It is not a guarantee of truth or a calibrated confidence score.
- The app currently supports one local user and a single SQLite database.
- Follow-ups use only the source material stored for the current investigation and do not trigger a new web search.
- The frontend is currently HTML/CSS/vanilla JavaScript rather than React/TypeScript/Vite. Moving to the originally proposed stack is a future task.
- There is no authentication, multi-user collaboration, PDF RAG, OCR, cloud deployment, or production-grade background job queue.
