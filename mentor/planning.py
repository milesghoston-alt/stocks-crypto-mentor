"""Educational planning helpers: position sizing and a risk-readiness check."""

from __future__ import annotations


def position_size(total: float, percent: float) -> str:
    """Return a plain-English risk calculation for one position."""
    if total <= 0:
        raise ValueError("Portfolio value must be more than zero.")
    if percent <= 0 or percent > 100:
        raise ValueError("The percentage must be between 0 and 100.")
    amount = total * percent / 100.0
    down_30 = amount * 0.30
    down_50 = amount * 0.50
    down_80 = amount * 0.80
    lines = [
        "**Position-size check**",
        f"Portfolio value: ${total:,.2f}",
        f"One position at {percent:g}%: ${amount:,.2f}",
        "",
        "If this one position falls...",
        f"- 30%: you lose ${down_30:,.2f} ({percent * 0.30:.2f}% of the whole portfolio)",
        f"- 50%: you lose ${down_50:,.2f} ({percent * 0.50:.2f}% of the whole portfolio)",
        f"- 80%: you lose ${down_80:,.2f} ({percent * 0.80:.2f}% of the whole portfolio)",
        "",
    ]
    if percent > 10:
        lines.extend([
            "Warning: more than 10% in one idea is a large slice. A single company can go to zero, and a crypto asset can fall 80% or more.",
            "Ask: would I still be okay if this position lost most of its value?",
        ])
    elif percent > 5:
        lines.append("A 5-10% slice is meaningful. For a beginner, many learning plans keep a single speculative idea at 1-5% of the portfolio.")
    else:
        lines.append("With a 1-5% slice, even a total loss is painful but does not sink the whole portfolio.")
    lines.append("This is a risk calculation, not a recommendation to buy anything.")
    return "\n".join(lines)


def risk_assessment(answers: dict) -> str:
    """Build a non-personalised educational risk-readiness review.

    answers keys: emergency (yes/no/unsure), debt (yes/no/unsure), near_money
    (yes/no/unsure), reaction (sell/hold/add), crypto (small/medium/large),
    experience (none/some/lots).
    """
    emergency = answers.get("emergency", "unsure")
    debt = answers.get("debt", "unsure")
    near_money = answers.get("near_money", "unsure")
    reaction = answers.get("reaction", "hold")
    crypto = answers.get("crypto", "small")
    experience = answers.get("experience", "none")

    signals = 0
    if emergency == "yes":
        signals += 1
    if debt == "no":
        signals += 1
    if near_money == "no":
        signals += 1
    if reaction in {"hold", "add"}:
        signals += 1
    if crypto in {"small", "medium"}:
        signals += 1

    lines = [
        "**Your risk-readiness check**",
        f"Foundation signals: {signals} of 5",
        "",
        "What your answers suggest:",
    ]

    if emergency == "yes":
        lines.append("- You have a cash buffer. That is the foundation that lets investments be left alone to grow.")
    elif emergency == "no":
        lines.append("- You do not have an emergency fund yet. Build 3-6 months of essential costs in an insured savings account first. Then you will not be forced to sell investments at a bad time.")
    else:
        lines.append("- You are not sure about your emergency fund. Add up 3-6 months of essential costs and check where that money sits.")

    if debt == "no":
        lines.append("- No high-interest debt is a strong position to invest from.")
    elif debt == "yes":
        lines.append("- High-interest debt (like credit cards) usually costs more than investments can reliably earn. Paying it off is often the best first 'return'.")
    else:
        lines.append("- Check whether you carry high-interest debt. Its interest rate is a certain cost; investment returns are not certain.")

    if near_money == "no":
        lines.append("- You are not investing money you need within 3 years. That gives you time to ride out market falls.")
    elif near_money == "yes":
        lines.append("- Some money is needed within 3 years. Do not put that money in stocks or crypto. Keep it in insured cash or short-term savings.")
    else:
        lines.append("- Check your time horizon. Money needed within 3 years should not be in stocks or crypto.")

    if reaction == "sell":
        lines.append("- You would likely sell everything after a 30% fall. That is useful to know. A smaller amount in risky assets, more cash, and more learning may help you stay the course.")
    elif reaction == "hold":
        lines.append("- You think you would worry but hold through a 30% fall. Make sure the amount you invest is small enough that this feels true in real life.")
    else:
        lines.append("- You think you would hold or add after a 30% fall. That helps, but only if the money is truly not needed for years. Real falls feel worse than imagined ones.")

    if crypto == "small":
        lines.append("- Your crypto slice is small or none. That limits the damage if crypto has a bad year.")
    elif crypto == "medium":
        lines.append("- A 5-20% crypto slice is meaningful. Remember that crypto can fall 50-80% and may never recover. That slice should be money you can afford to lose.")
    else:
        lines.append("- More than 20% in crypto is a large concentration. A single bad year could take a huge part of your savings. This is a warning sign, not a plan.")

    if experience == "none":
        lines.append("- You are new. Start small, keep learning, and write down your reasons before any trade.")

    lines.extend([
        "",
        "**Classroom example only - not a personal recommendation**",
        "For long-term money that you will not need for many years, a common learning model has three parts:",
        "- A broad, low-cost stock index fund or ETF as the growth engine",
        "- Bonds or cash-like savings to steady the portfolio and cover nearer needs",
        "- At most a small speculative slice in crypto or single stocks (many learners keep crypto to 0-5%) that you can afford to lose",
        "A rough educational mix often quoted is 70-90% stocks, 10-30% bonds/cash, and 0-5% crypto. The right mix depends on your goals, time horizon, and ability to stay calm. A short horizon needs much less risk.",
        "",
        "Never invest borrowed money or money for rent, food, or next year's bills. If you want personal advice, speak with a licensed fiduciary adviser who is paid only by clients.",
    ])
    return "\n".join(lines)
