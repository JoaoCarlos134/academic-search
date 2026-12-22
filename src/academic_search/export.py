"""Turn a list of Articles into reference files: BibTeX, RIS, CSV, TSV and xlsx.

No Streamlit here, so that the web screen and other projects that install
academic-search (SciKeywordMap) write the same files. Titles, abstracts and
names come from public databases: they are cleaned and escaped before use.
"""

import csv
import html
import io
import re
import unicodedata

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill

from academic_search.models import Article
from academic_search.utils import _normalize_doi

CSV_FIELDS = [
    "title", "year", "doi", "venue", "authors", "citations", "score", "source",
    "url", "venue_type", "open_access", "retracted",
]
REFERENCE_HEADERS = ["Journal", "Author", "Year", "Content", "Title", "Link"]

# Control characters: xlsx refuses them and they break line-based formats.
_CONTROL = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")
# Only the markup the databases really send, with nothing but name="value"
# attributes: "T<Tc and H>Hc" is a comparison, not a tag.
_TAG = re.compile(
    r"</?(?:(?:jats|mml|xhtml):[\w-]+|i|b|u|em|strong|sub|sup|scp|sc|p|br|div|span"
    r"|italic|bold|math|a|ul|ol|li|h[1-6]|title|sec)"
    r"""(?:\s+[\w:-]+\s*=\s*(?:"[^"]*"|'[^']*'))*\s*/?>""",
    re.IGNORECASE,
)


def _utf8(text: str) -> str:
    """Drop lone surrogates: no file format can write them."""
    return text.encode("utf-8", "ignore").decode("utf-8")


def clean_text(value: object) -> str:
    """One line of plain text: no markup, entities, control characters or breaks."""
    if value is None:
        return ""
    text = _utf8(html.unescape(_TAG.sub("", str(value))))
    return " ".join(_CONTROL.sub(" ", text).split())


def _link(value: str | None) -> str:
    """A URL or DOI: no blanks or control characters, and nothing else touched
    ("&copy=2" in a query string is not the copyright sign)."""
    return "".join(_CONTROL.sub("", _utf8(value or "")).split())


def bare_doi(doi: str | None) -> str:
    """'https://doi.org/10.1/X' and 'doi:10.1/X' become '10.1/X' (case kept)."""
    text = _link(doi)
    return text[len(text) - len(_normalize_doi(text)):] if text else ""


def article_link(article: Article) -> str:
    """Canonical URL: DOI, else the open-access copy, else the record page."""
    doi = bare_doi(article.doi)
    if doi:
        return f"https://doi.org/{doi}"
    return _link(article.oa_url or article.url)


def author_str(article: Article) -> str:
    """First author; 'et al.' when there is more than one."""
    if not article.authors:
        return ""
    if len(article.authors) == 1:
        return article.authors[0]
    return f"{article.authors[0]} et al."


# ── BibTeX ───────────────────────────────────────────────────────────────────

# Braces become commands: BibTeX counts even "\{" when matching braces, so one
# stray brace in a title would break the whole file.
_LATEX = str.maketrans({
    "\\": r"\textbackslash{}", "{": r"\textbraceleft{}", "}": r"\textbraceright{}",
    "&": r"\&", "%": r"\%", "$": r"\$", "#": r"\#", "_": r"\_",
    "~": r"\textasciitilde{}", "^": r"\textasciicircum{}",
})


def _tex(value: object) -> str:
    return clean_text(value).translate(_LATEX)


def _verbatim(value: str) -> str:
    """doi and url fields: not LaTeX-escaped, only braces encoded."""
    return value.replace("{", "%7B").replace("}", "%7D")


def _ascii_word(text: str) -> str:
    plain = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    return re.sub(r"[^A-Za-z0-9]", "", plain)


def _bibtex_key(article: Article, used: set[str]) -> str:
    """SurnameYearFirstword, made unique within the file (a, b, ...)."""
    surname = ""
    if article.authors:
        name = article.authors[0]
        parts = name.split(",")[0].split() if "," in name else name.split()
        surname = _ascii_word(parts[-1]) if parts else ""
    words = (_ascii_word(w) for w in clean_text(article.title).split())
    first = next((w for w in words if w), "")
    base = (
        f"{surname.capitalize() or 'Unknown'}{article.year or '0000'}"
        f"{first.capitalize() or 'Untitled'}"
    )
    key, n = base, 0
    while key.lower() in used:
        n += 1
        key = f"{base}{chr(ord('a') + n - 1) if n <= 26 else n}"
    used.add(key.lower())
    return key


def _entry_type(article: Article) -> tuple[str, str | None]:
    """(BibTeX entry type, field that holds the venue)."""
    if article.venue_type == "conference":
        return "inproceedings", "booktitle"
    if article.venue_type == "book":
        return ("incollection", "booktitle") if article.venue else ("book", None)
    if article.venue_type == "repository" or not article.venue:
        return "misc", "howpublished"
    return "article", "journal"


def _bib_author(name: str) -> str:
    """Braces keep BibTeX from reading a name as two ('and') or from refusing it:
    more than two commas, as in an institution's full address, is an error."""
    text = _tex(name)
    whole = re.search(r"\s+and\s+", text, re.IGNORECASE) or text.count(",") > 2
    return f"{{{text}}}" if whole else text


