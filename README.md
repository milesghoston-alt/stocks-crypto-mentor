# Stocks and Crypto Mentor

A free, friendly, offline-first learning and practice-trading agent for stocks and crypto. It teaches the basics in plain words, warns about risk and scams, helps with research and planning, lets you trade with fake money, sends rule-based buy and sell alerts, and can connect to your own optional Alpaca account.

**It is an educational mentor, not a licensed financial adviser or broker.** It does not promise profits, does not predict prices, and never tells you to put all your money in one thing. Practice trading uses fake money. Real-money trading is optional, uses only your own Alpaca keys, stays off until you turn it on yourself, and asks for typed confirmation on every order.

Version: **1.1.0** | Built for: **Moon Buff** | Feedback: **Moonbuff1.0@outlook.com**

---

## Install in about 3 minutes

You need a normal Mac or Windows computer and an internet connection for the install. After that, all lessons, research notes, paper trading, and training work offline. Live prices, email alerts, and broker orders need internet.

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

Full beginner steps: [INSTALL-GUIDE.md](INSTALL-GUIDE.md).

**Official download page:** https://github.com/milesghoston-alt/stocks-crypto-mentor

---

## Your first five minutes

Type these inside the mentor and press Enter:

| Type this | What it does |
|---|---|
| `/learn` | Starts the next short lesson and asks one quiz question |
| `/plan` | Shows your 12-week learning plan and progress |
| `/help` | Shows every command |
| `/trade` | Opens your practice (paper) account with fake money |
| `/alerts` | Shows alert settings and how to set your own email |
| `/quit` | Closes the mentor |

Try these questions too: "What is a PE ratio?", "How do I spot a scam?", "ETF vs mutual fund", "How do wallets work?", "How are crypto taxes handled?"

---

## What it can do

### Teach
- **12 modules, 48 lessons, 48 quiz questions, 149 glossary terms, 17 quick comparison answers.**
- A **12-week plan** with four short lessons each week (about 5-8 minutes each). You can go faster or slower; the mentor remembers where you are.
- Topics: money foundations and risk; how the stock market works; ETFs, index funds, and mutual funds; bonds; dividends and earnings; reading financial statements; valuation and sectors; free research sources; orders, brokers, and fees; crypto and blockchain; wallets and security; stablecoins; tokenomics; portfolio planning; US tax basics; psychology and hype.

### Practice trading (fake money, real prices)
- `/trade` shows a built-in **practice account** with $100,000 fake dollars. No sign-up, no keys, no real money.
- `/trade buy SYMBOL AMOUNT your reason...` and `/trade sell SYMBOL QTY|all your reason...` use free live prices for stocks, ETFs, and major crypto. Every order needs a **written reason** of at least 12 characters.
- The account tracks every position, trade, written reason, realized profit/loss, and unrealized profit/loss.
- **Strict risk rules** are checked before every buy:
  - max percent per position: default **10%**, hard cap **25%** (so the account can never put all money in one thing)
  - stop-loss on every position: default **8%** below the average buy price
  - per-day loss limit: default **3%**. When hit, new buys are blocked for the rest of the day; selling to reduce risk is still allowed
  - max invested percent: default **90%**
  - written reason for every buy and sell
- `/trade rules` shows the rules. `/trade rules set max_position 10 stop_loss 8 daily_loss 3 max_invested 90 real_order_limit 100` changes them within safe limits.
- `/trade history` shows recent paper trades and the reasons. `/trade reset` starts the practice account over (it asks you to type RESET).
- Practice trading works with internet for prices. If prices are offline, the lessons, quizzes, research, planning, and offline training still work.

### Optional: your own Alpaca account (paper keys first)
- The broker connection is **off** by default. Nothing is included from Ghost or Moon Buff.
- Use `/trade connect` to save **your own free Alpaca paper keys** on your computer. Then `/trade account` shows your paper account, and `/trade broker buy ...` or `/trade broker sell ...` sends a paper order to Alpaca after you type CONFIRM.
- Keys are stored only in `data/private/alpaca.json` on your computer, with owner-only file permissions on Mac. They are never printed, logged, committed, or sent anywhere except Alpaca.
- **Real-money mode is off until you turn it on yourself.** `/trade real keys` saves your own live keys (hidden input). `/trade real on` shows a clear warning and requires you to type `ENABLE REAL TRADING`.
- Every real-money order also requires you to type `CONFIRM`. Real buys are capped by your local `real_order_limit_usd` (default **$100** per buy), plus the same position, invested, stop-loss, and daily-loss rules. `/trade real off` turns real mode off at any time.
- `/trade disconnect` deletes saved Alpaca keys from this computer.
- Getting keys: make a free account at https://alpaca.markets, open the Paper Trading dashboard, and create paper API keys there. Only add live keys if you understand real risk.
- The mentor is not a broker or adviser. Market orders can fill at a different price, and stop-losses can gap through. Check your Alpaca account yourself.

