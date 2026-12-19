# Stocks and Crypto Mentor

A free, friendly, offline-first learning agent for stocks and crypto. It teaches the basics in plain words, warns about risk and scams, helps with research and planning, and answers questions in your own words.

**It is an educational mentor, not a licensed financial adviser.** It does not promise profits, does not predict prices, and never tells you to put all your money in one thing.

Version: **1.0.0** | Built for: **Moon Buff** | Feedback: **Moonbuff1.0@outlook.com**

---

## Install in about 3 minutes

You need a normal Mac or Windows computer and an internet connection for the install. After that, all lessons and tools work offline.

### Mac

1. Download `StocksAndCryptoMentor.zip` and double-click it to unzip it.
2. Open the unzipped `StocksCryptoMentor` folder.
3. Double-click **`Install-Mac.command`**.
   - If macOS says it cannot open it: right-click `Install-Mac.command`, choose **Open**, then click **Open** again.
   - The installer may ask for your Mac password to install the official free Python package from python.org. This is normal and only happens if Python is missing.
4. A Terminal window opens with the mentor. Next time, double-click **`Stocks Crypto Mentor.command`** on your Desktop.

### Windows

1. Download `StocksAndCryptoMentor.zip` and unzip it (right-click > Extract All).
2. Open the unzipped `StocksCryptoMentor` folder.
3. Double-click **`Install-Windows.bat`**.
   - If Windows shows a "protected your PC" warning: click **More info**, then **Run anyway**. Only do this if you got the ZIP from Ghost or from the official GitHub page below.
   - If Python is missing, the installer tries to install Python 3.12 for free using Microsoft's built-in `winget`. No admin password is usually needed. If that fails, install Python from python.org and tick **Add python.exe to PATH**, then run the installer again.
4. The mentor opens in a new window. Next time, double-click **`Stocks Crypto Mentor`** on your Desktop or in the Start Menu.

Full beginner steps with pictures-in-words: [INSTALL-GUIDE.md](INSTALL-GUIDE.md).

**Official download page:** https://github.com/milesghoston-alt/stocks-crypto-mentor

---

## Your first five minutes

Type these inside the mentor and press Enter:

| Type this | What it does |
|---|---|
| `/learn` | Starts the next short lesson and asks one quiz question |
| `/plan` | Shows your 12-week learning plan and progress |
| `/help` | Shows every command |
| `What is an ETF?` | Ask any question in your own words |
| `/quit` | Closes the mentor |

Try these questions too: "What is a PE ratio?", "How do I spot a scam?", "ETF vs mutual fund", "How do wallets work?", "How are crypto taxes handled?"

---

## What it can do

### Teach
- **12 modules, 48 lessons, 48 quiz questions, 149 glossary terms, 17 quick comparison answers.**
- A **12-week plan** with four short lessons each week (about 5-8 minutes each). You can go faster or slower; the mentor remembers where you are.
- Topics: money foundations and risk; how the stock market works; ETFs, index funds, and mutual funds; bonds; dividends and earnings; reading financial statements; valuation and sectors; free research sources; orders, brokers, and fees; crypto and blockchain; wallets and security; stablecoins; tokenomics; portfolio planning; US tax basics; psychology and hype.

### Warn and protect
- Explains risk clearly: no guaranteed returns, only invest money you can afford to lose, diversify, size positions, and understand crypto volatility.
- Refuses to give personal buy/sell advice or price predictions. It gives you questions to ask and a research checklist instead.
- **Scam checker:** type `/scam` and paste a suspicious offer to see common warning signs.
- Gives urgent steps if you think you have been scammed.
- Says **"I don't know"** when a question is outside the built-in knowledge. It does not make things up.

### Research and plan
- **Research notes:** `/research NVDA` or `/research BTC` saves a checklist file on your computer.
- **Watchlist:** `/watchlist add NVDA Why I am watching`, `/watchlist list`, `/watchlist remove NVDA`.
- **Risk-readiness check:** `/risk` asks six short questions and gives an educational review.
- **Position-size calculator:** `/size 10000 5` shows what a 5% position could lose in a bad fall.
- **Live prices (optional):** `/price BTC` or ask "What is the price of AAPL?" It tries free public endpoints from CoinGecko (crypto) and Yahoo Finance (stocks/ETFs). These need internet, may be delayed, and can be unavailable. Every core feature still works without them.

