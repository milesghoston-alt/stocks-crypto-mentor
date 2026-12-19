# Install Guide: Stocks and Crypto Mentor

This guide takes about 3 minutes. No sign-up. No payment. No GitHub account needed.

## What you need

- A Mac or Windows computer.
- The file `StocksAndCryptoMentor.zip` (from Ghost or the official link below).
- An internet connection for the install. After that, lessons and tools work offline.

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

## Get updates

1. Type `/update` and press Enter.
2. If a new version is available, type `y` and press Enter.
3. Close the mentor window, then open it again from your Desktop shortcut.

Your progress, watchlist, research notes, and feedback files are kept. You need internet for updates. No GitHub login is needed.

---

## Send feedback or ask Moon Buff for help

Type `/feedback` and then your message. For example:

```
/feedback The crypto lesson on stablecoins was helpful. Can you add more about wallets?
```

The mentor:

- saves a copy of your message on your computer,
- opens an email draft to **Moonbuff1.0@outlook.com**,
- and lets you review and send it yourself.

Nothing is sent without you. Attach the saved feedback file if you like. Never include passwords, seed phrases, private keys, bank details, or account numbers.

You can also email **Moonbuff1.0@outlook.com** directly or open an issue on the GitHub page.

---

## Quick fixes

| What happened | What to do |
|---|---|
| Mac will not open the installer | Right-click it, choose Open, then Open again. Or open Terminal, type `bash ` (with a space), drag the installer into the window, press Return. |
| Windows shows a warning | Click More info, then Run anyway. Only if you trust where the ZIP came from. |
| Windows says Python is still missing | Install Python from python.org and tick "Add python.exe to PATH". Run the installer again. |
| The live price does not show | Check your internet. Free price services can be busy. Try again later. Lessons and tools still work offline. |
| Update says it cannot reach GitHub | Check your internet and try again. The current version still works. |
| The window closes too fast | Open the Desktop shortcut, or open Command Prompt / Terminal and run the installed app. On Windows, open the Start Menu shortcut. If it still fails, ask Ghost to send help. |
| You want to start the plan over | Your progress file is in the `data` folder inside the install folder. Close the mentor, rename `progress.json` to `progress-old.json`, and open the mentor again. |

---

## Where things are kept

- **Windows:** `%LOCALAPPDATA%\StocksCryptoMentor`
- **Mac:** `~/.stocks-crypto-mentor` (in Finder: press Command+Shift+G, type `~/.stocks-crypto-mentor`, press Return)

Inside that folder:

- `app` is the program. `/update` replaces this folder.
- `data` is yours: progress, watchlist, research notes, and feedback files. Updates do not touch it.

No account. No cloud. No secrets. No spending.

---

## Important reminder

This mentor is for learning. It is not a licensed financial adviser, broker, or tax professional. It does not promise profits and does not tell you what to buy. Never invest money you cannot afford to lose, and never share your crypto seed phrase or private key with anyone.
