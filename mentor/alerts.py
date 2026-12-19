"""Buy and sell alerts: market check, local SMTP email, and desktop fallback.

Alerts always go to the friend's own email address, never to Ghost's inbox.
SMTP passwords are stored only in data/private/alerts.json on this computer.
The desktop fallback and the local alert file work with no email setup.
"""

from __future__ import annotations

import base64
import json
import os
import platform as platform_mod
import re
import shutil
import smtplib
import subprocess
import sys
import xml.sax.saxutils
from datetime import date, datetime, timezone
from email.message import EmailMessage
from pathlib import Path
from typing import Any, Callable

from . import CONTACT_EMAIL, REPO_URL, alpaca, live, research, trading
from . import watchlist as watch_mod
from .paths import APP_DIR, ensure_data_dir
from .private import load_private, private_dir, save_private
from .storage import load_json, save_json

EMAIL_RE = re.compile(r"^[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}$")
TASK_NAME = "StocksCryptoMentorAlerts"
CHECK_INTERVAL_MINUTES = 30
BLOCKED_ALERT_ADDRESSES = {CONTACT_EMAIL.strip().lower()}
DEFAULT_SETTINGS: dict[str, Any] = {
    "email": "",
    "smtp_host": "",
    "smtp_port": 587,
    "smtp_user": "",
    "smtp_password": "",
    "smtp_security": "starttls",
    "desktop_enabled": True,
}


class AlertError(Exception):
    """A friendly alert error that never contains a password."""


# ---------- settings ----------
def _settings_path(data_dir: Path | None) -> Path:
    folder = Path(data_dir) if data_dir else ensure_data_dir()
    return private_dir(folder) / "alerts.json"


def alerts_dir(data_dir: Path | None = None) -> Path:
    folder = (Path(data_dir) if data_dir else ensure_data_dir()) / "alerts"
    folder.mkdir(parents=True, exist_ok=True)
    return folder


def validate_alert_email(address: str) -> str:
    clean = (address or "").strip()
    if not clean or not EMAIL_RE.match(clean):
        raise AlertError("That email address does not look right. Use your own email, like name@example.net.")
    if clean.lower() in BLOCKED_ALERT_ADDRESSES:
        raise AlertError(
            "Alerts must go to your own email address, never to Moon Buff's feedback inbox. Please use your own email."
        )
    return clean


def load_alert_settings(data_dir: Path | None) -> dict[str, Any]:
    raw = load_private(_settings_path(data_dir), None)
    settings = dict(DEFAULT_SETTINGS)
    if isinstance(raw, dict):
        for key in settings:
            if key in raw:
                settings[key] = raw[key]
    try:
        settings["smtp_port"] = int(settings.get("smtp_port") or 587)
    except (TypeError, ValueError):
        settings["smtp_port"] = 587
    settings["email"] = str(settings.get("email") or "").strip()
    settings["smtp_host"] = str(settings.get("smtp_host") or "").strip()
    settings["smtp_user"] = str(settings.get("smtp_user") or "").strip()
    settings["smtp_password"] = str(settings.get("smtp_password") or "")
    if settings.get("smtp_security") not in {"starttls", "ssl", "none"}:
        settings["smtp_security"] = "starttls"
    settings["desktop_enabled"] = bool(settings.get("desktop_enabled", True))
    return settings


def save_alert_settings(data_dir: Path | None, settings: dict[str, Any]) -> dict[str, Any]:
    cleaned = dict(DEFAULT_SETTINGS)
    for key in cleaned:
        if key in settings:
            cleaned[key] = settings[key]
    cleaned["email"] = str(cleaned.get("email") or "").strip()
    if cleaned["email"]:
        cleaned["email"] = validate_alert_email(cleaned["email"])
    cleaned["smtp_host"] = str(cleaned.get("smtp_host") or "").strip()
    cleaned["smtp_user"] = str(cleaned.get("smtp_user") or "").strip()
    if cleaned["smtp_user"] and cleaned["smtp_user"].lower() in BLOCKED_ALERT_ADDRESSES:
        raise AlertError("The sending account cannot be Moon Buff's feedback inbox. Use your own email account.")
    cleaned["smtp_password"] = str(cleaned.get("smtp_password") or "")
    try:
        cleaned["smtp_port"] = int(cleaned.get("smtp_port") or 587)
    except (TypeError, ValueError) as exc:
        raise AlertError("SMTP port must be a number, like 587 or 465.") from exc
    if not (1 <= cleaned["smtp_port"] <= 65535):
        raise AlertError("SMTP port must be between 1 and 65535.")
    if cleaned.get("smtp_security") not in {"starttls", "ssl", "none"}:
        cleaned["smtp_security"] = "starttls"
    cleaned["desktop_enabled"] = bool(cleaned.get("desktop_enabled", True))
    save_private(_settings_path(data_dir), cleaned)
    return cleaned


