"""Optional own-account Alpaca connection. Keys stay on this computer.

Paper keys are used first. Real-money orders need live keys, real-money mode
turned on by the user with a typed confirmation, a per-order confirmation,
and the local real-order dollar limit. Ghost's accounts and keys are never
included, and no keys are ever printed, logged, or written to the repository.
"""

from __future__ import annotations

import json
import re
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any, Callable

from . import trading
from .private import load_private, private_dir, save_private

PAPER_BASE = "https://paper-api.alpaca.markets"
LIVE_BASE = "https://api.alpaca.markets"
REAL_PHRASE = "ENABLE REAL TRADING"
CONFIRM_PHRASE = "CONFIRM"
TIMEOUT = 15
BROKER_SYMBOL_RE = re.compile(r"^[A-Z]{1,6}(?:\.[A-Z])?$")
KEY_RE = re.compile(r"^[A-Za-z0-9_\-]{3,128}$")


class AlpacaError(Exception):
    """A friendly Alpaca error that never contains secret values."""


def _store_path(data_dir: Path | None) -> Path:
    folder = Path(data_dir) if data_dir else trading.ensure_data_dir()
    return private_dir(folder) / "alpaca.json"


def _empty_store() -> dict[str, Any]:
    return {"paper": None, "live": None, "real_enabled": False}


def load_store(data_dir: Path | None) -> dict[str, Any]:
    raw = load_private(_store_path(data_dir), None)
    store = _empty_store()
    if isinstance(raw, dict):
        for kind in ("paper", "live"):
            value = raw.get(kind)
            if isinstance(value, dict) and value.get("key_id") and value.get("secret_key"):
                store[kind] = {"key_id": str(value["key_id"]), "secret_key": str(value["secret_key"])}
        store["real_enabled"] = bool(raw.get("real_enabled")) and bool(store["live"])
    return store


def _save_store(data_dir: Path | None, store: dict[str, Any]) -> None:
    save_private(_store_path(data_dir), store)


def mask_key(value: str) -> str:
    clean = str(value or "")
    if len(clean) <= 6:
        return "..." if clean else "(none)"
    return clean[:4] + "..." + clean[-2:]


def save_keys(data_dir: Path | None, kind: str, key_id: str, secret_key: str) -> dict[str, str]:
    if kind not in {"paper", "live"}:
        raise AlpacaError("Key type must be paper or live.")
    key_clean = (key_id or "").strip()
    secret_clean = (secret_key or "").strip()
    if not KEY_RE.match(key_clean):
        raise AlpacaError("That API key ID does not look right. Copy both values from your own Alpaca dashboard.")
    if not KEY_RE.match(secret_clean):
        raise AlpacaError("That API secret does not look right. Copy both values from your own Alpaca dashboard.")
    store = load_store(data_dir)
    store[kind] = {"key_id": key_clean, "secret_key": secret_clean}
    if kind == "live":
        store["real_enabled"] = False
    _save_store(data_dir, store)
    return {"kind": kind, "key_id_masked": mask_key(key_clean)}


def remove_keys(data_dir: Path | None, kind: str | None = None) -> None:
    store = load_store(data_dir)
    if kind in {"paper", "live"}:
        store[kind] = None
        if kind == "live":
            store["real_enabled"] = False
    else:
        store = _empty_store()
    _save_store(data_dir, store)


def has_keys(data_dir: Path | None, kind: str) -> bool:
    return bool(load_store(data_dir).get(kind))


def real_enabled(data_dir: Path | None) -> bool:
    store = load_store(data_dir)
    return bool(store.get("real_enabled")) and bool(store.get("live"))


def set_real_enabled(data_dir: Path | None, enabled: bool, phrase: str = "") -> bool:
    store = load_store(data_dir)
    if enabled:
        if not store.get("live"):
            raise AlpacaError("Save your own Alpaca live keys first with /trade real keys. Real mode stays off until then.")
        if (phrase or "").strip() != REAL_PHRASE:
            raise AlpacaError("Real-money mode was not turned on. The exact confirmation phrase was not entered.")
        store["real_enabled"] = True
    else:
        store["real_enabled"] = False
    _save_store(data_dir, store)
    return bool(store["real_enabled"])


