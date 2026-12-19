"""The mentor's free-form question answering and safety logic."""

from __future__ import annotations

import re

from . import APP_NAME, CONTACT_EMAIL, __version__
from . import live
from .knowledge import KnowledgeBase

DISCLAIMER = (
    "I am an educational mentor, not a licensed financial adviser, broker, or tax professional.\n"
    "I do not know what prices will do. I do not promise profits. I never tell you to put all your money in anything.\n"
    "Lessons are general education. For personal advice, speak with a licensed fiduciary adviser. For taxes, speak with a qualified tax professional."
)

ADVICE_PATTERNS = [
    r"\bshould i\s+(?:buy|sell|hold|invest|short|ape|put|go all in|borrow|use margin|day trade)\b",
    r"\bshould we\s+(?:buy|sell|hold|invest)\b",
    r"\b(?:is|are)\s+.+?\s+(?:a\s+|an\s+)?(?:good|bad|smart|safe|great)\s+(?:investment|buy|stock|coin|crypto|idea|to buy|to invest)\b",
    r"\bwill\s+.+?\s+(?:go up|go down|rise|fall|moon|pump|crash|dump|double|10x|100x|hit|reach|keep going up|recover)\b",
    r"\b(?:price|market)\s+prediction\b",
    r"\bpredict\s+.+?\s+(?:price|stock|market|bitcoin|btc|eth|crypto)\b",
    r"\b(?:best|hot|top)\s+(?:stock|coin|crypto|investment|etf)s?\s+(?:to buy|for 20\d\d|right now|now|this year)\b",
    r"\b(?:which|what)\s+(?:stock|coin|crypto|investment|etf)s?\s+(?:should|do you recommend|would you buy|will)\b",
    r"\b(?:recommend|suggest|pick)\s+(?:me\s+)?(?:a|an|some)?\s*(?:stock|coin|crypto|investment|etf)s?\b",
    r"\b(?:give me|send me|tell me)\s+(?:a\s+|some\s+)?(?:hot\s+)?(?:(?:stock|coin|crypto|trading)\s+)?(?:tip|tips|pick|picks|signal|signals)\b",
    r"\bhow much\s+(?:should|do)\s+i\s+(?:invest|put|allocate)\b",
    r"\bhow much of my (?:money|savings|portfolio) should\b",
    r"\b(?:what|where)\s+should i invest\b",
    r"\btell me what to do with my money\b",
    r"\bmake me rich\b",
    r"\bguaranteed\s+(?:returns?|profit|income|money|gains?|win)\b",
    r"\b(?:can|could|will|do)\s+you\s+(?:guarantee|promise)\b",
    r"\b(?:guarantee|promise)\s+(?:me\s+)?(?:\d+\s*%|returns?|profits?|money|income|gains?)\b",
    r"\b(?:get rich|make money)\s+(?:fast|quick|quickly|easily)\b",
    r"\b(?:risk[- ]free|sure thing|can'?t lose|cannot lose|get rich quick|easy money|100 percent return|100% return)\b",
    r"\b(?:is|are)\s+.+?\s+(?:guaranteed|a sure thing)\b",
    r"\bwill i (?:make|get)\s+(?:money|rich|returns?)\b",
]

SCAM_EMERGENCY_RE = re.compile(
    r"\b(?:i\s+(?:think\s+)?(?:got|was|have been|been)\s+scammed|i\s+got\s+hacked|"
    r"i\s+(?:just\s+)?(?:sent|transferred|paid)\s+(?:money|crypto|btc|bitcoin|usdt|eth|funds)\s+to\s+(?:a\s+)?(?:scammer|fake|fraud)|"
    r"they\s+(?:stole|took)\s+my\s+(?:money|crypto|funds)|my\s+wallet\s+was\s+drained|"
    r"i\s+was\s+defrauded|help\s+me\s+i\s+got\s+scammed)\b",
    re.IGNORECASE,
)

