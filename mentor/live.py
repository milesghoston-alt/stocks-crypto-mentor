"""Optional free live prices. Core features work without internet."""

from __future__ import annotations

import json
import re
import urllib.parse
import urllib.request
from dataclasses import dataclass
from datetime import datetime, timezone

USER_AGENT = "Mozilla/5.0 (compatible; StocksCryptoMentor/1.0; educational)"
TIMEOUT = 8

# CoinGecko ids for well-known crypto assets. No API key is used.
CRYPTO_IDS: dict[str, tuple[str, str]] = {
    "BTC": ("bitcoin", "Bitcoin"),
    "ETH": ("ethereum", "Ethereum"),
    "SOL": ("solana", "Solana"),
    "XRP": ("ripple", "XRP"),
    "ADA": ("cardano", "Cardano"),
    "DOGE": ("dogecoin", "Dogecoin"),
    "BNB": ("binancecoin", "BNB"),
    "LTC": ("litecoin", "Litecoin"),
    "LINK": ("chainlink", "Chainlink"),
    "DOT": ("polkadot", "Polkadot"),
    "AVAX": ("avalanche-2", "Avalanche"),
    "TRX": ("tron", "TRON"),
    "MATIC": ("matic-network", "Polygon (MATIC)"),
    "POL": ("polygon-ecosystem-token", "Polygon (POL)"),
    "SHIB": ("shiba-inu", "Shiba Inu"),
    "UNI": ("uniswap", "Uniswap"),
    "XLM": ("stellar", "Stellar"),
    "BCH": ("bitcoin-cash", "Bitcoin Cash"),
    "ATOM": ("cosmos", "Cosmos"),
    "ETC": ("ethereum-classic", "Ethereum Classic"),
    "TON": ("the-open-network", "Toncoin"),
    "SUI": ("sui", "Sui"),
    "NEAR": ("near", "NEAR Protocol"),
    "APT": ("aptos", "Aptos"),
    "ARB": ("arbitrum", "Arbitrum"),
    "OP": ("optimism", "Optimism"),
    "USDT": ("tether", "Tether"),
    "USDC": ("usd-coin", "USD Coin"),
    "DAI": ("dai", "Dai"),
}

CRYPTO_NAMES: dict[str, str] = {
    "bitcoin": "BTC",
    "ethereum": "ETH",
    "ether": "ETH",
    "solana": "SOL",
    "ripple": "XRP",
    "cardano": "ADA",
    "dogecoin": "DOGE",
    "doge": "DOGE",
    "binance coin": "BNB",
    "litecoin": "LTC",
    "chainlink": "LINK",
    "polkadot": "DOT",
    "avalanche": "AVAX",
    "tron": "TRX",
    "polygon": "POL",
    "shiba inu": "SHIB",
    "uniswap": "UNI",
    "stellar": "XLM",
    "bitcoin cash": "BCH",
    "cosmos": "ATOM",
    "toncoin": "TON",
    "tether": "USDT",
    "usd coin": "USDC",
    "dai": "DAI",
}

SYMBOL_RE = re.compile(r"^[A-Za-z0-9.\^=\-]{1,15}$")


@dataclass
class Quote:
    ok: bool
    asset_type: str = ""
    symbol: str = ""
    name: str = ""
    price: float | None = None
    currency: str = "USD"
    change_pct: float | None = None
    as_of: str = ""
    source: str = ""
    error: str = ""


def crypto_symbol_for(text: str) -> str | None:
    key = re.sub(r"\s+", " ", text.strip().lower().lstrip("$"))
    if key.upper() in CRYPTO_IDS:
        return key.upper()
    if key in CRYPTO_NAMES:
        return CRYPTO_NAMES[key]
    return None


def symbol_kind(text: str) -> str:
    cleaned = text.strip().lstrip("$")
    if cleaned.lower() in CRYPTO_IDS or cleaned.lower() in CRYPTO_NAMES or cleaned.upper() in CRYPTO_IDS:
        return "crypto"
    return "stock"


def _get_json(url: str, timeout: float = TIMEOUT):
    request = urllib.request.Request(
        url,
        headers={
            "User-Agent": USER_AGENT,
            "Accept": "application/json,text/plain,*/*",
        },
    )
    with urllib.request.urlopen(request, timeout=timeout) as response:
        raw = response.read(2_000_000)
    return json.loads(raw.decode("utf-8", "replace"))


def _format_time(value: datetime) -> str:
    local = value.astimezone()
    return local.strftime("%Y-%m-%d %H:%M %Z").strip()