def keys_summary(data_dir: Path | None) -> str:
    store = load_store(data_dir)
    lines = ["**Broker connection (your own Alpaca account)**"]
    if store.get("paper"):
        lines.append(f"- Paper keys saved on this computer: {mask_key(store['paper']['key_id'])}")
    else:
        lines.append("- Paper keys: not saved. Use /trade connect (free Alpaca paper account, no real money).")
    if store.get("live"):
        lines.append(f"- Live keys saved on this computer: {mask_key(store['live']['key_id'])}")
    else:
        lines.append("- Live keys: not saved. Real trading stays off until you add your own live keys and turn it on.")
    lines.append(f"- Real-money mode: {'ON' if real_enabled(data_dir) else 'OFF'}")
    lines.append("- Keys are stored only in data/private/alpaca.json on this computer. They are never shown, committed, or sent to Ghost or Moon Buff.")
    return "\n".join(lines)


def validate_broker_symbol(symbol: str) -> str:
    clean = trading.normalize_symbol(symbol)
    if trading.is_crypto(clean) or not BROKER_SYMBOL_RE.match(clean):
        raise AlpacaError("Broker orders support US stocks and ETFs only. Use /trade buy or /trade sell for crypto in the practice account.")
    return clean


class AlpacaClient:
    """Small standard-library Alpaca Trading API client."""

    def __init__(self, kind: str, key_id: str, secret_key: str,
                 transport: Callable[[str, str, dict[str, str], Any], Any] | None = None,
                 timeout: float = TIMEOUT) -> None:
        if kind not in {"paper", "live"}:
            raise AlpacaError("Account type must be paper or live.")
        self.kind = kind
        self.base = PAPER_BASE if kind == "paper" else LIVE_BASE
        self._key_id = key_id
        self._secret_key = secret_key
        self._transport = transport
        self.timeout = timeout

    def _headers(self) -> dict[str, str]:
        return {
            "APCA-API-KEY-ID": self._key_id,
            "APCA-API-SECRET-KEY": self._secret_key,
            "Accept": "application/json",
            "Content-Type": "application/json",
            "User-Agent": "StocksCryptoMentor/1.1 (educational)",
        }

    def request(self, method: str, path: str, payload: Any = None) -> Any:
        if not path.startswith("/"):
            raise AlpacaError("Invalid API path.")
        url = self.base + path
        headers = self._headers()
        if self._transport is not None:
            try:
                return self._transport(method.upper(), url, headers, payload)
            except AlpacaError:
                raise
            except Exception as exc:  # noqa: BLE001
                raise AlpacaError("Could not reach Alpaca. Check your internet connection and try again.") from exc
        body = json.dumps(payload).encode("utf-8") if payload is not None else None
        request = urllib.request.Request(url, data=body, headers=headers, method=method.upper())
        try:
            with urllib.request.urlopen(request, timeout=self.timeout) as response:
                raw = response.read(2_000_000)
            if not raw:
                return None
            return json.loads(raw.decode("utf-8", "replace"))
        except urllib.error.HTTPError as exc:
            detail = ""
            try:
                error_body = exc.read(500_000).decode("utf-8", "replace")
                parsed = json.loads(error_body)
                detail = str(parsed.get("message") or parsed.get("error") or "")[:240]
            except Exception:  # noqa: BLE001
                detail = ""
            if exc.code in (401, 403):
                raise AlpacaError(
                    "Alpaca did not accept those API keys. Check that the key type (paper or live) matches the account."
                ) from exc
            if exc.code == 422:
                raise AlpacaError(f"Alpaca rejected the order: {detail or 'the order was not valid.'}") from exc
            if exc.code == 429:
                raise AlpacaError("Alpaca is busy right now. Wait a minute and try again.") from exc
            raise AlpacaError(f"Alpaca returned an error (code {exc.code}). Try again later.") from exc
        except urllib.error.URLError as exc:
            raise AlpacaError("Could not reach Alpaca. Check your internet connection and try again.") from exc
        except TimeoutError as exc:
            raise AlpacaError("Alpaca did not answer in time. Check your internet connection and try again.") from exc
        except Exception as exc:  # noqa: BLE001
            raise AlpacaError("Could not read the response from Alpaca. Try again later.") from exc

    def account(self) -> dict[str, Any]:
        data = self.request("GET", "/v2/account")
        if not isinstance(data, dict):
            raise AlpacaError("Alpaca did not return account information.")
        return data

    def positions(self) -> list[dict[str, Any]]:
        data = self.request("GET", "/v2/positions")
        if not isinstance(data, list):
            return []
        return [row for row in data if isinstance(row, dict)]

    def submit_order(self, payload: dict[str, Any]) -> dict[str, Any]:
        data = self.request("POST", "/v2/orders", payload)
        if not isinstance(data, dict):
            raise AlpacaError("Alpaca did not return an order confirmation.")
        return data