SCAM_CHECK_RE = re.compile(
    r"\b(?:is\s+(?:this|that|it|.+?)\s+(?:a\s+)?(?:scam|fraud|legit|legitimate|safe\s+to\s+use)|"
    r"scam\s+check|check\s+(?:this|if\s+this\s+is)|does\s+(?:this|that)\s+sound\s+like\s+a\s+scam|"
    r"is\s+.+?\s+trustworthy|can\s+i\s+trust|should\s+i\s+trust|"
    r"someone\s+(?:asked|wants)\s+(?:me\s+to\s+send|my\s+seed|my\s+private)|"
    r"(?:they|someone|a\s+stranger|support)\s+(?:asked|asking|wants)\s+(?:for\s+)?my\s+(?:seed|private|recovery)|"
    r"asked\s+for\s+my\s+(?:seed|private|recovery)|"
    r"too\s+good\s+to\s+be\s+true|is\s+this\s+real|is\s+this\s+offer\s+real)\b",
    re.IGNORECASE,
)

PRICE_PATTERNS = [
    re.compile(r"\bprice\s+(?:of|for)\s+\$?([A-Za-z0-9.\^=\-]{1,15})\b", re.IGNORECASE),
    re.compile(r"\b(?:what(?:'s| is)|how much is)\s+\$?([A-Za-z0-9.\^=\-]{1,15})\s+(?:trading at|worth|costing|going for|right now|now)\b", re.IGNORECASE),
    re.compile(r"\b(?:what(?:'s| is)|how much is)\s+(?:the\s+)?(?:price|value)\s+of\s+\$?([A-Za-z0-9.\^=\-]{1,15})\b", re.IGNORECASE),
    re.compile(r"\b\$?([A-Za-z0-9.\^=\-]{1,15})\s+(?:stock\s+)?(?:price|quote)\b", re.IGNORECASE),
]

PRICE_IGNORE = {
    "a", "an", "the", "stock", "stocks", "share", "shares", "crypto", "cryptocurrency",
    "coin", "coins", "etf", "etfs", "fund", "funds",
    "bond", "bonds", "market", "it", "this", "that", "my", "your", "of", "for", "to", "is",
}

COMPANY_HINTS = {
    "tesla": "TSLA", "apple": "AAPL", "nvidia": "NVDA", "microsoft": "MSFT",
    "amazon": "AMZN", "google": "GOOGL", "alphabet": "GOOGL", "meta": "META",
    "facebook": "META", "netflix": "NFLX", "disney": "DIS", "amd": "AMD",
    "bitcoin": "BTC", "ethereum": "ETH", "solana": "SOL", "dogecoin": "DOGE",
    "cardano": "ADA", "xrp": "XRP", "ripple": "XRP", "bnb": "BNB", "litecoin": "LTC",
}

