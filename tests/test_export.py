"""export: the reference files written by the web screen and by SciKeywordMap."""

import csv
import io
import re

from openpyxl import load_workbook

from academic_search import export
from academic_search.models import Article


def _art(**kw):
    base = dict(title="Soiling of PV modules", year=2024, doi="10.1/abc",
                abstract="An abstract.", authors=["Maria Silva", "João de Souza"],
                venue="Solar Energy", source="openalex", url=None,
                venue_type="journal")
    return Article(**{**base, **kw})


def _braces_balanced(text: str) -> bool:
    depth = 0
    for ch in text:
        depth += {"{": 1, "}": -1}.get(ch, 0)
        if depth < 0:
            return False
    return depth == 0


def _keys(bib: str) -> list[str]:
    return re.findall(r"^@\w+\{([^,]+),", bib, re.M)


class TestBibtex:
    def test_fields_and_bare_doi(self):
        bib = export.to_bibtex([_art(doi="https://doi.org/10.1/ABC", keywords=["pv", "soiling"])])
        assert bib.startswith("@article{Silva2024Soiling,\n")
        assert "author       = {Maria Silva and João de Souza}," in bib
        assert "doi          = {10.1/ABC}," in bib
        assert "url          = {https://doi.org/10.1/ABC}," in bib
        assert "keywords     = {pv, soiling}," in bib

    def test_hostile_text_keeps_the_file_parseable(self):
        bib = export.to_bibtex([_art(
            title="A } stray { brace, 50% & <i>CO<sub>2</sub></i> $x_1$ #2 ~ ^ \\end",
            abstract="Line one\nline\x0b two &amp; {",
        )])
        assert _braces_balanced(bib)
        title = next(line for line in bib.splitlines() if line.strip().startswith("title"))
        assert "<" not in title
        assert r"50\%" in title and r"\$x\_1\$" in title and r"\#2" in title
        assert not re.search(r"(?<!\\)[%$_#&]", title)
        assert "Line one line two \\& \\textbraceleft{}" in bib

    def test_keys_are_unique_and_ascii(self):
        same = [_art(authors=["José Gonçalves"]) for _ in range(3)]
        assert _keys(export.to_bibtex(same)) == [
            "Goncalves2024Soiling", "Goncalves2024Soilinga", "Goncalves2024Soilingb"]
        assert _keys(export.to_bibtex([_art(authors=["Silva, Maria"])])) == ["Silva2024Soiling"]
        assert _keys(export.to_bibtex([_art(authors=[], title="", year=None)])) == [
            "Unknown0000Untitled"]

    def test_entry_type_follows_the_publication_type(self):
        cases = {
            "conference": ("@inproceedings{", "booktitle"),
            "repository": ("@misc{", "howpublished"),
            "book": ("@incollection{", "booktitle"),
            None: ("@article{", "journal"),
        }
        for venue_type, (entry, field) in cases.items():
            bib = export.to_bibtex([_art(venue_type=venue_type)])
            assert bib.startswith(entry) and f"  {field} " in bib, venue_type
        assert export.to_bibtex([_art(venue=None)]).startswith("@misc{")

    def test_a_name_with_and_stays_one_author(self):
        bib = export.to_bibtex([_art(authors=["Energy and Buildings Group"])])
        assert "author       = {{Energy and Buildings Group}}," in bib


def test_ris():
    ris = export.to_ris([_art(keywords=["pv"]), _art(venue_type="conference", doi=None,
                                                      url="https://x.org/1")])
    records = ris.split("ER  - ")
    assert len(records) == 3
    lines = records[0].split("\r\n")
    assert lines[0] == "TY  - JOUR"
    assert "AU  - Maria Silva" in lines and "AU  - João de Souza" in lines
    assert {"TI  - Soiling of PV modules", "PY  - 2024", "DO  - 10.1/abc", "KW  - pv",
            "T2  - Solar Energy", "UR  - https://doi.org/10.1/abc"} <= set(lines)
    assert "TY  - CONF" in records[1] and "UR  - https://x.org/1" in records[1]
    assert "DO  - " not in records[1]


def test_csv_columns_and_formula_guard():
    data = export.to_csv([_art(title='=HYPERLINK("x")', is_oa=True, retracted=False)])
    row = next(csv.DictReader(io.StringIO(data.decode("utf-8"))))
    assert row["title"] == "'=HYPERLINK(\"x\")"
    assert row["doi"] == "10.1/abc" and row["open_access"] == "yes"
    assert row["retracted"] == "no" and row["venue_type"] == "journal"


def test_tsv_is_one_line_per_article():
    tsv = export.to_tsv([_art(abstract="a\tb\nc"), _art()])
    rows = tsv.split("\n")
    assert len(rows) == 2 and all(len(r.split("\t")) == 6 for r in rows)
    assert rows[0].split("\t")[3] == "a b c"


def test_xlsx_takes_control_characters_and_never_writes_formulas():
    data = export.to_xlsx([_art(title="=1+1", abstract="bad\x00byte")])
    ws = load_workbook(io.BytesIO(data)).active
    assert [c.value for c in ws[1]] == export.REFERENCE_HEADERS
    assert ws["E2"].value == "'=1+1" and ws["E2"].data_type == "s"
    assert ws["D2"].value == "bad byte"