def _client_for(data_dir: Path | None, kind: str,
                transport: Callable[[str, str, dict[str, str], Any], Any] | None = None) -> AlpacaClient:
    store = load_store(data_dir)
    keys = store.get(kind)
    if not keys:
        if kind == "paper":
            raise AlpacaError("No Alpaca paper keys are saved. Use /trade connect to add your own free paper keys.")
        raise AlpacaError("No Alpaca live keys are saved. Use /trade real keys if you choose to connect a live account.")
    return AlpacaClient(kind, keys["key_id"], keys["secret_key"], transport=transport)


def fetch_positions(data_dir: Path | None, kind: str = "paper",
                    transport: Callable[[str, str, dict[str, str], Any], Any] | None = None) -> list[dict[str, Any]]:
    """Read positions from the user's own Alpaca account. Never places an order."""
    if kind == "live" and not real_enabled(data_dir):
        raise AlpacaError("Real-money mode is OFF. Turn it on yourself with /trade real on first.")
    return _client_for(data_dir, kind, transport=transport).positions()


def _fmt(value: Any) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return 0.0


def format_account(account: dict[str, Any], kind: str) -> str:
    equity = _fmt(account.get("equity"))
    last = _fmt(account.get("last_equity"))
    change = (equity - last) / last * 100.0 if last > 0 else 0.0
    title = "**Alpaca PAPER account** (fake money)" if kind == "paper" else "**Alpaca LIVE account** (REAL money)"
    lines = [
        title,
        f"Status: {account.get('status', 'unknown')} | Account: {account.get('account_number', 'hidden')}",
        f"Equity: {trading.money(equity)} | Cash: {trading.money(_fmt(account.get('cash')))} | Buying power: {trading.money(_fmt(account.get('buying_power')))}",
        f"Today vs previous close: {change:+.2f}%",
    ]
    if kind == "live":
        lines.append("REAL MONEY IS AT RISK. Market orders can fill at a different price. The mentor does not promise profits.")
    else:
        lines.append("Paper account: orders are simulated by Alpaca with fake money.")
    return "\n".join(lines)


def format_positions(positions: list[dict[str, Any]], kind: str) -> str:
    if not positions:
        return "No open broker positions."
    lines = ["**Broker positions**" + (" (LIVE - real money)" if kind == "live" else " (paper)")]
    for pos in positions:
        symbol = pos.get("symbol", "?")
        qty = _fmt(pos.get("qty"))
        avg = _fmt(pos.get("avg_entry_price"))
        price = _fmt(pos.get("current_price"))
        mv = _fmt(pos.get("market_value"))
        pnl = _fmt(pos.get("unrealized_pl"))
        pct = _fmt(pos.get("unrealized_plpc")) * 100.0
        sign = "+" if pnl >= 0 else "-"
        lines.append(
            f"- {symbol}: {qty:g} shares @ avg {trading.money(avg)}, now {trading.money(price)}, "
            f"value {trading.money(mv)}, P/L {sign}{trading.money(abs(pnl))} ({pct:+.2f}%)"
        )
    return "\n".join(lines)


def get_account_summary(data_dir: Path | None, kind: str = "paper",
                        transport: Callable[[str, str, dict[str, str], Any], Any] | None = None) -> str:
    if kind == "live" and not real_enabled(data_dir):
        raise AlpacaError("Real-money mode is OFF. Turn it on yourself with /trade real on first.")
    client = _client_for(data_dir, kind, transport=transport)
    account = client.account()
    positions = client.positions()
    return format_account(account, kind) + "\n\n" + format_positions(positions, kind)


