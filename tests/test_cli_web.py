"""The search flow of the CLI and the web app, with fake providers."""

import csv
import importlib
from types import SimpleNamespace

import pytest
from typer.testing import CliRunner

from academic_search import cache, cli, engine, retractions, web
from academic_search.models import Article

_SOURCES = ("openalex", "semanticscholar")


@pytest.fixture
def fake(tmp_path, monkeypatch):
    """Temporary cache, fake providers, no embedding model, no retraction file."""
    monkeypatch.setenv("CACHE_DB", str(tmp_path / "cache.db"))
    importlib.reload(cache)
    calls: list[str] = []
    down: set[str] = set()

    def provider(name):
        async def search(query, limit):
            calls.append(name)
            if name in down:
                raise RuntimeError(f"{name} HTTP 500")
            return [
                Article(title=f"{name} {i}", year=2024, doi=f"10.1/{name}{i}",
                        abstract=None, authors=[], venue=None, source=name, url=None)
                for i in range(3)
            ]

        return search

    monkeypatch.setattr(engine, "PROVIDERS", {n: provider(n) for n in _SOURCES})
    monkeypatch.setattr(cli, "score_articles", lambda arts, q: arts)
    monkeypatch.setattr(web, "score_articles", lambda arts, q: arts)
    monkeypatch.setattr(retractions, "mark_retracted", lambda arts: 0)

    def run_cli(*sources):
        """Run `search main` and return the set of sources in the saved CSV."""
        calls.clear()
        out = tmp_path / "out.csv"
        args = ["main", "q", "--limit", "3", "--output", str(out)]
        for s in sources:
            args += ["--source", s]
        result = CliRunner().invoke(cli.app, args)
        assert result.exit_code == 0, result.output
        with out.open(encoding="utf-8") as f:
            return {row["source"] for row in csv.DictReader(f)}

    def run_web(*sources):
        """Run web._fetch and return (sources in the result, from_cache, failed)."""
        calls.clear()
        # limit=1 asks for 3 candidates, what one fake provider returns.
        articles, from_cache, failed, *_ = web._fetch("q", 1, set(sources or _SOURCES))
        return {a.source for a in articles}, from_cache, failed

    return SimpleNamespace(calls=calls, down=down, cli=run_cli, web=run_web)


# ── AS-01: the chosen sources are part of the cache key ────────────────────


def test_cli_cached_search_respects_the_chosen_sources(fake):
    assert fake.cli("openalex") == {"openalex"}
    assert fake.cli("semanticscholar") == {"semanticscholar"}
    assert fake.calls == ["semanticscholar"]


def test_web_cached_search_respects_the_chosen_sources(fake):
    fake.web("openalex")
    assert fake.web("semanticscholar") == ({"semanticscholar"}, False, [])


def test_each_source_set_keeps_its_own_cache_entry(fake):
    fake.web("openalex")
    fake.web("semanticscholar")
    assert fake.web("openalex") == ({"openalex"}, True, [])
    assert fake.calls == []


def test_cli_without_source_shares_the_cache_with_all_sources_on_the_web(fake):
    fake.cli()
    assert fake.web() == (set(_SOURCES), True, [])


# ── AS-03: a partial result is not reused as the complete one ──────────────


def test_cli_retries_a_source_that_failed(fake):
    fake.down.add("semanticscholar")
    fake.cli()
    fake.down.clear()
    fake.cli()
    assert fake.calls == list(_SOURCES)


def test_web_retries_a_source_that_failed(fake):
    fake.down.add("semanticscholar")
    assert fake.web() == ({"openalex"}, False, ["semanticscholar"])
    fake.down.clear()
    assert fake.web() == (set(_SOURCES), False, [])


def test_partial_result_is_cached_for_the_sources_that_answered(fake):
    fake.down.add("semanticscholar")
    fake.web()
    assert fake.web("openalex") == ({"openalex"}, True, [])


# ── AS-04: hide key of an article without DOI ──────────────────────────────


def test_hide_key_without_doi_is_the_same_in_every_process():
    article = Article(title="A paper without DOI", year=2024, doi=None,
                      abstract=None, authors=[], venue=None, source="openalex",
                      url=None)
    # Pinned value: hidden articles are stored in the database and must still
    # match after a restart.
    assert web._hide_key(article) == "notitle_712b00d0a11f2353"
