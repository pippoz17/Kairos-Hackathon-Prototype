"""Tavily search integration and source normalization."""
from datetime import datetime, timezone
from urllib.parse import urlsplit, urlunsplit, parse_qsl, urlencode
import httpx
from app.core.config import settings


class SearchConfigurationError(RuntimeError):
    pass


class SearchProviderError(RuntimeError):
    pass


def canonicalize_url(url: str) -> str:
    """Normalize URLs enough to eliminate tracking and fragment duplicates."""
    try:
        parsed = urlsplit(url.strip())
        host = (parsed.hostname or "").lower().removeprefix("www.")
        if not host:
            return url.strip().lower()
        port = f":{parsed.port}" if parsed.port and parsed.port not in (80, 443) else ""
        path = parsed.path.rstrip("/") or "/"
        query = [(k, v) for k, v in parse_qsl(parsed.query, keep_blank_values=True)
                 if not k.lower().startswith("utm_") and k.lower() not in {"ref", "fbclid", "gclid"}]
        return urlunsplit((parsed.scheme.lower() or "https", host + port, path, urlencode(sorted(query)), ""))
    except Exception:
        return url.strip().lower()


def search_web(question: str, on_results=None) -> list[dict]:
    if not settings.tavily_api_key:
        raise SearchConfigurationError(
            "Tavily is not configured. Add TAVILY_API_KEY to backend/.env and restart the server."
        )

    payload = {
        "query": question,
        "search_depth": "advanced",
        "topic": "general",
        "max_results": max(1, min(settings.max_search_results, 10)),
        "include_answer": False,
        "include_raw_content": True,
        "include_images": False,
    }
    try:
        with httpx.Client(
            timeout=httpx.Timeout(35.0, connect=10.0),
            headers={"Authorization": f"Bearer {settings.tavily_api_key}"},
        ) as client:
            response = client.post("https://api.tavily.com/search", json=payload)
            response.raise_for_status()
            body = response.json()
            if on_results:
                on_results()
    except httpx.TimeoutException as exc:
        raise SearchProviderError("Tavily search timed out. Please try again.") from exc
    except httpx.HTTPStatusError as exc:
        status = exc.response.status_code
        if status == 429:
            message = "Tavily rate limit reached. Please wait a moment and try again."
        elif status in (401, 403):
            message = "Tavily rejected the API key. Check TAVILY_API_KEY in backend/.env."
        else:
            message = f"Tavily returned an HTTP {status} error. Please try again later."
        raise SearchProviderError(message) from exc
    except (httpx.HTTPError, ValueError) as exc:
        raise SearchProviderError("Could not connect to Tavily. Check your network and try again.") from exc

    retrieved_at = datetime.now(timezone.utc).isoformat()
    seen: set[str] = set()
    sources: list[dict] = []
    for result in body.get("results", []):
        url = str(result.get("url") or "").strip()
        title = str(result.get("title") or "Untitled source").strip()
        if not url.startswith(("http://", "https://")):
            continue
        key = canonicalize_url(url)
        if key in seen:
            continue
        seen.add(key)
        raw_content = str(result.get("raw_content") or "").strip()
        description = str(result.get("content") or "").strip()
        content = (raw_content or description)[:settings.max_source_content_length]
        try:
            domain = urlsplit(url).hostname or ""
        except Exception:
            domain = ""
        sources.append({
            "id": f"source_{len(sources) + 1}",
            "title": title[:240],
            "url": url,
            "domain": domain.removeprefix("www."),
            "description": description[:1000],
            "content": content,
            "content_retrieved": bool(raw_content),
            "published_date": result.get("published_date"),
            "retrieved_at": retrieved_at,
        })
        if len(sources) >= settings.max_search_results:
            break
    return sources