### Buy and sell alerts
- **Manual check:** `/alerts check` scans your watchlist and holdings with free prices and applies the research and risk rules. It prints the alerts, saves a copy in `data/alerts/latest.txt`, and sends them through your chosen delivery.
- **Research buy levels:** add a watchlist idea and a buy-below level:
  ```
  /watchlist add NVDA Data center demand and strong margins
  /research NVDA
  /watchlist level NVDA 120.00 Wait for a better price
  ```
  A BUY candidate alert fires only when the price reaches your level **and** you have a written watchlist reason, a saved research note, and enough room under the risk rules. If research is missing, you get a RESEARCH FIRST alert instead. If you already hold the symbol, you get NO BUY (not an add signal).
- **Sell alerts:** `/alerts check` warns you when a paper holding, Alpaca paper position, or enabled live Alpaca position is at or below its stop-loss, and warns when a holding is within 2% of its stop. A stop-loss SELL alert always blocks a buy candidate for that symbol.
- **Daily loss alert:** when the practice account hits its daily loss limit, the check sends a RISK LIMIT alert and blocks new buys.
- **Email to your own address:** `/alerts setup` asks for your own email, SMTP server, and app password (hidden input). The simple free setup is Gmail SMTP: `smtp.gmail.com`, port `587`, and a Gmail **App Password**. For Gmail, turn on 2-Step Verification, then create an App Password at https://myaccount.google.com/apppasswords. Use the 16-character app password, not your normal password.
- Alerts are sent **only to the email address you set**. They never go to Moon Buff's inbox (`Moonbuff1.0@outlook.com` is only for `/feedback`). The app refuses to use Moon Buff's inbox as an alert recipient or sender.
- **Desktop fallback:** if email is not set up or fails, the mentor tries a desktop notification (macOS notification, Windows notification, or `notify-send` on Linux) and always saves the alert in the local alert file. No email setup is needed for this.
- **Schedule:** `/alerts schedule on` sets a check every 30 minutes on Mac (LaunchAgent) or Windows (Task Scheduler). `/alerts schedule status` and `/alerts schedule off` manage it. Your computer must be on, logged in, and online for scheduled email. The same check can be run by hand at any time with `/alerts check` or `python3 mentor.py --alerts-check`.
- `/alerts test` sends a test alert. `/alerts email ADDRESS` changes only your alert address. `/alerts clear` deletes saved alert email settings.
- Alerts are rule checks, not promises. Prices can be delayed or wrong, and an alert does not place an order by itself (even a real-money SELL alert only tells you what to review; you must confirm any order yourself).

### Training mode (strict paper practice)
- `/training` shows the latest training summary on this computer. `/training run quick` replays one historical session set; `/training run all` runs 8 historical market periods under 3 strict risk profiles (24 sessions).
- Training uses saved historical daily bars (Yahoo Finance free chart endpoint, adjusted for splits and dividends where available), the same paper account and risk rules as the app, written research reasons, and a simple buy-and-hold benchmark.
- Every session is scored on return versus the benchmark, win rate, worst drawdown, rule violations, and whether stop-losses and position limits were honored.
- The full report is in the public repository: [TRAINING-REPORT.md](TRAINING-REPORT.md). It logs every session and explains what was fixed after Round 1.
- Training is for discipline and reliability. It does not promise profits, and past simulated results do not predict live results.

### Warn and protect
- Explains risk clearly: no guaranteed returns, only invest money you can afford to lose, diversify, size positions, and understand crypto volatility.
- Refuses to give personal buy/sell advice or price predictions in free-form chat. It gives you questions to ask and a research checklist instead. Practice orders are done with explicit `/trade` commands and written reasons, not by asking the chatbot "should I buy?".
- **Scam checker:** type `/scam` and paste a suspicious offer to see common warning signs.
- Gives urgent steps if you think you have been scammed.
- Says **"I don't know"** when a question is outside the built-in knowledge. It does not make things up.