def to_bibtex(articles: list[Article]) -> str:
    used: set[str] = set()
    entries = []
    for a in articles:
        kind, venue_field = _entry_type(a)
        authors = " and ".join(_bib_author(n) for n in a.authors if clean_text(n))
        fields = [
            ("author", authors or "Unknown"),
            ("title", _tex(a.title)),
            (venue_field, _tex(a.venue) if venue_field else ""),
            ("year", str(a.year) if a.year else ""),
            ("publisher", _tex(a.publisher)),
            ("doi", _verbatim(bare_doi(a.doi))),
            ("url", _verbatim(article_link(a))),
            ("keywords", ", ".join(_tex(k) for k in a.keywords or [])),
            ("abstract", _tex(a.abstract)),
            ("note", f"Cited by: {a.citations}" if a.citations else ""),
        ]
        body = "".join(
            f"  {name:<12} = {{{value}}},\n" for name, value in fields if name and value
        )
        entries.append(f"@{kind}{{{_bibtex_key(a, used)},\n{body}}}\n")
    return "\n".join(entries)


# ── RIS ──────────────────────────────────────────────────────────────────────

_RIS_TYPES = {"journal": "JOUR", "conference": "CONF", "book": "BOOK"}


def to_ris(articles: list[Article]) -> str:
    """RIS, read by Zotero, Mendeley and EndNote."""
    lines: list[str] = []
    for a in articles:
        kind = _RIS_TYPES.get(a.venue_type or "", "JOUR" if a.venue else "GEN")
        if a.venue_type == "repository":
            kind = "GEN"
        elif kind == "BOOK" and a.venue:
            kind = "CHAP"
        fields = [("TY", kind)]
        fields += [("AU", clean_text(n)) for n in a.authors]
        fields += [
            ("TI", clean_text(a.title)),
            ("T2", clean_text(a.venue)),
            ("PY", str(a.year) if a.year else ""),
            ("PB", clean_text(a.publisher)),
            ("DO", bare_doi(a.doi)),
            ("UR", article_link(a)),
            ("AB", clean_text(a.abstract)),
        ]
        fields += [("KW", clean_text(k)) for k in a.keywords or []]
        lines += [f"{tag}  - {value}" for tag, value in fields if value]
        lines += ["ER  - ", ""]
    return "\r\n".join(lines)


# ── spreadsheets ─────────────────────────────────────────────────────────────


def _guard(text: str) -> str:
    """A leading quote keeps a spreadsheet from running the cell as a formula."""
    return f"'{text}" if text.startswith(("=", "+", "-", "@")) else text


def _cell(value: object) -> str:
    return _guard(clean_text(value))


def to_csv(articles: list[Article]) -> bytes:
    buf = io.StringIO()
    writer = csv.DictWriter(buf, fieldnames=CSV_FIELDS)
    writer.writeheader()
    yes_no = {True: "yes", False: "no", None: ""}
    for a in articles:
        writer.writerow({
            "title": _cell(a.title),
            "year": a.year or "",
            "doi": _guard(bare_doi(a.doi)),
            "venue": _cell(a.venue),
            "authors": _cell("; ".join(a.authors)),
            "citations": a.citations,
            "score": f"{a.score:.4f}",
            "source": a.source,
            "url": _guard(_link(a.url)),
            "venue_type": a.venue_type or "",
            "open_access": yes_no[a.is_oa],
            "retracted": yes_no[a.retracted],
        })
    # With a BOM, Excel reads the accents right.
    return buf.getvalue().encode("utf-8-sig")


def _content(article: Article) -> str:
    """Abstract cut at 300 characters."""
    text = clean_text(article.abstract)
    return text if len(text) <= 300 else text[:300] + "..."


def _reference_row(article: Article) -> list:
    return [
        _cell(article.venue),
        _cell(author_str(article)),
        article.year or "",
        _guard(_content(article)),  # already cleaned: cleaning twice eats text
        _cell(article.title),
        _guard(article_link(article)),
    ]


def to_tsv(articles: list[Article]) -> str:
    """One row per article, no header: paste it under an existing sheet."""
    return "\n".join(
        "\t".join(str(v) for v in _reference_row(a)) for a in articles
    )


def to_xlsx(articles: list[Article]) -> bytes:
    wb = Workbook()
    ws = wb.active
    ws.title = "References"
    bold = Font(bold=True)
    gray = PatternFill(fill_type="solid", fgColor="D9D9D9")
    wrap = Alignment(wrap_text=True)
    for col, header in enumerate(REFERENCE_HEADERS, 1):
        cell = ws.cell(row=1, column=col, value=header)
        cell.font = bold
        cell.fill = gray
    for row, a in enumerate(articles, 2):
        for col, value in enumerate(_reference_row(a), 1):
            cell = ws.cell(row=row, column=col, value=value)
            if col in (4, 5):  # Content, Title
                cell.alignment = wrap
    for col, width in enumerate([20, 25, 8, 50, 45, 40], 1):
        ws.column_dimensions[ws.cell(row=1, column=col).column_letter].width = width
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()
