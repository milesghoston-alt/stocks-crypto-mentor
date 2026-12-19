"""Practice (paper) trading account, strict risk rules, and trade journal.

All money in this module is fake practice money unless the optional Alpaca
module is used. The paper account needs no sign-up and no keys.
"""

from __future__ import annotations

import json
import re
import shutil
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Any, Callable

from . import live
from .paths import ensure_data_dir
from .storage import load_json, save_json

MIN_REASON_CHARS = 12
DEFAULT_START_CASH = 100_000.00
PAPER_FILENAME = "paper.json"
RULES_FILENAME = "rules.json"
BROKER_JOURNAL = "broker_journal.jsonl"

RULE_DEFS: dict[str, dict[str, Any]] = {
    "max_position_pct": {
        "default": 10.0, "min": 1.0, "max": 25.0,
        "label": "Maximum percent of the portfolio in one position",
    },
    "stop_loss_pct": {
        "default": 8.0, "min": 1.0, "max": 50.0,
        "label": "Stop-loss distance below the average buy price",
    },
    "daily_loss_limit_pct": {
        "default": 3.0, "min": 0.5, "max": 25.0,
        "label": "Daily loss limit that blocks new buys",
    },
    "max_invested_pct": {
        "default": 90.0, "min": 10.0, "max": 100.0,
        "label": "Maximum percent of the portfolio invested at once",
    },
    "real_order_limit_usd": {
        "default": 100.0, "min": 1.0, "max": 1_000_000.0,
        "label": "Maximum dollars for one real-money buy order",
    },
}

RULE_ALIASES = {
    "max_position": "max_position_pct",
    "position": "max_position_pct",
    "position_limit": "max_position_pct",
    "max_position_pct": "max_position_pct",
    "stop_loss": "stop_loss_pct",
    "stop": "stop_loss_pct",
    "stop_loss_pct": "stop_loss_pct",
    "daily_loss": "daily_loss_limit_pct",
    "daily_limit": "daily_loss_limit_pct",
    "daily_loss_limit": "daily_loss_limit_pct",
    "daily_loss_limit_pct": "daily_loss_limit_pct",
    "max_invested": "max_invested_pct",
    "max_invested_pct": "max_invested_pct",
    "real_order_limit": "real_order_limit_usd",
    "real_limit": "real_order_limit_usd",
    "real_order_limit_usd": "real_order_limit_usd",
}

SYMBOL_CLEAN_RE = re.compile(r"^[A-Z0-9][A-Z0-9.\-]{0,14}$")


class TradingError(Exception):
    """A friendly trading error that is safe to show to the user."""


def _trading_dir(data_dir: Path | None = None) -> Path:
    folder = (Path(data_dir) if data_dir else ensure_data_dir()) / "trading"
    folder.mkdir(parents=True, exist_ok=True)
    return folder


def _paper_path(data_dir: Path | None = None) -> Path:
    return _trading_dir(data_dir) / PAPER_FILENAME


def _rules_path(data_dir: Path | None = None) -> Path:
    return _trading_dir(data_dir) / RULES_FILENAME


def _now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _today_iso(today: str | None = None) -> str:
    return today or date.today().isoformat()


def money(value: float) -> str:
    return f"${value:,.2f}"


def clean_reason(reason: str) -> str:
    return " ".join((reason or "").strip().split())[:500]


def validate_reason(reason: str, side: str = "trade") -> str:
    cleaned = clean_reason(reason)
    if len(cleaned) < MIN_REASON_CHARS:
        raise TradingError(
            f"Write a reason for this {side} of at least {MIN_REASON_CHARS} characters. "
            "For example: 'Revenue is growing and the price is below my research level.'"
        )
    return cleaned


def normalize_symbol(symbol: str) -> str:
    raw = (symbol or "").strip().upper()
    if raw.startswith("$"):
        raw = raw[1:]
    if not raw:
        raise TradingError("No symbol was given. Try NVDA, VOO, or BTC.")
    crypto = live.crypto_symbol_for(raw)
    if crypto:
        return crypto
    if not SYMBOL_CLEAN_RE.match(raw):
        raise TradingError("That does not look like a ticker. Use letters and numbers, like NVDA, VOO, or BTC.")
    return raw