### Research and plan
- **Research notes:** `/research NVDA` or `/research BTC` saves a checklist file on your computer. Alerts require a saved research note before a BUY candidate.
- **Watchlist:** `/watchlist add NVDA Why I am watching`, `/watchlist level NVDA 120 Wait for a better price`, `/watchlist list`, `/watchlist remove NVDA`.
- **Risk-readiness check:** `/risk` asks six short questions and gives an educational review.
- **Position-size calculator:** `/size 10000 5` shows what a 5% position could lose in a bad fall.
- **Live prices (optional):** `/price BTC` or ask "What is the price of AAPL?" It tries free public endpoints from CoinGecko (crypto) and Yahoo Finance (stocks/ETFs). These need internet, may be delayed, and can be unavailable.

### Stay connected
- **Update:** `/update` downloads the newest public version from GitHub, checks it, and replaces only the app files. Your progress, watchlist, research notes, feedback, paper account, broker keys, and alert settings are kept.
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
/watchlist level <symbol> <price> [reason]
/watchlist list
/watchlist remove <symbol>
/risk                  Risk-readiness check
/size [value] [percent]  Position-size check

/trade                 Paper account dashboard and rules
/trade rules           Show risk rules
/trade rules set KEY VALUE ...
/trade buy SYMBOL AMOUNT your reason...
/trade sell SYMBOL QTY|all your reason...
/trade history [count]
/trade reset
/trade connect         Save your own Alpaca paper keys (hidden secret)
/trade account         Show your Alpaca paper account
/trade broker buy SYMBOL AMOUNT reason...
/trade broker sell SYMBOL QTY|all reason...
/trade real keys       Save your own Alpaca live keys (hidden; real mode stays OFF)
/trade real on|off     Turn real-money mode on or off
/trade real-buy SYMBOL AMOUNT reason...
/trade real-sell SYMBOL QTY|all reason...
/trade keys            Show masked key status
/trade disconnect      Delete saved Alpaca keys

/alerts                Show alert settings and schedule status
/alerts setup          Set your own email and SMTP app password (hidden)
/alerts email ADDRESS  Change only your alert email
/alerts check          Run the market check now
/alerts test           Send a test alert
/alerts schedule on|off|status
/alerts clear          Delete saved alert email settings

/training              Show the latest training summary
/training run [quick|all|standard|conservative|tight]

/scam <message>        Check an offer for warning signs
/feedback [message]    Save feedback and open an email draft to Moon Buff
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

- **Free:** no paid tools, no subscriptions, no API keys required, no ads. It uses only Python's standard library. Optional Alpaca keys and SMTP email are your own free accounts, if you choose to use them.
- **No sign-up needed:** paper trading, lessons, quizzes, alerts (desktop/local file), and training need no account. Alpaca and email setup are optional and use your own accounts.
- **Your data stays local:** progress, watchlist, research notes, feedback, paper account, broker order journal, alert files, and training results are stored on your computer. In an installed copy:
  - Windows: `%LOCALAPPDATA%\StocksCryptoMentor\data`
  - Mac: `~/.stocks-crypto-mentor/data`
- **Private settings stay local:** Alpaca API keys and the SMTP app password are stored in `data/private/alpaca.json` and `data/private/alerts.json`. On Mac they are written with owner-only permissions. They are never printed in full, logged, included in feedback, or committed to the public repository.
- **No secrets in the package:** the download and repository contain no passwords, API keys, tokens, or private Buffy/Ghost/Moon data. Nothing connects to Ghost's accounts.
- **Alerts never go to Ghost:** alert emails go only to the address you set. The app blocks Moon Buff's feedback inbox as an alert recipient or sender.
- **Real-money guardrails:** real mode is OFF by default. Turning it on needs your own live keys, a typed warning phrase, and every order needs typed CONFIRM. Real buys also obey a local dollar limit and the risk rules. You can turn real mode off and delete keys at any time.
- **Updates are public:** `/update` fetches only the public files of https://github.com/milesghoston-alt/stocks-crypto-mentor. It needs no GitHub login and does not touch your data folder or private settings.
- **Feedback is manual:** `/feedback` opens an email draft to Moon Buff and saves a text file. You decide whether to send it. Do not include keys, passwords, or account details in feedback.
- **Never share secrets:** no real support person will ask for your Alpaca keys, SMTP password, seed phrase, private key, or one-time code. Do not paste them anywhere.

