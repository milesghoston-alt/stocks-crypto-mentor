# Install Guide: Stocks and Crypto Mentor

This guide takes about 3 minutes for the basic install. No sign-up. No payment. No GitHub account needed.

Version 1.1.0 adds practice trading, optional Alpaca paper keys, buy and sell alerts, and strict practice-mode training. All of these are optional after the install. The core lessons, quizzes, watchlist, and research tools work offline.

## What you need

- A Mac or Windows computer.
- The file `StocksAndCryptoMentor.zip` (from Ghost or the official link below).
- An internet connection for the install. After that, lessons and research work offline; live prices, email alerts, and broker orders need internet.

Official page: https://github.com/milesghoston-alt/stocks-crypto-mentor

---

## Step 1: Get the folder

1. Save `StocksAndCryptoMentor.zip` to your Downloads folder.
2. Unzip it:
   - **Mac:** double-click the ZIP file.
   - **Windows:** right-click the ZIP file, choose **Extract All**, then **Extract**.
3. Open the new folder called **StocksCryptoMentor**. You should see files like `Install-Mac.command`, `Install-Windows.bat`, and `README.md`.

Keep the whole folder together. Do not move one file out by itself.

---

## Step 2: Run the installer

### On a Mac

1. Double-click **`Install-Mac.command`**.
2. If macOS says it cannot open the file because it is from an unidentified developer:
   - Right-click (or Control-click) `Install-Mac.command`.
   - Choose **Open**.
   - Click **Open** in the box that appears.
3. A Terminal window opens and starts the installer.
4. If your Mac does not have a newer Python, the installer downloads the official free Python package from python.org. macOS may ask for your password. Type your normal Mac password when asked. You will not see letters while typing. Press Return.
5. When you see **"Installed successfully"**, the mentor starts in that window.
6. Next time: double-click **`Stocks Crypto Mentor.command`** on your Desktop. If macOS blocks it once, right-click it, choose **Open**, then **Open** again.

### On Windows

1. Open the `StocksCryptoMentor` folder.
2. Double-click **`Install-Windows.bat`**.
3. If Windows shows a blue "Windows protected your PC" box:
   - Click **More info**.
   - Click **Run anyway**.
   - Only do this if you got the ZIP from Ghost or the official GitHub page above.
4. A black window opens and installs the mentor.
5. If Python is missing, the installer tries to install Python 3.12 for free using the built-in `winget` tool. This usually needs no admin password. If Windows asks for permission, choose **Yes**.
6. If the automatic Python install fails:
   - Go to https://www.python.org/downloads/windows/
   - Download and run the latest Python 3 installer.
   - On the first screen, tick **Add python.exe to PATH**.
   - Run `Install-Windows.bat` again.
7. When you see **"Installed successfully"**, the mentor opens in a new window.
8. Next time: double-click **Stocks Crypto Mentor** on your Desktop or in the Start Menu.

You do not need to install the ZIP again for updates. The `/update` command does that for you.

---

## Step 3: Start learning

In the mentor window, type this and press Enter:

```
/learn
```

It shows a short lesson, then one quiz question. Answer with A, B, C, or D, or press Enter to skip.

Other useful first commands:

- `/plan` shows your 12-week plan.
- `/help` shows every command.
- `/quit` closes the mentor.

You can also just ask a question:

```
What is an ETF?
How do I spot a scam?
How do I read a balance sheet?
```

Do four lessons a week to finish the plan in 12 weeks. Each lesson takes about 5-8 minutes.

---

## Step 4: Try practice trading (fake money, no sign-up)

Practice trading uses fake money and real free market prices. It needs no account and no keys.

```
/trade
```

You start with $100,000 fake dollars. Type a buy or sell with a short written reason:

```
/trade buy VOO 5000 Broad index fund; research note saved; buying below my buy level.
/trade sell VOO all Trend broke and my thesis changed.
/trade history
```

Strict rules run before every buy:

- At most 10% of the practice account in one position by default (hard cap 25%, so it can never put all money in one thing).
- A stop-loss 8% below the average buy price by default.
- A 3% daily loss limit. If hit, new buys are blocked for the rest of the day. Selling to reduce risk is still allowed.
- At most 90% invested by default.
- A written reason of at least 12 characters for every buy and sell.

