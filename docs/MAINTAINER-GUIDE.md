# Maintainer Guide (Ghost and Buffy)

This package is built to stay connected to Buffy through a public GitHub repository:

- Repository: https://github.com/milesghoston-alt/stocks-crypto-mentor
- Default branch: `main`
- Visibility: public. This is needed so the friend's `/update` can download new versions without a GitHub account or any secret.

Nothing in the installed app can access Ghost's GitHub, Buffy, Moon, email, or any other account. The only outbound actions are:

1. Optional price lookups to public CoinGecko and Yahoo Finance endpoints.
2. `/update`: downloads the public GitHub archive of `main`.
3. `/feedback`: opens a `mailto:` draft in the friend's own email app. The friend decides whether to send it.

There are no API keys, passwords, or private tokens in the package.

## Repository layout

```
mentor.py                    Entry point
mentor/                      Application code (Python standard library only)
knowledge/lessons/*.md       48 lessons in 12 modules (Markdown, easy to edit)
knowledge/quizzes.json       48 quiz questions keyed by lesson ID
knowledge/plan.json          12-week plan and module goals
knowledge/glossary.json      149 terms and definitions
knowledge/reference.json     17 quick answers, source links, red flags
install/install-windows.ps1  Windows installer logic called by the .bat file
Install-Windows.bat          Windows one-step installer
Install-Mac.command          Mac one-step installer (keep its executable bit in ZIP and git)
README.md                    Main user guide
INSTALL-GUIDE.md             Short beginner install guide
EMAIL-TO-FRIEND.md           Ready-to-send email draft for Ghost (not in the release ZIP)
docs/COVERAGE.md             Requirement-to-content map
docs/MAINTAINER-GUIDE.md     This file
tests/test_mentor.py         Automated tests
tools/build_release.py       ZIP builder and release check
dist/                        Built ZIP downloads (committed so the friend can download by link)
```

## How updates reach the friend

`/update` (in an installed copy):

1. Reads `VERSION` from `https://raw.githubusercontent.com/milesghoston-alt/stocks-crypto-mentor/main/VERSION` with a cache-busting timestamp.
2. Compares it with the installed version.
3. If newer (or if the friend runs `/update force`), downloads `https://github.com/milesghoston-alt/stocks-crypto-mentor/archive/refs/heads/main.zip`.
4. Checks every ZIP path for traversal, size limits, and required app files.
5. Moves the old `app` folder to `.app-old`, moves the extracted new app into `app`, and deletes the backup.
6. Leaves the sibling `data` folder (progress, watchlist, research notes, feedback) untouched.

The friend restarts the mentor to use the new code.

### Important

- **Any commit to `main` is an update** for installed copies as soon as `VERSION` changes. Keep `main` working.
- **Bump `VERSION` and `mentor/__init__.py` together** for a user-visible update. A code change without a version bump will not reach installed copies through normal `/update` (they can use `/update force`, but do not rely on that).
- **Never commit secrets, tokens, `.env` files, `user_data/`, feedback files, or private Buffy/Ghost/Moon data.** The repository is public.
- The release ZIP in `dist/` does not need to be updated for `/update` to work, because `/update` uses the GitHub source archive. Rebuild and commit `dist/` so the download link gives new friends the newest version.

## Change checklist

1. Edit the relevant lesson, JSON, or Python file.
2. Update `VERSION` and `mentor/__init__.py` for a user-visible release. Use semantic versioning: major for breaking changes, minor for new features/content, patch for fixes.
3. Run tests:
   ```
   python3 -m unittest discover -s tests -v
   ```
4. Build and validate the release:
   ```
   python3 tools/build_release.py
   ```
5. Commit source and rebuilt `dist/` to `main` using the GitHub integration (Buffy) or git (Ghost).
6. Check the repository tree and the raw `VERSION` URL.
7. Optionally test `/update force` from an installed copy after the commit.

If you cannot push from the current chat, save the full package and commit it manually:

```
git clone https://github.com/milesghoston-alt/stocks-crypto-mentor.git
# copy the updated files into the clone
cd stocks-crypto-mentor
git add -A
git commit -m "Update mentor package to vX.Y.Z"
git push origin main
```

## Adding lessons or content

### New lesson

1. Add a section in the right `knowledge/lessons/mNN-*.md` file:

   ```
   ## mNN-lX | Lesson title | 7 min | tag one, tag two, tag three

   ### Section heading
   Plain text. ASCII only is best.

   ### Key takeaways
   - Point one.
   - Point two.
   ```

2. Add a quiz entry in `knowledge/quizzes.json` under the same lesson ID:

   ```
   "mNN-lX": [
     {"q": "Question?", "options": ["A", "B", "C", "D"], "answer": 1, "explain": "Why B is right."}
   ]
   ```

   `answer` is zero-based: 0 = A, 1 = B, 2 = C, 3 = D.
3. Add the lesson ID to a week in `knowledge/plan.json` if it should be in the 12-week plan. The current plan has every lesson exactly once.
4. Update `knowledge/reference.json` sources/FAQs if needed.
5. Run the tests. The tests check that every lesson has a quiz, every lesson is in the plan once, and core questions still retrieve the right answer.

### New glossary term

Add an object to `knowledge/glossary.json`:

```
{"term": "Term", "aliases": ["alias one", "alias two"], "definition": "One or two clear sentences."}
```