def smtp_configured(settings: dict[str, Any]) -> bool:
    return bool(
        settings.get("email") and settings.get("smtp_host") and settings.get("smtp_user")
        and settings.get("smtp_password") and int(settings.get("smtp_port") or 0) > 0
    )


def format_alert_settings(settings: dict[str, Any] | None = None) -> str:
    settings = settings or load_alert_settings(None)
    lines = ["**Buy and sell alerts**"]
    if settings.get("email"):
        lines.append(f"- Your alert email: {settings['email']}")
    else:
        lines.append("- Your alert email: not set yet. Use /alerts setup.")
    if settings.get("smtp_host"):
        password_state = "saved on this computer (hidden)" if settings.get("smtp_password") else "not saved"
        lines.append(
            f"- SMTP: {settings['smtp_host']}:{settings.get('smtp_port', 587)} "
            f"({settings.get('smtp_security', 'starttls')}), user {settings.get('smtp_user', '')}, app password: {password_state}"
        )
    else:
        lines.append("- SMTP email: not set up. Desktop notifications and the local alert file still work.")
    lines.append(f"- Desktop notification fallback: {'ON' if settings.get('desktop_enabled', True) else 'OFF'}")
    lines.append("- Alerts are sent only to your own address. They never go to Moon Buff's inbox.")
    lines.append("- The password, host, and email are stored only in data/private/alerts.json on this computer.")
    return "\n".join(lines)


def clear_alert_settings(data_dir: Path | None) -> None:
    path = _settings_path(data_dir)
    if path.exists():
        path.unlink()


# ---------- email and desktop delivery ----------
def send_alert_email(settings: dict[str, Any], subject: str, body: str, smtp_factory=None) -> None:
    """Send one alert email to the user's own address. Never uses Ghost's inbox."""
    recipient = validate_alert_email(settings.get("email", ""))
    sender = str(settings.get("smtp_user") or "").strip() or recipient
    if sender.lower() in BLOCKED_ALERT_ADDRESSES:
        raise AlertError("Alerts cannot use Moon Buff's inbox as the sender. Use your own email account.")
    if not smtp_configured(settings):
        raise AlertError("Email alerts are not set up. The desktop fallback and local alert file will be used.")
    message = EmailMessage()
    message["From"] = settings.get("smtp_user") or recipient
    message["To"] = recipient
    message["Subject"] = subject
    message.set_content(body)
    host = str(settings["smtp_host"])
    port = int(settings["smtp_port"])
    security = settings.get("smtp_security", "starttls")
    server = None
    try:
        if smtp_factory is not None:
            server = smtp_factory(host, port, timeout=15) if security != "ssl" else smtp_factory(host, port, timeout=15)
        elif security == "ssl":
            server = smtplib.SMTP_SSL(host, port, timeout=15)
        else:
            server = smtplib.SMTP(host, port, timeout=15)
        server.ehlo()
        if security == "starttls":
            server.starttls()
            server.ehlo()
        server.login(str(settings["smtp_user"]), str(settings["smtp_password"]))
        server.send_message(message)
    except AlertError:
        raise
    except Exception as exc:  # noqa: BLE001
        raise AlertError(
            "Could not send the alert email. Check your email setup and internet connection. "
            "The desktop fallback and local alert file still work."
        ) from exc
    finally:
        if server is not None:
            try:
                server.quit()
            except Exception:  # noqa: BLE001
                pass


def _applescript_quote(text: str) -> str:
    return str(text).replace("\\", "\\\\").replace('"', '\\"').replace("\r", " ").replace("\n", " ")[:230]


def _windows_notify_command(title: str, message: str) -> list[str]:
    def single(text: str) -> str:
        return str(text).replace("'", "''").replace("\r", " ").replace("\n", " ")[:230]
    script = (
        "Add-Type -AssemblyName System.Windows.Forms; "
        "Add-Type -AssemblyName System.Drawing; "
        "$n = New-Object System.Windows.Forms.NotifyIcon; "
        "$n.Icon = [System.Drawing.SystemIcons]::Information; "
        "$n.Visible = $true; "
        f"$n.ShowBalloonTip(10000, '{single(title)}', '{single(message)}', [System.Windows.Forms.ToolTipIcon]::Info); "
        "Start-Sleep -Milliseconds 2500; $n.Dispose()"
    )
    encoded = base64.b64encode(script.encode("utf-16le")).decode("ascii")
    return ["powershell", "-NoProfile", "-NonInteractive", "-WindowStyle", "Hidden", "-EncodedCommand", encoded]


