"""HTTP API for investigations, evidence, exports, and follow-ups."""
from datetime import datetime, timezone
from uuid import uuid4
from importlib.util import find_spec
from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException
from fastapi.responses import PlainTextResponse
from sqlalchemy.orm import Session
from app.core.config import settings
from app.core.database import get_db
from app.models.entities import Investigation, ResearchJob
from app.schemas.research import ResearchRequest, JobRead, FollowUpRequest
from app.services.orchestrator import run_research_job
from app.services.analysis import answer_follow_up

router = APIRouter(prefix="/api")


def _iso(value):
    return value.isoformat() if value else None


def _investigation_dict(item: Investigation) -> dict:
    return {
        "id": item.id,
        "question": item.question,
        "title": item.title,
        "executive_summary": item.executive_summary,
        "findings": item.findings or [],
        "sources": item.sources or [],
        "limitations": item.limitations or [],
        "follow_up_questions": item.follow_up_questions or [],
        "followups": item.followups or [],
        "is_saved": item.is_saved,
        "created_at": _iso(item.created_at),
    }


@router.get("/health")
def health():
    missing = []
    if not settings.tavily_api_key:
        missing.append("TAVILY_API_KEY")
    if not settings.gemini_api_key:
        missing.append("GEMINI_API_KEY")
    try:
        sdk_installed = find_spec("google.genai") is not None
    except (ImportError, ModuleNotFoundError, ValueError):
        sdk_installed = False
    ready = not missing and sdk_installed
    return {
        "status": "ok",
        "app": "A.I.'s View",
        "environment": settings.app_env,
        "research_ready": ready,
        "sdk_installed": sdk_installed,
        "missing_configuration": missing,
        "message": "Live research is ready." if ready else "The app is running. Add the missing backend API keys and install backend requirements to enable live research.",
    }


@router.post("/research", response_model=JobRead, status_code=202)
def start_research(payload: ResearchRequest, background_tasks: BackgroundTasks, db: Session = Depends(get_db)):
    job = ResearchJob(
        id=str(uuid4()),
        question=payload.question,
        status="running",
        stage="understanding",
        message="Understanding your question",
    )
    db.add(job)
    db.commit()
    background_tasks.add_task(run_research_job, job.id, payload.question)
    return JobRead(job_id=job.id, status=job.status, stage=job.stage, message=job.message)


@router.get("/research/{job_id}", response_model=JobRead)
def get_research_job(job_id: str, db: Session = Depends(get_db)):
    job = db.get(ResearchJob, job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Research job not found.")
    return JobRead(
        job_id=job.id,
        status=job.status,
        stage=job.stage,
        message=job.message,
        investigation_id=job.investigation_id,
        error=job.error,
    )


@router.get("/investigations")
def list_investigations(db: Session = Depends(get_db)):
    records = (db.query(Investigation)
               .filter(Investigation.is_saved.is_(True))
               .order_by(Investigation.created_at.desc())
               .limit(50).all())
    return [_investigation_dict(item) for item in records]


@router.get("/investigations/{investigation_id}")
def get_investigation(investigation_id: str, db: Session = Depends(get_db)):
    item = db.get(Investigation, investigation_id)
    if not item:
        raise HTTPException(status_code=404, detail="Investigation not found.")
    return _investigation_dict(item)


@router.post("/investigations/{investigation_id}/save")
def save_investigation(investigation_id: str, db: Session = Depends(get_db)):
    item = db.get(Investigation, investigation_id)
    if not item:
        raise HTTPException(status_code=404, detail="Investigation not found.")
    item.is_saved = True
    db.commit()
    return {"saved": True, "message": "Your investigation is saved."}


@router.delete("/investigations/{investigation_id}")
def delete_investigation(investigation_id: str, db: Session = Depends(get_db)):
    item = db.get(Investigation, investigation_id)
    if not item:
        raise HTTPException(status_code=404, detail="Investigation not found.")
    db.delete(item)
    db.commit()
    return {"deleted": True}


@router.get("/investigations/{investigation_id}/export.md", response_class=PlainTextResponse)
def export_markdown(investigation_id: str, db: Session = Depends(get_db)):
    item = db.get(Investigation, investigation_id)
    if not item:
        raise HTTPException(status_code=404, detail="Investigation not found.")
    lines = [
        f"# {item.title}", "",
        f"**Research question:** {item.question}", "",
        f"**Generated:** {_iso(item.created_at)}", "",
        "## Executive summary", "", item.executive_summary, "", "## Evidence findings", "",
    ]
    labels = {
        "supported": "Supported",
        "partially_supported": "Partially supported",
        "conflicting_evidence": "Conflicting evidence",
        "insufficient_evidence": "Insufficient evidence",
    }
    sources = {s["id"]: s for s in (item.sources or [])}
    for index, finding in enumerate(item.findings or [], 1):
        lines.extend([f"### {index}. {finding['claim']}", "", f"**Evidence status:** {labels.get(finding['status'], finding['status'])}", "", finding["explanation"], ""])
        for quote in finding.get("evidence_quotes", []):
            source = sources.get(quote["source_id"])
            if source:
                lines.extend([f"> {quote['quote']}", f"> — [{source['title']}]({source['url']}) ({quote['relation']})", ""])
    lines.extend(["## Sources", ""])
    for source in item.sources or []:
        retrieval = "Page content retrieved" if source.get("content_retrieved") else "Search excerpt only"
        lines.append(f"- [{source['title']}]({source['url']}) — {source.get('domain', '')}; {retrieval}")
    lines.extend(["", "## Limitations", ""])
    lines.extend([f"- {limitation}" for limitation in (item.limitations or ["No limitations were added to this brief."])])
    lines.extend(["", "---", "Evidence statuses are AI-assisted assessments of the retrieved material, not guarantees of factual truth.", ""])
    filename = f"ai-s-view-{item.id[:8]}.md"
    return PlainTextResponse("\n".join(lines), headers={"Content-Disposition": f'attachment; filename="{filename}"'})


@router.post("/investigations/{investigation_id}/follow-up")
def follow_up(investigation_id: str, payload: FollowUpRequest, db: Session = Depends(get_db)):
    item = db.get(Investigation, investigation_id)
    if not item:
        raise HTTPException(status_code=404, detail="Investigation not found.")
    context = _investigation_dict(item)
    try:
        answer = answer_follow_up(payload.question, context)
    except Exception as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
    history = list(item.followups or [])
    history.append({**answer, "created_at": datetime.now(timezone.utc).isoformat()})
    item.followups = history
    db.commit()
    return answer
