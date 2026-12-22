"""engine: the public entry point used by the CLI, the web app and SciKeywordMap."""

import asyncio

from academic_search import engine
from academic_search.models import Article


def _art(title, doi, source):
    return Article(title=title, year=2024, doi=doi, abstract=None, authors=[],
                   venue=None, source=source, url=None)


def _providers(monkeypatch, calls):
    async def oa(q, n):
        calls.append(("openalex", q, n))
        return [_art("A", "10.1/a", "openalex"), _art("B", "10.1/b", "openalex")]

    async def s2(q, n):
        calls.append(("semanticscholar", q, n))
        return [_art("A again", "https://doi.org/10.1/A", "semanticscholar")]

    async def broken(q, n):
        raise RuntimeError("OpenAlex HTTP 429")

    monkeypatch.setattr(engine, "PROVIDERS", {"openalex": oa, "semanticscholar": s2,
                                              "elsevier": broken})


def test_only_chosen_sources_are_queried_and_duplicates_removed(monkeypatch):
    calls = []
    _providers(monkeypatch, calls)
    r = asyncio.run(engine.search_all("q", 7, ["openalex", "semanticscholar"]))
    assert {c[0] for c in calls} == {"openalex", "semanticscholar"}
    assert [a.title for a in r.articles] == ["A", "B"]  # first copy wins
    assert r.total_raw == 3 and r.failed == {}
    assert r.counts == {"openalex": 2, "semanticscholar": 1}


def test_failed_provider_is_reported_not_fatal(monkeypatch):
    _providers(monkeypatch, [])
    r = asyncio.run(engine.search_all("q", 5, ["openalex", "elsevier"]))
    assert r.failed == {"elsevier": "OpenAlex HTTP 429"}
    assert len(r.articles) == 2


def test_search_ranks(monkeypatch):
    _providers(monkeypatch, [])
    monkeypatch.setattr(engine, "score_articles",
                        lambda arts, q: sorted(arts, key=lambda a: a.title, reverse=True))
    monkeypatch.setattr(engine.retractions, "mark_retracted", lambda arts: 0)
    r = engine.search("q", 5, ["openalex"])
    assert [a.title for a in r.articles] == ["B", "A"]