def desktop_command(platform_name: str, title: str, message: str) -> list[str] | None:
    if platform_name == "darwin":
        script = (
            'display notification "%s" with title "%s"'
            % (_applescript_quote(message), _applescript_quote(title))
        )
        return ["osascript", "-e", script]
    if platform_name == "win32":
        return _windows_notify_command(title, message)
    if shutil.which("notify-send"):
        return ["notify-send", str(title)[:80], str(message)[:230]]
    return None


def notify_desktop(title: str, message: str, platform_name: str | None = None,
                   runner: Callable[..., Any] | None = None) -> bool:
    if os.environ.get("STOCKS_MENTOR_NO_DESKTOP"):
        return False
    cmd = desktop_command(platform_name or sys.platform, title, message)
    if not cmd:
        return False
    run = runner or subprocess.run
    try:
        result = run(cmd, capture_output=True, text=True, timeout=10)
        return int(getattr(result, "returncode", 1)) == 0
    except Exception:  # noqa: BLE001
        return False


# ---------- alert rules ----------
def _quote_details(result: Any) -> tuple[bool, float, str]:
    if isinstance(result, bool):
        return False, 0.0, "No price was returned."
    if isinstance(result, (int, float)):
        if float(result) > 0:
            return True, float(result), ""
        return False, 0.0, "No valid price."
    if result is None:
        return False, 0.0, "No price was returned."
    ok = bool(getattr(result, "ok", False))
    price = getattr(result, "price", None)
    if ok and price is not None and float(price) > 0:
        return True, float(price), ""
    return False, 0.0, str(getattr(result, "error", "") or "Price unavailable.")


def _today(today: str | None = None) -> str:
    return today or date.today().isoformat()


def _fmt_level(value: float) -> str:
    return f"${float(value):,.2f}" if float(value) >= 1 else f"${float(value):,.4f}"