Include plural forms as aliases. Terms are matched offline by keywords, not by exact wording only. Re-run tests and check that generic questions still hit the right entry.

### New quick comparison

Add an FAQ object to `knowledge/reference.json` under `faqs` with `id`, `question`, `aliases`, `tags`, and `answer`. Include the likely short phrasings in `aliases` (for example, "x vs y", "difference between x and y").

## Retrieval and answer design

- `mentor/knowledge.py` builds an in-memory search index from lesson sections, glossary entries, and FAQ entries at startup.
- Scores combine title, tags, heading, body matches, inverse document frequency, alias matches, and phrase bonuses.
- A result must be "strong" (alias hit, title/heading match, or at least two matched query words) to answer. This prevents unrelated questions from getting a random answer.
- If nothing passes the minimum score, the mentor says "I don't know" and offers `/feedback`.
- Glossary answers include one short related lesson passage when available. Lesson answers include up to two relevant sections plus key takeaways. FAQ answers are returned directly.
- Advisory and prediction questions are caught in `mentor/engine.py` before knowledge lookup. Scam checks run before advisory checks.
- When editing content, run the question probes in the tests and add new probes for any content you add.

## Safety and refusal patterns

`mentor/engine.py` holds:

- `ADVICE_PATTERNS`: buy/sell/hold, predictions, hot tips, "how much should I invest".
- `SCAM_EMERGENCY_RE`: "I got scammed" urgent steps.
- `SCAM_CHECK_RE`: "is this a scam", "is this legit", "they asked for my seed phrase".
- `RED_FLAG_HITS`: signs detected in pasted messages.
- `UNKNOWN_REPLY`: honest "I don't know" answer.

Be careful when changing these. The tests assert that common advice requests are refused and that unknown questions return "I don't know". Do not add guarantees, price targets, or "you should buy" language anywhere in the knowledge pack.

## Live prices

`mentor/live.py` uses only free public endpoints:

- Crypto: `https://api.coingecko.com/api/v3/simple/price` (CoinGecko demo/public, no key).
- Stocks and ETFs: `https://query1.finance.yahoo.com/v8/finance/chart/{symbol}` with fallback `query2` (no key).

These are unofficial free endpoints and can change, rate-limit, or be blocked. The app catches all errors and prints a friendly offline fallback. No trading, order placement, or account access happens. Prices are labeled indicative and may be delayed.

## Installers

### Mac

- `Install-Mac.command` runs in bash.
- Finds Python 3.10+ in common locations.
- If none is found, downloads the official Python 3.12.10 macOS package from python.org, runs `sudo installer`, and re-checks.
- Copies app files to `~/.stocks-crypto-mentor/app`; user data goes to `~/.stocks-crypto-mentor/data`.
- Writes launchers to `~/.stocks-crypto-mentor/Start Mentor.command` and the Desktop.
- `STOCKS_MENTOR_NO_LAUNCH=1` skips launching the app (used by the automated installer simulation on Linux).
- The ZIP must preserve the executable bit for `Install-Mac.command`. The build script sets it.

### Windows

- `Install-Windows.bat` calls `powershell.exe -NoProfile -ExecutionPolicy Bypass -File install\install-windows.ps1`.
- Finds `py -3`, `python`, or common Python install paths; requires 3.10+.
- If none is found, tries `winget install --id Python.Python.3.12 -e --source winget --scope user ...`. If that fails, directs the user to python.org and exits.
- Copies app files to `%LOCALAPPDATA%\StocksCryptoMentor\app`; user data goes to `...\data`.
- Writes `Start Stocks Crypto Mentor.cmd` in the install folder, on the Desktop, and in the Start Menu, then starts it in a new window.

### Installer tests

- The Mac installer is simulated on Linux in `tests/test_mentor.py` (bash + Python present, launch disabled). This checks copying, launcher creation, installed version, and a short installed run.
- The Windows installer uses Windows-specific PowerShell/.cmd features and must be checked on a Windows computer before release if it changes. Keep the script ASCII-only and Windows PowerShell 5.1 compatible (no `??`, no ternary operator, no PS7-only syntax).

## Release build

`python3 tools/build_release.py`:

- Checks that `VERSION` and `mentor/__init__.py` match.
- Runs a secret scan over packaged text files.
- Builds `dist/StocksAndCryptoMentor.zip` and `dist/StocksAndCryptoMentor-vX.Y.Z.zip` with a top-level `StocksCryptoMentor/` folder.
- Includes only the friend-facing app, knowledge, installers, README, INSTALL-GUIDE, and LICENSE. It excludes tests, tools, docs, email draft, user data, caches, and `.git`.
- Prints the list of files and SHA-256 hashes.

## Feedback

`/feedback` creates `data/feedback/feedback-YYYYMMDD-HHMMSS.txt` with the message, date, and app version. It then opens a `mailto:Moonbuff1.0@outlook.com` draft containing the message. There is no server and no automatic sending. If the friend wants to send the file, they attach it in their own email app.

## Current limitations

- The Windows installer path needs a real Windows test after changes.
- Live price endpoints are free and can break without notice; the offline fallback is the supported core.
- US tax content is general education. Rates, limits, and reporting rules change; verify with IRS.gov or a tax professional before relying on it.
- The content is English and US-focused. A future version could add localized tax and account guidance.
- No browser UI. The agent runs in a terminal window, which is the window the installer opens.
