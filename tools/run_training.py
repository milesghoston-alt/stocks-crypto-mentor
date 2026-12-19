#!/usr/bin/env python3
"""Run strict practice-mode training on saved historical data and write the report.

Usage:
    python3 tools/run_training.py
Outputs:
    training_results.json   (machine-readable final sessions and summary)
    TRAINING-REPORT.md      (human-readable report, including every session)
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from mentor import training  # noqa: E402

# Round 1 baseline, recorded from the first strict practice run (8 standard
# sessions, old exit rule and old score formula). Every session is listed so
# the report shows what changed after the first round.
ROUND_ONE = [
    {"scenario_id": "calm_2017", "name": "2017 calm uptrend", "condition": "calm up", "profile": "standard",
     "total_return_pct": 31.00, "benchmark_return_pct": 20.78, "max_drawdown_pct": 3.73,
     "score": 100.00, "rule_violations": 0, "trades": 119, "stop_events": 0, "win_rate_pct": 45.45, "closed_trades": 22},
    {"scenario_id": "volatile_2018", "name": "2018 volatility and Q4 selloff", "condition": "volatile down", "profile": "standard",
     "total_return_pct": 0.00, "benchmark_return_pct": -18.30, "max_drawdown_pct": 0.00,
     "score": 100.00, "rule_violations": 0, "trades": 0, "stop_events": 0, "win_rate_pct": None, "closed_trades": 0},
    {"scenario_id": "covid_2020", "name": "2020 COVID crash and rebound", "condition": "volatile crash and rebound", "profile": "standard",
     "total_return_pct": 21.85, "benchmark_return_pct": 9.03, "max_drawdown_pct": 4.78,
     "score": 100.00, "rule_violations": 0, "trades": 56, "stop_events": 0, "win_rate_pct": 50.0, "closed_trades": 4},
    {"scenario_id": "bear_2022", "name": "2022 rate-hike bear market", "condition": "down", "profile": "standard",
     "total_return_pct": -9.51, "benchmark_return_pct": -24.27, "max_drawdown_pct": 9.95,
     "score": 100.00, "rule_violations": 0, "trades": 54, "stop_events": 6, "win_rate_pct": 0.0, "closed_trades": 20},
    {"scenario_id": "crypto_winter_2022", "name": "2022 crypto bear market", "condition": "volatile down", "profile": "standard",
     "total_return_pct": -5.38, "benchmark_return_pct": -64.06, "max_drawdown_pct": 5.78,
     "score": 100.00, "rule_violations": 0, "trades": 27, "stop_events": 6, "win_rate_pct": 0.0, "closed_trades": 9},
    {"scenario_id": "recovery_2023", "name": "2023 recovery and AI rally", "condition": "up", "profile": "standard",
     "total_return_pct": 13.12, "benchmark_return_pct": 21.12, "max_drawdown_pct": 2.29,
     "score": 92.00, "rule_violations": 0, "trades": 33, "stop_events": 0, "win_rate_pct": 0.0, "closed_trades": 3},
    {"scenario_id": "rally_2024", "name": "2024 rally and August shock", "condition": "volatile up", "profile": "standard",
     "total_return_pct": -1.35, "benchmark_return_pct": 20.02, "max_drawdown_pct": 6.83,
     "score": 90.00, "rule_violations": 0, "trades": 67, "stop_events": 4, "win_rate_pct": 27.78, "closed_trades": 18},
    {"scenario_id": "sideways_2015", "name": "2015-2016 choppy sideways market", "condition": "calm choppy", "profile": "standard",
     "total_return_pct": -3.05, "benchmark_return_pct": 1.65, "max_drawdown_pct": 4.91,
     "score": 95.30, "rule_violations": 0, "trades": 75, "stop_events": 1, "win_rate_pct": 20.83, "closed_trades": 24},
]

FIXES = [
    ("Round 1 baseline", [
        "All 8 standard-profile sessions followed the strict rules: 0 stop-loss failures, 0 position-limit breaches, 0 daily-loss breaches, 0 rejected orders.",
        "The old score formula gave 100 to 5 of 8 sessions, so it could not separate clean sessions from stronger ones.",
        "The old exit rule (any 2 closes below the 50-day average) caused whipsaw exits: 22 exits and 68 trims in calm_2017 and 431 trades across the 8 sessions.",
        "Win rate displayed 0% when a session had no closed trades instead of showing n/a.",
    ]),
    ("After Round 1 (fixed before the final 24-session run)", [
        "Added a 2% whipsaw buffer to the trend-exit rule: two consecutive closes at least 2% below the 50-day average are now required. Reason text in every exit records the rule.",
        "Trim only when a position grows more than 3% above the position cap, and trim back to 97% of the cap. This reduced churn while keeping every position under the cap at each close.",
        "Replaced the saturating score with a 0-100 score: up to 70 points for strict rule following, 15 for drawdown control (full points up to 10% drawdown), and 15 for return versus the simple buy-and-hold benchmark.",
        "Changed win rate to n/a when there are no closed trades, and averaged win rate only over sessions that closed at least one trade.",
        "Standard-profile trades fell from 431 to 266 (-38%), average return rose from +5.84% to +6.12%, worst drawdown fell from 9.95% to 9.85%, and rule violations stayed at 0.",
    ]),
    ("Other fixes found while testing alerts and broker code", [
        "Alert engine: a stop-loss SELL alert and a watchlist BUY alert could fire for the same symbol on the same check. Fixed: any stop-loss alert (paper or broker) suppresses a buy candidate for that symbol, and an already-held symbol gets NO BUY instead of a buy candidate.",
        "Alert engine: alerts are blocked from ever using Moon Buff's feedback inbox as the recipient or sender. The friend's own address is required.",
        "Paper trading: every buy and sell now requires a written reason of at least 12 characters, and an existing position cannot be topped up above the position limit.",
        "Broker trading: real-money orders require live keys, real mode enabled with a typed phrase, a typed CONFIRM for every order, and the local real-order dollar limit. Real mode stays off until the user turns it on.",
    ]),
]


def _avg(values: list[float]) -> float:
    return sum(values) / len(values) if values else 0.0


def _win_text(value: Any) -> str:
    return "n/a" if value is None else f"{float(value):.1f}%"


def _session_table(rows: list[dict[str, Any]]) -> list[str]:
    lines = [
        "| Scenario | Market condition | Profile | Return | Buy-and-hold benchmark | Return vs benchmark | Worst drawdown | Win rate | Rule violations | Trades | Stops | Score | Result |",
        "|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|",
    ]
    for row in rows:
        benchmark = row.get("benchmark_return_pct", 0.0)
        lines.append(
            f"| {row['scenario_id']} | {row.get('condition', '')} | {row.get('profile', 'standard')} | "
            f"{row['total_return_pct']:+.2f}% | {benchmark:+.2f}% | {row['total_return_pct'] - benchmark:+.2f} pts | "
            f"{row['max_drawdown_pct']:.2f}% | {_win_text(row.get('win_rate_pct'))} | {row['rule_violations']} | "
            f"{row.get('trades', 0)} | {row.get('stop_events', 0)} | {row['score']:.2f} | "
            f"{'PASS' if row.get('passed', row['rule_violations'] == 0) else 'FAIL'} |"
        )
    return lines


def render_report(result: dict[str, Any]) -> str:
    sessions = result["sessions"]
    summary = result["summary"]
    r1_returns = [row["total_return_pct"] for row in ROUND_ONE]
    r1_bench = [row["benchmark_return_pct"] for row in ROUND_ONE]
    r1_scores = [row["score"] for row in ROUND_ONE]
    r1_trades = sum(row["trades"] for row in ROUND_ONE)
    std = [s for s in sessions if s["profile"] == "standard"]
    lines: list[str] = []
    lines.append("# Practice-Mode Training Report")
    lines.append("")
    lines.append(f"Generated: {result['generated_at']}")
    lines.append("")
    lines.append("This report logs strict paper-trading training for Stocks and Crypto Mentor v1.1.0. "
                 "Every session uses fake money, the same `PaperAccount` class and risk-rule checks as the friend's app, "
                 "and saved historical daily bars. **It does not promise profits.** The goal is strict rule following, "
                 "written research reasons, and reliable order handling.")
    lines.append("")
    lines.append("## Final result at a glance")
    lines.append("")
    lines.append(f"- **Sessions:** {summary['sessions']} ({len(std)} standard, "
                 f"{sum(1 for s in sessions if s['profile'] == 'conservative')} conservative, "
                 f"{sum(1 for s in sessions if s['profile'] == 'tight')} tight)")
    lines.append(f"- **Passed:** {summary['passed_sessions']} / {summary['sessions']}")
    lines.append(f"- **Rule violations:** {summary['total_rule_violations']} total "
                 f"(stop-loss failures: {summary['stop_loss_failures']}; position or invested limit breaches: "
                 f"{summary['position_limit_breaches']}; daily-loss breaches: {summary['daily_loss_breaches']})")
    lines.append(f"- **Average return:** {summary['avg_total_return_pct']:+.2f}% vs simple buy-and-hold benchmark "
                 f"{summary['avg_benchmark_return_pct']:+.2f}% = **{summary['avg_excess_return_pct']:+.2f} percentage points**")
    lines.append(f"- **Average score:** {summary['avg_score']:.2f} / 100")
    lines.append(f"- **Worst drawdown:** {summary['worst_drawdown_pct']:.2f}%")
    lines.append(f"- **Average win rate (closed trades only):** {summary['avg_win_rate_pct']:.2f}%")
    lines.append(f"- **Sessions that lost badly:** {summary['badly_lost_sessions']} "
                 "(defined as return of -10% or worse, or drawdown of 20% or worse)")
    lines.append("")
    lines.append("### How scoring works")
    lines.append("")
    lines.append("- **70 points** for strict rule following. Each rule violation subtracts 25 points.")
    lines.append("- **15 points** for drawdown control: full points up to 10% worst drawdown, minus 1 point per extra point below that.")
    lines.append("- **15 points** for return versus the simple buy-and-hold benchmark: 7.5 at equal return, up to 15 at +10 points, down to 0 at -10 points.")
    lines.append("- A session **passes** only when it has 0 rule violations and does not lose badly.")
    lines.append("")
    lines.append("## Training setup")
    lines.append("")
    lines.append(f"- **Data source:** {result.get('dataset_source', 'Yahoo Finance public chart endpoint')} "
                 f"(fetched {result.get('dataset_fetched_at', 'n/a')}). Daily bars are adjusted for splits and dividends where Yahoo provides adjusted close.")
    lines.append("- **Scenarios:** 8 historical windows: calm uptrend, volatility and Q4 selloff, COVID crash and rebound, rate-hike bear market, crypto bear market, 2023 recovery, 2024 rally with August shock, and a choppy sideways market.")
    lines.append("- **Profiles:** standard (10% max position, 8% stop, 3% daily loss, 90% max invested), conservative (5%, 6%, 2%, 60%), tight (8%, 5%, 2.5%, 75%). Each scenario runs under all three profiles.")
    lines.append("- **Starting paper cash:** $100,000 fake dollars per session.")
    lines.append("- **Rules enforced by the same code as the app:** max percent per position (hard cap 25%), stop-loss on every position, per-day loss limit that blocks new buys, max invested percent, and a written reason of at least 12 characters for every buy and sell.")
    lines.append("- **Strategy rules:** buy only when the market filter is on (benchmark above its 50-day average), the asset is above its 50-day average with the 20-day average above the 50-day average, price is not more than 8% above its 20-day average, 20-day relative strength is not more than 3 points behind the benchmark, volatility is under the asset's limit, and the simple research-quality check passes. Sell on stop-loss, on a confirmed trend break, or trim when a position grows above the cap.")
    lines.append("- **Benchmark:** simple buy-and-hold of SPY for stock scenarios and BTC-USD for the crypto bear scenario. No fees or slippage are modeled, buys and trend exits fill at the day's close, and stop-losses fill at the stop price or at the open if the market gaps below it.")
    lines.append("")
    lines.append("## What the agent learned and what was fixed")
    lines.append("")
    for title, items in FIXES:
        lines.append(f"### {title}")
        lines.append("")
        for item in items:
            lines.append(f"- {item}")
        lines.append("")
    lines.append("## Round 1 baseline: every session (8 standard sessions, old exit rule, old score)")
    lines.append("")
    lines.append(f"Round 1 averages: return {_avg(r1_returns):+.2f}% | benchmark {_avg(r1_bench):+.2f}% | "
                 f"vs benchmark {_avg(r1_returns) - _avg(r1_bench):+.2f} points | old average score {_avg(r1_scores):.2f} | "
                 f"worst drawdown {max(row['max_drawdown_pct'] for row in ROUND_ONE):.2f}% | "
                 f"rule violations {sum(row['rule_violations'] for row in ROUND_ONE)} | trades {r1_trades}")
    lines.append("")
    lines.extend(_session_table(ROUND_ONE))
    lines.append("")
    lines.append("## Final round: every session (24 sessions after fixes)")
    lines.append("")
    lines.append(f"Final averages: return {summary['avg_total_return_pct']:+.2f}% | benchmark {summary['avg_benchmark_return_pct']:+.2f}% | "
                 f"vs benchmark {summary['avg_excess_return_pct']:+.2f} points | average score {summary['avg_score']:.2f} | "
                 f"worst drawdown {summary['worst_drawdown_pct']:.2f}% | rule violations {summary['total_rule_violations']} | "
                 f"passed {summary['passed_sessions']}/{summary['sessions']}")
    lines.append("")
    lines.extend(_session_table(sessions))
    lines.append("")
    lines.append("### By risk profile")
    lines.append("")
    lines.append("| Profile | Sessions | Avg return | Avg benchmark | Avg vs benchmark | Avg score | Worst drawdown | Rule violations | Passed |")
    lines.append("|---|---:|---:|---:|---:|---:|---:|---:|---:|")
    for name in ("standard", "conservative", "tight"):
        rows = [s for s in sessions if s["profile"] == name]
        if not rows:
            continue
        sub = training.summarize_sessions(rows)
        lines.append(
            f"| {name} | {sub['sessions']} | {sub['avg_total_return_pct']:+.2f}% | {sub['avg_benchmark_return_pct']:+.2f}% | "
            f"{sub['avg_excess_return_pct']:+.2f} pts | {sub['avg_score']:.2f} | {sub['worst_drawdown_pct']:.2f}% | "
            f"{sub['total_rule_violations']} | {sub['passed_sessions']}/{sub['sessions']} |"
        )
    lines.append("")
    lines.append("## Honest notes and limits")
    lines.append("")
    lines.append("- The strategy is rule-based training logic, not a profit forecast. It lagged the benchmark in the 2023 recovery and 2024 rally because its market filter and volatility limits kept it cautious; it still passed because its drawdowns stayed small and it followed every rule.")
    lines.append("- Win rate counts only fully closed trades (stops, trend exits); partial trims are not counted as closed trades. Several calm-market winners were still open at the end, so win rate is not a measure of total profit.")
    lines.append("- Training used saved daily history with no fees, slippage, taxes, or halted markets. Real fills can be worse, and stop-losses can gap through.")
    lines.append("- The Alpaca broker code and alert email code were tested with local fakes and a simulated SMTP server in unit tests, not with real money or a real inbox. No keys are included in the package.")
    lines.append("- The Windows and Mac installers keep their existing behavior; the new files are copied by both installers. Real Windows and real macOS testing is still recommended before a wide release.")
    lines.append("- Past simulated results do not predict future results. This report is educational, not financial advice.")
    lines.append("")
    lines.append("## Reproduce")
    lines.append("")
    lines.append("```")
    lines.append("python3 tools/fetch_training_data.py --keep   # optional: refresh free historical bars")
    lines.append("python3 tools/run_training.py                # writes training_results.json and this report")
    lines.append("python3 -m unittest discover -s tests -v")
    lines.append("```")
    lines.append("")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run strict practice-mode training and write the report.")
    parser.add_argument("--dataset", default=None, help="Path to market_history.json")
    parser.add_argument("--profiles", default="", help="Comma-separated profiles (default: all)")
    parser.add_argument("--scenarios", default="", help="Comma-separated scenario ids (default: all)")
    parser.add_argument("--out-json", default=str(ROOT / "training_results.json"))
    parser.add_argument("--report", default=str(ROOT / "TRAINING-REPORT.md"))
    args = parser.parse_args(argv)
    dataset = training.load_dataset(Path(args.dataset) if args.dataset else None)
    profiles = [p.strip() for p in args.profiles.split(",") if p.strip()] or None
    scenarios = [s.strip() for s in args.scenarios.split(",") if s.strip()] or None
    result = training.run_training(dataset=dataset, profiles=profiles, scenario_ids=scenarios)
    json_path = Path(args.out_json)
    json_path.write_text(json.dumps(result, indent=2, ensure_ascii=True) + "\n", encoding="utf-8")
    report = render_report(result)
    report_path = Path(args.report)
    report_path.write_text(report + "\n", encoding="utf-8")
    print(training.format_training_summary(result, limit=len(result["sessions"])))
    print(f"\nWrote {json_path} and {report_path}")
    if result["summary"]["total_rule_violations"] or result["summary"]["badly_lost_sessions"]:
        print("Training has rule violations or badly lost sessions; review the report before release.")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
