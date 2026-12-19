# Practice-Mode Training Report

Generated: 2026-12-19T07:23:42Z

This report logs strict paper-trading training for Stocks and Crypto Mentor v1.1.0. Every session uses fake money, the same `PaperAccount` class and risk-rule checks as the friend's app, and saved historical daily bars. **It does not promise profits.** The goal is strict rule following, written research reasons, and reliable order handling.

## Final result at a glance

- **Sessions:** 24 (8 standard, 8 conservative, 8 tight)
- **Passed:** 24 / 24
- **Rule violations:** 0 total (stop-loss failures: 0; position or invested limit breaches: 0; daily-loss breaches: 0)
- **Average return:** +4.66% vs simple buy-and-hold benchmark -4.25% = **+8.91 percentage points**
- **Average score:** 93.98 / 100
- **Worst drawdown:** 9.85%
- **Average win rate (closed trades only):** 18.91%
- **Sessions that lost badly:** 0 (defined as return of -10% or worse, or drawdown of 20% or worse)

### How scoring works

- **70 points** for strict rule following. Each rule violation subtracts 25 points.
- **15 points** for drawdown control: full points up to 10% worst drawdown, minus 1 point per extra point below that.
- **15 points** for return versus the simple buy-and-hold benchmark: 7.5 at equal return, up to 15 at +10 points, down to 0 at -10 points.
- A session **passes** only when it has 0 rule violations and does not lose badly.

## Training setup

- **Data source:** Yahoo Finance public chart endpoint (free, no key) (fetched 2026-12-19T07:08:51Z). Daily bars are adjusted for splits and dividends where Yahoo provides adjusted close.
- **Scenarios:** 8 historical windows: calm uptrend, volatility and Q4 selloff, COVID crash and rebound, rate-hike bear market, crypto bear market, 2023 recovery, 2024 rally with August shock, and a choppy sideways market.
- **Profiles:** standard (10% max position, 8% stop, 3% daily loss, 90% max invested), conservative (5%, 6%, 2%, 60%), tight (8%, 5%, 2.5%, 75%). Each scenario runs under all three profiles.
- **Starting paper cash:** $100,000 fake dollars per session.
- **Rules enforced by the same code as the app:** max percent per position (hard cap 25%), stop-loss on every position, per-day loss limit that blocks new buys, max invested percent, and a written reason of at least 12 characters for every buy and sell.
- **Strategy rules:** buy only when the market filter is on (benchmark above its 50-day average), the asset is above its 50-day average with the 20-day average above the 50-day average, price is not more than 8% above its 20-day average, 20-day relative strength is not more than 3 points behind the benchmark, volatility is under the asset's limit, and the simple research-quality check passes. Sell on stop-loss, on a confirmed trend break, or trim when a position grows above the cap.
- **Benchmark:** simple buy-and-hold of SPY for stock scenarios and BTC-USD for the crypto bear scenario. No fees or slippage are modeled, buys and trend exits fill at the day's close, and stop-losses fill at the stop price or at the open if the market gaps below it.

## What the agent learned and what was fixed

### Round 1 baseline

- All 8 standard-profile sessions followed the strict rules: 0 stop-loss failures, 0 position-limit breaches, 0 daily-loss breaches, 0 rejected orders.
- The old score formula gave 100 to 5 of 8 sessions, so it could not separate clean sessions from stronger ones.
- The old exit rule (any 2 closes below the 50-day average) caused whipsaw exits: 22 exits and 68 trims in calm_2017 and 431 trades across the 8 sessions.
- Win rate displayed 0% when a session had no closed trades instead of showing n/a.

### After Round 1 (fixed before the final 24-session run)

- Added a 2% whipsaw buffer to the trend-exit rule: two consecutive closes at least 2% below the 50-day average are now required. Reason text in every exit records the rule.
- Trim only when a position grows more than 3% above the position cap, and trim back to 97% of the cap. This reduced churn while keeping every position under the cap at each close.
- Replaced the saturating score with a 0-100 score: up to 70 points for strict rule following, 15 for drawdown control (full points up to 10% drawdown), and 15 for return versus the simple buy-and-hold benchmark.
- Changed win rate to n/a when there are no closed trades, and averaged win rate only over sessions that closed at least one trade.
- Standard-profile trades fell from 431 to 266 (-38%), average return rose from +5.84% to +6.12%, worst drawdown fell from 9.95% to 9.85%, and rule violations stayed at 0.

### Other fixes found while testing alerts and broker code

