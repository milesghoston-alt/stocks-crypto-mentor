# Maintainer Guide (Ghost and Buffy)

This package is built to stay connected to Buffy through a public GitHub repository:

- Repository: https://github.com/milesghoston-alt/stocks-crypto-mentor
- Default branch: `main`
- Visibility: public. This is needed so the friend's `/update` can download new versions without a GitHub account or any secret.
- Current version: `1.1.0`

Nothing in the installed app can access Ghost's GitHub, Buffy, Moon, email, or any other account. The only outbound actions are:

1. Optional price lookups to public CoinGecko and Yahoo Finance endpoints.
2. `/update`: downloads the public GitHub archive of `main`.
3. `/feedback`: opens a `mailto:` draft in the friend's own email app. The friend decides whether to send it.
4. Optional own-account Alpaca requests (paper or live) using keys the friend enters locally.
5. Optional alert emails sent through the friend's own SMTP account to the friend's own address, or a local desktop notification.

There are no API keys, passwords, SMTP credentials, or private tokens in the package. The repository must stay clean and public-safe.

## Repository layout

```
mentor.py                    Entry point
mentor/                      Application code (Python standard library only)
  trading.py                 Practice (paper) account, strict risk rules, trade journal
  alpaca.py                  Optional own-key Alpaca client, real-money gates, local order journal
  alerts.py                  Market check, alert rules, SMTP email, desktop fallback, scheduler
  strategy.py                Research rules used by the training harness
  training.py                Historical replay, scoring, audit checks
  private.py                 Owner-only local storage for keys and SMTP settings
  ...                        Existing lessons, engine, live prices, update, CLI, etc.
knowledge/lessons/*.md       48 lessons in 12 modules (Markdown, easy to edit)
knowledge/quizzes.json       48 quiz questions keyed by lesson ID
knowledge/plan.json          12-week plan and module goals
knowledge/glossary.json      149 terms and definitions
knowledge/reference.json     17 quick answers, source links, red flags
training_data/market_history.json  Saved free daily bars for offline training (about 760 KB)
install/install-windows.ps1  Windows installer logic called by the .bat file
Install-Windows.bat          Windows one-step installer
Install-Mac.command          Mac one-step installer (keep its executable bit in ZIP and git)
TRAINING-REPORT.md           Generated training report: every session, score, and fix
training_results.json        Machine-readable final training results
README.md                    Main user guide
INSTALL-GUIDE.md             Short beginner install guide
EMAIL-TO-FRIEND.md           Ready-to-send email draft for Ghost (not in the release ZIP)
docs/COVERAGE.md             Requirement-to-content map
docs/MAINTAINER-GUIDE.md     This file
tests/test_mentor.py         Automated tests (offline; fake price, SMTP, and Alpaca transports)
tools/build_release.py       ZIP builder and release check
tools/fetch_training_data.py Free historical data fetcher for training
tools/run_training.py        Training runner and report generator
dist/                        Built ZIP downloads (committed so the friend can download by link)
```

Local-only files created at runtime (never in the repo):

- `user_data/` in a source checkout, or `<install root>/data/` in the installed app.
- `data/private/alpaca.json`: the friend's own Alpaca keys and real-mode flag. Owner-only permissions on POSIX.
- `data/private/alerts.json`: the friend's own alert email, SMTP host/user, and app password. Owner-only permissions on POSIX.
- `data/trading/`: paper account, rules, journal, broker journal.
- `data/alerts/`: alert state, latest alert, archive, log, last check.
- `data/training/last_run.json`: last in-app training run.

## How updates reach the friend

`/update` (in an installed copy):

1. Reads `VERSION` from `https://raw.githubusercontent.com/milesghoston-alt/stocks-crypto-mentor/main/VERSION` with a cache-busting timestamp.
2. Compares it with the installed version.
3. If newer (or if the friend runs `/update force`), downloads `https://github.com/milesghoston-alt/stocks-crypto-mentor/archive/refs/heads/main.zip`.
4. Checks every ZIP path for traversal, size limits, and required app files.
5. Moves the old `app` folder to `.app-old`, moves the extracted new app into `app`, and deletes the backup.
6. Leaves the sibling `data` folder (progress, watchlist, research, feedback, paper account, rules, broker keys, alert settings, training results) untouched.

The friend restarts the mentor to use the new code.

### Important

- **Any commit to `main` is an update** for installed copies as soon as `VERSION` changes. Keep `main` working.
- **Bump `VERSION` and `mentor/__init__.py` together** for a user-visible update. Current version is `1.1.0`.
- The GitHub archive includes tests, tools, training data, and docs in `app/` after `/update`; the installed app only uses its modules, knowledge, and training data. This is normal and lets maintainers run tests from an installed copy if needed.
- **Never commit secrets, tokens, `.env` files, `user_data/`, `data/`, `alpaca.json`, `alerts.json`, feedback files, or private Buffy/Ghost/Moon data.** The repository is public. The `.gitignore` excludes the main local paths and private settings.
- The release ZIP in `dist/` does not need to be updated for `/update` to work, because `/update` uses the GitHub source archive. Rebuild and commit `dist/` so the download link gives new friends the newest version.