def is_crypto(symbol: str) -> bool:
    upper = symbol.upper()
    return bool(live.crypto_symbol_for(upper)) or upper.endswith("-USD")


def is_crypto_symbol(symbol: str) -> bool:
    return is_crypto(symbol)


def parse_rule_changes(changes: dict[str, Any]) -> dict[str, float]:
    """Validate rule changes. Accepts aliases and numeric strings."""
    if not changes:
        raise TradingError("No rule changes were given.")
    parsed: dict[str, float] = {}
    for raw_key, raw_value in changes.items():
        key = RULE_ALIASES.get(str(raw_key).strip().lower())
        if not key:
            valid = ", ".join(sorted(RULE_DEFS))
            raise TradingError(f"I do not know the rule '{raw_key}'. Rules are: {valid}.")
        try:
            value = float(str(raw_value).replace(",", "").replace("$", "").replace("%", ""))
        except (TypeError, ValueError) as exc:
            raise TradingError(f"The value for {key} must be a number.") from exc
        if value != value or value in (float("inf"), float("-inf")):
            raise TradingError(f"The value for {key} must be a finite number.")
        spec = RULE_DEFS[key]
        if not (spec["min"] <= value <= spec["max"]):
            raise TradingError(
                f"{key} must be between {spec['min']:g} and {spec['max']:g}. "
                "The hard cap keeps the account from putting too much in one idea."
            )
        parsed[key] = round(value, 4)
    return parsed


def load_rules(data_dir: Path | None = None) -> dict[str, float]:
    saved = load_json(_rules_path(data_dir), {})
    rules = {key: float(spec["default"]) for key, spec in RULE_DEFS.items()}
    if isinstance(saved, dict):
        for key, value in saved.items():
            if key in RULE_DEFS:
                try:
                    parsed = parse_rule_changes({key: value})
                    rules[key] = parsed[key]
                except TradingError:
                    pass
    if rules["max_invested_pct"] < rules["max_position_pct"]:
        rules["max_invested_pct"] = rules["max_position_pct"]
    return rules


def set_rules(data_dir: Path | None, changes: dict[str, Any]) -> tuple[dict[str, float], dict[str, float]]:
    """Update rules. Returns (old_rules, new_rules)."""
    old = load_rules(data_dir)
    new = dict(old)
    new.update(parse_rule_changes(changes))
    if new["max_invested_pct"] < new["max_position_pct"]:
        raise TradingError("max_invested must be at least as large as max_position.")
    save_json(_rules_path(data_dir), new)
    return old, new


def format_rules(rules: dict[str, float] | None = None) -> str:
    rules = rules or {key: float(spec["default"]) for key, spec in RULE_DEFS.items()}
    lines = ["**Trading risk rules** (strict, checked before every buy)"]
    for key in RULE_DEFS:
        spec = RULE_DEFS[key]
        unit = "USD" if key.endswith("_usd") else "%"
        lines.append(f"- {key}: {rules[key]:g}{unit} - {spec['label']}")
    lines.extend([
        "",
        "Hard cap: max_position_pct cannot be higher than 25%. The account never allows all money in one position.",
        "Every buy must include a written reason. Every position gets a stop-loss at the rule distance below its average price.",
        "When the daily loss limit is reached, new buys are blocked for the rest of the day. Selling to reduce risk is still allowed.",
        "These rules reduce risk. They do not remove risk and do not promise a profit.",
    ])
    return "\n".join(lines)


def default_account(starting_cash: float = DEFAULT_START_CASH, today: str | None = None) -> dict[str, Any]:
    start = float(starting_cash)
    day = _today_iso(today)
    return {
        "version": 1,
        "created": _now_iso(),
        "starting_cash": start,
        "cash": start,
        "realized_pnl": 0.0,
        "positions": {},
        "trades": [],
        "next_trade_id": 1,
        "day": {"date": day, "start_equity": start},
        "last_equity": start,
        "last_prices": {},
    }


