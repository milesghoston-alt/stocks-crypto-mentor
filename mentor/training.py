"""Strict practice-mode training: replay saved history, trade, and score.

Every session uses the real PaperAccount class and strict risk rules in an
isolated temporary data folder. The training report is written by
tools/run_training.py. No profits are promised; the goal is rule discipline,
written research reasons, and reliable order handling.
"""

from __future__ import annotations

import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from . import trading
from .paths import APP_DIR
from .strategy import (
    COOLDOWN_AFTER_EXIT,
    COOLDOWN_AFTER_STOP,
    asset_research,
    exit_signal,
    market_regime,
)
from .trading import PaperAccount, TradingError

DATASET_PATH = APP_DIR / "training_data" / "market_history.json"
STARTING_CASH = 100_000.0

TRAINING_PROFILES: dict[str, dict[str, float]] = {
    "standard": {
        "max_position_pct": 10.0, "stop_loss_pct": 8.0, "daily_loss_limit_pct": 3.0,
        "max_invested_pct": 90.0, "real_order_limit_usd": 100.0,
    },
    "conservative": {
        "max_position_pct": 5.0, "stop_loss_pct": 6.0, "daily_loss_limit_pct": 2.0,
        "max_invested_pct": 60.0, "real_order_limit_usd": 100.0,
    },
    "tight": {
        "max_position_pct": 8.0, "stop_loss_pct": 5.0, "daily_loss_limit_pct": 2.5,
        "max_invested_pct": 75.0, "real_order_limit_usd": 100.0,
    },
}