See the rules with `/trade rules`. Change them safely with:

```
/trade rules set max_position 10 stop_loss 8 daily_loss 3 max_invested 90
```

Practice money only. A stop-loss is a rule, not a guarantee: a gap down can fill at a worse price. Stop-losses in practice are checked when you run `/alerts check`. The training mode checks them automatically on saved history.

---

## Step 5: Turn on buy and sell alerts (your own email or desktop)

The mentor can check your watchlist and holdings for you. It sends alerts only to the email address **you** set. It never sends alerts to Ghost or to Moon Buff's feedback inbox.

1. Add a watchlist idea with a reason:

```
/watchlist add NVDA Data center demand and strong margins
```

2. Create a research note for it:

```
/research NVDA
```

3. Set the price where you want an alert. A BUY candidate alert only fires when price is at or below this level, your reason and research note are on file, and the risk rules leave room:

```
/watchlist level NVDA 120.00 Wait for a better price
```

4. Set up your own alert email (optional; desktop and local file work without it):

```
/alerts setup
```

Enter your own email address, then press Enter for Gmail (`smtp.gmail.com`) and port `587`. For the app password:

- For Gmail, turn on 2-Step Verification, then create a free App Password at https://myaccount.google.com/apppasswords
- Use the 16-character App Password, not your normal Gmail password.
- The password is typed hidden and saved only on your computer.

If you skip the app password, the mentor still saves local alerts and can show a desktop notification.

5. Send a test:

```
/alerts test
```

6. Run a check by hand anytime:

```
/alerts check
```

7. Turn on automatic checks every 30 minutes (Mac and Windows; computer must be on, logged in, and online):

```
/alerts schedule on
/alerts schedule status
```

Sell alerts fire when a holding is at or below its stop-loss, or within 2% of its stop. A SELL alert always blocks a BUY candidate for that symbol. A daily-loss alert blocks new buys for the day. An alert never places an order by itself.

To change only your email, use `/alerts email your@email-provider.com`. To remove saved email settings, use `/alerts clear`.

---

## Optional later: connect your own Alpaca account

You do not need this for practice trading. When you want to try a real broker, use your own free Alpaca account. Ghost's or Moon's accounts and keys are never included.

### Paper keys first (fake money at Alpaca)

1. Make a free account at https://alpaca.markets and open the **Paper Trading** dashboard.
2. Create a paper API key pair there.
3. In the mentor, type `/trade connect` and paste the paper key ID and secret when asked. The secret is hidden.
4. Check the connection with `/trade account`.
5. Send a paper order with `/trade broker buy SYMBOL AMOUNT your reason...` or `/trade broker sell SYMBOL QTY|all your reason...`. You must type `CONFIRM`.

Keys are saved only on your computer in `data/private/alpaca.json`. They are never shown in full, committed, or sent to Moon Buff.

### Real money (only if you choose it)

Real-money mode is OFF by default. It only works after you add your own live keys and turn it on yourself:

```
/trade real keys
/trade real on
```

`/trade real on` shows a warning and asks you to type `ENABLE REAL TRADING`. After that, every real order still asks you to type `CONFIRM`. Each real buy is capped at $100 by your local `real_order_limit_usd` unless you change it yourself:

```
/trade rules set real_order_limit 100
```

The same position, invested, stop-loss, and daily-loss rules apply. Use `/trade real-buy ...` and `/trade real-sell ...` for real orders. Turn it off with `/trade real off`. Delete saved keys with `/trade disconnect` and confirm.

**Real money is at risk. Market orders can fill at a different price, stops can gap through, and the mentor is not a broker or adviser. Check your Alpaca account yourself.**

---

## Practice-mode training

Want to see how the rules hold up on historical data? Run:

```
/training run quick
/training run all
/training
```

Training replays saved historical market periods with fake money and strict rules. It scores each session on return versus a simple buy-and-hold benchmark, win rate, worst drawdown, rule violations, and whether stop-losses and position limits were honored. The full report is in the repository file `TRAINING-REPORT.md`. It does not promise profits.

---

## Get updates

1. Type `/update` and press Enter.
2. If a new version is available, type `y` and press Enter.
3. Close the mentor window, then open it again from your Desktop shortcut.