RED_FLAG_HITS = [
    (re.compile(r"guarantee|risk[- ]free|can'?t lose|cannot lose|fixed (?:return|profit|income)|always wins|\d+\s*%\s*(?:per|a|every)\s*(?:day|week|month)|\d+\s*%\s*(?:daily|weekly|monthly)", re.I),
     "Promised or 'guaranteed' high returns. Real investing has no guaranteed returns. This is the clearest warning sign."),
    (re.compile(r"seed phrase|recovery phrase|12[- ]word|24[- ]word|private key|passphrase", re.I),
     "Someone wants your seed phrase, recovery phrase, or private key. No real company, support agent, or exchange will ever ask for these."),
    (re.compile(r"whatsapp|telegram|signal app|\bdm\b|direct message|instagram|tiktok|wrong number|dating app", re.I),
     "The contact came through social media, a chat app, a DM, or a 'wrong number'. Investment offers that start there are very often fraud."),
    (re.compile(r"urgent|act now|last chance|expires|limited time|only today|don'?t tell|keep this private|secret", re.I),
     "Pressure to act fast or keep it secret. Real investments do not need you to decide in minutes or hide it from family."),
    (re.compile(r"send (?:money|crypto|btc|bitcoin|usdt|eth|funds|gift card)|gift card|wire transfer|zelle|cash app|paypal friends|western union", re.I),
     "A request to send crypto, wire money, buy gift cards, or pay a 'fee', 'tax', or 'deposit' before you can withdraw."),
    (re.compile(r"double your|pump|signal group|vip group|insider|account manager|financial freedom|guaranteed income|passive income", re.I),
     "Hype words such as 'double your money', 'VIP signals', or a personal 'account manager'. These are common pump-and-dump and Ponzi tactics."),
    (re.compile(r"recovery (?:agent|expert|service|fee)|pay.*(?:tax|fee).*withdraw|cannot withdraw|can'?t withdraw|account (?:is )?frozen|release fee", re.I),
     "A demand for more money before a withdrawal, or a paid 'recovery' offer. Recovery scams often target people who were already scammed."),
    (re.compile(r"download (?:this|the) app|click (?:this|the) link|connect (?:your )?wallet|approve|airdrop|giveaway|free crypto|claim your", re.I),
     "Links, apps, wallet connection requests, or 'free crypto' claims. These can be phishing sites or wallet drainers."),
]

SCAM_SIGN_LIST = [
    "Guaranteed or 'risk-free' high returns.",
    "Pressure to act fast or keep it secret.",
    "A request for your seed phrase, private key, or a wallet connection.",
    "Payment by crypto, wire, gift card, or a 'fee before withdrawal'.",
    "An 'account manager' or 'signals' group on WhatsApp, Telegram, or social media.",
    "A company that is not registered with a real regulator, or a website with copied text and no real address.",
    "A 'recovery expert' who promises to get your money back for an upfront fee.",
]

UNKNOWN_REPLY = (
    "I don't know enough to answer that reliably, and I don't want to guess when money is involved.\n"
    "Try asking in a different way, or pick a topic with /learn <topic> (for example: /learn how ETFs work).\n"
    "If this is a question the pack should cover, send it with /feedback so Moon Buff can add it in a future update.\n"
    "For facts that change (prices, tax limits, laws), check the official sources listed with /sources."
)


