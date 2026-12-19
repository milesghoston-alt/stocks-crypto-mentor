"""Research checklist generator and local research notes."""

from __future__ import annotations

import re
from datetime import date, datetime
from pathlib import Path

from .live import SYMBOL_RE, crypto_symbol_for, format_quote, Quote
from .paths import ensure_data_dir

STOCK_TEMPLATE = """# Research note: {symbol}

Date started: {today}
Type: Stock or ETF
Live price at start: {price_line}

## 1. What does the business do?
- In one sentence, how does it make money?
- Who are its customers? Is revenue steady or tied to the economy?

## 2. Is it growing?
- Revenue growth (last 1, 3, and 5 years)
- Gross margin, operating margin, and net margin
- Are margins rising or falling? Why?

## 3. Is it financially strong?
- Cash and total debt
- Free cash flow and how steadily it is produced
- Share count: is it rising (dilution) or falling (buybacks)?

## 4. Is the price reasonable?
- PE ratio now, versus its own 5-year range and close peers
- Free cash flow yield (free cash flow / market value)
- What growth and profit does the current price seem to assume?

## 5. What is the moat?
- Why might customers stay? (brand, switching costs, network, low costs, regulation)
- What could weaken that moat?

## 6. Management and owners
- Who runs the company? How are they paid?
- Do insiders own shares? Is capital spent wisely?

## 7. Risks and the other side
- Three things that could go wrong.
- What is the strongest argument against my view?

## 8. My conclusion (a question, not a command)
- My one-sentence thesis:
- What would prove me wrong:
- Review date:

## Sources checked (write the date and what you read)
- Company investor relations: latest annual report (10-K) and recent quarterly report (10-Q)
- SEC EDGAR filings: https://www.sec.gov/edgar/search/
- At least one independent source with the opposite view

This note is for learning. It is not financial advice and not a buy or sell instruction.
"""

CRYPTO_TEMPLATE = """# Research note: {symbol}

Date started: {today}
Type: Crypto asset
Live price at start: {price_line}

## 1. What is it for?
- What problem does it claim to solve? Who uses it today?
- Is it a coin with its own blockchain, or a token on another network?

## 2. How would it gain value?
- What creates demand? Who needs to buy it, and why?
- Does it produce revenue or fees, or does its value depend mostly on what others will pay?

## 3. Supply and tokenomics
- Circulating supply, total supply, and maximum supply
- New coins created each year (inflation) and token unlocks in the next 12 months
- Who holds the largest share? Does the team or a company hold a lot?

## 4. Real activity
- Users, transactions, fees, or total value locked (TVL), if relevant
- Is activity growing for real reasons, or only because the price is rising?
- Liquidity and trading volume on reputable exchanges

## 5. Security and control
- Is the code audited? Is it open source?
- Can a small group change the rules or freeze funds?
- Which wallets and bridges does it depend on? Those can be hacked.

## 6. Team and community
- Are the founders public? What have they built before?
- Is the community paid or organic? Beware paid promoters.

## 7. Risks and the other side
- Three things that could make it go to zero.
- What is the strongest argument against my view?

## 8. My conclusion (a question, not a command)
- My one-sentence thesis:
- What would prove me wrong:
- Review date:

## Sources checked (write the date and what you read)
- Official project website, whitepaper, and documentation (find them yourself; do not use links from DMs)
- CoinGecko: https://www.coingecko.com/ (supply, market cap, unlocks where available)
- DefiLlama: https://defillama.com/ (for DeFi activity and TVL)
- Block explorer for the network (transactions, holders, contract address)

This note is for learning. It is not financial advice and not a buy or sell instruction.
"""


def _safe_symbol(symbol: str) -> str:
    return re.sub(r"[^A-Z0-9.\^=\-]", "", symbol.upper())[:15]


def create_research_template(symbol: str, data_dir: Path | None = None,
                             quote: Quote | None = None) -> tuple[str, Path, str]:
    """Create and save a research note. Returns (symbol, path, text)."""
    raw = symbol.strip().lstrip("$")
    crypto = crypto_symbol_for(raw)
    if crypto:
        clean = crypto
        kind = "crypto"
    else:
        clean = _safe_symbol(raw)
        kind = "stock"
    if not clean or not SYMBOL_RE.match(raw.replace("$", "")):
        raise ValueError("That does not look like a ticker. Try NVDA, VOO, or BTC.")
    folder = (Path(data_dir) if data_dir else ensure_data_dir()) / "research"
    folder.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    path = folder / f"{clean}.md"
    if path.exists():
        path = folder / f"{clean}-{stamp}.md"
    if quote and quote.ok:
        price_line = format_quote(quote).splitlines()[0] + f" ({quote.source})"
    else:
        price_line = "Not fetched (works offline). Check a free source listed at the end."
    template = CRYPTO_TEMPLATE if kind == "crypto" else STOCK_TEMPLATE
    text = template.format(symbol=clean, today=date.today().isoformat(), price_line=price_line)
    path.write_text(text, encoding="utf-8")
    return clean, path, text


def note_exists(symbol: str, data_dir: Path | None = None) -> bool:
    """Return True when a saved research note exists for this symbol."""
    clean = _safe_symbol(symbol.strip().lstrip("$"))
    if not clean:
        return False
    folder = (Path(data_dir) if data_dir else ensure_data_dir()) / "research"
    if not folder.is_dir():
        return False
    try:
        names = {path.name.upper() for path in folder.glob("*.md")}
    except OSError:
        return False
    return f"{clean}.MD" in names or any(name.startswith(f"{clean}-") and name.endswith(".MD") for name in names)


def research_summary(clean: str, path: Path, kind: str) -> str:
    what = "crypto asset" if kind == "crypto" else "stock or ETF"
    lines = [
        f"Research note saved for {clean} ({what}).",
        f"File: {path}",
        "",
        "Open the file in any text editor and fill it in as you learn. It covers:",
        "  1. What the business or network does",
        "  2. Growth and financial strength" if kind != "crypto" else "  2. Supply, demand, and tokenomics",
        "  3. Valuation and what the price assumes" if kind != "crypto" else "  3. Real activity and security",
        "  4. Risks, the other side, and what would prove you wrong",
        "",
        "A research note is a thinking tool, not a buy signal. If you cannot answer a section, write 'I don't know yet' and keep learning.",
    ]
    return "\n".join(lines)
