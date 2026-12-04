import pytest

from academic_search.models import Article


def _art(doi):
    return Article(
        title="T", year=2020, doi=doi, abstract=None,
        authors=[], venue=None, source="openalex", url=None,
    )


@pytest.fixture
def retractions_mod(tmp_path, monkeypatch):
    """Isolated retractions module with a temp CSV path."""
    import importlib

    import academic_search.retractions as r
    monkeypatch.setattr(r, "CACHE_FILE", tmp_path / "retractions.csv")
    importlib.reload(r)
    monkeypatch.setattr(r, "CACHE_FILE", tmp_path / "retractions.csv")
    r._dois_set = None
    return r


def _write_csv(path, dois):
    header = "Record ID,OriginalPaperDOI,RetractionDate\n"
    rows = "\n".join(f"{i},{d},2024-01-01" for i, d in enumerate(dois))
    path.write_text(header + rows + "\n", encoding="utf-8")


class TestCacheLifecycle:
    def test_no_cache_initially(self, retractions_mod):
        assert not retractions_mod.is_cache_present()
        assert retractions_mod.get_retracted_dois() == set()

    def test_loads_after_csv_present(self, retractions_mod):
        _write_csv(retractions_mod.CACHE_FILE, ["10.1/x", "10.1/y"])
        retractions_mod._dois_set = None  # force reload
        dois = retractions_mod.get_retracted_dois()
        assert "10.1/x" in dois
        assert "10.1/y" in dois

    def test_skip_unavailable_doi(self, retractions_mod):
        _write_csv(retractions_mod.CACHE_FILE, ["Unavailable", "10.1/real"])
        retractions_mod._dois_set = None
        dois = retractions_mod.get_retracted_dois()
        assert "10.1/real" in dois
        assert "unavailable" not in dois


class TestMarkRetracted:
    def test_no_op_without_cache(self, retractions_mod):
        arts = [_art("10.1/x"), _art("10.1/y")]
        n = retractions_mod.mark_retracted(arts)
        assert n == 0
        assert all(a.retracted is None for a in arts)

    def test_marks_matching_dois(self, retractions_mod):
        _write_csv(retractions_mod.CACHE_FILE, ["10.1/bad"])
        retractions_mod._dois_set = None
        arts = [_art("10.1/bad"), _art("10.1/good")]
        n = retractions_mod.mark_retracted(arts)
        assert n == 1
        assert arts[0].retracted is True
        assert arts[1].retracted is False

    def test_handles_doi_url_prefix(self, retractions_mod):
        _write_csv(retractions_mod.CACHE_FILE, ["10.1/bad"])
        retractions_mod._dois_set = None
        a = _art("https://doi.org/10.1/bad")
        retractions_mod.mark_retracted([a])
        assert a.retracted is True

    def test_no_doi_stays_none(self, retractions_mod):
        _write_csv(retractions_mod.CACHE_FILE, ["10.1/x"])
        retractions_mod._dois_set = None
        a = _art(None)
        retractions_mod.mark_retracted([a])
        assert a.retracted is None


# ── download: primary URL, then Crossref's mirror ─────────────────────────────
class _Resp:
    def __init__(self, status, content):
        self.status_code = status
        self.content = content


def _fake_get(answers, calls):
    def get(url, timeout=15, **kw):
        calls.append(url)
        a = answers[url]
        if isinstance(a, Exception):
            raise a
        return a
    return get


CSV = b"Record ID,OriginalPaperDOI\n1,10.1/x\n"


def test_download_falls_back_to_mirror(retractions_mod, monkeypatch):
    r = retractions_mod
    calls = []
    monkeypatch.setattr(r, "http_get_sync", _fake_get(
        {r.CSV_URL: _Resp(503, b"<html>down</html>"), r.MIRROR_URL: _Resp(200, CSV)}, calls))
    assert r.download() == len(CSV)
    assert calls == [r.CSV_URL, r.MIRROR_URL]
    assert r.CACHE_FILE.read_bytes() == CSV


def test_error_page_with_200_does_not_overwrite_cache(retractions_mod, monkeypatch):
    r = retractions_mod
    r.CACHE_FILE.write_bytes(CSV)
    monkeypatch.setattr(r, "http_get_sync", _fake_get(
        {r.CSV_URL: _Resp(200, b"<html>maintenance</html>"),
         r.MIRROR_URL: ConnectionError("offline")}, []))
    with pytest.raises(RuntimeError, match="Retraction Watch download failed"):
        r.download()
    assert r.CACHE_FILE.read_bytes() == CSV  # old cache kept