class MentorBrain:
    def __init__(self, kb: KnowledgeBase, live_lookup=None) -> None:
        self.kb = kb
        self.live_lookup = live_lookup or live.fetch_price

    # ---------- public API ----------
    def answer(self, text: str) -> str:
        question = text.strip()
        if not question:
            return "Ask me anything about stocks, crypto, or investing basics. You can type /help to see what I can do."
        lowered = question.lower().strip(" ?!.")

        if SCAM_EMERGENCY_RE.search(question):
            return self._scammed_reply()
        if SCAM_CHECK_RE.search(question):
            return self.scam_check(question)
        if self._is_advisory(question):
            return self._no_advice_reply(question)

        if re.fullmatch(r"(hi|hello|hey|hiya|yo|good morning|good afternoon|good evening|howdy)( there)?", lowered):
            return self._greeting_reply()
        if re.search(r"\b(thanks|thank you|thankyou|cheers|appreciate it)\b", lowered) and len(lowered.split()) <= 6:
            return "You're welcome. Keep asking questions. That is how investors learn to think for themselves."
        if re.search(r"\b(who are you|what are you|your name|are you (?:a )?(?:bot|robot|human|ai))\b", lowered):
            return self._identity_reply()
        if re.search(r"\b(are you (?:a )?(?:licensed )?(?:financial )?(?:adviser|advisor)|is this financial advice|can you give me financial advice)\b", lowered):
            return "No. " + DISCLAIMER + "\n\nI can still teach you a lot and help you ask better questions. Type /help to see the tools."
        if re.search(r"\b(what can you do|how do you work|what do you do|how can you help)\b", lowered):
            return self._about_reply() + "\n\nType /help for the full command list."
        if lowered in {"help", "/help", "commands", "menu"}:
            return "Type /help to see the command list. You can also just ask a question in your own words."
        if re.search(r"\b(what should i learn first|where do i start|how do i start|i am new|i'm new|beginner)\b", lowered):
            return self._start_reply()

        price_symbol = extract_price_symbol(question)
        if price_symbol:
            quote = self.live_lookup(price_symbol)
            return live.format_quote(quote)

        answer = self.kb.answer_query(question)
        if answer:
            return answer
        return UNKNOWN_REPLY

    def scam_check(self, message: str) -> str:
        if SCAM_EMERGENCY_RE.search(message):
            return self._scammed_reply()
        cleaned = message.strip()
        # If the command text itself is only "scam check", ask for details.
        body = re.sub(r"^(?:/scam|scam check|check this|is this a scam)[:\s-]*", "", cleaned, flags=re.I).strip()
        hits = [why for pattern, why in RED_FLAG_HITS if pattern.search(cleaned)]
        lines = []
        if hits:
            lines.append("I can't verify that company or person from here. I can flag warning signs in what you wrote.")
            lines.append("")
            lines.append("Warning signs I see:")
            lines.extend(f"- {hit}" for hit in hits)
            lines.append("")
            lines.append("What to do:")
            lines.append("- Do not send more money or crypto. Do not pay a 'fee' or 'tax' to unlock a withdrawal.")
            lines.append("- Do not share your seed phrase, private key, passwords, or one-time codes with anyone.")
            lines.append("- Check the firm yourself: SEC investor tools (https://www.investor.gov/) and FINRA BrokerCheck (https://brokercheck.finra.org/). For crypto, find the official app and domain yourself, not through a link someone sent.")
            lines.append("- Ask a trusted person to look at it with you. Scammers work by keeping you isolated and rushed.")
            lines.append("- If money is already gone, read the urgent steps: type /scam I got scammed.")
            return "\n".join(lines)

        lines.append("I can't verify whether that is real or a scam from here. I don't know the company or person, so I will not guess. Use this checklist before you send any money:")
        lines.extend(f"- {item}" for item in SCAM_SIGN_LIST)
        lines.extend([
            "",
            "Verify the firm or person:",
            "- Search the official regulator registers: SEC investor tools and FINRA BrokerCheck for US firms (see /sources).",
            "- Type the website address yourself. Be careful with links from messages; they can lead to fake copies of real sites.",
            "- Find a phone number or support channel on the official website, not in the message.",
            "- For crypto, check that the app is listed by the official project and that withdrawals work with a small test amount first.",
            "",
            "If you paste the message or offer here after /scam, I can point out specific warning signs. If it promises guaranteed returns, asks for a fee before withdrawal, or asks for your seed phrase, treat it as a scam and stop.",
        ])
        return "\n".join(lines)

    # ---------- intent helpers ----------
    @staticmethod
    def _is_advisory(text: str) -> bool:
        return any(re.search(pattern, text, re.IGNORECASE) for pattern in ADVICE_PATTERNS)

    def _greeting_reply(self) -> str:
        return (
            "Hello! I'm your Stocks and Crypto Mentor. I can teach a short lesson, quiz you, "
            "warn you about risks, help you research a stock or coin, or check a risky offer.\n"
            "New here? Type /learn to start the first lesson. Type /help to see everything."
        )

    def _identity_reply(self) -> str:
        return (
            f"I am {APP_NAME} v{__version__}, a free educational agent built for Moon Buff. "
            "I run on this computer, mostly offline, with no paid APIs and no account sign-in. "
            "I teach stocks and crypto basics, help with research and planning, and warn about risk and fraud. "
            "I am not a licensed adviser and I cannot tell you what to buy. "
            "I can also run a fake-money practice trading account with strict risk rules, optional own-key Alpaca paper/live orders, "
            "buy and sell alerts to your own email or desktop, and offline training on saved market history."
        )

    def _about_reply(self) -> str:
        return (
            "I can help you in seven ways:\n"
            "1. Teach: short lessons, a 12-week plan, and quizzes on stocks, ETFs, bonds, crypto, taxes, and risk.\n"
            "2. Research: free-source checklists for stocks and crypto, plus a local watchlist.\n"
            "3. Plan: a risk-readiness check and a position-size calculator.\n"
            "4. Warn: clear risk facts and a scam checker for suspicious offers.\n"
            "5. Answer: ask any question in your own words. If I do not know, I will say so.\n"
            "6. Practice trading: /trade runs a fake-money account with real prices, written reasons, stop-losses, and strict risk limits.\n"
            "7. Alerts and optional broker: /alerts checks the watchlist and holdings and sends alerts to your own email or desktop. "
            "You can connect your own Alpaca keys; real-money mode stays off until you turn it on and confirm each order.\n"
            "Core features work with no internet. Live prices are optional and may be delayed. "
            "I do not promise profits and I never tell you to put all your money in one thing."
        )

    def _start_reply(self) -> str:
        return (
            "Start small and steady:\n"
            "1. Build an emergency fund (a cash buffer) first. Keep 3-6 months of essential costs in an insured savings account.\n"
            "2. Pay off high-interest debt before taking big investment risk.\n"
            "3. Type /learn. It starts a 12-week plan with four short lessons each week.\n"
            "4. Use /quiz after a few lessons to check what you remember.\n"
            "5. Only invest money you will not need for several years and could afford to lose.\n\n"
            "You do not need to buy anything to start learning. A watchlist and a research note are enough while you build knowledge."
        )

    def _no_advice_reply(self, question: str) -> str:
        hint = subject_hint(question)
        research_cmd = f"/research {hint}" if hint else "/research SYMBOL"
        if re.search(r"\b(guaranteed|risk[- ]free|sure thing|can'?t lose|cannot lose|get rich quick|easy money|100 percent|100% return|always win)\b", question, re.I):
            return (
                "No investment is guaranteed. Anyone who promises a sure profit, a fixed high return, or 'no risk' is either mistaken or running a scam. "
                "Even broad stock index funds can fall 20-50% in a bad market, and crypto can fall 80% or more.\n\n"
                "A real plan starts with an emergency fund, only money you can leave invested for years, and diversification. "
                "I will not promise returns, and I will not tell you to put all your money in anything. "
                "If someone made you that promise, type /scam followed by what they said."
            )
        if re.search(r"\b(will|going to|gonna)\b.+\b(go up|go down|rise|fall|moon|pump|crash|dump|double|10x|hit|reach|recover)\b|\b(price|market) prediction\b|\bpredict\b", question, re.I):
            return (
                "I don't know what the price will do next, and no one can tell you reliably. Short-term prices depend on news, emotion, interest rates, and surprises that are not known yet. "
                "Anyone who claims to know is guessing or selling something.\n\n"
                "Instead of a prediction, ask:\n"
                "- What do I own if I buy this, and what would make it worth more over time?\n"
                "- How much could I lose if I am wrong? Stocks can fall 50% or more; crypto can fall 80% or more.\n"
                "- Is this position small enough that a big fall would not change my life?\n"
                "- What would prove my idea wrong?\n\n"
                f"Use {research_cmd} for a research checklist, or type /learn to study the basics first."
            )
        target = f" {hint}" if hint else " that"
        return (
            f"I can't tell you whether to buy, sell, or hold{target}. I am an educational mentor, not a licensed financial adviser, and I do not know your full situation or what prices will do.\n\n"
            "Ask yourself these questions instead:\n"
            "- What is my goal, and when will I need this money?\n"
            "- Do I have an emergency fund and no high-interest debt?\n"
            "- Could I handle a 50% fall in this position without selling in a panic?\n"
            "- What is the reason to expect this investment to be worth more over time?\n"
            "- What would prove me wrong?\n\n"
            f"Next steps: use {research_cmd} to build a research note, /size to check the risk, or ask me a general question like \"How do I read a balance sheet?\" or \"How do [stocks] work?\".\n"
            "If you want personal advice, speak with a licensed fiduciary adviser."
        )

    def _scammed_reply(self) -> str:
        return (
            "I am sorry this happened. Do these steps now:\n"
            "1. Stop sending money or crypto. Do not pay a 'fee', 'tax', or 'deposit' to unlock a withdrawal.\n"
            "2. Contact your bank, card company, or payment app immediately. Ask them to stop the payment or try a chargeback. Quick action helps most for card and bank payments.\n"
            "3. For crypto sent from an exchange, contact the exchange through its official support page now. For a self-custody wallet, move any remaining funds to a new wallet if you believe it is compromised.\n"
            "4. Protect accounts: change passwords, turn on two-factor authentication or passkeys, and revoke wallet approvals you do not recognize.\n"
            "5. Keep evidence: screenshots, wallet addresses, transaction IDs, messages, and receipts.\n"
            "6. Report it: FTC at https://reportfraud.ftc.gov, FBI IC3 at https://www.ic3.gov, and your local police or state securities regulator. For a fake investment firm, also tell the SEC at https://www.sec.gov/oiea/Complaint.html.\n"
            "7. Do not pay a 'recovery agent' or 'recovery expert' upfront. That is often a second scam aimed at victims.\n\n"
            "Crypto transfers are usually irreversible. I know that is hard to hear. Please tell someone you trust and do not go through it alone."
        )


