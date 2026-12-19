"""Feedback files and email draft links for the Moon Buff inbox."""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import quote

from . import CONTACT_EMAIL, __version__
from .paths import ensure_data_dir


def build_feedback(message: str, data_dir: Path | None = None,
                   version: str = __version__, from_name: str = "") -> tuple[Path, str]:
    """Save feedback as a text file and return (path, mailto link)."""
    folder = (Path(data_dir) if data_dir else ensure_data_dir()) / "feedback"
    folder.mkdir(parents=True, exist_ok=True)
    now = datetime.now(timezone.utc)
    stamp = now.strftime("%Y%m%d-%H%M%S")
    path = folder / f"feedback-{stamp}.txt"
    counter = 2
    while path.exists():
        path = folder / f"feedback-{stamp}-{counter}.txt"
        counter += 1
    message = message.strip()
    lines = [
        "Stocks and Crypto Mentor - feedback",
        f"Date (UTC): {now.strftime('%Y-%m-%d %H:%M:%S')}",
        f"App version: {version}",
    ]
    if from_name.strip():
        lines.append(f"From: {from_name.strip()[:80]}")
    lines += ["", "Message:", message, ""]
    path.write_text("\n".join(lines), encoding="utf-8")

    subject = f"Stocks and Crypto Mentor feedback (v{version})"
    body_lines = [message, "", f"(Sent from Stocks and Crypto Mentor v{version})"]
    if from_name.strip():
        body_lines.insert(0, f"From: {from_name.strip()[:80]}")
    mailto = (
        f"mailto:{CONTACT_EMAIL}"
        f"?subject={quote(subject, safe='')}"
        f"&body={quote(chr(10).join(body_lines), safe='')}"
    )
    return path, mailto