def evaluate_market(data_dir: Path | None, price_fn: Callable[[str], Any] | None = None,
                    today: str | None = None, paper: trading.PaperAccount | None = None,
                    transport=None, include_broker: bool = True) -> dict[str, Any]:
    """Scan watchlist and holdings with the research and risk rules.

    Returns a dictionary with all alerts and data notes. It does not send
    anything; run_market_check() handles delivery and de-duplication.
    """
    price_fn = price_fn or live.fetch_price
    today_s = _today(today)
    data_path = Path(data_dir) if data_dir else ensure_data_dir()
    paper = paper or trading.PaperAccount(data_path, price_fn=price_fn)
    rules = paper.rules()
    account = paper.load()
    watch_items = watch_mod.load_watchlist(data_path)
    positions = account.get("positions") or {}

    broker_positions: dict[str, list[dict[str, Any]]] = {}
    broker_notes: list[str] = []
    if include_broker:
        store = alpaca.load_store(data_path)
        for kind in ("paper", "live"):
            if not store.get(kind):
                continue
            if kind == "live" and not store.get("real_enabled"):
                continue
            try:
                broker_positions[kind] = alpaca.fetch_positions(data_path, kind, transport=transport)
            except alpaca.AlpacaError as exc:
                broker_notes.append(f"{kind}: {exc}")

    symbols: set[str] = set()
    for item in watch_items:
        if item.get("symbol"):
            symbols.add(str(item["symbol"]))
    for sym in positions:
        symbols.add(sym)
    for rows in broker_positions.values():
        for row in rows:
            if row.get("symbol"):
                symbols.add(str(row["symbol"]))

    quotes: dict[str, float] = {}
    quote_errors: dict[str, str] = {}
    for sym in sorted(symbols):
        try:
            result = price_fn(sym)
        except Exception as exc:  # noqa: BLE001
            quote_errors[sym] = f"Price lookup failed ({exc.__class__.__name__})."
            continue
        ok, price, error = _quote_details(result)
        if ok:
            quotes[sym] = price
            account.setdefault("last_prices", {})[sym] = price
        else:
            quote_errors[sym] = error

    marks = paper.mark_prices(account, quotes)
    paper.start_day(account, today_s, marks)
    equity = paper.equity(account, marks)
    invested = paper.invested_value(account, marks)
    cash = float(account.get("cash", 0.0))
    daily_loss_reached = paper.daily_loss_reached(account, marks)
    daily_loss_pct = paper.daily_loss_pct(account, marks)
    alerts: list[dict[str, Any]] = []
    sell_hit_symbols: set[str] = set()

    def add(level: str, symbol: str, reason: str, action: str, key: str) -> None:
        alerts.append({
            "level": level, "symbol": symbol, "reason": reason, "action": action, "key": key,
        })

    if daily_loss_reached:
        add(
            "RISK LIMIT", "", 
            f"Practice account is down {abs(daily_loss_pct):.2f}% today, at or beyond the -{rules['daily_loss_limit_pct']:g}% daily loss limit.",
            "Do not open new positions today. Do not trade to win it back. Selling to reduce risk is still allowed.",
            f"RISK:DAILY_LOSS:{today_s}",
        )

    # Paper holdings: stop-loss and near-stop warnings.
    for sym in sorted(positions):
        pos = positions[sym]
        price = quotes.get(sym)
        if price is None:
            continue
        stop = float(pos.get("stop_loss") or 0.0)
        avg = float(pos.get("avg_price") or 0.0)
        if stop > 0 and price <= stop + 1e-9:
            sell_hit_symbols.add(sym)
            add(
                "SELL", sym,
                f"Stop-loss hit. Price {_fmt_level(price)} is at or below your stop {_fmt_level(stop)}. "
                f"Average cost was {_fmt_level(avg)}, so this position is about {(price - avg) / avg * 100:+.2f}% from cost.",
                f"Sell the practice position now: /trade sell {sym} all Stop-loss triggered at {_fmt_level(price)}. Do not average down.",
                f"PAPER-SELL:{sym}:STOP:{today_s}",
            )
        elif stop > 0 and price <= stop * 1.02:
            add(
                "WATCH", sym,
                f"Price {_fmt_level(price)} is within 2% of your stop-loss at {_fmt_level(stop)}.",
                f"Review the position and the reason you bought it. Do not add money just to lower your average cost. Your stop is {_fmt_level(stop)}.",
                f"PAPER-WATCH:{sym}:NEAR:{today_s}",
            )

    # Pre-compute broker stop hits so a broker SELL alert also blocks a buy candidate for that symbol.
    broker_stop_symbols: set[str] = set()
    for kind in ("paper", "live"):
        for row in broker_positions.get(kind, []):
            sym = str(row.get("symbol", "")).upper()
            avg = float(row.get("avg_entry_price") or 0.0)
            price = quotes.get(sym)
            if price is None:
                try:
                    price = float(row.get("current_price") or 0.0)
                except (TypeError, ValueError):
                    price = 0.0
            if avg > 0 and price > 0 and price <= avg * (1.0 - rules["stop_loss_pct"] / 100.0) + 1e-9:
                broker_stop_symbols.add(sym)

    # Watchlist: buy-below level + written reason + research note + risk rules.
    for item in watch_items:
        sym = str(item.get("symbol", ""))
        if "buy_below" not in item or item.get("buy_below") is None:
            continue
        try:
            level = float(item["buy_below"])
        except (TypeError, ValueError):
            continue
        price = quotes.get(sym)
        if price is None or level <= 0 or price > level + 1e-9:
            continue
        note = str(item.get("note") or "").strip()
        base_reason = f"Price {_fmt_level(price)} is at or below your buy-below level {_fmt_level(level)}."
        if len(note) < trading.MIN_REASON_CHARS:
            add(
                "RESEARCH FIRST", sym,
                base_reason + " You have no written reason for this watchlist idea yet.",
                f"Write a reason with /watchlist add {sym} your reason, and create a research note with /research {sym}. Do not buy yet.",
                f"WATCHLIST-RESEARCH:{sym}:{today_s}",
            )
            continue
        if not research.note_exists(sym, data_path):
            add(
                "RESEARCH FIRST", sym,
                base_reason + f" Watchlist reason: {note}. No saved research note exists yet.",
                f"Create your research note with /research {sym}, fill it in, then review again. Do not buy yet.",
                f"WATCHLIST-RESEARCH:{sym}:{today_s}",
            )
            continue
        # A stop-loss SELL alert always wins. Never show a buy candidate for the same symbol that day.
        if sym in sell_hit_symbols or sym in broker_stop_symbols:
            continue
        if sym in positions:
            add(
                "NO BUY", sym,
                base_reason + f" Research is on file, but you already hold {sym} in the practice account. This is not an add signal.",
                f"Review your existing position and stop-loss. Do not add money because of this level alone.",
                f"WATCHLIST-NOBUY:{sym}:{today_s}",
            )
            continue
        pos = positions.get(sym)
        existing_value = float(pos.get("qty", 0.0)) * price if pos else 0.0
        other_invested = max(0.0, invested - existing_value)
        max_pos_value = equity * rules["max_position_pct"] / 100.0
        max_inv_value = equity * rules["max_invested_pct"] / 100.0
        room_pos = max(0.0, max_pos_value - existing_value)
        room_inv = max(0.0, max_inv_value - other_invested - existing_value)
        room = min(room_pos, room_inv, cash)
        if daily_loss_reached:
            add(
                "NO BUY", sym,
                base_reason + f" Research is on file, but the daily loss limit (-{rules['daily_loss_limit_pct']:g}%) is reached.",
                "Do not buy today. Review again on the next trading day.",
                f"WATCHLIST-NOBUY:{sym}:{today_s}",
            )
            continue
        if room < 1.0:
            add(
                "NO BUY", sym,
                base_reason + f" Research is on file, but position and invested limits leave less than $1.00 of room.",
                "Do not add. Review your position sizes and wait for room.",
                f"WATCHLIST-NOBUY:{sym}:{today_s}",
            )
            continue
        stop_estimate = price * (1.0 - rules["stop_loss_pct"] / 100.0)
        add(
            "BUY", sym,
            base_reason + f" Watchlist reason: {note}. Research note is on file.",
            f"Review the thesis. If it still holds, open a paper position of up to {trading.money(room)} with: "
            f"/trade buy {sym} {room:.2f} your reason. The stop-loss will be set near {_fmt_level(stop_estimate)} "
            f"({rules['stop_loss_pct']:g}% below the buy price). This is a rule-based alert, not a promise of profit.",
            f"WATCHLIST-BUY:{sym}:{today_s}",
        )

    # Broker holdings (paper and enabled live account): default stop-loss check.
    for kind in ("paper", "live"):
        for row in broker_positions.get(kind, []):
            sym = str(row.get("symbol", "")).upper()
            if not sym:
                continue
            avg = float(row.get("avg_entry_price") or 0.0)
            price = quotes.get(sym)
            if price is None:
                try:
                    price = float(row.get("current_price") or 0.0)
                except (TypeError, ValueError):
                    price = 0.0
            if avg <= 0 or price <= 0:
                continue
            stop = avg * (1.0 - rules["stop_loss_pct"] / 100.0)
            if price <= stop + 1e-9:
                sell_hit_symbols.add(sym)
                if kind == "live":
                    action = (
                        f"Review now. If your plan says sell, use /trade real-sell {sym} all Stop-loss triggered at {_fmt_level(price)} "
                        "after enabling real mode. The alert does not place a real order by itself. Check your Alpaca app too."
                    )
                else:
                    action = (
                        f"Sell the Alpaca paper position: /trade broker sell {sym} all Stop-loss triggered at {_fmt_level(price)}. Do not average down."
                    )
                add(
                    "SELL", sym,
                    f"{'LIVE' if kind == 'live' else 'Alpaca paper'} position is below its stop-loss. Price {_fmt_level(price)}, "
                    f"average entry {_fmt_level(avg)}, stop {_fmt_level(stop)} (about {(price - avg) / avg * 100:+.2f}% from entry).",
                    action,
                    f"BROKER-{kind.upper()}-SELL:{sym}:STOP:{today_s}",
                )

    if quotes:
        paper.end_day(account, marks)
    paper.save(account)
    priority = {"SELL": 0, "RISK LIMIT": 1, "NO BUY": 2, "RESEARCH FIRST": 3, "BUY": 4, "WATCH": 5}
    alerts.sort(key=lambda a: (priority.get(a["level"], 9), a["symbol"]))
    return {
        "today": today_s, "alerts": alerts, "quotes": quotes, "quote_errors": quote_errors,
        "broker_notes": broker_notes, "rules": rules, "equity": equity,
        "daily_loss_reached": daily_loss_reached, "watchlist_count": len(watch_items),
        "paper_positions_count": len(positions),
    }