Your progress, watchlist, research notes, feedback files, paper account, training results, broker keys, and alert settings are kept. You need internet for updates. No GitHub login is needed.

---

## Send feedback or ask Moon Buff for help

Type `/feedback` and then your message. For example:

```
/feedback The practice trading rules were helpful. Can you add more about stop-limit orders?
```

The mentor:

- saves a copy of your message on your computer,
- opens an email draft to **Moonbuff1.0@outlook.com**,
- and lets you review and send it yourself.

Nothing is sent without you. Attach the saved feedback file if you like. Never include passwords, API keys, seed phrases, private keys, bank details, or account numbers.

This feedback inbox is separate from alerts. Buy and sell alerts never go to Moonbuff1.0@outlook.com; they go only to the address you set with `/alerts setup`, or to your desktop.

You can also email **Moonbuff1.0@outlook.com** directly or open an issue on the GitHub page.

---

## Quick fixes

| What happened | What to do |
|---|---|
| Mac will not open the installer | Right-click it, choose Open, then Open again. Or open Terminal, type `bash ` (with a space), drag the installer into the window, press Return. |
| Windows shows a warning | Click More info, then Run anyway. Only if you trust where the ZIP came from. |
| Windows says Python is still missing | Install Python from python.org and tick "Add python.exe to PATH". Run the installer again. |
| The live price does not show | Check your internet. Free price services can be busy. Try again later. Lessons and training still work offline. |
| `/trade buy` says Trade blocked | Read the reason. It is one of the strict rules (position limit, invested limit, daily loss limit, or missing written reason). No money moved. |
| `/trade real on` does not work | You need your own live keys saved with `/trade real keys` and must type `ENABLE REAL TRADING` exactly. Real mode stays OFF until then. |
| Alpaca does not accept the keys | Copy both the key ID and secret from your own Alpaca dashboard. Use paper keys with `/trade connect` and live keys with `/trade real keys`. |
| Alert email does not arrive | Check internet, spam, the SMTP host and port, and the app password. Gmail needs 2-Step Verification and a 16-character App Password. Run `/alerts test`. Desktop and the local alert file still work. |
| No buy alert fires | You need all of these: `/watchlist level SYMBOL PRICE`, a written watchlist reason, a saved research note, price at or below the level, and room under the rules. A stop-loss alert or existing holding blocks a buy candidate. |
| Scheduled checks do not run | Run `/alerts schedule status`. The computer must be on and logged in. You can always run `/alerts check` by hand. |
| Update says it cannot reach GitHub | Check your internet and try again. The current version still works. |
| The window closes too fast | Open the Desktop shortcut, or open Command Prompt / Terminal and run the installed app. On Windows, open the Start Menu shortcut. If it still fails, ask Ghost to send help. |
| You want to start the plan over | Your progress file is in the `data` folder inside the install folder. Close the mentor, rename `progress.json` to `progress-old.json`, and open the mentor again. |
| You want to reset practice money | Type `/trade reset` and then `RESET`. Your rules are kept and the old practice account file is archived. |

---

## Where things are kept

- **Windows:** `%LOCALAPPDATA%\StocksCryptoMentor`
- **Mac:** `~/.stocks-crypto-mentor` (in Finder: press Command+Shift+G, type `~/.stocks-crypto-mentor`, press Return)

Inside that folder:

- `app` is the program. `/update` replaces this folder.
- `data` is yours: progress, watchlist, research notes, feedback, paper account, alerts, training results, and private settings. Updates do not touch it.
  - `data/private/alpaca.json` holds your optional Alpaca keys.
  - `data/private/alerts.json` holds your optional SMTP email settings and app password.
  - On Mac these private files use owner-only permissions. Never copy, email, or share them.
- No account is needed for practice trading. No keys are included. No spending.

---

## Important reminder

This mentor is for learning and practice. It is not a licensed financial adviser, broker, or tax professional. It does not promise profits and does not tell you what to buy. Practice trading uses fake money. Real-money trading is optional, is controlled by you, and can lose real money. Never invest money you cannot afford to lose, and never share your crypto seed phrase, private key, Alpaca keys, or email app password with anyone.