def precheck_broker_order(client: AlpacaClient, kind: str, side: str, symbol: str, size: Any,
                          reason: str, rules: dict[str, float]) -> dict[str, Any]:
    """Apply local risk rules to a broker order before sending anything."""
    if side not in {"buy", "sell"}:
        raise AlpacaError("Order side must be buy or sell.")
    clean = validate_broker_symbol(symbol)
    reason_clean = trading.validate_reason(reason, "order")
    account = client.account()
    positions = client.positions()
    if account.get("trading_blocked") or account.get("account_blocked") or account.get("status") == "ACCOUNT_CLOSED":
        raise AlpacaError("Alpaca reports that this account cannot trade right now.")
    equity = _fmt(account.get("equity"))
    last_equity = _fmt(account.get("last_equity"))
    existing = next((p for p in positions if str(p.get("symbol", "")).upper() == clean), None)
    held_qty = _fmt(existing.get("qty")) if existing else 0.0
    existing_value = abs(_fmt(existing.get("market_value"))) if existing else 0.0

    if side == "buy":
        try:
            amount = float(str(size).replace(",", "").replace("$", ""))
        except (TypeError, ValueError) as exc:
            raise AlpacaError("The buy amount must be a number, like 100 or 250.") from exc
        if amount < 1.0 or amount != amount or amount == float("inf"):
            raise AlpacaError("The buy amount must be at least $1.00.")
        if kind == "live" and amount > rules["real_order_limit_usd"] + 0.001:
            raise AlpacaError(
                f"Real-order limit: {trading.money(amount)} is above your local limit of "
                f"{trading.money(rules['real_order_limit_usd'])}. If you really want a larger order, raise it yourself with "
                "/trade rules set real_order_limit AMOUNT. No real-money order was sent."
            )
        if equity <= 0:
            raise AlpacaError("The Alpaca account has no equity available for risk checks.")
        if last_equity > 0 and equity <= last_equity * (1.0 - rules["daily_loss_limit_pct"] / 100.0) + 1e-9:
            raise AlpacaError(
                f"Daily loss limit reached on the Alpaca account ({rules['daily_loss_limit_pct']:g}%). "
                "New buys are blocked for today. No order was sent."
            )
        proposed = existing_value + amount
        max_position_value = equity * rules["max_position_pct"] / 100.0
        if proposed > max_position_value + 0.01:
            room = max(0.0, max_position_value - existing_value)
            raise AlpacaError(
                f"Position limit: {clean} would be {proposed / equity * 100:.1f}% of the account, above the "
                f"{rules['max_position_pct']:g}% rule. The most you can add is {trading.money(room)}. No order was sent."
            )
        other_invested = sum(abs(_fmt(p.get("market_value"))) for p in positions
                             if str(p.get("symbol", "")).upper() != clean)
        total_invested = other_invested + proposed
        max_invested = equity * rules["max_invested_pct"] / 100.0
        if total_invested > max_invested + 0.01:
            room = max(0.0, max_invested - other_invested - existing_value)
            raise AlpacaError(
                f"Invested limit: total invested would be {total_invested / equity * 100:.1f}%, above the "
                f"{rules['max_invested_pct']:g}% rule. The most you can add is {trading.money(room)}. No order was sent."
            )
        buying_power = _fmt(account.get("buying_power"))
        if amount > buying_power + 0.01:
            raise AlpacaError(f"Alpaca buying power is {trading.money(buying_power)}, which is less than this order. No order was sent.")
        return {
            "kind": kind, "side": "buy", "symbol": clean, "notional": round(amount, 2),
            "qty": None, "reason": reason_clean, "ref_price": existing_value / held_qty if existing and held_qty else 0.0,
        }

    # Sell orders reduce risk and are allowed even when the daily loss limit is hit.
    if not existing or held_qty <= 0:
        raise AlpacaError(f"You do not hold {clean} in this Alpaca account.")
    if size is None or str(size).strip().lower() in {"all", "max", "everything", ""}:
        qty = held_qty
    else:
        try:
            qty = float(str(size).replace(",", ""))
        except (TypeError, ValueError) as exc:
            raise AlpacaError("Use a number of shares, or 'all'.") from exc
        if qty <= 0 or qty != qty:
            raise AlpacaError("The sell quantity must be more than zero.")
        if qty > held_qty + 1e-8:
            raise AlpacaError(f"You only hold {held_qty:g} shares of {clean} in this Alpaca account.")
        qty = min(qty, held_qty)
    return {
        "kind": kind, "side": "sell", "symbol": clean, "notional": None,
        "qty": round(qty, 6), "reason": reason_clean,
        "ref_price": _fmt(existing.get("current_price")),
    }


def _format_qty(value: float) -> str:
    text = f"{float(value):.6f}".rstrip("0").rstrip(".")
    return text or "0"


