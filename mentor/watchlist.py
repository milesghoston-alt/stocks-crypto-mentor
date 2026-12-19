"""Local watchlist with a short reason for each idea."""

from __future__ import annotations

import re
from datetime import date
from pathlib import Path

from .paths import ensure_data_dir
from .storage import load_json, save_json

SYMBOL_RE = re.compile(r"^[A-Z0-9.\^=\-]{1,15}$")


def _path(data_dir: Path | None) -> Path:
    folder = Path(data_dir) if data_dir else ensure_data_dir()
    return folder / "watchlist.json"


def load_watchlist(data_dir: Path | None = None) -> list[dict]:
    items = load_json(_path(data_dir), [])
    return items if isinstance(items, list) else []


def _save(data_dir: Path | None, items: list[dict]) -> None:
    save_json(_path(data_dir), items)


def add_symbol(symbol: str, note: str = "", data_dir: Path | None = None) -> tuple[bool, str]:
    clean = symbol.strip().upper().lstrip("$")
    if not clean or not SYMBOL_RE.match(clean):
        return False, "That does not look like a ticker. Use letters and numbers, like NVDA, VOO, or BTC."
    note = " ".join(note.strip().split())[:300]
    items = load_watchlist(data_dir)
    for item in items:
        if item.get("symbol") == clean:
            if note:
                item["note"] = note
                _save(data_dir, items)
                return True, f"{clean} is already on your watchlist. Its note was updated."
            return True, f"{clean} is already on your watchlist. Nothing changed."
    items.append({
        "symbol": clean,
        "note": note,
        "added": date.today().isoformat(),
    })
    _save(data_dir, items)
    return True, f"Added {clean} to your watchlist. Add a reason for each idea so you track the business, not just the price."


def remove_symbol(symbol: str, data_dir: Path | None = None) -> tuple[bool, str]:
    clean = symbol.strip().upper().lstrip("$")
    items = load_watchlist(data_dir)
    kept = [item for item in items if item.get("symbol") != clean]
    if len(kept) == len(items):
        return False, f"{clean or 'That ticker'} is not on your watchlist."
    _save(data_dir, kept)
    return True, f"Removed {clean} from your watchlist."


def format_watchlist(data_dir: Path | None = None) -> str:
    items = load_watchlist(data_dir)
    if not items:
        return (
            "Your watchlist is empty.\n"
            "Add one with: /watchlist add NVDA Why I am curious about the business\n"
            "Keep a short reason next to every ticker. A watchlist is for learning and patience, not a to-do list of trades."
        )
    lines = ["**Your watchlist** (saved on this computer)", ""]
    for idx, item in enumerate(items, 1):
        symbol = item.get("symbol", "?")
        note = item.get("note", "")
        added = item.get("added", "")
        lines.append(f"{idx}. {symbol}  (added {added})")
        if note:
            lines.append(f"   Note: {note}")
        else:
            lines.append("   Note: (none yet - add why you are watching it)")
    lines.append("")
    lines.append("Research one idea with /research SYMBOL. Remove one with /watchlist remove SYMBOL.")
    return "\n".join(lines)