def fetch_crypto_price(text: str) -> Quote:
    symbol = crypto_symbol_for(text)
    if not symbol:
        return Quote(ok=False, error="Unknown crypto symbol.")
    coin_id, name = CRYPTO_IDS[symbol]
    query = urllib.parse.urlencode({
        "ids": coin_id,
        "vs_currencies": "usd",
        "include_24hr_change": "true",
        "include_last_updated_at": "true",
    })
    url = "https://api.coingecko.com/api/v3/simple/price?" + query
    try:
        data = _get_json(url)
        row = data.get(coin_id) if isinstance(data, dict) else None
        if not row or "usd" not in row:
            return Quote(ok=False, error="No price was returned.")
        stamp = row.get("last_updated_at")
        as_of = _format_time(datetime.fromtimestamp(stamp, tz=timezone.utc)) if stamp else ""
        return Quote(
            ok=True,
            asset_type="crypto",
            symbol=symbol,
            name=name,
            price=float(row["usd"]),
            currency="USD",
            change_pct=float(row["usd_24h_change"]) if row.get("usd_24h_change") is not None else None,
            as_of=as_of,
            source="CoinGecko (free public API)",
        )
    except Exception as exc:  # noqa: BLE001 - show a friendly failure instead of a crash
        return Quote(ok=False, error=_friendly_error(exc))


def fetch_stock_price(symbol: str) -> Quote:
    clean = symbol.strip().upper().lstrip("$")
    if not SYMBOL_RE.match(clean):
        return Quote(ok=False, error="That does not look like a ticker.")
    path_symbol = urllib.parse.quote(clean, safe="")
    last_error = "No price was returned."
    for host in ("query1.finance.yahoo.com", "query2.finance.yahoo.com"):
        url = f"https://{host}/v8/finance/chart/{path_symbol}?range=1d&interval=1m"
        try:
            data = _get_json(url)
            result = ((data or {}).get("chart") or {}).get("result") or []
            if not result:
                last_error = "No price was returned."
                continue
            meta = result[0].get("meta") or {}
            price = meta.get("regularMarketPrice")
            if price is None:
                last_error = "No price was returned."
                continue
            prev = meta.get("previousClose") or meta.get("chartPreviousClose")
            change = ((float(price) - float(prev)) / float(prev) * 100.0) if prev else None
            stamp = meta.get("regularMarketTime")
            as_of = _format_time(datetime.fromtimestamp(stamp, tz=timezone.utc)) if stamp else ""
            return Quote(
                ok=True,
                asset_type="stock",
                symbol=clean,
                name=meta.get("shortName") or meta.get("longName") or clean,
                price=float(price),
                currency=meta.get("currency", "USD"),
                change_pct=change,
                as_of=as_of,
                source="Yahoo Finance (free public endpoint)",
            )
        except Exception as exc:  # noqa: BLE001
            last_error = _friendly_error(exc)
    return Quote(ok=False, error=last_error)


def _friendly_error(exc: Exception) -> str:
    text = str(exc)
    if "timed out" in text.lower() or "timeout" in text.lower():
        return "The request timed out. Check your internet connection."
    if "429" in text or "too many" in text.lower():
        return "The free price service is busy. Wait a minute and try again."
    if "name or service" in text.lower() or "nodename" in text.lower() or "temporary failure" in text.lower():
        return "No internet connection was found."
    return "The free price service did not answer."


def fetch_price(text: str) -> Quote:
    """Fetch a free, indicative price for crypto or a stock/ETF ticker."""
    cleaned = text.strip()
    if not cleaned:
        return Quote(ok=False, error="No symbol was given.")
    if crypto_symbol_for(cleaned):
        return fetch_crypto_price(cleaned)
    return fetch_stock_price(cleaned)


def _format_number(value: float) -> str:
    if value >= 1000:
        return f"{value:,.2f}"
    if value >= 1:
        return f"{value:,.2f}"
    if value >= 0.01:
        return f"{value:.4f}"
    return f"{value:.8f}".rstrip("0").rstrip(".")


def format_quote(quote: Quote) -> str:
    if not quote.ok:
        return (
            f"I could not get a live price for that symbol ({quote.error}).\n"
            "This is not a problem: the lessons, quizzes, research checklists, and planning tools work offline.\n"
            "You can still use /research SYMBOL to study the idea without a live quote."
        )
    currency = quote.currency or "USD"
    if currency == "USD":
        price_text = "$" + _format_number(quote.price or 0)
    else:
        price_text = f"{_format_number(quote.price or 0)} {currency}"
    lines = [f"{quote.name} ({quote.symbol}): {price_text}"]
    if quote.change_pct is not None:
        sign = "+" if quote.change_pct >= 0 else ""
        label = "24h change" if quote.asset_type == "crypto" else "change vs previous close"
        lines.append(f"{label}: {sign}{quote.change_pct:.2f}%")
    if quote.as_of:
        lines.append(f"Time shown by source: {quote.as_of}")
    lines.append(f"Source: {quote.source}")
    lines.append("")
    lines.append("Indicative only. Prices may be delayed or wrong. A price is not a reason to buy or sell.")
    return "\n".join(lines)