## Change checklist

1. Edit the relevant lesson, JSON, training data, or Python file.
2. Update `VERSION` and `mentor/__init__.py` for a user-visible release. Use semantic versioning: major for breaking changes, minor for new features/content, patch for fixes.
3. If decision logic or risk rules change, run training and commit the regenerated report:
   ```
   python3 tools/run_training.py
   ```
4. Run tests:
   ```
   python3 -m unittest discover -s tests -v
   ```
5. Build and validate the release:
   ```
   python3 tools/build_release.py
   ```
6. Commit source and rebuilt `dist/` to `main` using the GitHub integration (Buffy) or git (Ghost).
7. Check the repository tree and the raw `VERSION` URL.
8. Test `/update` from an installed older copy, and check that data files (including `data/private`) are unchanged. Test `/alerts-check` in a headless run and run the installers on real Mac and Windows if they changed.

If you cannot push from the current chat, save the full package and commit it manually:

```
git clone https://github.com/milesghoston-alt/stocks-crypto-mentor.git
# copy the updated files into the clone
cd stocks-crypto-mentor
git add -A
git commit -m "Update mentor package to vX.Y.Z"
git push origin main
```

## Training and data

- `training_data/market_history.json` is committed for offline, reproducible training. Source: Yahoo Finance public chart endpoint (free, no key), daily bars adjusted for splits and dividends where Yahoo provides adjusted close. Fetched 2026-12-19.
- Refresh with `python3 tools/fetch_training_data.py --keep` (needs internet). `--keep` keeps the existing file if Yahoo is unreachable.
- Run `python3 tools/run_training.py` to write `training_results.json` and `TRAINING-REPORT.md`. It exits non-zero if any session has a rule violation or loses badly.
- Training uses only data up to each simulated day. Decisions fill at that day's close; stop-losses fill at the stop or at the open if the market gaps below it. No fees, slippage, or taxes are modeled. This is a rule-discipline test, not a profit forecast.
- `tools/run_training.py` contains the recorded Round 1 baseline. If you change the strategy or scoring, update the report narrative and rerun. Do not delete failed sessions from the report; log what failed and what you fixed.
- Final 24-session result (2026-12-19): 24/24 passed, 0 rule violations, average score 93.98/100, average return +4.66% vs simple buy-and-hold benchmark -4.25% (+8.91 points), worst drawdown 9.85%, no badly lost sessions.

## Trading and broker tests

- `mentor/trading.py` owns the practice account and rules. Tests cover position caps, daily loss block, written reasons, stop-loss math, reset archive, and journal logging.
- `mentor/alpaca.py` talks to Alpaca's v2 Trading API. Paper base: `https://paper-api.alpaca.markets`; live base: `https://api.alpaca.markets`. Endpoints used: `GET /v2/account`, `GET /v2/positions`, `POST /v2/orders`. Paper broker orders use market orders with `notional` for buys and `qty` for sells, `time_in_force` `day`.
- Broker orders are stocks and ETFs only. Crypto practice trading uses free CoinGecko prices and the local paper account; Alpaca crypto orders are not implemented.
- Real mode requires: live keys saved locally, `/trade real on` with the exact phrase `ENABLE REAL TRADING`, per-order confirmation typed as `CONFIRM`, the local `real_order_limit_usd` cap (default $100), and the same position, invested, and daily-loss checks. Selling to reduce risk is allowed after the daily loss limit is hit.
- Keys never appear in logs, summaries, tests, or release files. `keys_summary` shows only a masked key ID. Unit tests use fake clients and transports; **no live Alpaca order has been sent**. Do not test with real money unless the account owner explicitly asks and confirms.

## Alerts and email tests

- `mentor/alerts.py` never uses `CONTACT_EMAIL` (Moonbuff1.0@outlook.com) as an alert recipient or sender; it explicitly blocks that address. Alerts go only to the address saved in `data/private/alerts.json`.
- Rules: stop-loss hit on paper or broker holdings -> SELL; near stop (within 2%) -> WATCH; watchlist price at or below `buy_below` -> BUY only if a written reason (12+ chars), saved research note, no risk block, and no stop-loss/held-symbol conflict. Missing research -> RESEARCH FIRST. Held symbol or no room or daily loss block -> NO BUY. Daily loss limit -> RISK LIMIT.
- Alert deduplication is per day via `data/alerts/state.json`. Alerts are logged in `data/alerts/alert-log.jsonl`; copies go to `data/alerts/latest.txt` and `data/alerts/archive/`.
- Delivery: SMTP if configured (Gmail example: `smtp.gmail.com`, port 587 STARTTLS, app password), then desktop notification fallback, and always the local file. Desktop notifications use `osascript` on macOS, PowerShell NotifyIcon on Windows, and `notify-send` on Linux if available.
- Scheduled check: `python3 mentor.py --alerts-check` runs one headless check. `/alerts schedule on` writes a LaunchAgent on macOS (`~/Library/LaunchAgents/com.stockscryptomentor.alerts.plist`, every 30 minutes) or a Windows scheduled task (`StocksCryptoMentorAlerts`, every 30 minutes). `/alerts schedule off` removes it. Scheduling was tested with fake runners and generated command/plist content, not on real macOS or Windows.
- Unit tests inject fixed prices, a fake SMTP server (local only, no network), and a fake notifier. **No real email has been sent.**

