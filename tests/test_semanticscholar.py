"""Semantic Scholar provider, with http_get replaced."""

import asyncio

import httpx

from academic_search import engine
from academic_search.providers import semanticscholar


def test_rate_limit_is_a_failed_source_not_an_empty_result(monkeypatch):
    async def http_get(url, params=None, headers=None):
        return httpx.Response(429, request=httpx.Request("GET", url, params=params))

    monkeypatch.setattr(semanticscholar, "http_get", http_get)
    monkeypatch.setattr(engine, "PROVIDERS", {"semanticscholar": semanticscholar.search})

    result = asyncio.run(engine.search_all("q", 5))

    assert result.failed == {"semanticscholar": "Semantic Scholar HTTP 429 (rate limit)"}
    assert result.articles == []
