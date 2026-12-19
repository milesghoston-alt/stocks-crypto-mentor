# Coverage Map: What the Mentor Covers

The target is to cover at least 80% of what a beginner-to-intermediate investor needs to learn, research safely, plan, and avoid common mistakes. This file maps each requested capability to the files that deliver it.

## Quick numbers

- 12 modules
- 48 lessons
- 48 quiz questions (one or more per lesson)
- 149 glossary entries
- 17 quick comparison answers
- 12-week plan, four lessons per week
- 4 groups of free research and safety links
- 3 interactive planning tools: risk check, position-size calculator, research note generator
- Local watchlist and progress tracking

Run `python3 tools/build_release.py` to print the current counts from the live pack.

## Required topics

| Requirement | Where it is covered |
|---|---|
| How the stock market works | Module 2 (m02-l1 to m02-l4), Module 9 |
| What a share is | m02-l1, glossary `Share` and `Stock` |
| Exchanges | m02-l2, m02-l3, glossary `Exchange` |
| ETFs and index funds | Module 3, FAQ `etf-vs-mutual-fund`, FAQ `etf-vs-stock`, glossary `ETF`, `Index fund` |
| Mutual funds | m03-l2, m03-l3, FAQ `etf-vs-mutual-fund`, glossary `Mutual fund` |
| Bonds | Module 4, glossary `Bond`, FAQ `bond-vs-bond-fund` |
| Dividends | Module 5, m05-l1 and m05-l2, glossary `Dividend` |
| Market cap and sectors | m02-l4, m07-l1, glossary `Market capitalization`, `Sector` |
| How crypto works | Module 10, Module 11 |
| Coins vs tokens | m10-l2, FAQ `coins-vs-tokens`, glossary `Coin`, `Token` |
| Crypto exchanges | m11-l1, FAQ `cex-vs-dex`, glossary `Centralized exchange (CEX)`, `Decentralized exchange (DEX)` |
| Wallets and security | m10-l4, m11-l4, FAQ `hot-vs-cold-wallet`, glossary `Wallet`, `Seed phrase`, `Private key` |
| Stablecoins | m11-l2, FAQ `stablecoin-vs-crypto`, glossary `Stablecoin` |
| Reading company basics: revenue, profit, debt, PE | Module 6, m07-l2, m07-l3, glossary `PE ratio`, `PEG ratio`, `Free cash flow`, `EPS` |
| Research with free sources | m08-l1, m08-l2, m08-l3, `/sources`, source catalog in `knowledge/reference.json` |
| Build a watchlist | m08-l4, `/watchlist`, local `watchlist.json` |
| Order types | m09-l2, FAQ `market-vs-limit-order`, FAQ `stop-vs-stop-limit` |
| Fees | m09-l3, m03-l3, glossary `Expense ratio`, `Bid-ask spread`, `Commission` |
| US tax basics | m12-l3, FAQ `roth-vs-traditional-ira`, FAQ `ira-vs-401k`, glossary `Wash sale`, `Tax-loss harvesting`, `Cost basis` |
| Spot scams, pump-and-dump, hype | m11-l4, m12-l4, `/scam`, scam patterns in `mentor/engine.py`, red flags in `knowledge/reference.json` |
| No guaranteed returns; only invest what you can lose | m01-l1, m01-l2, m12-l1, engine refusal patterns, `/risk`, `/size` |
| Diversification and position sizing | m03-l1, m12-l1, `/size`, see also m03-l4 |
| Crypto volatility and fraud signs | m10-l1, m11-l2, m11-l3, m11-l4, `/scam` |
| Honest "I don't know" | `KnowledgeBase.answer_query` score threshold and strong-match rule; `UNKNOWN_REPLY` in `mentor/engine.py`; tests |
| Not a licensed adviser; no promises or all-in calls | `DISCLAIMER`, `ADVICE_PATTERNS` in `mentor/engine.py`, `/disclaimer`, tests |
| Works offline; free-form questions | Local JSON/Markdown pack, local search index, no network needed for core; one-shot `--ask` and interactive free text |
| Free online prices (optional) | `mentor/live.py` (CoinGecko and Yahoo Finance public endpoints, no keys, graceful fallback) |
| Beginner-friendly: short lessons, quizzes, plan | `knowledge/lessons/*.md`, `knowledge/quizzes.json`, `knowledge/plan.json`, `/learn`, `/quiz`, `/plan` |
| Update command / GitHub connection | `/update`, `mentor/update.py`, public repo `milesghoston-alt/stocks-crypto-mentor` |
| Feedback to Moon Buff inbox | `/feedback`, `mentor/feedback.py`, `mailto:Moonbuff1.0@outlook.com` plus saved text file |
| No secrets, keys, or private Buffy data | `tests/test_mentor.py` secret scan and ZIP content audit; README security notes |
| One-step installer for Mac and Windows | `Install-Mac.command`, `Install-Windows.bat`, `install/install-windows.ps1` |

## Extra topics included beyond the minimum

- Emergency fund, goals, time horizon, and account types (401(k), IRA, Roth IRA, HSA, 529)
- Compounding, inflation, and the Rule of 72
- Fund factsheets, tracking, turnover, and core-satellite building
- Bond risks, duration, Treasury types, TIPS, I bonds, yield curve
- Buybacks, splits, dilution, stock-based compensation, and earnings quality
- Valuation methods: PE, PEG, P/S, P/B, FCF yield, EV/EBITDA, DCF concept, margin of safety
- Moats, management, capital allocation, and value traps
- Crypto: Ethereum, smart contracts, gas, Layer 2, DeFi, staking, proof of work vs proof of stake, tokenomics, FDV, unlocks, bridges, stablecoin depeg risk, historical failures (TerraUSD, Celsius, Voyager, BlockFi, USDC 2023 scare)
- Margin, short selling, options, and leveraged crypto futures
- Tax-loss harvesting, cost basis, wash-sale difference for crypto, 1099-DA mention, estimated taxes
- Psychology and biases, hype playbook, fiduciary vs commission-based help

## Deliberate limits

The mentor does **not**:

- Give personal buy/sell/hold advice or price predictions.
- Recommend a specific allocation as a personal plan. It gives generic classroom examples with warnings.
- Provide legal, tax, or accounting advice for an individual situation. It explains concepts and points to official sources.
- Verify whether a specific person or company is a scam. It flags warning signs and shows how to check regulators.
- Provide real-time news, analyst reports, or trading execution. It is a learning and research-support tool.
- Replace a licensed fiduciary adviser, CPA, or tax professional.

The 80% target is a design goal for a beginner-to-intermediate syllabus, not a measured statistical claim. The curriculum covers the core areas a new investor needs and marks the boundaries honestly.
