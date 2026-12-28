from app.services.search import canonicalize_url


def test_canonicalize_url_removes_tracking_and_fragment():
    first = "https://www.example.com/story/?utm_source=newsletter&id=42#section"
    second = "https://example.com/story?id=42"
    assert canonicalize_url(first) == canonicalize_url(second)


def test_canonicalize_url_keeps_distinct_content_paths():
    assert canonicalize_url("https://example.com/a") != canonicalize_url("https://example.com/b")


def test_tavily_request_uses_bearer_auth_and_deduplicates(monkeypatch):
    from dataclasses import replace
    from app.services import search

    test_settings = replace(
        search.settings,
        tavily_api_key="test-token",
        max_search_results=5,
        max_source_content_length=1000,
    )
    monkeypatch.setattr(search, "settings", test_settings)

    captured = {}

    class FakeResponse:
        def raise_for_status(self):
            return None

        def json(self):
            return {"results": [
                {"title": "One", "url": "https://www.example.com/a?utm_source=x", "content": "Snippet A", "raw_content": "Verbatim page content A"},
                {"title": "Duplicate", "url": "https://example.com/a", "content": "Duplicate", "raw_content": "Duplicate content"},
                {"title": "Two", "url": "https://example.com/b", "content": "Snippet B", "published_date": "2026-12-01"},
            ]}

    class FakeClient:
        def __init__(self, **kwargs):
            captured["headers"] = kwargs.get("headers")

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def post(self, url, json):
            captured["url"] = url
            captured["payload"] = json
            return FakeResponse()

    monkeypatch.setattr(search.httpx, "Client", FakeClient)
    stages = []
    sources = search.search_web("Example research question", on_results=lambda: stages.append("gathering"))

    assert captured["headers"]["Authorization"] == "Bearer test-token"
    assert "api_key" not in captured["payload"]
    assert captured["url"] == "https://api.tavily.com/search"
    assert len(sources) == 2
    assert sources[0]["content"] == "Verbatim page content A"
    assert sources[0]["content_retrieved"] is True
    assert sources[1]["published_date"] == "2026-12-01"
    assert stages == ["gathering"]