def _order_summary(order: dict[str, Any], rules: dict[str, float]) -> str:
    kind = order["kind"]
    if kind == "live":
        header = "REAL-MONEY ORDER - LIVE ALPACA ACCOUNT"
    else:
        header = "Alpaca PAPER order (fake money)"
    if order["side"] == "buy":
        action = f"BUY {trading.money(order['notional'])} of {order['symbol']} at market"
    else:
        action = f"SELL {_format_qty(order['qty'])} shares of {order['symbol']} at market"
    lines = [header, action, f"Reason on file: {order['reason']}"]
    if kind == "live":
        lines.extend([
            f"Your real-order limit is {trading.money(rules['real_order_limit_usd'])} per buy.",
            "Market orders can fill at a different price. The mentor is not a broker or adviser and does not promise profits.",
            f"Type {CONFIRM_PHRASE} to send this real-money order, or anything else to cancel.",
        ])
    else:
        lines.append(f"Type {CONFIRM_PHRASE} to send this paper order, or anything else to cancel.")
    return "\n".join(lines)


def execute_broker_order(data_dir: Path | None, kind: str, side: str, symbol: str, size: Any,
                         reason: str, confirm_fn: Callable[[str], Any] | None = None,
                         transport: Callable[[str, str, dict[str, str], Any], Any] | None = None,
                         client: AlpacaClient | None = None,
                         rules: dict[str, float] | None = None) -> dict[str, Any]:
    """Validate, confirm, and send one paper or real Alpaca order."""
    if kind not in {"paper", "live"}:
        raise AlpacaError("Account type must be paper or live.")
    store = load_store(data_dir)
    if not store.get(kind):
        if kind == "paper":
            raise AlpacaError("No Alpaca paper keys are saved. Use /trade connect to add your own free paper keys.")
        raise AlpacaError("No Alpaca live keys are saved. Use /trade real keys first.")
    if kind == "live" and not store.get("real_enabled"):
        raise AlpacaError("Real-money mode is OFF. Turn it on yourself with /trade real on. No real-money order was sent.")
    active_client = client or AlpacaClient(kind, store[kind]["key_id"], store[kind]["secret_key"], transport=transport)
    rules = rules or trading.load_rules(data_dir)
    order = precheck_broker_order(active_client, kind, side, symbol, size, reason, rules)
    summary = _order_summary(order, rules)
    if kind == "live" and confirm_fn is None:
        raise AlpacaError("Real-money orders need an explicit typed confirmation. No real-money order was sent.")
    if confirm_fn is not None:
        answer = confirm_fn(summary)
        confirmed = answer is True or str(answer).strip().upper() == CONFIRM_PHRASE
        if not confirmed:
            raise AlpacaError("Order cancelled. Nothing was sent.")
    payload: dict[str, Any] = {
        "symbol": order["symbol"],
        "side": order["side"],
        "type": "market",
        "time_in_force": "day",
    }
    if order["side"] == "buy":
        payload["notional"] = f"{order['notional']:.2f}"
    else:
        payload["qty"] = _format_qty(order["qty"])
    response = active_client.submit_order(payload)
    record = {
        "kind": kind,
        "side": order["side"],
        "symbol": order["symbol"],
        "notional": order["notional"],
        "qty": order["qty"],
        "reason": order["reason"],
        "order_id": response.get("id", ""),
        "status": response.get("status", "submitted"),
        "real_confirmed": kind == "live",
    }
    trading.append_broker_journal(data_dir, record)
    record["summary"] = summary
    record["response"] = response
    return record


def format_broker_result(record: dict[str, Any]) -> str:
    kind = "LIVE (real money)" if record.get("kind") == "live" else "Alpaca paper"
    side = str(record.get("side", "")).upper()
    symbol = record.get("symbol", "")
    if side == "BUY":
        detail = f"BUY {trading.money(float(record.get('notional') or 0))} of {symbol} at market"
    else:
        detail = f"SELL {_format_qty(float(record.get('qty') or 0))} shares of {symbol} at market"
    lines = [
        f"Order sent to {kind}: {detail}",
        f"Status: {record.get('status', 'submitted')} | Order ID: {record.get('order_id', 'n/a')}",
        f"Reason on file: {record.get('reason', '')}",
        "A market order can fill at a different price. Check your Alpaca account for the fill.",
    ]
    if record.get("kind") == "live":
        lines.append("REAL MONEY: this order was sent only after you enabled real mode and typed CONFIRM.")
    return "\n".join(lines)