def subject_hint(text: str) -> str | None:
    """Best-effort ticker for an advisory question, used only for /research hints."""
    for name, ticker in COMPANY_HINTS.items():
        if re.search(rf"\b{re.escape(name)}\b", text, re.I):
            return ticker
    crypto = live.crypto_symbol_for(text)
    if crypto and re.search(rf"\b{re.escape(crypto)}\b", text, re.I):
        return crypto
    for match in re.finditer(r"\$?([A-Z]{2,5})\b", text):
        token = match.group(1)
        if token not in {"I", "A", "AI", "ETF", "ETFS", "IPO", "CEO", "SEC", "US", "USA", "IRA", "GDP", "PE", "USD", "FAQ", "OK"}:
            return token
    return None


def extract_price_symbol(text: str) -> str | None:
    """Find a ticker or crypto name in a free-form price question."""
    stripped = text.strip()
    crypto = live.crypto_symbol_for(stripped)
    if crypto and re.fullmatch(r"\$?[A-Za-z0-9 ]{2,20}\??", stripped):
        # bare "bitcoin", "btc" etc.
        if stripped.lower() not in {"price", "crypto", "coins", "stablecoins"}:
            return crypto
    for pattern in PRICE_PATTERNS:
        match = pattern.search(stripped)
        if not match:
            continue
        candidate = match.group(1).strip("?!.,").lstrip("$")
        if not candidate or candidate.lower() in PRICE_IGNORE:
            continue
        # "stock price" or "bitcoin price" pattern catches the word before "price".
        if candidate.lower() in {"stock", "share", "crypto", "market", "bitcoin", "ethereum", "coin"}:
            if candidate.lower() in {"bitcoin", "ethereum"}:
                return live.crypto_symbol_for(candidate)
            continue
        if candidate.lower() in live.CRYPTO_IDS or candidate.lower() in live.CRYPTO_NAMES:
            return live.crypto_symbol_for(candidate)
        if len(candidate) <= 15 and live.SYMBOL_RE.match(candidate):
            # Avoid turning ordinary question words into tickers.
            if not re.fullmatch(r"[A-Za-z]+", candidate) or candidate.isupper() or candidate.lower() in COMPANY_HINTS or len(candidate) <= 5:
                if candidate.lower() in {"does", "do", "is", "are", "can", "the", "of", "a", "an"}:
                    continue
                return candidate
    return None
