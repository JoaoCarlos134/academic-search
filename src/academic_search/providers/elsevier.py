import logging
import os
from datetime import date
from typing import Optional

from dotenv import load_dotenv

from academic_search.models import Article
from academic_search.utils import http_get

logger = logging.getLogger(__name__)

BASE_URL = "https://api.elsevier.com/content/search/scopus"

# Mapeamento de prism:aggregationType (tipo de venue) → venue_type interno
_AGGREGATION_TYPE_MAP = {
    "journal": "journal",
    "trade journal": "journal",
    "conference proceedings": "conference",
    "conference proceeding": "conference",
    "book series": "book",
    "book": "book",
}


async def search(query: str, limit: int = 20) -> list[Article]:
    load_dotenv()
    api_key = os.getenv("ELSEVIER_API_KEY", "")
    inst_token = os.getenv("ELSEVIER_INST_TOKEN", "")
    if not api_key:
        logger.debug("ELSEVIER_API_KEY not set; skipping Elsevier provider.")
        return []

    headers = {
        "X-ELS-APIKey": api_key,
        "X-ELS-Insttoken": inst_token,
        "Accept": "application/json",
    }
    params = {
        "query": query,
        # view=COMPLETE is required for dc:description but caps results at 25.
        "count": min(limit, 25),
        "view": "COMPLETE",
    }

    response = await http_get(BASE_URL, params=params, headers=headers)
    response.raise_for_status()
    data = response.json()

    articles = []
    for entry in data.get("search-results", {}).get("entry", []):
        citations = int(entry.get("citedby-count") or 0)
        doi = entry.get("prism:doi")
        articles.append(
            Article(
                title=entry.get("dc:title") or "",
                year=_extract_year(entry.get("prism:coverDate")),
                doi=doi,
                abstract=entry.get("dc:description"),
                authors=_extract_authors(entry.get("author", [])),
                venue=entry.get("prism:publicationName"),
                source="elsevier",
                url=_extract_article_url(entry, doi),
                citations=citations,
                venue_type=_extract_venue_type(entry.get("prism:aggregationType")),
                publisher=None,
                is_oa=_extract_oa(entry.get("openaccess")),
                oa_url=None,
                concepts=None,
                keywords=None,  # OpenAlex only (see Article.keywords)
                score_parts=None,  # set by ranking
            )
        )

    return articles


def _extract_article_url(entry: dict, doi: Optional[str]) -> Optional[str]:
    """Prefer scopus '@ref=scopus' link, then DOI, then None."""
    for link in entry.get("link", []) or []:
        if link.get("@ref") == "scopus":
            href = link.get("@href")
            if href:
                return href
    if doi:
        return f"https://doi.org/{doi}"
    return None


def _extract_year(cover_date: Optional[str]) -> Optional[int]:
    if not cover_date:
        return None
    try:
        year = int(cover_date[:4])
    except (ValueError, IndexError):
        return None
    current_year = date.today().year
    return year if 1000 <= year <= current_year + 2 else None


def _extract_authors(authors: list) -> list[str]:
    return [a["authname"] for a in authors if a.get("authname")]


def _extract_venue_type(aggregation_type: Optional[str]) -> str:
    if not aggregation_type:
        return "other"
    return _AGGREGATION_TYPE_MAP.get(aggregation_type.lower(), "other")


def _extract_oa(raw: Optional[str | int]) -> Optional[bool]:
    if raw is None:
        return None
    return str(raw) == "1"
