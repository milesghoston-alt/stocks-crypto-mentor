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


def set_level(symbol: str, level: str, note: str | None = None,
              data_dir: Path | None = None) -> tuple[bool, str]:
    """Set a research buy-below price for a watchlist symbol. Use 'off' to clear it."""
    clean = symbol.strip().upper().lstrip("$")
    if not clean or not SYMBOL_RE.match(clean):
        return False, "That does not look like a ticker. Use letters and numbers, like NVDA, VOO, or BTC."
    items = load_watchlist(data_dir)
    item = next((row for row in items if row.get("symbol") == clean), None)
    if item is None:
        item = {"symbol": clean, "note": "", "added": date.today().isoformat()}
        items.append(item)
    text = str(level or "").strip().lower().replace(",", "").replace("$", "")
    if text in {"off", "clear", "none", "remove", "0"}:
        item.pop("buy_below", None)
        _save(data_dir, items)
        return True, f"Buy-below alert level cleared for {clean}."
    try:
        value = float(text)
    except ValueError:
        return False, "Use a price, for example: /watchlist level NVDA 120.00 Wait for a better price"
    if value <= 0 or value != value or value == float("inf"):
        return False, "The buy-below price must be more than zero."
    item["buy_below"] = round(value, 6)
    if note is not None and note.strip():
        item["note"] = " ".join(note.strip().split())[:300]
    _save(data_dir, items)
    reason_tip = "" if item.get("note") else "\nAdd a written reason with: /watchlist add %s your reason" % clean
    return True, (
        f"Buy-below alert level set for {clean}: ${item['buy_below']:,.2f}. "
        "The market check will alert you only when the price is at or below this level, and after you have a research note on file."
        + reason_tip
    )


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
        if item.get("buy_below") is not None:
            lines.append(f"   Buy-below alert level: ${float(item['buy_below']):,.2f}")
    lines.append("")
    lines.append("Research one idea with /research SYMBOL. Set an alert level with /watchlist level SYMBOL PRICE reason. Remove one with /watchlist remove SYMBOL.")
    return "\n".join(lines)
