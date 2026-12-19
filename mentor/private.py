"""Local private settings (API keys, SMTP password). Never committed or printed."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any

from .storage import load_json, save_json


def private_dir(data_dir: Path) -> Path:
    folder = Path(data_dir) / "private"
    folder.mkdir(parents=True, exist_ok=True)
    if os.name != "nt":
        try:
            folder.chmod(0o700)
        except OSError:
            pass
    return folder


def load_private(path: Path, default: Any) -> Any:
    return load_json(path, default)


def save_private(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if os.name != "nt":
        try:
            path.parent.chmod(0o700)
        except OSError:
            pass
    save_json(path, data)
    if os.name != "nt":
        try:
            path.chmod(0o600)
        except OSError:
            pass
