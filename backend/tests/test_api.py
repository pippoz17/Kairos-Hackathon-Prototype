from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def test_health_endpoint_reports_setup_state():
    response = client.get("/api/health")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert "research_ready" in body
    assert "missing_configuration" in body


def test_research_request_validation_rejects_short_question():
    response = client.post("/api/research", json={"question": "Too short"})
    assert response.status_code == 422


def test_frontend_is_served_by_fastapi():
    response = client.get("/")
    assert response.status_code == 200
    assert "A.I.'s View" in response.text


def test_investigation_save_export_and_delete():
    from uuid import uuid4
    from app.core.database import SessionLocal
    from app.models.entities import Investigation

    item_id = str(uuid4())
    with SessionLocal() as db:
        db.add(Investigation(
            id=item_id,
            question="How can a campus understand its electricity use?",
            title="Campus electricity research",
            executive_summary="This is a test brief with enough detail for the export route.",
            findings=[{"claim": "The test source describes energy monitoring.", "status": "supported", "explanation": "This is test data only.", "supporting_source_ids": ["source_1"], "conflicting_source_ids": [], "evidence_quotes": [{"source_id": "source_1", "relation": "supports", "quote": "Energy monitoring can help identify unusual use."}]}],
            sources=[{"id": "source_1", "title": "Test source", "url": "https://example.com/source", "domain": "example.com", "content": "Energy monitoring can help identify unusual use.", "description": "Test source excerpt", "content_retrieved": True}],
            limitations=["Test record only."],
            follow_up_questions=[],
            followups=[],
            is_saved=False,
        ))
        db.commit()

    save_response = client.post(f"/api/investigations/{item_id}/save")
    assert save_response.status_code == 200
    assert save_response.json()["saved"] is True

    export_response = client.get(f"/api/investigations/{item_id}/export.md")
    assert export_response.status_code == 200
    assert "Campus electricity research" in export_response.text
    assert "https://example.com/source" in export_response.text

    saved_response = client.get("/api/investigations")
    assert any(item["id"] == item_id for item in saved_response.json())

    delete_response = client.delete(f"/api/investigations/{item_id}")
    assert delete_response.status_code == 200
    assert client.get(f"/api/investigations/{item_id}").status_code == 404


def test_background_job_reports_missing_search_configuration(monkeypatch):
    from app.services import orchestrator
    from app.services.search import SearchConfigurationError

    def missing_key(question, on_results=None):
        raise SearchConfigurationError("Tavily is not configured. Add TAVILY_API_KEY to backend/.env.")

    monkeypatch.setattr(orchestrator, "search_web", missing_key)
    created = client.post("/api/research", json={"question": "How can local schools evaluate energy use?"})
    assert created.status_code == 202
    job_id = created.json()["job_id"]
    result = client.get(f"/api/research/{job_id}")
    assert result.status_code == 200
    assert result.json()["status"] == "failed"
    assert "TAVILY_API_KEY" in result.json()["error"]