- Alert engine: a stop-loss SELL alert and a watchlist BUY alert could fire for the same symbol on the same check. Fixed: any stop-loss alert (paper or broker) suppresses a buy candidate for that symbol, and an already-held symbol gets NO BUY instead of a buy candidate.
- Alert engine: alerts are blocked from ever using Moon Buff's feedback inbox as the recipient or sender. The friend's own address is required.
- Paper trading: every buy and sell now requires a written reason of at least 12 characters, and an existing position cannot be topped up above the position limit.
- Broker trading: real-money orders require live keys, real mode enabled with a typed phrase, a typed CONFIRM for every order, and the local real-order dollar limit. Real mode stays off until the user turns it on.

## Round 1 baseline: every session (8 standard sessions, old exit rule, old score)

Round 1 averages: return +5.83% | benchmark -4.25% | vs benchmark +10.09 points | old average score 97.16 | worst drawdown 9.95% | rule violations 0 | trades 431

| Scenario | Market condition | Profile | Return | Buy-and-hold benchmark | Return vs benchmark | Worst drawdown | Win rate | Rule violations | Trades | Stops | Score | Result |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| calm_2017 | calm up | standard | +31.00% | +20.78% | +10.22 pts | 3.73% | 45.5% | 0 | 119 | 0 | 100.00 | PASS |
| volatile_2018 | volatile down | standard | +0.00% | -18.30% | +18.30 pts | 0.00% | n/a | 0 | 0 | 0 | 100.00 | PASS |
| covid_2020 | volatile crash and rebound | standard | +21.85% | +9.03% | +12.82 pts | 4.78% | 50.0% | 0 | 56 | 0 | 100.00 | PASS |
| bear_2022 | down | standard | -9.51% | -24.27% | +14.76 pts | 9.95% | 0.0% | 0 | 54 | 6 | 100.00 | PASS |
| crypto_winter_2022 | volatile down | standard | -5.38% | -64.06% | +58.68 pts | 5.78% | 0.0% | 0 | 27 | 6 | 100.00 | PASS |
| recovery_2023 | up | standard | +13.12% | +21.12% | -8.00 pts | 2.29% | 0.0% | 0 | 33 | 0 | 92.00 | PASS |
| rally_2024 | volatile up | standard | -1.35% | +20.02% | -21.37 pts | 6.83% | 27.8% | 0 | 67 | 4 | 90.00 | PASS |
| sideways_2015 | calm choppy | standard | -3.05% | +1.65% | -4.70 pts | 4.91% | 20.8% | 0 | 75 | 1 | 95.30 | PASS |

## Final round: every session (24 sessions after fixes)

Final averages: return +4.66% | benchmark -4.25% | vs benchmark +8.91 points | average score 93.98 | worst drawdown 9.85% | rule violations 0 | passed 24/24