def format_alert_text(alerts: list[dict[str, Any]], today: str) -> str:
    if not alerts:
        return (
            f"Market check for {today}: no buy or sell alerts right now.\n"
            "Alerts only fire when a rule is met: a stop-loss is reached, or a watchlist buy-below level is reached "
            "with a written reason and research note on file."
        )
    lines = [f"**Market check for {today}: {len(alerts)} alert(s)**", ""]
    for alert in alerts:
        label = f"[{alert['level']}]"
        if alert.get("symbol"):
            label += f" {alert['symbol']}"
        lines.append(label)
        lines.append(f"Why: {alert['reason']}")
        lines.append(f"Do now: {alert['action']}")
        lines.append("")
    lines.extend([
        "Rule-based alert only. Not a promise of profit and not personal advice. Prices may be delayed or wrong.",
        "Every buy still needs your written reason and passes the strict risk rules.",
    ])
    return "\n".join(lines)


def format_alert_email(alerts: list[dict[str, Any]], today: str) -> str:
    body = [
        "Stocks and Crypto Mentor - buy and sell alert",
        f"Date: {today}",
        "",
    ]
    for alert in alerts:
        label = f"[{alert['level']}]" + (f" {alert['symbol']}" if alert.get("symbol") else "")
        body.extend([label, f"Why: {alert['reason']}", f"Do now: {alert['action']}", ""])
    body.extend([
        "This alert is a rule check, not a promise of profit or personal financial advice.",
        "Prices from free sources may be delayed or wrong. Market orders can fill at a different price.",
        f"Manage alerts inside the mentor with /alerts. Project page: {REPO_URL}",
        "This message was sent to the email address you set on your own computer. It never goes to Moon Buff.",
    ])
    return "\n".join(body)