## Live prices

`mentor/live.py` uses only free public endpoints:

- Crypto: `https://api.coingecko.com/api/v3/simple/price` (CoinGecko demo/public, no key).
- Stocks and ETFs: `https://query1.finance.yahoo.com/v8/finance/chart/{symbol}` with fallback `query2` (no key).

These are unofficial free endpoints and can change, rate-limit, or be blocked. The app catches all errors and prints a friendly offline fallback. Prices are labeled indicative and may be delayed. Optional Alpaca account data is separate and uses only the friend's keys.

## Installers

### Mac

- `Install-Mac.command` runs in bash.
- Finds Python 3.10+ in common locations.
- If none is found, downloads the official Python 3.12.10 macOS package from python.org, runs `sudo installer`, and re-checks.
- Copies app files (including `training_data` and `TRAINING-REPORT.md`) to `~/.stocks-crypto-mentor/app`; user data goes to `~/.stocks-crypto-mentor/data`.
- Writes launchers to `~/.stocks-crypto-mentor/Start Mentor.command` and the Desktop.
- `STOCKS_MENTOR_NO_LAUNCH=1` skips launching the app (used by the automated installer simulation on Linux).
- The ZIP must preserve the executable bit for `Install-Mac.command`. The build script sets it.

### Windows

- `Install-Windows.bat` calls `powershell.exe -NoProfile -ExecutionPolicy Bypass -File install\install-windows.ps1`.
- Finds `py -3`, `python`, or common Python install paths; requires 3.10+.
- If none is found, tries `winget install --id Python.Python.3.12 -e --source winget --scope user ...`. If that fails, directs the user to python.org and exits.
- Copies app files (including `training_data` and `TRAINING-REPORT.md`) to `%LOCALAPPDATA%\StocksCryptoMentor\app`; user data goes to `...\data`.
- Writes `Start Stocks Crypto Mentor.cmd` in the install folder, on the Desktop, and in the Start Menu, then starts it in a new window.

### Installer tests

- The Mac installer is simulated on Linux in `tests/test_mentor.py` (bash + Python present, launch disabled). This checks copying, launcher creation, installed version, and an installed run.
- The Windows installer is parsed with PowerShell and exercised on Linux with shims for Windows-only APIs. It must still be checked on a real Windows computer before release if it changes. Keep the script ASCII-only and Windows PowerShell 5.1 compatible (no `??`, no ternary operator, no PS7-only syntax).

## Release build

`python3 tools/build_release.py`:

- Checks that `VERSION` and `mentor/__init__.py` match.
- Runs a secret scan over packaged text files.
- Builds `dist/StocksAndCryptoMentor.zip` and `dist/StocksAndCryptoMentor-vX.Y.Z.zip` with a top-level `StocksCryptoMentor/` folder.
- Includes the friend-facing app, knowledge, training data, training report, installers, README, INSTALL-GUIDE, and LICENSE. It excludes tests, tools, docs, email draft, user data, caches, and `.git`.
- Prints the list of files and SHA-256 hashes.

## Feedback

`/feedback` creates `data/feedback/feedback-YYYYMMDD-HHMMSS.txt` with the message, date, and app version. It then opens a `mailto:Moonbuff1.0@outlook.com` draft containing the message. There is no server and no automatic sending. This is separate from alerts; alerts never use that inbox.

## Current limitations

- The Windows installer path and Windows desktop notifications need a real Windows test after changes.
- The Mac LaunchAgent schedule and macOS notifications need a real Mac test after changes.
- Live Alpaca and SMTP flows are tested with local fakes, not against real accounts; keep them optional and guarded.
- Live price endpoints are free and can break without notice; the offline fallback is the supported core. Practice trading needs live prices.
- Training uses daily bars, no fees or slippage, and a small set of 8 historical windows. It measures rule discipline, not future returns.
- US tax content is general education. Rates, limits, and reporting rules change; verify with IRS.gov or a tax professional before relying on it.
- The content is English and US-focused. A future version could add localized tax and account guidance.
- No browser UI. The agent runs in a terminal window, which is the window the installer opens.
