"""Where academic-search keeps its files (search cache, Retraction Watch CSV).

Run from a checkout, they sit at the repository root, as before. Installed as a
library into another project, the package lives in that project's site-packages,
which may be read-only and is wiped with the venv, so the files go to
~/.academic-search instead. ACADEMIC_SEARCH_HOME overrides both.
"""

import os
from pathlib import Path

_CHECKOUT_ROOT = Path(__file__).resolve().parents[2]


def is_checkout() -> bool:
    """True when running from a clone of this repository (not an installed wheel)."""
    return (_CHECKOUT_ROOT / "pyproject.toml").is_file() and (
        _CHECKOUT_ROOT / "src" / "academic_search"
    ).is_dir()


def data_dir() -> Path:
    env = os.getenv("ACADEMIC_SEARCH_HOME")
    if env:
        path = Path(env)
    elif is_checkout():
        path = _CHECKOUT_ROOT
    else:
        path = Path.home() / ".academic-search"
    path.mkdir(parents=True, exist_ok=True)
    return path


def checkout_env_file() -> Path | None:
    """The repository's .env when running from a checkout; a library leaves
    .env loading to the application that installed it."""
    return _CHECKOUT_ROOT / ".env" if is_checkout() else None