def _short_alert(alert: dict[str, Any]) -> str:
    head = str(alert.get("level", "ALERT"))
    if alert.get("symbol"):
        head += " " + str(alert["symbol"])
    return f"{head}: {str(alert.get('reason', ''))[:120]}"


def _state_path(data_dir: Path | None) -> Path:
    return alerts_dir(data_dir) / "state.json"


def _load_seen(data_dir: Path | None, today: str) -> set[str]:
    state = load_json(_state_path(data_dir), {})
    if isinstance(state, dict) and state.get("date") == today and isinstance(state.get("keys"), list):
        return {str(k) for k in state["keys"]}
    return set()


def _save_seen(data_dir: Path | None, today: str, keys: set[str]) -> None:
    save_json(_state_path(data_dir), {"date": today, "keys": sorted(keys)})


def _append_alert_log(data_dir: Path | None, entry: dict[str, Any]) -> None:
    path = alerts_dir(data_dir) / "alert-log.jsonl"
    with path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(entry, ensure_ascii=True) + "\n")


def _write_alert_file(data_dir: Path | None, text: str, today: str) -> Path:
    folder = alerts_dir(data_dir)
    latest = folder / "latest.txt"
    latest.write_text(text + "\n", encoding="utf-8")
    archive = folder / "archive"
    archive.mkdir(exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    path = archive / f"alerts-{today}-{stamp}.txt"
    counter = 2
    while path.exists():
        path = archive / f"alerts-{today}-{stamp}-{counter}.txt"
        counter += 1
    path.write_text(text + "\n", encoding="utf-8")
    return path


def run_market_check(data_dir: Path | None = None, price_fn: Callable[[str], Any] | None = None,
                     today: str | None = None, smtp_factory=None, notify_fn: Any = None,
                     transport=None, include_broker: bool = True) -> dict[str, Any]:
    """Run the scheduled/manual market check, deliver new alerts, and log it."""
    data_path = Path(data_dir) if data_dir else ensure_data_dir()
    today_s = _today(today)
    settings = load_alert_settings(data_path)
    evaluated = evaluate_market(data_path, price_fn=price_fn, today=today_s, transport=transport,
                                include_broker=include_broker)
    seen = _load_seen(data_path, today_s)
    new_alerts = [a for a in evaluated["alerts"] if a["key"] not in seen]
    channels: list[str] = []
    email_sent = False
    email_error = ""
    desktop_sent = False
    text = format_alert_text(new_alerts, today_s)
    if evaluated["alerts"] and not new_alerts:
        text = (
            f"Market check for {today_s}: no new alerts. "
            f"{len(evaluated['alerts'])} alert(s) were already sent earlier today."
        )
    if evaluated["quote_errors"]:
        text += "\n\nSymbols without a price right now: " + ", ".join(sorted(evaluated["quote_errors"])) + "."
    if evaluated["broker_notes"]:
        text += "\nBroker note: " + " | ".join(evaluated["broker_notes"])
    if new_alerts:
        saved_path = _write_alert_file(data_path, text, today_s)
        channels.append("file")
        if smtp_configured(settings):
            names = ", ".join(
                (str(a["level"]) + " " + str(a["symbol"])).strip() for a in new_alerts[:3]
            )
            subject = f"[Stocks and Crypto Mentor] {len(new_alerts)} alert(s): {names}"[:180]
            try:
                send_alert_email(settings, subject, format_alert_email(new_alerts, today_s), smtp_factory=smtp_factory)
                email_sent = True
                channels.append("email")
            except AlertError as exc:
                email_error = str(exc)
        if settings.get("desktop_enabled", True):
            notifier = notify_fn if notify_fn is not None else notify_desktop
            if notifier is not None:
                try:
                    desktop_sent = bool(notifier(
                        f"Stocks and Crypto Mentor: {len(new_alerts)} alert(s)",
                        _short_alert(new_alerts[0]),
                    ))
                except Exception:  # noqa: BLE001
                    desktop_sent = False
            if desktop_sent:
                channels.append("desktop")
        seen.update(a["key"] for a in new_alerts)
        _save_seen(data_path, today_s, seen)
        text += f"\n\nSaved alert copy: {saved_path}"
        if email_sent:
            text += f"\nEmail sent to your own address: {settings.get('email')}"
        elif email_error:
            text += "\nEmail not sent: " + email_error
        elif not smtp_configured(settings):
            text += "\nEmail is not set up. Use /alerts setup to add your own email later; desktop and the local alert file work now."
        if desktop_sent:
            text += "\nDesktop notification sent."
        elif settings.get("desktop_enabled", True):
            text += "\nDesktop notification was not available. The alert is saved in the local alert file."
    _append_alert_log(data_path, {
        "checked_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "today": today_s,
        "new_alerts": len(new_alerts),
        "total_alerts": len(evaluated["alerts"]),
        "channels": channels,
        "email_error": bool(email_error),
        "quote_errors": sorted(evaluated["quote_errors"]),
    })
    summary = {
        "ok": True, "today": today_s, "alerts": evaluated["alerts"], "new_alerts": new_alerts,
        "text": text, "email_sent": email_sent, "email_error": email_error,
        "desktop_sent": desktop_sent, "channels": channels,
        "quote_errors": evaluated["quote_errors"], "broker_notes": evaluated["broker_notes"],
    }
    save_json(alerts_dir(data_path) / "last_check.json", {
        "checked_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "today": today_s, "new_alerts": len(new_alerts), "alerts": new_alerts,
        "email_sent": email_sent, "desktop_sent": desktop_sent, "channels": channels,
    })
    return summary


def send_test_alert(data_dir: Path | None = None, smtp_factory=None, notify_fn: Any = None) -> dict[str, Any]:
    """Send a test alert to the user's own email or the desktop fallback."""
    data_path = Path(data_dir) if data_dir else ensure_data_dir()
    settings = load_alert_settings(data_path)
    today_s = _today()
    alert = {
        "level": "TEST", "symbol": "",
        "reason": "This is a test alert from your own Stocks and Crypto Mentor.",
        "action": "Nothing to buy or sell. If you can see this, alert delivery works.",
        "key": "TEST",
    }
    text = format_alert_text([alert], today_s)
    saved_path = _write_alert_file(data_path, text, today_s)
    channels = ["file"]
    email_sent = False
    email_error = ""
    desktop_sent = False
    if smtp_configured(settings):
        try:
            send_alert_email(
                settings, "[Stocks and Crypto Mentor] Test alert",
                format_alert_email([alert], today_s), smtp_factory=smtp_factory,
            )
            email_sent = True
            channels.append("email")
        except AlertError as exc:
            email_error = str(exc)
    if settings.get("desktop_enabled", True):
        notifier = notify_fn if notify_fn is not None else notify_desktop
        if notifier is not None:
            try:
                desktop_sent = bool(notifier("Stocks and Crypto Mentor: test alert", alert["reason"]))
            except Exception:  # noqa: BLE001
                desktop_sent = False
        if desktop_sent:
            channels.append("desktop")
    lines = ["**Test alert**", text, "", f"Saved alert copy: {saved_path}"]
    if email_sent:
        lines.append(f"Email sent to your own address: {settings.get('email')}")
    elif email_error:
        lines.append("Email not sent: " + email_error)
    elif not smtp_configured(settings):
        lines.append("Email is not set up. Use /alerts setup to add your own email. Desktop and local file work now.")
    if desktop_sent:
        lines.append("Desktop notification sent.")
    elif settings.get("desktop_enabled", True):
        lines.append("Desktop notification was not available on this system. The test alert is saved locally.")
    lines.append("Alerts never go to Moon Buff's inbox.")
    return {"email_sent": email_sent, "email_error": email_error, "desktop_sent": desktop_sent,
            "channels": channels, "text": "\n".join(lines), "path": str(saved_path)}


# ---------- schedule helpers ----------
def _schedule_script() -> str:
    return str(Path(APP_DIR) / "mentor.py")


def _python_executable() -> str:
    return sys.executable or "python3"


def build_launch_agent(data_dir: Path | None = None, python_exe: str | None = None,
                       app_dir: Path | None = None) -> str:
    app = Path(app_dir) if app_dir else Path(APP_DIR)
    data = (Path(data_dir) if data_dir else ensure_data_dir()) / "alerts"
    data.mkdir(parents=True, exist_ok=True)
    escape = xml.sax.saxutils.escape
    arguments = "\n".join(
        f"        <string>{escape(str(arg))}</string>"
        for arg in (python_exe or _python_executable(), str(app / "mentor.py"), "--alerts-check")
    )
    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">\n'
        '<plist version="1.0">\n'
        '<dict>\n'
        '    <key>Label</key>\n'
        '    <string>com.stockscryptomentor.alerts</string>\n'
        '    <key>ProgramArguments</key>\n'
        '    <array>\n' + arguments + '\n    </array>\n'
        f'    <key>StartInterval</key>\n    <integer>{CHECK_INTERVAL_MINUTES * 60}</integer>\n'
        '    <key>RunAtLoad</key>\n    <false/>\n'
        f'    <key>StandardOutPath</key>\n    <string>{escape(str(data / "schedule.log"))}</string>\n'
        f'    <key>StandardErrorPath</key>\n    <string>{escape(str(data / "schedule-error.log"))}</string>\n'
        '</dict>\n'
        '</plist>\n'
    )


