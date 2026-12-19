#!/usr/bin/env python3
"""Build the friend-facing release ZIP and run release checks.

Usage: python3 tools/build_release.py
Output: dist/StocksAndCryptoMentor.zip and dist/StocksAndCryptoMentor-vX.Y.Z.zip
"""

from __future__ import annotations

import hashlib
import json
import re
import shutil
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from mentor import __version__  # noqa: E402
from mentor.knowledge import KnowledgeBase  # noqa: E402

DIST = ROOT / "dist"
ZIP_ROOT = "StocksCryptoMentor"
INCLUDE_FILES = [
    "mentor.py",
    "VERSION",
    "README.md",
    "INSTALL-GUIDE.md",
    "TRAINING-REPORT.md",
    "LICENSE",
    "Install-Mac.command",
    "Install-Windows.bat",
]
INCLUDE_DIRS = ["mentor", "knowledge", "training_data", "install"]
EXECUTABLE = {"Install-Mac.command"}
SECRET_PATTERNS = [
    r"AKIA[0-9A-Z]{16}",
    r"ghp_[A-Za-z0-9]{36}",
    r"github_pat_[A-Za-z0-9_]{20,}",
    r"sk-[A-Za-z0-9]{20,}",
    r"xox[baprs]-[A-Za-z0-9-]{10,}",
    r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----",
]


def iter_payload() -> list[tuple[Path, str]]:
    items: list[tuple[Path, str]] = []
    for name in INCLUDE_FILES:
        path = ROOT / name
        if not path.is_file():
            raise SystemExit(f"Missing required file: {name}")
        items.append((path, f"{ZIP_ROOT}/{name}"))
    for dirname in INCLUDE_DIRS:
        folder = ROOT / dirname
        if not folder.is_dir():
            raise SystemExit(f"Missing required folder: {dirname}")
        for path in sorted(folder.rglob("*")):
            if not path.is_file():
                continue
            if "__pycache__" in path.parts or path.suffix in {".pyc", ".pyo"}:
                continue
            if path.name in {".DS_Store", "Thumbs.db"}:
                continue
            rel = path.relative_to(ROOT).as_posix()
            items.append((path, f"{ZIP_ROOT}/{rel}"))
    return items


def main() -> int:
    version_file = (ROOT / "VERSION").read_text(encoding="utf-8").strip()
    if version_file != __version__:
        raise SystemExit(f"Version mismatch: VERSION={version_file} but mentor.__version__={__version__}")

    kb = KnowledgeBase()
    stats = kb.stats()
    print(f"Version: {__version__}")
    print("Knowledge pack:", ", ".join(f"{k}={v}" for k, v in stats.items()))

    issues: list[str] = []
    if len(kb.lessons) != len(set(l.id for l in kb.lessons)):
        issues.append("Duplicate lesson IDs")
    if set(kb.quizzes) != {l.id for l in kb.lessons}:
        issues.append("Quiz keys do not match lesson IDs")
    plan_ids = [d.get("lesson") for w in kb.plan.get("weeks", []) for d in w.get("days", [])]
    if len(plan_ids) != len(set(plan_ids)) or set(plan_ids) != {l.id for l in kb.lessons}:
        issues.append("Plan does not contain every lesson exactly once")

    payload = iter_payload()
    for path, _ in payload:
        if path.suffix.lower() in {".py", ".md", ".json", ".txt", ".bat", ".ps1", ".command"} or path.name == "VERSION":
            text = path.read_text(encoding="utf-8", errors="replace")
            for pattern in SECRET_PATTERNS:
                if re.search(pattern, text):
                    issues.append(f"Possible secret in {path.relative_to(ROOT)}")
            if "BEGIN PRIVATE KEY" in text:
                issues.append(f"Possible private key in {path.relative_to(ROOT)}")
    for path, arcname in payload:
        parts = arcname.split("/")
        if ".." in parts or arcname.startswith("/"):
            issues.append(f"Unsafe archive path: {arcname}")
        if any(word in arcname.lower() for word in ("user_data", "feedback-", ".env", ".git/")):
            issues.append(f"Unexpected private path in release: {arcname}")

    if issues:
        print("Release check FAILED:")
        for issue in issues:
            print(" -", issue)
        return 1

    DIST.mkdir(exist_ok=True)
    stable = DIST / "StocksAndCryptoMentor.zip"
    versioned = DIST / f"StocksAndCryptoMentor-v{__version__}.zip"
    for target in (stable, versioned):
        tmp = target.with_suffix(".zip.tmp")
        with zipfile.ZipFile(tmp, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
            for path, arcname in payload:
                info = zipfile.ZipInfo(arcname, date_time=(2026, 12, 19, 0, 0, 0))
                info.compress_type = zipfile.ZIP_DEFLATED
                mode = 0o755 if path.name in EXECUTABLE or arcname.endswith("/Install-Mac.command") else 0o644
                info.external_attr = (0o100000 | mode) << 16
                archive.writestr(info, path.read_bytes())
        tmp.replace(target)

    print(f"Files in ZIP: {len(payload)}")
    for target in (stable, versioned):
        digest = hashlib.sha256(target.read_bytes()).hexdigest()
        print(f"{target.relative_to(ROOT)}: {target.stat().st_size} bytes, sha256 {digest}")
    print("Release check passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
