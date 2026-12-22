import logging
import os
from typing import Optional

from dotenv import load_dotenv

from academic_search.models import Article
from academic_search.utils import http_get

load_dotenv()
logger = logging.getLogger(__name__)

BASE_URL = "https://api.openalex.org/works"
# OPENALEX_EMAIL (polite pool) and OPENALEX_API_KEY are read at call time, so an
# application that sets them after import (e.g. from its own secrets) is honoured.
# Keyless requests share a small per-IP daily budget; a free key
# (https://openalex.org/settings/api) gets its own. Needed for a public site.

# The key travels in the query string, and httpx logs every request URL at
# INFO. Keep that logger at WARNING so the key never reaches a log.
logging.getLogger("httpx").setLevel(logging.WARNING)

_VENUE_TYPE_MAP = {
    "journal": "journal",
    "conference": "conference",
    "repository": "repository",
    "book series": "book",
}


async def search(query: str, limit: int = 20) -> list[Article]:
    params = {
        "search": query,
        "per-page": limit,
        "select": (
            "title,publication_year,doi,abstract_inverted_index,"
            "authorships,primary_location,cited_by_count,"
            "open_access,concepts,keywords,id"
        ),
    }
    email = os.getenv("OPENALEX_EMAIL", "")
    api_key = os.getenv("OPENALEX_API_KEY", "")
    if email:
        params["mailto"] = email
    if api_key:
        params["api_key"] = api_key

    response = await http_get(BASE_URL, params=params)
    if response.is_error:
        # Not raise_for_status(): its message holds the full URL, key included,
        # and callers show provider errors to users.
        raise RuntimeError(f"OpenAlex HTTP {response.status_code}")
    data = response.json()

    articles = []
    for work in data.get("results", []):
        location = work.get("primary_location") or {}
        oa = work.get("open_access") or {}
        doi_url = work.get("doi")
        articles.append(
            Article(
                title=work.get("title") or "",
                year=work.get("publication_year"),
                doi=doi_url,
                abstract=_reconstruct_abstract(work.get("abstract_inverted_index")),
                authors=_extract_authors(work.get("authorships", [])),
                venue=_extract_venue_name(location),
                source="openalex",
                url=doi_url or work.get("id"),
                citations=work.get("cited_by_count", 0),
                venue_type=_extract_venue_type(location),
                publisher=_extract_publisher(location),
                is_oa=oa.get("is_oa"),
                oa_url=oa.get("oa_url"),
                concepts=_extract_concepts(work.get("concepts", [])),
                keywords=_extract_keywords(work.get("keywords") or []),
                score_parts=None,  # set by ranking
            )
        )

    return articles


def _reconstruct_abstract(inverted: Optional[dict]) -> Optional[str]:
    if not inverted:
        return None
    positions: dict[int, str] = {}
    for word, pos_list in inverted.items():
        for pos in pos_list:
            positions[pos] = word
    return " ".join(positions[i] for i in sorted(positions))


def _extract_authors(authorships: list) -> list[str]:
    # All of them (the API sends at most 100): a reference export needs them.
    return [
        a["author"]["display_name"]
        for a in authorships
        if a.get("author", {}).get("display_name")
    ]


def _extract_venue_name(location: dict) -> Optional[str]:
    source = location.get("source") or {}
    return source.get("display_name")


def _extract_venue_type(location: dict) -> str:
    source = location.get("source") or {}
    raw = (source.get("type") or "").lower()
    return _VENUE_TYPE_MAP.get(raw, "other")


def _extract_publisher(location: dict) -> Optional[str]:
    source = location.get("source") or {}
    return source.get("host_organization_name")


def _extract_concepts(concepts: list) -> Optional[list[str]]:
    names = [c["display_name"] for c in concepts[:5] if c.get("display_name")]
    return names if names else None


def _extract_keywords(keywords: list) -> Optional[list[str]]:
    """OpenAlex keywords, highest score first, lower-cased, without repeats."""
    ranked = sorted(keywords, key=lambda k: k.get("score") or 0, reverse=True)
    names: list[str] = []
    for k in ranked:
        name = (k.get("display_name") or "").strip().lower()
        if name and name not in names:
            names.append(name)
    return names or None
