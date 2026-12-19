"""Filesystem paths used by the app."""

from __future__ import annotations

import os
from pathlib import Path

APP_DIR = Path(__file__).resolve().parent.parent
KNOWLEDGE_DIR = APP_DIR / "knowledge"


def _data_dir() -> Path:
    override = os.environ.get("STOCKS_MENTOR_DATA", "").strip()
    if override:
        return Path(override).expanduser().resolve()
    # Installed layout: <install root>/app and <install root>/data.
    if APP_DIR.name == "app":
        return APP_DIR.parent / "data"
    # Source checkout layout: keep user files out of the repository.
    return APP_DIR / "user_data"


USER_DATA_DIR = _data_dir()


def is_installed_layout() -> bool:
    """Return True when running from the installer's app/ directory."""
    return APP_DIR.name == "app" and USER_DATA_DIR == (APP_DIR.parent / "data")


def ensure_data_dir() -> Path:
    USER_DATA_DIR.mkdir(parents=True, exist_ok=True)
    return USER_DATA_DIR
