"""IEEE provider, with http_get replaced: it has never run against the real API."""

import asyncio
import importlib
import logging

import httpx

from academic_search import engine
from academic_search.providers import ieee


def test_api_key_never_in_errors_or_logs(monkeypatch, caplog):
    seen: list = []

    async def http_get(url, params=None, headers=None):
        seen.append(params)
        request = httpx.Request("GET", url, params=params)
        return httpx.Response(403, request=request)

    monkeypatch.setattr(ieee, "http_get", http_get)
    monkeypatch.setattr(ieee, "_API_KEY", "SECRET123")
    monkeypatch.setattr(engine, "PROVIDERS", {"ieee": ieee.search})

    result = asyncio.run(engine.search_all("q", 5))

    assert seen[0]["apikey"] == "SECRET123"
    assert result.failed == {"ieee": "IEEE HTTP 403"}
    assert "SECRET123" not in caplog.text


def test_importing_the_provider_silences_httpx_url_logging():
    """httpx logs full URLs at INFO, and the IEEE key travels in the URL."""
    httpx_logger = logging.getLogger("httpx")
    httpx_logger.setLevel(logging.NOTSET)
    importlib.reload(ieee)
    assert httpx_logger.level == logging.WARNING