def _normalize_account(account: Any, starting_cash: float = DEFAULT_START_CASH) -> dict[str, Any]:
    if not isinstance(account, dict):
        return default_account(starting_cash)
    base = default_account(starting_cash)
    for key, value in base.items():
        account.setdefault(key, value)
    if not isinstance(account.get("positions"), dict):
        account["positions"] = {}
    if not isinstance(account.get("trades"), list):
        account["trades"] = []
    if not isinstance(account.get("last_prices"), dict):
        account["last_prices"] = {}
    if not isinstance(account.get("day"), dict):
        account["day"] = {"date": date.today().isoformat(), "start_equity": float(account.get("last_equity") or starting_cash)}
    account["cash"] = float(account.get("cash", starting_cash))
    account["starting_cash"] = float(account.get("starting_cash", starting_cash))
    account["realized_pnl"] = float(account.get("realized_pnl", 0.0))
    account["next_trade_id"] = int(account.get("next_trade_id", len(account["trades"]) + 1))
    return account


def load_account(data_dir: Path | None = None) -> dict[str, Any]:
    return _normalize_account(load_json(_paper_path(data_dir), None))


def save_account(account: dict[str, Any], data_dir: Path | None = None) -> None:
    save_json(_paper_path(data_dir), account)


def _price_from_result(result: Any) -> float:
    if isinstance(result, bool):
        raise TradingError("No price was returned for that symbol.")
    if isinstance(result, (int, float)):
        price = float(result)
        if price > 0:
            return price
        raise TradingError("The price was not valid.")
    if result is None:
        raise TradingError("No live price is available right now.")
    ok = getattr(result, "ok", False)
    price = getattr(result, "price", None)
    if not ok or price is None or float(price) <= 0:
        error = getattr(result, "error", "") or "The free price source did not answer."
        raise TradingError(f"Could not get a live price: {error} Training mode works offline with saved market data.")
    return float(price)


def fresh_price(symbol: str, price_fn: Callable[[str], Any] | None = None) -> float:
    lookup = price_fn or live.fetch_price
    try:
        result = lookup(symbol)
    except Exception as exc:  # noqa: BLE001
        raise TradingError(f"Could not get a live price right now ({exc.__class__.__name__}). Try again or use /training.") from exc
    return _price_from_result(result)


def _positions_value(account: dict[str, Any], prices: dict[str, float] | None = None) -> float:
    total = 0.0
    marks = dict(account.get("last_prices") or {})
    if prices:
        marks.update(prices)
    for symbol, pos in (account.get("positions") or {}).items():
        mark = marks.get(symbol)
        if mark is None or float(mark) <= 0:
            mark = float(pos.get("avg_price") or 0.0)
        total += float(pos.get("qty", 0.0)) * float(mark)
    return total