---

## If something does not work

| Problem | What to do |
|---|---|
| Mac says it cannot open `Install-Mac.command` | Right-click the file, choose Open, then Open again. Or open Terminal, type `bash ` and drag the file into the window, then press Return. |
| Windows shows "Windows protected your PC" | Click More info, then Run anyway. Only use the ZIP from Ghost or the official GitHub page. |
| Windows cannot find Python or winget | Install Python 3.10 or newer from https://www.python.org/downloads/windows/ and tick "Add python.exe to PATH". Run `Install-Windows.bat` again. |
| The live price does not load | Live prices need internet and a free public service that may be busy. Try again later. Lessons, research notes, planning, and training still work offline. |
| `/trade buy` says it cannot get a price | Practice prices use free live sources and need internet. Try again later. Do not trade without a current price. |
| `/trade buy` says Trade blocked | Read the message. It explains the rule that blocked the order: position limit, invested limit, daily loss limit, or missing reason. No money moved. |
| Alpaca says it did not accept the keys | Check that you copied the full key ID and secret from your own Alpaca dashboard, and that paper keys are used with `/trade connect` and live keys with `/trade real keys`. |
| Real order button seems missing | Real mode is OFF by default. Use `/trade real keys`, then `/trade real on` and type `ENABLE REAL TRADING`. Every order then asks for `CONFIRM`. |
| Alert email does not arrive | Check internet, your spam folder, the SMTP host/port, and the app password. For Gmail use a 16-character App Password, not your normal password, and turn on 2-Step Verification. Run `/alerts test`. Desktop fallback and the local alert file still work without email. |
| No buy alerts fire | A BUY candidate needs all of these: a `/watchlist level SYMBOL PRICE`, a written reason on the watchlist, a saved research note from `/research SYMBOL`, price at or below the level, and room under the risk rules. A sell alert or existing holding blocks a buy candidate. |
| Scheduled alerts do not run | Check `/alerts schedule status`. The computer must be on and logged in. On Mac, allow notifications or background items if macOS asks. Run `/alerts check` by hand anytime. |
| I forgot to turn off real mode | Type `/trade real off`. To remove keys, type `/trade disconnect` and confirm. |
| `/update` says it cannot reach GitHub | Check your internet connection and try again. Your current version keeps working. |
| A command looks stuck | Press Enter to skip a prompt. Press Ctrl+C to cancel a quiz, check, or prompt and return to the prompt. Type `/quit` to exit. |
| You forgot a command | Type `/help`. |

---

## For maintainers (Ghost and Buffy)

- **Repository:** https://github.com/milesghoston-alt/stocks-crypto-mentor (public, so the friend's `/update` needs no login).
- **Version source of truth:** `VERSION` and `mentor/__init__.py` must match. Current version: `1.1.0`.
- **Run tests:** `python3 -m unittest discover -s tests -v`
- **Run training:** `python3 tools/run_training.py` (writes `training_results.json` and `TRAINING-REPORT.md`).
- **Refresh free historical data (optional):** `python3 tools/fetch_training_data.py --keep`
- **Build the release ZIP:** `python3 tools/build_release.py` (creates `dist/StocksAndCryptoMentor.zip` and the versioned copy).
- **Update guide:** [docs/MAINTAINER-GUIDE.md](docs/MAINTAINER-GUIDE.md)
- **Coverage map:** [docs/COVERAGE.md](docs/COVERAGE.md)
- **Training report:** [TRAINING-REPORT.md](TRAINING-REPORT.md)
- **Email draft for Ghost:** [EMAIL-TO-FRIEND.md](EMAIL-TO-FRIEND.md)

Do not commit `user_data/`, `data/`, paper accounts, feedback files, passwords, API keys, `alpaca.json`, `alerts.json`, or anything private from Buffy, Ghost, or Moon. The public repository is readable by anyone. The release builder excludes private paths and scans for common secret patterns.

---

## License

MIT License. See [LICENSE](LICENSE). This is educational software. It is not financial, investment, legal, or tax advice.