def launch_agent_path() -> Path:
    return Path.home() / "Library" / "LaunchAgents" / "com.stockscryptomentor.alerts.plist"


def build_windows_task_command(python_exe: str | None = None, app_dir: Path | None = None) -> list[str]:
    app = Path(app_dir) if app_dir else Path(APP_DIR)
    python_path = python_exe or _python_executable()
    task_command = f'"{python_path}" "{app / "mentor.py"}" --alerts-check'
    return [
        "schtasks", "/Create", "/F", "/SC", "MINUTE", "/MO", str(CHECK_INTERVAL_MINUTES),
        "/TN", TASK_NAME, "/TR", task_command,
    ]


def schedule_status(platform_name: str | None = None, runner: Callable[..., Any] | None = None) -> str:
    plat = platform_name or sys.platform
    if plat == "darwin":
        path = launch_agent_path()
        return "Alerts schedule is ON (every 30 minutes)." if path.is_file() else "Alerts schedule is OFF."
    if plat == "win32":
        run = runner or subprocess.run
        try:
            result = run(["schtasks", "/Query", "/TN", TASK_NAME], capture_output=True, text=True, timeout=15)
            return "Alerts schedule is ON (every 30 minutes)." if result.returncode == 0 else "Alerts schedule is OFF."
        except Exception:  # noqa: BLE001
            return "Could not check the Windows scheduled task."
    return "Automatic scheduling is available on Mac and Windows only. Run the market check by hand with /alerts check."


