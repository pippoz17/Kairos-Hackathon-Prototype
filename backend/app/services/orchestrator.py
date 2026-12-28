"""Orchestrates search, source analysis, validation, and persistence."""
from datetime import datetime, timezone
from uuid import uuid4
import json
import logging
from app.core.database import SessionLocal
from app.models.entities import Investigation, ResearchJob
from app.services.search import search_web
from app.services.analysis import analyse_research, validate_evidence

logger = logging.getLogger("ai_view.research")

STAGES = {
    "understanding": "Understanding your question",
    "searching": "Searching for sources",
    "gathering": "Gathering source information",
    "analysing": "Analysing findings",
    "checking": "Checking evidence associations",
    "preparing": "Preparing your research brief",
}


def update_job(job_id: str, *, stage: str | None = None, status: str | None = None,
               message: str | None = None, error: str | None = None,
               investigation_id: str | None = None):
    with SessionLocal() as db:
        job = db.get(ResearchJob, job_id)
        if not job:
            return
        if stage is not None:
            job.stage = stage
        if status is not None:
            job.status = status
        if message is not None:
            job.message = message
        if error is not None:
            job.error = error
        if investigation_id is not None:
            job.investigation_id = investigation_id
        job.updated_at = datetime.now(timezone.utc)
        db.commit()
    logger.info(json.dumps({
        "event": "research_job_updated",
        "job_id": job_id,
        "stage": stage,
        "status": status,
        "message": message,
    }))


def run_research_job(job_id: str, question: str):
    try:
        update_job(job_id, stage="searching", message=STAGES["searching"])
        sources = search_web(
            question,
            on_results=lambda: update_job(job_id, stage="gathering", message=STAGES["gathering"]),
        )
        if not sources:
            raise RuntimeError("The search provider returned no usable sources. Try a more specific question.")

        update_job(job_id, stage="analysing", message=STAGES["analysing"])
        analysis = analyse_research(question, sources)

        update_job(job_id, stage="checking", message=STAGES["checking"])
        findings = validate_evidence(analysis, sources)
        if not findings:
            raise RuntimeError("The analysis did not return any findings. Please try again.")
        valid_quotes = sum(len(item["evidence_quotes"]) for item in findings)
        limitations = list(analysis.limitations)
        if any(not s["content_retrieved"] for s in sources):
            limitations.append("Some sources provided search-result excerpts rather than retrievable page content; those excerpts provide limited context.")
        if valid_quotes == 0:
            limitations.append("The model did not provide any verbatim source passages that passed quote validation. Findings are therefore marked insufficient where appropriate.")
        limitations = list(dict.fromkeys(limitations))[:8]

        update_job(job_id, stage="preparing", message=STAGES["preparing"])
        investigation_id = str(uuid4())
        with SessionLocal() as db:
            record = Investigation(
                id=investigation_id,
                question=question,
                title=analysis.title,
                executive_summary=analysis.executive_summary,
                findings=findings,
                sources=sources,
                limitations=limitations,
                follow_up_questions=analysis.follow_up_questions,
                followups=[],
                is_saved=False,
            )
            db.add(record)
            db.commit()
        update_job(job_id, status="completed", investigation_id=investigation_id,
                   message="Your research brief is ready.")
    except Exception as exc:
        # Surface actionable setup/provider messages but avoid leaking secrets or traces.
        message = str(exc).strip() or "The investigation failed. Please try again."
        logger.error(json.dumps({"event": "research_job_failed", "job_id": job_id, "error_type": type(exc).__name__}))
        update_job(job_id, status="failed", error=message, message="We couldn't complete this investigation.")
