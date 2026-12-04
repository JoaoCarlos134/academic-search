"""paths: where the cache and Retraction Watch files go."""

from academic_search import paths


def test_checkout_uses_repo_root(monkeypatch):
    monkeypatch.delenv("ACADEMIC_SEARCH_HOME", raising=False)
    assert paths.is_checkout()
    assert paths.data_dir() == paths._CHECKOUT_ROOT
    assert paths.checkout_env_file() == paths._CHECKOUT_ROOT / ".env"


def test_installed_uses_home_folder(monkeypatch, tmp_path):
    monkeypatch.delenv("ACADEMIC_SEARCH_HOME", raising=False)
    monkeypatch.setattr(paths, "_CHECKOUT_ROOT", tmp_path / "site-packages-parent")
    monkeypatch.setattr(paths.Path, "home", lambda: tmp_path / "home")
    assert not paths.is_checkout()
    assert paths.data_dir() == tmp_path / "home" / ".academic-search"
    assert paths.checkout_env_file() is None


def test_env_override_wins(monkeypatch, tmp_path):
    monkeypatch.setenv("ACADEMIC_SEARCH_HOME", str(tmp_path / "data"))
    assert paths.data_dir() == tmp_path / "data"
    assert (tmp_path / "data").is_dir()
