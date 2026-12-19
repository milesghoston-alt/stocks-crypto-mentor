"""Rule-based research strategy used by the practice training harness.

It uses only data available up to the current day: trend, relative strength,
volatility, and a simple research-quality check per asset. Every decision
writes a plain-English reason. It does not predict prices or promise profits.
"""

from __future__ import annotations

import math
from typing import Any

# Simple research profiles. Quality 2 = broad or strong business with a long
# record; 1 = acceptable but more cyclical or speculative; 0 = fails the
# research check (no cash flow or highly speculative).
RESEARCH_PROFILES: dict[str, dict[str, Any]] = {
    "SPY": {"quality": 2, "label": "broad US large-company index ETF", "vol_cap": 0.55},
    "QQQ": {"quality": 2, "label": "large technology index ETF", "vol_cap": 0.60},
    "IWM": {"quality": 1, "label": "small-company index ETF", "vol_cap": 0.60},
    "AAPL": {"quality": 2, "label": "large profitable company with a strong brand", "vol_cap": 0.55},
    "MSFT": {"quality": 2, "label": "large profitable company with recurring revenue", "vol_cap": 0.50},
    "NVDA": {"quality": 2, "label": "profitable leader with high growth and high expectations", "vol_cap": 0.75},
    "JPM": {"quality": 1, "label": "large bank tied to the economy and interest rates", "vol_cap": 0.50},
    "XOM": {"quality": 1, "label": "large energy company tied to oil prices", "vol_cap": 0.55},
    "GLD": {"quality": 0, "label": "gold ETF with no earnings or cash flow (fails the business research check)", "vol_cap": 0.40},
    "COIN": {"quality": 0, "label": "crypto exchange stock with highly volatile earnings (fails the strict research check)", "vol_cap": 1.10},
    "MARA": {"quality": 0, "label": "bitcoin miner with highly volatile economics (fails the strict research check)", "vol_cap": 1.20},
    "BTC-USD": {"quality": 1, "label": "largest crypto asset by market value; high volatility and no cash flow", "vol_cap": 1.50},
    "ETH-USD": {"quality": 1, "label": "large smart-contract crypto asset; high volatility and no cash flow", "vol_cap": 1.60},
    "SOL-USD": {"quality": 0, "label": "smaller, more volatile crypto asset (fails the strict research check)", "vol_cap": 1.80},
}

MIN_BARS = 55
COOLDOWN_AFTER_STOP = 5
COOLDOWN_AFTER_EXIT = 3


def sma(values: list[float], window: int) -> float | None:
    if len(values) < window:
        return None
    return sum(values[-window:]) / float(window)


def annualized_volatility(closes: list[float], window: int = 20) -> float:
    if len(closes) < window + 1:
        return 0.0
    returns = []
    start = len(closes) - window
    for idx in range(start, len(closes)):
        prev = closes[idx - 1]
        if prev > 0:
            returns.append(closes[idx] / prev - 1.0)
    if len(returns) < 2:
        return 0.0
    mean = sum(returns) / len(returns)
    variance = sum((r - mean) ** 2 for r in returns) / (len(returns) - 1)
    return math.sqrt(max(variance, 0.0)) * math.sqrt(252.0)


def market_regime(benchmark_closes: list[float]) -> dict[str, Any]:
    """Simple market filter: risky buying is allowed only in an uptrend."""
    if len(benchmark_closes) < MIN_BARS:
        return {"risk_on": False, "reason": "not enough benchmark history yet"}
    close = benchmark_closes[-1]
    s20 = sma(benchmark_closes, 20) or 0.0
    s50 = sma(benchmark_closes, 50) or 0.0
    risk_on = close > s50 and s20 >= s50 * 0.99
    if risk_on:
        reason = f"benchmark {close:.2f} is above its 50-day average {s50:.2f}"
    else:
        reason = f"benchmark {close:.2f} is not in a confirmed uptrend (50-day average {s50:.2f})"
    return {"risk_on": risk_on, "reason": reason, "sma20": s20, "sma50": s50}


def asset_research(symbol: str, closes: list[float], benchmark_closes: list[float]) -> dict[str, Any]:
    """Apply the research rules to one asset using closes up to today only."""
    profile = RESEARCH_PROFILES.get(symbol, {"quality": 1, "label": "no saved research profile", "vol_cap": 0.55})
    quality = int(profile.get("quality", 0))
    result: dict[str, Any] = {
        "symbol": symbol, "eligible": False, "score": 0.0, "quality": quality,
        "reason": "", "volatility": 0.0, "relative_strength_20d": 0.0,
    }
    if quality < 1:
        result["reason"] = f"Research check failed: {symbol} is {profile['label']}. No trade."
        return result
    if len(closes) < MIN_BARS or len(benchmark_closes) < MIN_BARS:
        result["reason"] = f"Research check: not enough price history yet for {symbol}. No trade."
        return result
    close = closes[-1]
    s20 = sma(closes, 20) or 0.0
    s50 = sma(closes, 50) or 0.0
    vol = annualized_volatility(closes, 20)
    ret20 = close / closes[-21] - 1.0 if closes[-21] > 0 else 0.0
    bench_ret20 = benchmark_closes[-1] / benchmark_closes[-21] - 1.0 if len(benchmark_closes) >= 21 and benchmark_closes[-21] > 0 else 0.0
    rel = ret20 - bench_ret20
    vol_cap = float(profile.get("vol_cap", 0.55))
    checks = {
        "trend": close > s50 and s20 > s50,
        "not_overextended": close <= s20 * 1.08 if s20 > 0 else False,
        "relative_strength": rel >= -0.03,
        "volatility_ok": vol <= vol_cap,
    }
    result.update({"volatility": vol, "relative_strength_20d": rel, "sma20": s20, "sma50": s50, "close": close})
    if not all(checks.values()):
        failed = [name for name, ok in checks.items() if not ok]
        result["reason"] = f"Research check: {symbol} did not pass {', '.join(failed)}. No trade."
        return result
    score = ((close / s50 - 1.0) * 100.0) + (rel * 50.0) + (quality * 2.0) - (vol * 5.0)
    result["eligible"] = True
    result["score"] = round(score, 4)
    result["reason"] = (
        f"Research rule passed for {symbol}: price {close:.2f} above the 50-day average {s50:.2f}; "
        f"20-day trend ahead of the benchmark by {rel * 100:+.1f} points; "
        f"20-day volatility {vol * 100:.1f}% is within the {vol_cap * 100:.0f}% limit; "
        f"quality check {quality}/2 ({profile['label']}); not more than 8% above its 20-day average."
    )
    return result


def exit_signal(closes: list[float]) -> bool:
    """Exit when price closes clearly below its 50-day average for two days.

    A 2% buffer reduces whipsaw exits when price only dips just under the
    average. This was added after round 1 training showed too many small
    trend-exit trades in calm markets.
    """
    if len(closes) < MIN_BARS:
        return False
    cur_sma = sma(closes, 50) or 0.0
    prev_sma = sum(closes[-51:-1]) / 50.0 if len(closes) >= 51 else cur_sma
    return closes[-1] < cur_sma * 0.98 and closes[-2] < prev_sma * 0.98