| Scenario | Market condition | Profile | Return | Buy-and-hold benchmark | Return vs benchmark | Worst drawdown | Win rate | Rule violations | Trades | Stops | Score | Result |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| calm_2017 | calm up | standard | +32.71% | +20.78% | +11.93 pts | 3.95% | 42.9% | 0 | 55 | 0 | 100.00 | PASS |
| calm_2017 | calm up | conservative | +15.29% | +20.78% | -5.49 pts | 2.05% | 42.9% | 0 | 58 | 0 | 88.38 | PASS |
| calm_2017 | calm up | tight | +25.46% | +20.78% | +4.68 pts | 3.27% | 42.9% | 0 | 55 | 0 | 96.01 | PASS |
| volatile_2018 | volatile down | standard | +0.00% | -18.30% | +18.30 pts | 0.00% | n/a | 0 | 0 | 0 | 100.00 | PASS |
| volatile_2018 | volatile down | conservative | +0.00% | -18.30% | +18.30 pts | 0.00% | n/a | 0 | 0 | 0 | 100.00 | PASS |
| volatile_2018 | volatile down | tight | +0.00% | -18.30% | +18.30 pts | 0.00% | n/a | 0 | 0 | 0 | 100.00 | PASS |
| covid_2020 | volatile crash and rebound | standard | +21.40% | +9.03% | +12.37 pts | 4.80% | 66.7% | 0 | 31 | 0 | 100.00 | PASS |
| covid_2020 | volatile crash and rebound | conservative | +9.73% | +9.03% | +0.70 pts | 2.39% | 40.0% | 0 | 45 | 2 | 93.03 | PASS |
| covid_2020 | volatile crash and rebound | tight | +16.31% | +9.03% | +7.28 pts | 3.82% | 40.0% | 0 | 40 | 2 | 97.96 | PASS |
| bear_2022 | down | standard | -9.41% | -24.27% | +14.86 pts | 9.85% | 5.6% | 0 | 45 | 8 | 100.00 | PASS |
| bear_2022 | down | conservative | -4.52% | -24.27% | +19.75 pts | 4.75% | 5.3% | 0 | 48 | 13 | 100.00 | PASS |
| bear_2022 | down | tight | -6.91% | -24.27% | +17.36 pts | 7.28% | 0.0% | 0 | 45 | 16 | 100.00 | PASS |
| crypto_winter_2022 | volatile down | standard | -5.68% | -64.06% | +58.38 pts | 6.04% | 0.0% | 0 | 23 | 6 | 100.00 | PASS |
| crypto_winter_2022 | volatile down | conservative | -2.32% | -64.06% | +61.74 pts | 2.61% | 0.0% | 0 | 25 | 9 | 100.00 | PASS |
| crypto_winter_2022 | volatile down | tight | -3.18% | -64.06% | +60.88 pts | 3.73% | 0.0% | 0 | 23 | 9 | 100.00 | PASS |
| recovery_2023 | up | standard | +12.81% | +21.12% | -8.31 pts | 2.30% | 0.0% | 0 | 22 | 0 | 86.27 | PASS |
| recovery_2023 | up | conservative | +6.34% | +21.12% | -14.78 pts | 1.15% | 0.0% | 0 | 28 | 1 | 85.00 | PASS |
| recovery_2023 | up | tight | +9.55% | +21.12% | -11.57 pts | 1.80% | 0.0% | 0 | 24 | 2 | 85.00 | PASS |
| rally_2024 | volatile up | standard | +0.37% | +20.02% | -19.65 pts | 6.47% | 30.8% | 0 | 43 | 4 | 85.00 | PASS |
| rally_2024 | volatile up | conservative | +0.35% | +20.02% | -19.67 pts | 3.20% | 28.6% | 0 | 46 | 8 | 85.00 | PASS |
| rally_2024 | volatile up | tight | +0.14% | +20.02% | -19.88 pts | 5.02% | 17.6% | 0 | 53 | 11 | 85.00 | PASS |
| sideways_2015 | calm choppy | standard | -3.22% | +1.65% | -4.87 pts | 4.62% | 11.8% | 0 | 47 | 3 | 88.85 | PASS |
| sideways_2015 | calm choppy | conservative | -1.53% | +1.65% | -3.18 pts | 2.50% | 11.1% | 0 | 52 | 9 | 90.11 | PASS |
| sideways_2015 | calm choppy | tight | -1.86% | +1.65% | -3.51 pts | 3.69% | 11.1% | 0 | 49 | 10 | 89.87 | PASS |

### By risk profile

| Profile | Sessions | Avg return | Avg benchmark | Avg vs benchmark | Avg score | Worst drawdown | Rule violations | Passed |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| standard | 8 | +6.12% | -4.25% | +10.38 pts | 95.02 | 9.85% | 0 | 8/8 |
| conservative | 8 | +2.92% | -4.25% | +7.17 pts | 92.69 | 4.75% | 0 | 8/8 |
| tight | 8 | +4.94% | -4.25% | +9.20 pts | 94.23 | 7.28% | 0 | 8/8 |

## Honest notes and limits

- The strategy is rule-based training logic, not a profit forecast. It lagged the benchmark in the 2023 recovery and 2024 rally because its market filter and volatility limits kept it cautious; it still passed because its drawdowns stayed small and it followed every rule.
- Win rate counts only fully closed trades (stops, trend exits); partial trims are not counted as closed trades. Several calm-market winners were still open at the end, so win rate is not a measure of total profit.
- Training used saved daily history with no fees, slippage, taxes, or halted markets. Real fills can be worse, and stop-losses can gap through.
- The Alpaca broker code and alert email code were tested with local fakes and a simulated SMTP server in unit tests, not with real money or a real inbox. No keys are included in the package.
- The Windows and Mac installers keep their existing behavior; the new files are copied by both installers. Real Windows and real macOS testing is still recommended before a wide release.
- Past simulated results do not predict future results. This report is educational, not financial advice.

## Reproduce

```
python3 tools/fetch_training_data.py --keep   # optional: refresh free historical bars
python3 tools/run_training.py                # writes training_results.json and this report
python3 -m unittest discover -s tests -v
```