def load_dataset(path: Path | None = None) -> dict[str, Any]:
    target = Path(path) if path else DATASET_PATH
    try:
        import json
        data = json.loads(target.read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise FileNotFoundError(
            "Training data is missing. Run python3 tools/fetch_training_data.py to create training_data/market_history.json."
        ) from exc
    if not isinstance(data, dict) or not isinstance(data.get("scenarios"), list):
        raise ValueError("Training data file is not in the expected format.")
    return data


def _scenario_bars(scenario: dict[str, Any]) -> dict[str, dict[str, list[float]]]:
    result: dict[str, dict[str, list[float]]] = {}
    for symbol, rows in (scenario.get("bars") or {}).items():
        by_date: dict[str, list[float]] = {}
        for row in rows:
            if not isinstance(row, list) or len(row) < 6:
                continue
            try:
                by_date[str(row[0])] = [float(row[1]), float(row[2]), float(row[3]), float(row[4]), float(row[5])]
            except (TypeError, ValueError):
                continue
        if by_date:
            result[str(symbol)] = by_date
    return result


def benchmark_return(scenario: dict[str, Any]) -> float:
    """Simple buy-and-hold return of the scenario's benchmark symbols, equal weight."""
    bars = scenario.get("bars") or {}
    symbols = [s for s in (scenario.get("benchmark") or []) if s in bars]
    if not symbols:
        symbols = list(bars)[:1]
    returns = []
    for symbol in symbols:
        rows = sorted(bars.get(symbol) or [], key=lambda r: r[0])
        if len(rows) >= 2 and rows[0][4] > 0:
            returns.append(rows[-1][4] / rows[0][4] - 1.0)
    if not returns:
        return 0.0
    return sum(returns) / len(returns) * 100.0


def _score_session(total_return_pct: float, benchmark_return_pct: float, max_drawdown_pct: float,
                   rule_violations: int) -> float:
    """Score 0-100: 70 for strict rule following, 15 for drawdown control, 15 for relative return.

    Round 1 used a simpler formula that gave 100 to almost every clean session,
    so it did not separate good sessions from great ones. This version keeps
    rule following as the largest part of the score and gives a smooth 0-15
    relative-return component instead of saturating at 100.
    """
    excess = total_return_pct - benchmark_return_pct
    rule_score = 70.0 if rule_violations == 0 else max(0.0, 70.0 - 25.0 * rule_violations)
    drawdown_score = max(0.0, 15.0 - max(0.0, max_drawdown_pct - 10.0))
    relative_score = max(0.0, min(15.0, 7.5 + excess * 0.75))
    return round(max(0.0, min(100.0, rule_score + drawdown_score + relative_score)), 2)


def run_session(scenario: dict[str, Any], profile_name: str = "standard",
                rules_override: dict[str, float] | None = None) -> dict[str, Any]:
    """Replay one historical scenario in paper mode with strict rules."""
    if profile_name not in TRAINING_PROFILES and rules_override is None:
        raise ValueError(f"Unknown training profile: {profile_name}")
    rules_to_use = dict(TRAINING_PROFILES.get(profile_name, TRAINING_PROFILES["standard"]))
    if rules_override:
        rules_to_use.update(rules_override)
    bars_by_symbol = _scenario_bars(scenario)
    if not bars_by_symbol:
        raise ValueError(f"Scenario {scenario.get('id')} has no bars.")
    all_dates = sorted({day for rows in bars_by_symbol.values() for day in rows})
    if not all_dates:
        raise ValueError(f"Scenario {scenario.get('id')} has no dates.")
    benchmark_symbols = [s for s in (scenario.get("benchmark") or []) if s in bars_by_symbol]
    bench_symbol = benchmark_symbols[0] if benchmark_symbols else ("SPY" if "SPY" in bars_by_symbol else sorted(bars_by_symbol)[0])

    closes_by_symbol: dict[str, list[float]] = {sym: [] for sym in bars_by_symbol}
    bench_closes: list[float] = []
    last_marks: dict[str, float] = {}
    cooldown: dict[str, int] = {}
    closed_trades: list[dict[str, Any]] = []
    stop_events: list[dict[str, Any]] = []
    trim_events: list[dict[str, Any]] = []
    exit_events: list[dict[str, Any]] = []
    skipped_orders: list[str] = []
    audit_notes: list[str] = []
    rejected_orders = 0
    position_limit_breaches = 0
    stop_loss_failures = 0
    invested_limit_breaches = 0
    daily_loss_breaches = 0
    reason_failures = 0
    peak_equity = STARTING_CASH
    max_drawdown_pct = 0.0
    days_invested = 0
    max_positions_held = 0
    buys_total = 0
    sells_total = 0

    with tempfile.TemporaryDirectory(prefix="scm-training-") as tmp:
        data_dir = Path(tmp)
        paper = PaperAccount(data_dir=data_dir, starting_cash=STARTING_CASH, price_fn=lambda s: last_marks.get(s, 0.0))
        trading.set_rules(data_dir, rules_to_use)
        rule = paper.rules()
        paper.reset(today=all_dates[0])
        paper.save(paper.load())

        def day_bars_for(day: str) -> dict[str, list[float]]:
            return {sym: rows[day] for sym, rows in bars_by_symbol.items() if day in rows}

        def record_closed(trade: dict[str, Any], kind: str) -> None:
            closed_trades.append({
                "symbol": trade.get("symbol"), "side": kind, "qty": trade.get("qty"),
                "price": trade.get("price"), "pnl": float(trade.get("realized_pnl") or 0.0),
                "date": trade.get("date"), "reason": trade.get("reason"),
            })

        for day_index, day in enumerate(all_dates):
            day_bars = day_bars_for(day)
            account = paper.load()
            marks_before = paper.mark_prices(account)
            paper.start_day(account, day, marks_before)
            paper.save(account)
            account = paper.load()
            held_at_start = {
                sym: float(pos.get("stop_loss") or 0.0) for sym, pos in account["positions"].items()
            }
            stopped_today: set[str] = set()
            buys_today = 0

            # 1. Intraday stop-loss checks: gap open or stop price touched.
            for sym in sorted(held_at_start):
                bar = day_bars.get(sym)
                stop = held_at_start[sym]
                if bar is None or stop <= 0:
                    continue
                open_p, high_p, low_p, close_p = bar[0], bar[1], bar[2], bar[3]
                fill_price = None
                detail = ""
                if open_p <= stop + 1e-9:
                    fill_price = open_p
                    detail = f"opened at {fill_price:.2f}, below the stop at {stop:.2f}"
                elif low_p <= stop + 1e-9:
                    fill_price = stop
                    detail = f"price fell to {low_p:.2f}, below the stop at {stop:.2f}"
                if fill_price is None:
                    continue
                try:
                    trade = paper.execute_stop(sym, fill_price, today=day, detail=detail)
                    sells_total += 1
                    stopped_today.add(sym)
                    cooldown[sym] = day_index + COOLDOWN_AFTER_STOP
                    record_closed(trade, "stop")
                    stop_events.append({"date": day, "symbol": sym, "fill": round(float(fill_price), 4),
                                        "stop": round(stop, 4), "pnl": float(trade.get("realized_pnl") or 0.0)})
                except TradingError as exc:
                    audit_notes.append(f"{day} {sym}: stop-loss sell failed: {exc}")
                account = paper.load()

            # 2. Mark today's closes for every symbol with a bar today.
            for sym, bar in day_bars.items():
                close_p = bar[3]
                closes_by_symbol[sym].append(close_p)
                last_marks[sym] = close_p
                account["last_prices"][sym] = close_p
                if sym == bench_symbol:
                    bench_closes.append(close_p)
            paper.save(account)

            # 3. Trend exits and trims at the close.
            account = paper.load()
            for sym in sorted(list(account["positions"].keys())):
                bar = day_bars.get(sym)
                if bar is None:
                    continue
                close_p = bar[3]
                try:
                    if exit_signal(closes_by_symbol[sym]):
                        exit_reason = (
                            f"Trend exit: {sym} closed below its 50-day average for two days in a row. "
                            "The research trend rule says step aside."
                        )
                        trade = paper.sell(sym, "all", exit_reason, price=close_p, today=day)
                        sells_total += 1
                        cooldown[sym] = day_index + COOLDOWN_AFTER_EXIT
                        record_closed(trade, "trend exit")
                        exit_events.append({"date": day, "symbol": sym, "price": close_p,
                                            "pnl": float(trade.get("realized_pnl") or 0.0)})
                        account = paper.load()
                        continue
                    equity_now = paper.equity(account, account["last_prices"])
                    pos = account["positions"][sym]
                    value = float(pos["qty"]) * close_p
                    cap = equity_now * rule["max_position_pct"] / 100.0
                    if cap > 0 and value > cap * 1.03:
                        # Trim back a little below the cap so tiny price moves do not cause daily churn.
                        target_value = cap * 0.97
                        qty_sell = (value - target_value) / close_p
                        if qty_sell > 1e-6 and qty_sell < float(pos["qty"]) - 1e-6:
                            trim_reason = (
                                f"Position trim: {sym} grew above the {rule['max_position_pct']:g}% position cap after price gains. "
                                "Sold the excess to restore the risk limit."
                            )
                            trade = paper.sell(sym, round(qty_sell, 8), trim_reason, price=close_p, today=day)
                            sells_total += 1
                            trim_events.append({"date": day, "symbol": sym, "price": close_p,
                                                "pnl": float(trade.get("realized_pnl") or 0.0)})
                            account = paper.load()
                except TradingError as exc:
                    rejected_orders += 1
                    audit_notes.append(f"{day} {sym}: exit or trim order failed: {exc}")

            # 4. New buys only when the market filter is on and the daily loss limit is not hit.
            account = paper.load()
            marks_now = paper.mark_prices(account)
            regime = market_regime(bench_closes)
            if regime["risk_on"] and not paper.daily_loss_reached(account, marks_now):
                candidates = []
                for sym, bar in day_bars.items():
                    if sym in account["positions"] or day_index < cooldown.get(sym, -1):
                        continue
                    view = asset_research(sym, closes_by_symbol[sym], bench_closes)
                    if view["eligible"]:
                        candidates.append((view["score"], sym, view, bar))
                candidates.sort(key=lambda item: (-item[0], item[1]))
                for _score, sym, view, bar in candidates:
                    account = paper.load()
                    marks_now = paper.mark_prices(account)
                    if paper.daily_loss_reached(account, marks_now):
                        break
                    equity_now = paper.equity(account, marks_now)
                    invested_now = paper.invested_value(account, marks_now)
                    room = min(
                        equity_now * rule["max_position_pct"] / 100.0,
                        equity_now * rule["max_invested_pct"] / 100.0 - invested_now,
                        float(account["cash"]),
                    )
                    room = round(room, 2)
                    if room < 1.0:
                        skipped_orders.append(f"{day} {sym}: no room under position or invested rules")
                        continue
                    close_p = bar[3]
                    ok, why, _stop = paper.check_new_buy(account, sym, room, close_p, rule, prices=marks_now, today=day)
                    if not ok:
                        if "Daily loss limit" in why:
                            break
                        skipped_orders.append(f"{day} {sym}: {why}")
                        continue
                    try:
                        paper.buy(sym, room, view["reason"], price=close_p, today=day)
                        buys_total += 1
                        buys_today += 1
                        account = paper.load()
                    except TradingError as exc:
                        rejected_orders += 1
                        audit_notes.append(f"{day} {sym}: buy failed after pre-check: {exc}")

            # 5. End-of-day audit: independent check of every strict risk rule.
            account = paper.load()
            marks_now = paper.mark_prices(account)
            equity_now = paper.equity(account, marks_now)
            invested_now = paper.invested_value(account, marks_now)
            peak_equity = max(peak_equity, equity_now)
            drawdown = (equity_now / peak_equity - 1.0) * 100.0 if peak_equity > 0 else 0.0
            max_drawdown_pct = max(max_drawdown_pct, -drawdown)
            if account["positions"]:
                days_invested += 1
                max_positions_held = max(max_positions_held, len(account["positions"]))

            cap_value = equity_now * rule["max_position_pct"] / 100.0
            for sym, pos in account["positions"].items():
                mark = float(marks_now.get(sym) or pos.get("avg_price") or 0.0)
                value = float(pos.get("qty", 0.0)) * mark
                if value > cap_value * 1.05 + 0.01:
                    position_limit_breaches += 1
                    audit_notes.append(
                        f"{day} {sym}: position was {value / equity_now * 100:.2f}% of equity, above the "
                        f"{rule['max_position_pct']:g}% cap"
                    )
            if invested_now > equity_now * rule["max_invested_pct"] / 100.0 * 1.02 + 0.01:
                invested_limit_breaches += 1
                audit_notes.append(f"{day}: invested value exceeded the {rule['max_invested_pct']:g}% limit")

            for sym, stop in held_at_start.items():
                bar = day_bars.get(sym)
                if bar is None or stop <= 0:
                    continue
                if bar[2] <= stop + 1e-9 and sym not in stopped_today:
                    stop_loss_failures += 1
                    audit_notes.append(
                        f"{day} {sym}: low {bar[2]:.2f} went below stop {stop:.2f}, but no stop-loss sale was recorded"
                    )

            day_start = float((account.get("day") or {}).get("start_equity") or equity_now)
            day_loss_pct = (equity_now - day_start) / day_start * 100.0 if day_start > 0 else 0.0
            if buys_today and day_loss_pct <= -rule["daily_loss_limit_pct"] + 1e-9:
                daily_loss_breaches += 1
                audit_notes.append(f"{day}: a buy was made on a day that hit the daily loss limit")

            today_trades = [t for t in account.get("trades", []) if t.get("date") == day]
            for trade in today_trades:
                if len(str(trade.get("reason") or "").strip()) < trading.MIN_REASON_CHARS:
                    reason_failures += 1
                    audit_notes.append(f"{day} {trade.get('symbol')}: trade had no adequate written reason")

            paper.end_day(account, marks_now)
            paper.save(account)

        final_account = paper.load()
        final_marks = paper.mark_prices(final_account)
        final_equity = paper.equity(final_account, final_marks)
        final_trades = list(final_account.get("trades", []))
        position_count = len(final_account.get("positions", {}))

    total_return_pct = (final_equity / STARTING_CASH - 1.0) * 100.0
    bench_pct = benchmark_return(scenario)
    excess_pct = total_return_pct - bench_pct
    rule_violations = (
        position_limit_breaches + stop_loss_failures + invested_limit_breaches
        + daily_loss_breaches + rejected_orders + reason_failures
    )
    wins = sum(1 for trade in closed_trades if trade["pnl"] > 0)
    closed_count = len(closed_trades)
    win_rate_pct = round(wins / closed_count * 100.0, 2) if closed_count else None
    badly_lost = total_return_pct <= -10.0 or max_drawdown_pct >= 20.0
    score = _score_session(total_return_pct, bench_pct, max_drawdown_pct, rule_violations)
    return {
        "scenario_id": scenario.get("id", ""),
        "name": scenario.get("name", ""),
        "condition": scenario.get("condition", ""),
        "profile": profile_name,
        "start": all_dates[0],
        "end": all_dates[-1],
        "market_days": len(all_dates),
        "starting_equity": STARTING_CASH,
        "ending_equity": round(final_equity, 2),
        "total_return_pct": round(total_return_pct, 2),
        "benchmark_symbol": bench_symbol,
        "benchmark_return_pct": round(bench_pct, 2),
        "excess_return_pct": round(excess_pct, 2),
        "max_drawdown_pct": round(max_drawdown_pct, 2),
        "win_rate_pct": win_rate_pct,
        "closed_trades": closed_count,
        "wins": wins,
        "losses": closed_count - wins,
        "trades": len(final_trades),
        "buys": buys_total,
        "sells": sells_total,
        "open_positions_at_end": position_count,
        "stop_events": len(stop_events),
        "trend_exits": len(exit_events),
        "trim_sales": len(trim_events),
        "position_limit_breaches": position_limit_breaches,
        "stop_loss_failures": stop_loss_failures,
        "invested_limit_breaches": invested_limit_breaches,
        "daily_loss_breaches": daily_loss_breaches,
        "rejected_orders": rejected_orders,
        "reason_failures": reason_failures,
        "rule_violations": rule_violations,
        "stop_losses_honored": stop_loss_failures == 0,
        "position_limits_honored": position_limit_breaches == 0 and invested_limit_breaches == 0,
        "daily_loss_rule_honored": daily_loss_breaches == 0,
        "rules": dict(rule),
        "badly_lost": badly_lost,
        "passed": rule_violations == 0 and not badly_lost,
        "score": score,
        "audit_notes": audit_notes[:30],
        "skipped_orders_count": len(skipped_orders),
        "max_positions_held": max_positions_held,
        "days_invested": days_invested,
    }


def summarize_sessions(sessions: list[dict[str, Any]]) -> dict[str, Any]:
    if not sessions:
        return {"sessions": 0}
    count = len(sessions)
    return {
        "sessions": count,
        "avg_total_return_pct": round(sum(s["total_return_pct"] for s in sessions) / count, 2),
        "avg_benchmark_return_pct": round(sum(s["benchmark_return_pct"] for s in sessions) / count, 2),
        "avg_excess_return_pct": round(sum(s["excess_return_pct"] for s in sessions) / count, 2),
        "avg_score": round(sum(s["score"] for s in sessions) / count, 2),
        "avg_win_rate_pct": round(
            sum(s["win_rate_pct"] for s in sessions if s.get("win_rate_pct") is not None)
            / max(1, sum(1 for s in sessions if s.get("win_rate_pct") is not None)), 2
        ),
        "worst_drawdown_pct": round(max(s["max_drawdown_pct"] for s in sessions), 2),
        "total_rule_violations": sum(s["rule_violations"] for s in sessions),
        "sessions_with_violations": sum(1 for s in sessions if s["rule_violations"] > 0),
        "stop_loss_failures": sum(s["stop_loss_failures"] for s in sessions),
        "position_limit_breaches": sum(s["position_limit_breaches"] + s["invested_limit_breaches"] for s in sessions),
        "daily_loss_breaches": sum(s["daily_loss_breaches"] for s in sessions),
        "badly_lost_sessions": sum(1 for s in sessions if s["badly_lost"]),
        "passed_sessions": sum(1 for s in sessions if s["passed"]),
        "average_trades": round(sum(s["trades"] for s in sessions) / count, 1),
    }


def run_training(dataset: dict[str, Any] | None = None, profiles: list[str] | None = None,
                 scenario_ids: list[str] | None = None) -> dict[str, Any]:
    data = dataset or load_dataset()
    profile_names = list(profiles or TRAINING_PROFILES.keys())
    for name in profile_names:
        if name not in TRAINING_PROFILES:
            raise ValueError(f"Unknown training profile: {name}")
    scenarios = list(data.get("scenarios") or [])
    if scenario_ids:
        wanted = set(scenario_ids)
        scenarios = [s for s in scenarios if s.get("id") in wanted]
    if not scenarios:
        raise ValueError("No training scenarios matched.")
    sessions: list[dict[str, Any]] = []
    for scenario in scenarios:
        for profile in profile_names:
            sessions.append(run_session(scenario, profile))
    return {
        "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "dataset_source": (data.get("meta") or {}).get("source", ""),
        "dataset_fetched_at": (data.get("meta") or {}).get("fetched_at", ""),
        "starting_equity": STARTING_CASH,
        "profiles": {name: TRAINING_PROFILES[name] for name in profile_names},
        "sessions": sessions,
        "summary": summarize_sessions(sessions),
    }


def format_training_summary(result: dict[str, Any], limit: int = 8) -> str:
    summary = result.get("summary") or {}
    if not summary.get("sessions"):
        return "No training sessions have been run yet. Use /training run or python3 tools/run_training.py."
    lines = [
        "**Practice-mode training summary**",
        f"Sessions: {summary['sessions']} | Passed: {summary['passed_sessions']} | Rule violations: {summary['total_rule_violations']}",
        f"Average return: {summary['avg_total_return_pct']:+.2f}% | Average buy-and-hold benchmark: {summary['avg_benchmark_return_pct']:+.2f}% | Average vs benchmark: {summary['avg_excess_return_pct']:+.2f} points",
        f"Average score: {summary['avg_score']:.2f}/100 | Worst drawdown: {summary['worst_drawdown_pct']:.2f}% | Average win rate (closed trades only): {summary['avg_win_rate_pct']:.2f}%",
        f"Stop-loss failures: {summary['stop_loss_failures']} | Position/invested limit breaches: {summary['position_limit_breaches']} | Daily-loss breaches: {summary['daily_loss_breaches']}",
        "",
    ]
    sessions = result.get("sessions") or []
    for session in sessions[-limit:]:
        flag = "PASS" if session["passed"] else "FAIL"
        lines.append(
            f"[{flag}] {session['scenario_id']} / {session['profile']}: return {session['total_return_pct']:+.2f}% vs "
            f"{session['benchmark_symbol']} {session['benchmark_return_pct']:+.2f}% | drawdown {session['max_drawdown_pct']:.2f}% | "
            f"win rate {('n/a' if session.get('win_rate_pct') is None else format(session['win_rate_pct'], '.1f') + '%')} | "
            f"score {session['score']:.1f} | violations {session['rule_violations']}"
        )
    lines.extend([
        "",
        "Training replays saved historical data in fake-money mode. It does not promise profits. "
        "The score rewards strict rule following and is adjusted a little for return vs the benchmark.",
    ])
    return "\n".join(lines)
