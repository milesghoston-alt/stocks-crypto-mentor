#!/usr/bin/env python3
"""Fetch free daily historical bars for the offline training harness.

Data source: Yahoo Finance public chart endpoint (no API key, no account).
Output: training_data/market_history.json

The file is committed so training runs offline and stays reproducible. If the
network blocks Yahoo, use a previously saved copy or pass --keep to keep the
existing file.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUTPUT = ROOT / "training_data" / "market_history.json"
USER_AGENT = "Mozilla/5.0 (compatible; StocksCryptoMentor/1.1; training data; educational)"

STOCKS = ["SPY", "QQQ", "AAPL", "MSFT", "NVDA", "JPM", "XOM", "GLD", "IWM", "COIN", "MARA"]
SCENARIOS = [
    {
        "id": "calm_2017",
        "name": "2017 calm uptrend",
        "condition": "calm up",
        "start": "2017-01-03",
        "end": "2017-12-29",
        "symbols": ["SPY", "QQQ", "AAPL", "MSFT", "JPM", "XOM", "GLD", "BTC-USD"],
        "benchmark": ["SPY"],
    },
    {
        "id": "volatile_2018",
        "name": "2018 volatility and Q4 selloff",
        "condition": "volatile down",
        "start": "2018-09-04",
        "end": "2018-12-24",
        "symbols": ["SPY", "QQQ", "AAPL", "MSFT", "NVDA", "JPM", "XOM", "BTC-USD"],
        "benchmark": ["SPY"],
    },
    {
        "id": "covid_2020",
        "name": "2020 COVID crash and rebound",
        "condition": "volatile crash and rebound",
        "start": "2020-01-02",
        "end": "2020-08-28",
        "symbols": ["SPY", "QQQ", "AAPL", "MSFT", "NVDA", "JPM", "XOM", "GLD", "BTC-USD"],
        "benchmark": ["SPY"],
    },
    {
        "id": "bear_2022",
        "name": "2022 rate-hike bear market",
        "condition": "down",
        "start": "2022-01-03",
        "end": "2022-10-14",
        "symbols": ["SPY", "QQQ", "AAPL", "MSFT", "NVDA", "JPM", "XOM", "GLD", "BTC-USD"],
        "benchmark": ["SPY"],
    },
    {
        "id": "crypto_winter_2022",
        "name": "2022 crypto bear market",
        "condition": "volatile down",
        "start": "2022-01-03",
        "end": "2022-11-18",
        "symbols": ["BTC-USD", "ETH-USD", "SOL-USD", "COIN", "MARA", "SPY"],
        "benchmark": ["BTC-USD"],
    },
    {
        "id": "recovery_2023",
        "name": "2023 recovery and AI rally",
        "condition": "up",
        "start": "2023-01-03",
        "end": "2023-07-31",
        "symbols": ["SPY", "QQQ", "AAPL", "MSFT", "NVDA", "JPM", "XOM", "GLD", "BTC-USD"],
        "benchmark": ["SPY"],
    },
    {
        "id": "rally_2024",
        "name": "2024 rally and August shock",
        "condition": "volatile up",
        "start": "2024-01-02",
        "end": "2024-08-30",
        "symbols": ["SPY", "QQQ", "AAPL", "MSFT", "NVDA", "JPM", "XOM", "GLD", "BTC-USD"],
        "benchmark": ["SPY"],
    },
    {
        "id": "sideways_2015",
        "name": "2015-2016 choppy sideways market",
        "condition": "calm choppy",
        "start": "2015-06-01",
        "end": "2016-06-30",
        "symbols": ["SPY", "QQQ", "AAPL", "MSFT", "JPM", "XOM", "GLD", "IWM"],
        "benchmark": ["SPY"],
    },
]


def _epoch(day: str) -> int:
    return int(datetime.strptime(day, "%Y-%m-%d").replace(tzinfo=timezone.utc).timestamp())


def fetch_symbol(symbol: str, start: str, end: str) -> list[list]:
    query = urllib.parse.urlencode({
        "period1": _epoch(start),
        "period2": _epoch(end) + 86400,
        "interval": "1d",
        "events": "div,split",
        "includeAdjustedClose": "true",
    })
    url = f"https://query1.finance.yahoo.com/v8/finance/chart/{urllib.parse.quote(symbol)}?{query}"
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": "application/json"})
    last_error: Exception | None = None
    for attempt in range(3):
        try:
            with urllib.request.urlopen(request, timeout=25) as response:
                data = json.loads(response.read(3_000_000).decode("utf-8", "replace"))
            results = ((data or {}).get("chart") or {}).get("result") or []
            if not results:
                raise RuntimeError("No chart result")
            result = results[0]
            timestamps = result.get("timestamp") or []
            quote = (result.get("indicators", {}).get("quote") or [{}])[0]
            adjusted = (result.get("indicators", {}).get("adjclose") or [{}])[0].get("adjclose") or []
            opens, highs, lows, closes, volumes = (quote.get(k) or [] for k in ("open", "high", "low", "close", "volume"))
            bars: list[list] = []
            for idx, stamp in enumerate(timestamps):
                if idx >= len(closes):
                    break
                o, h, l, c = opens[idx], highs[idx], lows[idx], closes[idx]
                if None in (o, h, l, c) or c <= 0 or o <= 0:
                    continue
                factor = 1.0
                if idx < len(adjusted) and adjusted[idx] and closes[idx]:
                    factor = float(adjusted[idx]) / float(closes[idx])
                day = datetime.fromtimestamp(stamp, tz=timezone.utc).strftime("%Y-%m-%d")
                volume = int(volumes[idx]) if idx < len(volumes) and volumes[idx] is not None else 0
                decimals = 4 if c >= 1 else 6
                bars.append([
                    day,
                    round(float(o) * factor, decimals),
                    round(float(h) * factor, decimals),
                    round(float(l) * factor, decimals),
                    round(float(c) * factor, decimals),
                    max(volume, 0),
                ])
            # Keep bars inside the requested window.
            bars = [b for b in bars if start <= b[0] <= end]
            if len(bars) < 40:
                raise RuntimeError(f"Only {len(bars)} bars")
            return bars
        except Exception as exc:  # noqa: BLE001
            last_error = exc
            time.sleep(1.5 * (attempt + 1))
    raise RuntimeError(f"Could not fetch {symbol}: {last_error}")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Fetch free daily bars for the training harness.")
    parser.add_argument("--keep", action="store_true", help="Keep the existing output if the download fails.")
    parser.add_argument("--output", default=str(OUTPUT))
    args = parser.parse_args(argv)
    output = Path(args.output)
    cache: dict[tuple[str, str, str], list[list]] = {}
    scenarios = []
    try:
        for scenario in SCENARIOS:
            bars = {}
            for symbol in scenario["symbols"]:
                key = (symbol, scenario["start"], scenario["end"])
                if key not in cache:
                    cache[key] = fetch_symbol(symbol, scenario["start"], scenario["end"])
                    time.sleep(0.35)
                bars[symbol] = cache[key]
            item = dict(scenario)
            item["bars"] = bars
            scenarios.append(item)
            print(f"Fetched {scenario['id']}: {len(bars)} symbols, {min(len(v) for v in bars.values())}-{max(len(v) for v in bars.values())} bars")
    except Exception as exc:  # noqa: BLE001
        print(f"Download failed: {exc}", file=sys.stderr)
        if args.keep and output.is_file():
            print("Keeping the existing dataset.", file=sys.stderr)
            return 0
        return 1
    payload = {
        "meta": {
            "source": "Yahoo Finance public chart endpoint (free, no key)",
            "fetched_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "note": "Daily bars adjusted for splits and dividends where Yahoo provides adjusted close. For offline training only.",
            "price_basis": "adjusted OHLC, USD",
        },
        "scenarios": scenarios,
    }
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(payload, separators=(",", ":"), ensure_ascii=True) + "\n", encoding="utf-8")
    print(f"Wrote {output} ({output.stat().st_size} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
