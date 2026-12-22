"""OpenAlex keyword parsing: the field SciKeywordMap builds its map from."""

from academic_search.providers.openalex import _extract_keywords


def test_keywords_ordered_by_score_lowercased_and_unique():
    raw = [
        {"display_name": "Small-World Networks", "score": 0.75},
        {"display_name": "Data Envelopment Analysis", "score": 0.98},
        {"display_name": "keyword co-occurrence", "score": 0.91},
        {"display_name": "data envelopment analysis", "score": 0.40},
    ]
    assert _extract_keywords(raw) == [
        "data envelopment analysis",
        "keyword co-occurrence",
        "small-world networks",
    ]


def test_keywords_missing_or_blank_give_none():
    assert _extract_keywords([]) is None
    assert _extract_keywords([{"display_name": "  ", "score": 0.5}]) is None


def test_keywords_without_score_go_last():
    raw = [{"display_name": "b"}, {"display_name": "a", "score": 0.1}]
    assert _extract_keywords(raw) == ["a", "b"]


# ── search(): request and response wiring, with http_get replaced ──────────
import asyncio  # noqa: E402

import httpx  # noqa: E402
import pytest  # noqa: E402

from academic_search.providers import openalex  # noqa: E402

_WORK = {
    "title": "Keyword maps",
    "publication_year": 2024,
    "doi": "https://doi.org/10.1/km",
    "abstract_inverted_index": {"keyword": [0], "maps": [1]},
    "authorships": [{"author": {"display_name": "A. Author"}}],
    "primary_location": {"source": {"display_name": "J", "type": "journal"}},
    "cited_by_count": 4,
    "open_access": {"is_oa": True, "oa_url": None},
    "concepts": [{"display_name": "Computer science"}],
    "keywords": [{"display_name": "Co-occurrence", "score": 0.9}],
}


def _fake_get(status: int, seen: list):
    async def http_get(url, params=None, headers=None):
        seen.append(params)
        req = httpx.Request("GET", url, params=params)
        return httpx.Response(status, json={"results": [_WORK]}, request=req)

    return http_get


def test_search_requests_keywords_and_fills_them(monkeypatch):
    seen: list = []
    monkeypatch.setattr(openalex, "http_get", _fake_get(200, seen))
    monkeypatch.delenv("OPENALEX_API_KEY", raising=False)
    [art] = asyncio.run(openalex.search("q", 5))
    assert "keywords" in seen[0]["select"].split(",")
    assert art.keywords == ["co-occurrence"]
    assert "api_key" not in seen[0]


def test_api_key_read_at_call_time_and_never_in_errors(monkeypatch):
    seen: list = []
    monkeypatch.setattr(openalex, "http_get", _fake_get(429, seen))
    monkeypatch.setenv("OPENALEX_API_KEY", "SECRET123")  # set after import
    with pytest.raises(RuntimeError) as exc:
        asyncio.run(openalex.search("q", 5))
    assert seen[0]["api_key"] == "SECRET123"
    assert "429" in str(exc.value)
    assert "SECRET123" not in str(exc.value)


def test_every_author_is_kept(monkeypatch):
    """A reference list needs all the names, not the first five."""
    names = [f"A. Author {i}" for i in range(8)]
    monkeypatch.setitem(_WORK, "authorships", [{"author": {"display_name": n}} for n in names])
    monkeypatch.setattr(openalex, "http_get", _fake_get(200, []))
    [art] = asyncio.run(openalex.search("q", 5))
    assert art.authors == names