class PaperAccount:
    """Local practice account with persistent positions and a trade journal."""

    def __init__(self, data_dir: Path | None = None, price_fn: Callable[[str], Any] | None = None,
                 starting_cash: float = DEFAULT_START_CASH) -> None:
        self.data_dir = Path(data_dir) if data_dir else ensure_data_dir()
        self.price_fn = price_fn or live.fetch_price
        self.starting_cash = float(starting_cash)
        self.last_error = ""

    # ---------- loading and valuation ----------
    def load(self) -> dict[str, Any]:
        account = _normalize_account(load_json(_paper_path(self.data_dir), None), self.starting_cash)
        return account

    def save(self, account: dict[str, Any]) -> None:
        save_account(account, self.data_dir)

    def refresh_account(self) -> dict[str, Any]:
        account = self.load()
        path = _paper_path(self.data_dir)
        if not path.exists():
            self.save(account)
        return account

    def rules(self) -> dict[str, float]:
        return load_rules(self.data_dir)

    def mark_prices(self, account: dict[str, Any], prices: dict[str, float] | None = None) -> dict[str, float]:
        marks = {}
        for symbol in (account.get("positions") or {}):
            mark = None
            if prices and prices.get(symbol):
                mark = float(prices[symbol])
            elif (account.get("last_prices") or {}).get(symbol):
                mark = float(account["last_prices"][symbol])
            if mark is None:
                mark = float(account["positions"][symbol].get("avg_price") or 0.0)
            marks[symbol] = mark
        return marks

    def equity(self, account: dict[str, Any], prices: dict[str, float] | None = None) -> float:
        return float(account.get("cash", 0.0)) + _positions_value(account, prices)

    def invested_value(self, account: dict[str, Any], prices: dict[str, float] | None = None) -> float:
        return _positions_value(account, prices)

    def start_day(self, account: dict[str, Any], today: str | None = None,
                  prices: dict[str, float] | None = None) -> bool:
        """Roll the daily loss tracker to a new date. Returns True when rolled."""
        today = _today_iso(today)
        day = account.get("day") or {}
        if day.get("date") == today:
            return False
        prior = account.get("last_equity")
        if prior is None or float(prior) <= 0:
            prior = self.equity(account, prices)
        account["day"] = {"date": today, "start_equity": round(float(prior), 6)}
        return True

    def end_day(self, account: dict[str, Any], prices: dict[str, float] | None = None) -> None:
        """Save the current equity as the reference for the next day's loss limit."""
        account["last_equity"] = round(self.equity(account, prices), 6)

    def _touch(self, account: dict[str, Any], prices: dict[str, float] | None = None) -> None:
        account["last_equity"] = round(self.equity(account, prices), 6)

    def daily_loss_pct(self, account: dict[str, Any], prices: dict[str, float] | None = None) -> float:
        start = float((account.get("day") or {}).get("start_equity") or 0.0)
        if start <= 0:
            return 0.0
        current = self.equity(account, prices)
        return (current - start) / start * 100.0

    def daily_loss_reached(self, account: dict[str, Any], prices: dict[str, float] | None = None) -> bool:
        limit = self.rules()["daily_loss_limit_pct"]
        return self.daily_loss_pct(account, prices) <= -limit + 1e-9

    def check_new_buy(self, account: dict[str, Any], symbol: str, amount: float, price: float,
                      rules: dict[str, float] | None = None, prices: dict[str, float] | None = None,
                      today: str | None = None) -> tuple[bool, str, float]:
        """Check all strict buy rules. Returns (allowed, message, stop_price)."""
        rules = rules or self.rules()
        if amount < 1.0:
            return False, "The order amount must be at least $1.00.", 0.0
        marks = dict(prices or {})
        marks.setdefault(symbol, float(price))
        equity = self.equity(account, marks)
        if equity <= 0:
            return False, "The account has no value left to trade.", 0.0
        self.start_day(account, today, marks)
        if self.daily_loss_reached(account, marks):
            return False, (
                f"Daily loss limit reached ({rules['daily_loss_limit_pct']:g}%). New buys are blocked for the rest of today. "
                "Do not trade to win it back. Selling to reduce risk is still allowed."
            ), 0.0
        positions = account.get("positions") or {}
        existing = positions.get(symbol)
        existing_qty = float(existing.get("qty", 0.0)) if existing else 0.0
        existing_value = existing_qty * price
        proposed = existing_value + amount
        max_position_value = equity * rules["max_position_pct"] / 100.0
        if proposed > max_position_value + 0.01:
            room = max(0.0, max_position_value - existing_value)
            return False, (
                f"Position limit: {symbol} would be {proposed / equity * 100:.1f}% of the portfolio, above the "
                f"{rules['max_position_pct']:g}% rule. The most you can add now is {money(room)}. No money is moved."
            ), 0.0
        other_invested = sum(
            float(p.get("qty", 0.0)) * float(marks.get(sym) or p.get("avg_price") or 0.0)
            for sym, p in positions.items() if sym != symbol
        )
        total_invested = other_invested + proposed
        max_invested = equity * rules["max_invested_pct"] / 100.0
        if total_invested > max_invested + 0.01:
            room = max(0.0, max_invested - other_invested - existing_value)
            return False, (
                f"Invested limit: total invested would be {total_invested / equity * 100:.1f}%, above the "
                f"{rules['max_invested_pct']:g}% rule. The most you can add now is {money(room)}. No money is moved."
            ), 0.0
        if amount > float(account.get("cash", 0.0)) + 0.005:
            return False, f"Not enough practice cash. Available: {money(float(account.get('cash', 0.0)))}.", 0.0
        stop_price = round(price * (1.0 - rules["stop_loss_pct"] / 100.0), 6)
        return True, "", stop_price

    # ---------- orders ----------
    def buy(self, symbol: str, amount: float, reason: str, price: float | None = None,
            today: str | None = None, journal: bool = True) -> dict[str, Any]:
        clean = normalize_symbol(symbol)
        cleaned_reason = validate_reason(reason, "buy")
        try:
            amount = float(str(amount).replace(",", "").replace("$", ""))
        except (TypeError, ValueError) as exc:
            raise TradingError("The buy amount must be a number, like 500 or 1000.") from exc
        if amount <= 0 or amount != amount or amount in (float("inf"),):
            raise TradingError("The buy amount must be more than zero.")
        account = self.load()
        rules = self.rules()
        if price is None:
            price = fresh_price(clean, self.price_fn)
        price = float(price)
        if price <= 0:
            raise TradingError("The price was not valid.")
        ok, message, stop_price = self.check_new_buy(account, clean, amount, price, rules, today=today)
        if not ok:
            raise TradingError(message)
        today_s = _today_iso(today)
        qty = amount / price
        positions = account["positions"]
        stamp = _now_iso()
        if clean in positions:
            pos = positions[clean]
            old_qty = float(pos["qty"])
            old_avg = float(pos["avg_price"])
            new_qty = old_qty + qty
            new_avg = (old_qty * old_avg + qty * price) / new_qty
            pos["qty"] = round(new_qty, 8)
            pos["avg_price"] = round(new_avg, 6)
            pos["stop_loss"] = round(new_avg * (1.0 - rules["stop_loss_pct"] / 100.0), 6)
            pos["thesis"] = (str(pos.get("thesis", "")) + " | " + cleaned_reason)[-700:]
            pos["updated"] = stamp
        else:
            positions[clean] = {
                "symbol": clean,
                "qty": round(qty, 8),
                "avg_price": round(price, 6),
                "stop_loss": stop_price,
                "opened": today_s,
                "updated": stamp,
                "thesis": cleaned_reason,
            }
        account["cash"] = round(float(account["cash"]) - amount, 6)
        account["last_prices"][clean] = price
        trade = {
            "id": account["next_trade_id"],
            "date": today_s,
            "timestamp": stamp,
            "kind": "paper",
            "side": "buy",
            "symbol": clean,
            "qty": round(qty, 8),
            "price": round(price, 6),
            "amount": round(amount, 2),
            "reason": cleaned_reason,
            "stop_loss": positions[clean]["stop_loss"],
            "realized_pnl": None,
        }
        account["next_trade_id"] += 1
        account["trades"].append(trade)
        self._touch(account)
        self.save(account)
        if journal:
            append_journal(self.data_dir, trade)
        return trade

    def sell(self, symbol: str, qty: Any = "all", reason: str = "", price: float | None = None,
             today: str | None = None, side: str = "sell", journal: bool = True) -> dict[str, Any]:
        clean = normalize_symbol(symbol)
        cleaned_reason = validate_reason(reason, "sell")
        account = self.load()
        pos = account["positions"].get(clean)
        if not pos:
            raise TradingError(f"You do not hold a practice position in {clean}.")
        held = float(pos.get("qty", 0.0))
        if qty is None or str(qty).strip().lower() in {"all", "max", "everything"}:
            sell_qty = held
        else:
            try:
                sell_qty = float(str(qty).replace(",", ""))
            except (TypeError, ValueError) as exc:
                raise TradingError("Use a number of shares, or 'all'.") from exc
        if sell_qty <= 0 or sell_qty != sell_qty:
            raise TradingError("The sell quantity must be more than zero.")
        if sell_qty > held + 1e-8:
            raise TradingError(f"You only hold {held:g} of {clean} in the practice account.")
        sell_qty = min(sell_qty, held)
        if price is None:
            price = fresh_price(clean, self.price_fn)
        price = float(price)
        if price <= 0:
            raise TradingError("The price was not valid.")
        today_s = _today_iso(today)
        stamp = _now_iso()
        proceeds = sell_qty * price
        avg = float(pos.get("avg_price", 0.0))
        realized = (price - avg) * sell_qty
        account["cash"] = round(float(account["cash"]) + proceeds, 6)
        account["realized_pnl"] = round(float(account.get("realized_pnl", 0.0)) + realized, 6)
        remaining = held - sell_qty
        if remaining <= 1e-8:
            del account["positions"][clean]
        else:
            pos["qty"] = round(remaining, 8)
            pos["updated"] = stamp
        account["last_prices"][clean] = price
        remaining_marks = self.mark_prices(account)
        trade = {
            "id": account["next_trade_id"],
            "date": today_s,
            "timestamp": stamp,
            "kind": "paper",
            "side": side if side in {"sell", "stop"} else "sell",
            "symbol": clean,
            "qty": round(sell_qty, 8),
            "price": round(price, 6),
            "amount": round(proceeds, 2),
            "reason": cleaned_reason,
            "stop_loss": float(pos.get("stop_loss")) if clean in account["positions"] else None,
            "realized_pnl": round(realized, 6),
        }
        account["next_trade_id"] += 1
        account["trades"].append(trade)
        self._touch(account, remaining_marks)
        self.save(account)
        if journal:
            append_journal(self.data_dir, trade)
        return trade

    def execute_stop(self, symbol: str, fill_price: float, today: str | None = None,
                     detail: str = "") -> dict[str, Any]:
        """Sell the full paper position after a stop-loss trigger. Used by training."""
        reason = "Stop-loss triggered" + (f": {detail}" if detail else "") + "."
        return self.sell(symbol, "all", reason, price=fill_price, today=today, side="stop", journal=False)

    def reset(self, today: str | None = None) -> dict[str, Any]:
        """Archive the current practice account and start again with fake money."""
        folder = _trading_dir(self.data_dir)
        path = folder / PAPER_FILENAME
        if path.exists():
            backup = folder / f"paper-backup-{datetime.now().strftime('%Y%m%d-%H%M%S')}.json"
            counter = 2
            while backup.exists():
                backup = folder / f"paper-backup-{datetime.now().strftime('%Y%m%d-%H%M%S')}-{counter}.json"
                counter += 1
            shutil.copy2(path, backup)
        account = default_account(DEFAULT_START_CASH, today)
        self.save(account)
        return account

    def update_marks(self, prices: dict[str, float]) -> dict[str, Any]:
        account = self.load()
        for symbol, price in prices.items():
            if price and float(price) > 0:
                account["last_prices"][symbol] = float(price)
        self._touch(account)
        self.save(account)
        return account

    def reset_journal(self) -> None:
        for name in (BROKER_JOURNAL,):
            path = _trading_dir(self.data_dir) / name
            if path.exists():
                path.unlink()