### Stay connected
- **Update:** `/update` downloads the newest public version from GitHub, checks it, and replaces only the app files. Your progress, watchlist, research notes, and feedback are kept.
- **Feedback:** `/feedback Your message` saves a feedback file and opens an email draft to **Moonbuff1.0@outlook.com**. Nothing is sent automatically. You stay in control.

---

## Commands at a glance

```
/learn                 Next lesson in the plan
/learn <topic>         Pick a lesson by topic (for example /learn etfs)
/plan                  Full 12-week plan and progress
/quiz                  Mixed 3-question quiz
/quiz <topic>          Topic quiz (for example /quiz crypto)
/quiz final            10-question final review
/progress              Completed lessons and quiz results
/ask <question>        Ask a question
/price <symbol>        Try a free live price (BTC, ETH, AAPL, VOO)
/research <symbol>     Save a research checklist
/watchlist add <symbol> [reason]
/watchlist list
/watchlist remove <symbol>
/risk                  Risk-readiness check
/size [value] [percent]  Position-size check (or run /size alone for prompts)
/scam <message>        Check an offer for warning signs
/feedback [message]    Save feedback and open an email draft
/contact               Feedback address and project page
/sources               Free research sources and official links
/update                Get the latest version from GitHub
/disclaimer            Education-only notice
/help                  Command list
/quit                  Exit
```

You do not need a slash for a normal question. Just type it.

---

## Privacy, safety, and cost

- **Free:** no paid tools, no subscriptions, no API keys, no ads. It uses only Python's standard library.
- **No accounts:** no sign-up, no login, no cloud sync, no telemetry. Nothing is sent anywhere unless you choose to send it.
- **Your data stays local:** progress, watchlist, research notes, and feedback files are stored on your computer. In an installed copy they are in:
  - Windows: `%LOCALAPPDATA%\StocksCryptoMentor\data`
  - Mac: `~/.stocks-crypto-mentor/data`
- **No secrets in the package:** it contains no passwords, API keys, tokens, or private Buffy data. It does not connect to Ghost's accounts or to Moon.
- **Updates are public:** `/update` fetches only the public files of https://github.com/milesghoston-alt/stocks-crypto-mentor. It needs no GitHub login.
- **Feedback is manual:** `/feedback` opens an email draft and saves a text file. You decide whether to send it.
- **Never share secrets:** no real support person or exchange will ask for your seed phrase, private key, password, or one-time code. Do not put those in feedback.

---

## If something does not work

| Problem | What to do |
|---|---|
| Mac says it cannot open `Install-Mac.command` | Right-click the file, choose Open, then Open again. Or open Terminal, type `bash ` and drag the file into the window, then press Return. |
| Windows shows "Windows protected your PC" | Click More info, then Run anyway. Only use the ZIP from Ghost or the official GitHub page. |
| Windows cannot find Python or winget | Install Python 3.10 or newer from https://www.python.org/downloads/windows/ and tick "Add python.exe to PATH". Run `Install-Windows.bat` again. |
| The live price does not load | Live prices need internet and a free public service that may be busy. Try again later. All lessons, research notes, and planning tools still work offline. |
| `/update` says it cannot reach GitHub | Check your internet connection and try again. Your current version keeps working. |
| A command looks stuck | Press Enter to skip a prompt. Press Ctrl+C to cancel a quiz or check and return to the prompt. Type `/quit` to exit. |
| You forgot a command | Type `/help`. |

---

## For maintainers (Ghost and Buffy)

- **Repository:** https://github.com/milesghoston-alt/stocks-crypto-mentor (public, so the friend's `/update` needs no login).
- **Version source of truth:** `VERSION` and `mentor/__init__.py` must match.
- **Run tests:** `python3 -m unittest discover -s tests -v`
- **Build the release ZIP:** `python3 tools/build_release.py` (creates `dist/StocksAndCryptoMentor.zip` and the versioned copy).
- **Update guide:** [docs/MAINTAINER-GUIDE.md](docs/MAINTAINER-GUIDE.md)
- **Coverage map:** [docs/COVERAGE.md](docs/COVERAGE.md)
- **Email draft for Ghost:** [EMAIL-TO-FRIEND.md](EMAIL-TO-FRIEND.md)

Do not commit `user_data/`, feedback files, passwords, API keys, or anything private from Buffy, Ghost, or Moon. The public repository is readable by anyone.

---

## License

MIT License. See [LICENSE](LICENSE). This is educational software. It is not financial, investment, legal, or tax advice.