def schedule_install(data_dir: Path | None = None, platform_name: str | None = None,
                     runner: Callable[..., Any] | None = None) -> str:
    plat = platform_name or sys.platform
    run = runner or subprocess.run
    if plat == "darwin":
        path = launch_agent_path()
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(build_launch_agent(data_dir), encoding="utf-8")
        try:
            result = run(["launchctl", "load", "-w", str(path)], capture_output=True, text=True, timeout=20)
        except Exception as exc:  # noqa: BLE001
            raise AlertError("Could not load the Mac alert schedule. Try /alerts schedule on again.") from exc
        if int(getattr(result, "returncode", 1)) != 0:
            raise AlertError("Mac could not start the alert schedule. You can still run /alerts check by hand.")
        return "Alerts schedule is ON. The market check runs every 30 minutes while you are logged in. Your computer must be on and online for email."
    if plat == "win32":
        cmd = build_windows_task_command(app_dir=Path(APP_DIR))
        try:
            result = run(cmd, capture_output=True, text=True, timeout=25)
        except Exception as exc:  # noqa: BLE001
            raise AlertError("Could not create the Windows alert schedule. Try /alerts schedule on again.") from exc
        if int(getattr(result, "returncode", 1)) != 0:
            raise AlertError("Windows could not create the alert schedule. You can still run /alerts check by hand.")
        return "Alerts schedule is ON. The market check runs every 30 minutes while you are logged in. Your computer must be on and online for email."
    raise AlertError("Automatic scheduling is available on Mac and Windows only. Run /alerts check by hand.")


def schedule_remove(platform_name: str | None = None, runner: Callable[..., Any] | None = None) -> str:
    plat = platform_name or sys.platform
    run = runner or subprocess.run
    if plat == "darwin":
        path = launch_agent_path()
        if path.exists():
            try:
                run(["launchctl", "unload", "-w", str(path)], capture_output=True, text=True, timeout=20)
            except Exception:  # noqa: BLE001
                pass
            try:
                path.unlink()
            except OSError:
                pass
        return "Alerts schedule is OFF."
    if plat == "win32":
        try:
            result = run(["schtasks", "/Delete", "/TN", TASK_NAME, "/F"], capture_output=True, text=True, timeout=20)
            if int(getattr(result, "returncode", 0)) not in (0, 1):
                return "Could not remove the Windows alert schedule. Try again."
        except Exception:  # noqa: BLE001
            return "Could not remove the Windows alert schedule. Try again."
        return "Alerts schedule is OFF."
    raise AlertError("Automatic scheduling is available on Mac and Windows only.")
