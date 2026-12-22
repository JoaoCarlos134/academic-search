# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

> **Read `ROADMAP.md` (repo root) before starting any task.** It is the canonical, always-current roadmap and changelog: the board at the top is the only list of what is open; completed work (with dates) and discarded ideas follow it. After finishing a unit of work, update `ROADMAP.md` in the same style. Do not keep a second copy of the roadmap in this file.

## Commands

```bash
# Install dependencies (creates/syncs .venv from uv.lock)
uv sync

# Run the CLI — the `main` subcommand is required (the Typer app also exposes
# `clear-cache` and `refresh-retractions`).
uv run search main "machine learning"
uv run search main "neural networks" --limit 20
uv run search main "deep learning" --source openalex --source semanticscholar

# Web interface
uv run streamlit run src/academic_search/web.py

# Lint / format (CI runs `ruff check src/ tests/` and pytest on every push)
ruff check src/ tests/
ruff check --fix src/ tests/
ruff format src/

# Run the test suite
uv run pytest

# Smoke-test after changes
uv run search main "machine learning" --limit 5
```

Python version is managed via `.python-version` (currently 3.14). Tests live in `tests/` (pytest) — run them with `uv run pytest`. `tests/test_cli_web.py` covers the search flow of the CLI and the web app with fake providers; the Streamlit rendering has no tests and is verified by running the app. `tests/conftest.py` points `CACHE_DB` at a temporary file, so tests never open the real cache.

## Architecture

Academic paper search engine with CLI and web (Streamlit) interfaces.

**Data flow:** `cli.py` / `web.py` / library users → `engine.py` → `providers/*.py` (async fetch in parallel) → `ranking.py` (score) → display / export

**Entry points:**
- CLI: `search` command (defined in `pyproject.toml` → `academic_search.cli:app`)
- Web: `uv run streamlit run src/academic_search/web.py` or `uv run academic-web`

### Core model (`src/academic_search/models.py`)

`Article` is the single shared dataclass all providers must produce. Deduplication uses DOI when available, falling back to title.

Fields: `title`, `year`, `doi`, `abstract`, `authors`, `venue`, `source`, `url`, `citations`, `score`, `venue_type`, `publisher`, `is_oa`, `oa_url`, `concepts`, `keywords` (OpenAlex only, used by SciKeywordMap), `retracted`, `score_parts` (set by ranking: what each of the four
components added; they sum to `score`). `authors` keeps the full list; only the screen shortens it.

### Releasing to SciKeywordMap

SciKeywordMap installs a pinned commit with pip, and pip does not reinstall a git URL whose package version did not
change. **Every change it must receive bumps `version` in `pyproject.toml` (and the matching entry in `uv.lock`).**

### Exports (`src/academic_search/export.py`)

`to_bibtex`, `to_ris`, `to_csv`, `to_tsv`, `to_xlsx` and `article_link`, with no UI dependency: the CLI, the web app
and SciKeywordMap use the same functions. Text from a provider is untrusted: BibTeX escapes it and spreadsheets get a
leading quote on anything that starts like a formula.

### Providers (`src/academic_search/providers/`)

Each provider is `async def search(query: str, limit: int) -> list[Article]`. All four run in parallel via `asyncio.gather` in `engine.search_all()`, the single orchestrator. `engine.search()` adds ranking and retraction flags and is the public API that SciKeywordMap installs and calls; keep its signature stable. Its result also carries `failed`, `total_raw` and `counts` (records per provider, before
dedup).

| Provider | Status | Key required |
|----------|--------|--------------|
| `openalex.py` | Functional — all `Article` fields populated | None (polite pool via `OPENALEX_EMAIL`) |
| `elsevier.py` | Functional — Scopus Search API (`view=COMPLETE` caps count at 25) | `ELSEVIER_API_KEY`, `ELSEVIER_INST_TOKEN` |
| `ieee.py` | Written, never run against the real API (no key) | `IEEE_API_KEY` |
| `semanticscholar.py` | Functional — Graph API; `publisher`/`concepts` left `None`; 0.2s pre-request sleep + HTTP 429 (rate limit) is reported as a failed source | Optional `SEMANTIC_SCHOLAR_API_KEY` (anonymous tier otherwise) |

**OpenAlex note:** set `OPENALEX_EMAIL` in `.env` to a real address to join the polite pool (better rate limits).

**Elsevier note:** year filter uses `date.today().year + 2` to allow in-press articles.

When adding a new provider: add it to `PROVIDERS` in `engine.py` (order = dedup priority), and register its `source` string in `ranking.py`'s `SOURCE_WEIGHTS`.

**Limit semantics:** the `limit` (CLI `--limit` / web slider) caps the *final* ranked list — it is not a per-provider fetch size. Both orchestrators fetch `min(limit * 3, 100)` candidates per provider for ranking headroom. Keep this pipeline order: fetch → merge + dedup → rank → apply filters → truncate to `limit`.

### Ranking (`src/academic_search/ranking.py`)

Scores each `Article` as a weighted sum of four components:

| Component | Weight | Method |
|-----------|--------|--------|
| similarity | 50% | Embedding-based (sentence-transformers `all-MiniLM-L6-v2`) with keyword overlap fallback if model unavailable |
| recency | 20% | Exponential decay: `exp(-age / 5)` |
| source | 15% | Lookup in `SOURCE_WEIGHTS` dict |
| citations | 15% | `log1p`-normalized citation count |

Model is lazy-loaded on first use; if `sentence-transformers` is not installed or fails, falls back silently to keyword overlap.

### Cache (`src/academic_search/cache.py`)

SQLite via SQLAlchemy. TTL 24h, keyed by `query` string plus the set of sources (column `sources`, sorted names). Rows from before that column have `NULL` there and are never served to the CLI or web app: which sources produced them is unknown. After a partial failure the CLI and web app store the result under the sources that answered only, so the next full search retries the failed one; the cost is that the full search is not served from cache while a source keeps failing (AS-16). Stores all `Article` fields including the extended ones. Has a `_migrate()` function that adds missing columns to existing databases (backward-compatible schema evolution).

### Web interface (`src/academic_search/web.py`), legacy

Legacy since 2026-12-22: fix bugs here, but new search features go to SciKeywordMap. It stays (not deleted) because it
is the only screen with Scopus and IEEE, which SciKeywordMap leaves out on purpose (institutional keys).

Streamlit single-page app (tabs: **Search**, **Export**, **Hidden**). All UI strings are English. Key design constraints:
- All search results are persisted in `st.session_state.results` — never re-fetch on widget events.
- Selected articles are persisted in `st.session_state.selected` (dict keyed by DOI or position index).
- Checkboxes use `sel_<key>` prefix in `st.session_state` so they can be cleared atomically.
- A new search clears all prior selection and checkbox state.
- `query_input` is widget-bound: never assign to it after the `st.text_input` is created. The recent-search buttons mutate it via an `on_click` callback (`_set_query_from_recent`), which runs before widgets instantiate.
- Provider failures are surfaced regardless of result count, so a full outage never looks like "no results for your filters".

Current features: search form with filters (year range, source, venue type, Open Access), recent-search shortcuts, optional topic clustering, ranked result cards with `st.expander("Details")`, per-card checkbox selection and hide, retraction flagging, CSV export of the shown results, an **Export** tab (TSV / xlsx / BibTeX / RIS), and a **Hidden** tab to restore hidden articles. The slider caps the displayed list.

### Environment

API keys are loaded from `.env` via `python-dotenv`. Required keys:
- `ELSEVIER_API_KEY`
- `ELSEVIER_INST_TOKEN`
- `IEEE_API_KEY`

Optional:
- `SEMANTIC_SCHOLAR_API_KEY` — higher rate limits for Semantic Scholar; if omitted, the anonymous tier is used
- `OPENALEX_EMAIL` — joins the OpenAlex polite pool (better rate limits)
- `OPENALEX_API_KEY` — optional free key; without it requests share a small per-IP daily budget
- `HTTPX_VERIFY_SSL=false` — disable SSL verification for corporate proxies with self-signed certs
- `CACHE_DB` — path for the SQLite cache file (default: `academic_cache.db` in the data folder)
- `ACADEMIC_SEARCH_HOME` — data folder for the cache and Retraction Watch CSV. Default: the repo root in a checkout, `~/.academic-search` when installed as a library (`paths.py`); site-packages may be read-only and dies with the venv

All outbound HTTP goes through `src/academic_search/utils.py`: `http_get()` (async, used by every
provider) and `http_get_sync()` (blocking, used by the Retraction Watch download).
Both honour `HTTPX_VERIFY_SSL` and retry once with verification off on
`CERTIFICATE_VERIFY_FAILED`. Never call `httpx` directly from a new module.

## Conventions

- No emojis in f-strings or print statements (Windows encoding issues)
- Use `uv add <package>` for new dependencies, never `pip install`
- Commits follow Conventional Commits: `feat:`, `fix:`, `chore:`, `refactor:`
- All providers must implement: `async def search(query: str, limit: int) -> list[Article]`
- All `Article` fields must be populated by every provider — use `None` for unavailable fields, never omit
- When adding a field to `Article`, update all providers and the cache schema simultaneously
- In `web.py`, always persist results to `st.session_state` before any widget interaction
- Run `uv run search main "machine learning" --limit 5` to smoke-test after changes

## Roadmap

**Status (2026-12-22): in maintenance; it is also the search engine of SciKeywordMap, which installs it as a library.** OpenAlex, Elsevier/Scopus (the author has a working institutional key) and Semantic Scholar are in use. There is no IEEE key: treat the IEEE provider as untested against the live API and don't propose work that depends on it.

The roadmap and changelog live in **`ROADMAP.md`** (repo root) — read it first and keep it current after each unit of work. Don't maintain a second copy here. Note one discarded idea worth not re-proposing: PT-BR abstract summarization via LLM was evaluated and dropped (hallucination risk once Elsevier abstracts were fixed) — see the DESCARTADAS section there.