def append_journal(data_dir: Path | None, trade: dict[str, Any]) -> None:
    folder = _trading_dir(data_dir)
    with (folder / "journal.jsonl").open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(trade, ensure_ascii=True) + "\n")


def append_broker_journal(data_dir: Path | None, record: dict[str, Any]) -> None:
    folder = _trading_dir(data_dir)
    entry = {"timestamp": _now_iso(), **record}
    with (folder / BROKER_JOURNAL).open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(entry, ensure_ascii=True) + "\n")


def load_broker_journal(data_dir: Path | None, limit: int = 20) -> list[dict[str, Any]]:
    path = _trading_dir(data_dir) / BROKER_JOURNAL
    if not path.is_file():
        return []
    rows: list[dict[str, Any]] = []
    try:
        for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
            line = line.strip()
            if not line:
                continue
            try:
                value = json.loads(line)
            except json.JSONDecodeError:
                continue
            if isinstance(value, dict):
                rows.append(value)
    except OSError:
        return []
    return rows[-limit:]


def format_dashboard(account: dict[str, Any], rules: dict[str, float] | None = None,
                     marks: dict[str, float] | None = None) -> str:
    rules = rules or {key: float(spec["default"]) for key, spec in RULE_DEFS.items()}
    marks = marks or {}
    positions = account.get("positions") or {}
    invested = _positions_value(account, marks)
    equity = float(account.get("cash", 0.0)) + invested
    start = float(account.get("starting_cash", DEFAULT_START_CASH))
    total_return = (equity - start) / start * 100.0 if start > 0 else 0.0
    day = account.get("day") or {}
    day_start = float(day.get("start_equity") or 0.0)
    day_pct = (equity - day_start) / day_start * 100.0 if day_start > 0 else 0.0
    unrealized = 0.0
    lines = [
        "**Practice (paper) account** - fake money, real prices when online",
        f"Total value: {money(equity)} | Cash: {money(float(account.get('cash', 0.0)))} | Invested: {money(invested)}",
        f"Total return since start: {total_return:+.2f}% | Realized profit/loss: {money(float(account.get('realized_pnl', 0.0)))}",
        f"Today vs day start ({day.get('date', 'n/a')}): {day_pct:+.2f}% | Daily loss limit: -{rules['daily_loss_limit_pct']:g}%",
        "",
    ]
    if not positions:
        lines.append("No open practice positions. Use /trade buy SYMBOL AMOUNT your reason... to open one.")
    else:
        lines.append("Positions:")
        lines.append("  Symbol   Qty        Avg price    Last/held price   Value        P/L        Stop-loss")
        for sym in sorted(positions):
            pos = positions[sym]
            qty = float(pos.get("qty", 0.0))
            avg = float(pos.get("avg_price", 0.0))
            mark = float(marks.get(sym) or (account.get("last_prices") or {}).get(sym) or avg)
            value = qty * mark
            pnl = (mark - avg) * qty
            unrealized += pnl
            stop = float(pos.get("stop_loss") or 0.0)
            lines.append(
                f"  {sym:<8} {qty:<10.4f} {money(avg):<12} {money(mark):<16} {money(value):<12} "
                f"{pnl:+,.2f}   {money(stop)}"
            )
        lines.append("")
        lines.append(f"Unrealized profit/loss at last marks: {money(unrealized)}")
        lines.append("Reasons on file:")
        for sym in sorted(positions):
            thesis = str(positions[sym].get("thesis", ""))[:180]
            lines.append(f"- {sym}: {thesis}")
    lines.extend([
        "",
        f"Rules: max {rules['max_position_pct']:g}% per position, {rules['stop_loss_pct']:g}% stop-loss, "
        f"{rules['daily_loss_limit_pct']:g}% daily loss block, max {rules['max_invested_pct']:g}% invested.",
        "Change rules with: /trade rules set max_position 10 stop_loss 8 daily_loss 3",
        "Practice only. No real money moves. A stop-loss limits losses only if the order fills; prices can gap through it.",
    ])
    return "\n".join(lines)


def format_history(trades: list[dict[str, Any]], limit: int = 10) -> str:
    if not trades:
        return "No practice trades yet. A trade needs a written reason and follows the risk rules."
    shown = trades[-limit:]
    lines = [f"**Last {len(shown)} practice trade(s)** (newest last)"]
    for trade in shown:
        side = str(trade.get("side", "?")).upper()
        pnl = trade.get("realized_pnl")
        pnl_text = f" | realized {float(pnl):+,.2f}" if pnl is not None else ""
        lines.append(
            f"#{trade.get('id', '?')} {trade.get('date', '')} {side} {trade.get('symbol', '')} "
            f"{float(trade.get('qty', 0)):g} @ {money(float(trade.get('price', 0)))}{pnl_text}"
        )
        lines.append(f"   Reason: {trade.get('reason', '')}")
    lines.append("")
    lines.append("Every order is logged locally. Reasons are learning notes, not proof that a trade will work.")
    return "\n".join(lines)
