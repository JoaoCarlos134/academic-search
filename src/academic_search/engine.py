"""Public search API: the one entry point for the CLI, the Streamlit app and
other projects that install academic-search as a library (SciKeywordMap).

    from academic_search.engine import search
    result = search("photovoltaic soiling", limit=50, sources=["openalex"])
    result.articles   # deduplicated, ranked, retractions flagged
    result.failed     # {provider: short error} for providers that failed
"""

import asyncio
import logging
from dataclasses import dataclass, field
from typing import Iterable

from academic_search import retractions
from academic_search.models import Article
from academic_search.providers.elsevier import search as elsevier_search
from academic_search.providers.ieee import search as ieee_search
from academic_search.providers.openalex import search as openalex_search
from academic_search.providers.semanticscholar import search as semanticscholar_search
from academic_search.ranking import score_articles
from academic_search.utils import dedup_articles

logger = logging.getLogger(__name__)

# Order matters: dedup keeps the first copy, so the richest source goes first.
PROVIDERS = {
    "openalex": openalex_search,
    "elsevier": elsevier_search,
    "ieee": ieee_search,
    "semanticscholar": semanticscholar_search,
}


@dataclass
class SearchResult:
    articles: list[Article]
    failed: dict[str, str] = field(default_factory=dict)
    total_raw: int = 0  # before deduplication
    counts: dict[str, int] = field(default_factory=dict)  # records per provider


async def search_all(
    query: str, limit: int, sources: Iterable[str] | None = None
) -> SearchResult:
    """Query the chosen providers concurrently and deduplicate. No ranking.

    A provider that fails is reported in `failed` and the others still count.
    """
    wanted = set(sources) if sources is not None else None
    names = [n for n in PROVIDERS if wanted is None or n in wanted]
    raw = await asyncio.gather(
        *(PROVIDERS[n](query, limit) for n in names), return_exceptions=True
    )
    articles: list[Article] = []
    failed: dict[str, str] = {}
    counts: dict[str, int] = {}
    for name, result in zip(names, raw):
        if isinstance(result, BaseException):
            failed[name] = str(result)
            logger.warning("[%s] provider failed: %s", name, result)
            continue
        counts[name] = len(result)
        articles.extend(result)
    return SearchResult(dedup_articles(articles), failed, len(articles), counts)


def search(
    query: str,
    limit: int = 25,
    sources: Iterable[str] | None = ("openalex", "semanticscholar"),
    rank: bool = True,
) -> SearchResult:
    """Search, deduplicate, rank and flag retracted papers (if the Retraction
    Watch dataset has been downloaded). Synchronous; call from a worker thread
    in async servers."""
    result = asyncio.run(search_all(query, limit, sources))
    if rank:
        result.articles = score_articles(result.articles, query)
    retractions.mark_retracted(result.articles)
    return result
