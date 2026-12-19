"""Loads the built-in knowledge pack and finds relevant answers offline."""

from __future__ import annotations

import json
import math
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterable

from .paths import KNOWLEDGE_DIR

STOPWORDS = set(
    """
    a an the is are was were be been being am do does did have has had i me my mine
    you your yours we our ours he she it its they them their this that these those
    of in on at to for from by with about into over under between through after before
    as like than then so if or and but not no yes can could should would will shall may might
    must what which who whom whose when where why how much many more most some any all
    please tell explain give show need want know really actually mean means thing things
    just also very too got get getting there here okay ok hey hi hello thanks thank
    """.split()
)

WORD_RE = re.compile(r"[a-z0-9]+")
LESSON_RE = re.compile(r"^##\s+(m\d+-l\d+)\s*\|\s*(.+?)\s*\|\s*(\d+)\s*min\s*\|\s*(.*?)\s*$")
MODULE_RE = re.compile(r"^#\s+Module\s+(\d+)\s*:\s*(.+?)\s*$")

# Query phrases mapped to clearer search words. Order matters.
QUERY_REPLACEMENTS = [
    ("what's", "what is"),
    ("whats", "what is"),
    ("how's", "how does"),
    ("p/e ratio", "pe ratio"),
    ("p/e", "pe ratio"),
    ("price-to-earnings", "pe ratio"),
    ("price to earnings", "pe ratio"),
    ("p/s ratio", "ps ratio"),
    ("price-to-sales", "ps ratio"),
    ("price to sales", "ps ratio"),
    ("p/b ratio", "pb ratio"),
    ("price-to-book", "pb ratio"),
    ("price to book", "pb ratio"),
    ("ev/ebitda", "ev ebitda"),
    ("s&p 500", "sp500 sp 500"),
    ("s and p 500", "sp500 sp 500"),
    ("s&p500", "sp500 sp 500"),
    ("dollar-cost averaging", "dollar cost averaging"),
    ("dollar cost average", "dollar cost averaging"),
    ("401(k)", "401k"),
    ("roth 401k", "roth 401k"),
    ("non-custodial", "non custodial"),
    ("self-custody", "self custody"),
    ("proof-of-stake", "proof of stake"),
    ("proof-of-work", "proof of work"),
    ("stop-limit", "stop limit"),
    ("stop loss", "stop order"),
    ("tax-loss harvesting", "tax loss harvesting"),
    ("tax loss harvesting", "tax loss harvesting"),
    ("pump-and-dump", "pump and dump"),
    ("get-rich-quick", "get rich quick"),
    ("risk-free", "risk free"),
    ("100%", "100 percent"),
    ("fdic", "fdic"),
    ("sipc", "sipc"),
    ("btc", "btc bitcoin"),
    ("bitcoin", "bitcoin btc"),
    ("eth", "eth ethereum"),
    ("ethereum", "ethereum eth"),
    ("ether", "ethereum eth"),
    ("stablecoins", "stablecoin stable coins"),
    ("stable coin", "stablecoin stable coins"),
    ("stable coins", "stablecoin stable coins"),
]

SYNONYM_GROUPS = [
    ["stock", "share", "equity"],
    ["crypto", "cryptocurrency", "cryptocurrencies", "digital asset", "digital assets"],
    ["etf", "etfs", "exchange traded fund", "exchange traded funds"],
    ["bond", "bonds", "fixed income"],
    ["scam", "scams", "fraud", "fraudulent", "scammer"],
    ["tax", "taxes", "taxed", "taxation"],
    ["fee", "fees", "commission", "commissions", "expense", "expenses"],
    ["portfolio", "portfolios", "holdings"],
    ["broker", "brokerage", "brokers"],
    ["wallet", "wallets", "custody"],
    ["mine", "mining", "miner", "miners"],
    ["value", "valuation", "valued"],
    ["profit", "profits", "earnings", "net income"],
    ["revenue", "sales", "turnover"],
    ["debt", "borrowing", "liabilities", "leverage"],
    ["dividend", "dividends"],
    ["index", "indices", "indexes"],
    ["retirement", "retire", "401k", "ira", "pension"],
    ["diversify", "diversified", "diversification"],
    ["volatile", "volatility", "fluctuation", "fluctuations"],
    ["liquid", "liquidity"],
    ["token", "tokens"],
    ["coin", "coins"],
    ["fraud", "scam"],
    ["learn", "study", "understand"],
    ["start", "begin", "beginner", "beginners", "new"],
    ["buy", "buying", "purchase"],
    ["sell", "selling", "sale"],
    ["safe", "safety", "secure", "security"],
    ["price", "prices", "pricing", "quote"],
    ["market", "markets"],
    ["company", "companies", "business"],
]
IRREGULAR = {
    "biases": "bias",
    "analyses": "analysis",
    "taxes": "tax",
    "losses": "loss",
    "classes": "class",
    "shares": "share",
    "prices": "price",
    "fees": "fee",
    "bonds": "bond",
    "funds": "fund",
    "stocks": "stock",
    "coins": "coin",
    "tokens": "token",
    "wallets": "wallet",
    "dividends": "dividend",
    "etfs": "etf",
    "iras": "ira",
    "data": "data",
    "assets": "asset",
    "scams": "scam",
    "fees": "fee",
    "exchanges": "exchange",
    "orders": "order",
    "risks": "risk",
    "futures": "future",
    "returns": "return",
    "yields": "yield",
    "loans": "loan",
    "charts": "chart",
    "indices": "index",
    "indexes": "index",
    "cryptocurrencies": "cryptocurrency",
}


def stem(word: str) -> str:
    word = word.lower()
    if word in IRREGULAR:
        return IRREGULAR[word]
    if len(word) > 4 and word.endswith("ies"):
        return word[:-3] + "y"
    if len(word) > 3 and word.endswith("s") and not word.endswith(("ss", "us", "is")):
        return word[:-1]
    return word


SYNONYMS: dict[str, set[str]] = {}
for _group in SYNONYM_GROUPS:
    _expanded = set()
    for _word in _group:
        for _part in WORD_RE.findall(_word.lower()):
            _expanded.add(_part)
            _expanded.add(stem(_part))
    for _word in _group:
        parts = [stem(p) for p in WORD_RE.findall(_word.lower())]
        if parts:
            SYNONYMS.setdefault(parts[0], set()).update(_expanded)
            SYNONYMS.setdefault(_word, set()).update(_expanded)


def normalize_query(text: str) -> str:
    lowered = text.lower().strip()
    for old, new in QUERY_REPLACEMENTS:
        lowered = lowered.replace(old, new)
    return lowered


def raw_tokens(text: str) -> list[str]:
    return WORD_RE.findall(normalize_query(text))


def content_tokens(text: str, keep_stop: bool = False) -> list[str]:
    out = []
    for tok in raw_tokens(text):
        if len(tok) < 2 and tok not in {"k"}:
            continue
        if not keep_stop and tok in STOPWORDS:
            continue
        out.append(stem(tok))
    return out


def _has_phrase(haystack: list[str], needle: list[str]) -> bool:
    if not needle or len(needle) > len(haystack):
        return False
    width = len(needle)
    return any(haystack[i:i + width] == needle for i in range(len(haystack) - width + 1))


@dataclass
class Lesson:
    id: str
    module_number: int
    module_title: str
    title: str
    minutes: int
    tags: list[str]
    sections: list[tuple[str, str]]
    takeaways: list[str]

    @property
    def module(self) -> str:
        return f"Module {self.module_number}: {self.module_title}"

    def section_text(self, heading: str) -> str:
        for h, body in self.sections:
            if h == heading:
                return body
        return ""

    def full_text(self) -> str:
        parts = [f"{heading}\n{body}" for heading, body in self.sections]
        if self.takeaways:
            parts.append("Key takeaways:\n" + "\n".join("- " + t for t in self.takeaways))
        return "\n\n".join(parts)

    def search_blob(self) -> str:
        return " ".join(
            [self.title, self.module_title, " ".join(self.tags)]
            + [f"{h} {b}" for h, b in self.sections]
        )


@dataclass
class SearchResult:
    score: float
    kind: str  # lesson, glossary, faq
    title: str
    text: str
    item_id: str
    heading: str = ""
    subtitle: str = ""
    order: int = 0
    matched: list[str] = field(default_factory=list)
    strong: bool = False


class KnowledgeBase:
    def __init__(self, knowledge_dir: Path | None = None) -> None:
        self.dir = Path(knowledge_dir or KNOWLEDGE_DIR)
        self.modules: list[dict] = []
        self.lessons: list[Lesson] = []
        self.lesson_by_id: dict[str, Lesson] = {}
        self.quizzes: dict[str, list[dict]] = {}
        self.plan: dict = {}
        self.glossary: list[dict] = []
        self.faqs: list[dict] = []
        self.sources: list[dict] = []
        self.red_flags: list[dict] = []
        self._docs: list[dict] = []
        self._df: dict[str, int] = {}
        self._load()

    # ---------- loading ----------
    def _load(self) -> None:
        self._load_lessons()
        self.quizzes = self._read_json("quizzes.json", {})
        self.plan = self._read_json("plan.json", {})
        self.glossary = self._read_json("glossary.json", [])
        ref = self._read_json("reference.json", {})
        self.faqs = ref.get("faqs", [])
        self.sources = ref.get("sources", [])
        self.red_flags = ref.get("scam_red_flags", [])
        self._build_index()

    def _read_json(self, name: str, default):
        path = self.dir / name
        try:
            with path.open("r", encoding="utf-8") as handle:
                return json.load(handle)
        except (FileNotFoundError, json.JSONDecodeError, OSError):
            return default

    def _load_lessons(self) -> None:
        lessons_dir = self.dir / "lessons"
        if not lessons_dir.exists():
            raise FileNotFoundError(f"Knowledge pack is missing: {lessons_dir}")
        for path in sorted(lessons_dir.glob("*.md")):
            self._parse_lesson_file(path)
        self.lessons.sort(key=lambda l: (l.module_number, l.id))
        for lesson in self.lessons:
            self.lesson_by_id[lesson.id] = lesson
        # Modules come from the plan when available, else from lessons.
        planned_modules = self.plan.get("modules", [])
        if planned_modules:
            self.modules = planned_modules
        else:
            seen = {}
            for lesson in self.lessons:
                seen.setdefault(lesson.module_number, lesson.module_title)
            self.modules = [
                {"number": n, "title": t, "goal": ""} for n, t in sorted(seen.items())
            ]

    def _parse_lesson_file(self, path: Path) -> None:
        text = path.read_text(encoding="utf-8").replace("\r\n", "\n")
        current_module_number = 0
        current_module_title = ""
        current: Lesson | None = None
        section_title: str | None = None
        section_lines: list[str] = []
        takeaways: list[str] = []
        in_takeaways = False

        def finish_section() -> None:
            nonlocal section_title, section_lines, in_takeaways
            if current is None or section_title is None:
                section_title = None
                section_lines = []
                return
            body = "\n".join(section_lines).strip()
            if section_title.lower() == "key takeaways" or in_takeaways:
                for line in section_lines:
                    clean = line.strip()
                    if clean.startswith(("- ", "* ")):
                        takeaways.append(clean[2:].strip())
            elif body:
                current.sections.append((section_title, body))
            section_title = None
            section_lines = []
            in_takeaways = False

        def finish_lesson() -> None:
            nonlocal current, takeaways
            if current is not None:
                finish_section()
                current.takeaways = takeaways
                self.lessons.append(current)
            current = None
            takeaways = []

        for line in text.split("\n"):
            mod = MODULE_RE.match(line.strip())
            if mod:
                finish_lesson()
                current_module_number = int(mod.group(1))
                current_module_title = mod.group(2).strip()
                continue
            les = LESSON_RE.match(line.strip())
            if les:
                finish_lesson()
                current = Lesson(
                    id=les.group(1),
                    module_number=current_module_number,
                    module_title=current_module_title,
                    title=les.group(2).strip(),
                    minutes=int(les.group(3)),
                    tags=[t.strip().lower() for t in les.group(4).split(",") if t.strip()],
                    sections=[],
                    takeaways=[],
                )
                continue
            if current is None:
                continue
            if line.startswith("### "):
                finish_section()
                section_title = line[4:].strip()
                in_takeaways = section_title.lower() == "key takeaways"
                section_lines = []
            elif section_title is not None:
                section_lines.append(line)
        finish_lesson()

    # ---------- index ----------
    def _build_index(self) -> None:
        docs: list[dict] = []
        order = 0
        for lesson in self.lessons:
            module_words = content_tokens(lesson.module_title)
            tag_words = content_tokens(" ".join(lesson.tags) + " " + lesson.module_title)
            for heading, body in lesson.sections:
                docs.append({
                    "kind": "lesson",
                    "item_id": lesson.id,
                    "title": lesson.title,
                    "subtitle": lesson.module,
                    "heading": heading,
                    "text": body,
                    "title_tokens": set(content_tokens(lesson.title)),
                    "tag_tokens": set(tag_words),
                    "module_tokens": set(module_words),
                    "heading_tokens": set(content_tokens(heading)),
                    "body_tokens": content_tokens(body),
                    "order": order,
                })
                order += 1
        for entry in self.glossary:
            term = entry.get("term", "").strip()
            if not term:
                continue
            aliases = entry.get("aliases", [])
            definition = entry.get("definition", "").strip()
            alias_tokens = []
            for alias in [term] + aliases:
                for variant in self._alias_variants(alias):
                    toks = [stem(t) for t in content_tokens(variant, keep_stop=True) if len(t) >= 1]
                    if toks:
                        alias_tokens.append(toks)
            docs.append({
                "kind": "glossary",
                "item_id": term,
                "title": term,
                "subtitle": "Glossary",
                "heading": "",
                "text": definition,
                "title_tokens": set(t for a in alias_tokens for t in a),
                "tag_tokens": set(),
                "module_tokens": set(),
                "heading_tokens": set(),
                "body_tokens": content_tokens(definition),
                "order": order,
                "aliases": alias_tokens,
            })
            order += 1
        for faq in self.faqs:
            aliases = faq.get("aliases", [])
            question = faq.get("question", "").strip()
            answer = faq.get("answer", "").strip()
            alias_tokens = []
            for alias in aliases + [question]:
                for variant in self._alias_variants(alias):
                    toks = [stem(t) for t in content_tokens(variant, keep_stop=True) if len(t) >= 1]
                    if toks:
                        alias_tokens.append(toks)
            docs.append({
                "kind": "faq",
                "item_id": faq.get("id", question),
                "title": question,
                "subtitle": "Quick answer",
                "heading": "",
                "text": answer,
                "title_tokens": set(content_tokens(question)),
                "tag_tokens": set(content_tokens(" ".join(faq.get("tags", [])))),
                "module_tokens": set(),
                "heading_tokens": set(),
                "body_tokens": content_tokens(answer),
                "order": order,
                "aliases": alias_tokens,
            })
            order += 1
        self._docs = docs
        df: dict[str, int] = {}
        for doc in docs:
            vocab = (
                set(doc["title_tokens"]) | set(doc["tag_tokens"]) | set(doc["module_tokens"])
                | set(doc["heading_tokens"]) | set(doc["body_tokens"])
            )
            for tok in vocab:
                df[tok] = df.get(tok, 0) + 1
        self._df = df

    @staticmethod
    def _alias_variants(alias: str) -> list[str]:
        """Add a few friendly variants for matching common word forms."""
        base = normalize_query(alias).strip().lower()
        variants = [base]
        # Drop leading articles: "the pe ratio" == "pe ratio".
        for article in ("the ", "a ", "an ", "what is ", "what are ", "whats "):
            if base.startswith(article):
                variants.append(base[len(article):].strip())
        return [v for v in dict.fromkeys(variants) if v]

    def _idf(self, token: str) -> float:
        n = len(self._docs)
        df = self._df.get(token, 0)
        if df == 0:
            return 0.0
        return math.log((n + 1) / (df + 0.6)) + 0.25

    # ---------- stats ----------
    def stats(self) -> dict:
        quiz_count = sum(len(v) for v in self.quizzes.values())
        return {
            "modules": len(self.modules),
            "lessons": len(self.lessons),
            "glossary": len(self.glossary),
            "faqs": len(self.faqs),
            "quiz_questions": quiz_count,
            "sources": len(self.sources),
        }

    # ---------- search ----------
    def search(self, query: str, limit: int = 8) -> list[SearchResult]:
        query_norm = normalize_query(query)
        q_tokens = content_tokens(query, keep_stop=False)
        # Keep only meaningful query tokens for matching, but use order for phrases.
        q_all = [stem(t) for t in raw_tokens(query_norm)]
        q_set = set(q_tokens)
        if not q_set:
            return []
        q_syn: dict[str, set[str]] = {}
        unknown_count = 0
        for tok in q_set:
            exp = {tok} | SYNONYMS.get(tok, set())
            # add synonyms for base forms too
            for extra in list(exp):
                exp |= SYNONYMS.get(extra, set())
            q_syn[tok] = exp
            if not any(e in self._df for e in exp):
                unknown_count += 1

        phrase_tokens = [stem(t) for t in raw_tokens(query_norm) if t not in STOPWORDS and len(t) >= 1]
        phrase_tokens = [t for t in phrase_tokens if t]
        joined_query = " " + " ".join(q_all) + " "

        results: list[SearchResult] = []
        if unknown_count and unknown_count >= len(q_set):
            return []
        for doc in self._docs:
            score = 0.0
            matched: list[str] = []
            alias_bonus = 0.0
            title_token_hit = False
            all_doc_tokens = (
                doc["title_tokens"] | doc["tag_tokens"] | doc["module_tokens"]
                | doc["heading_tokens"] | set(doc["body_tokens"])
            )
            for tok in sorted(q_set):
                best_weighted = 0.0
                best_idf = 0.0
                for exp in sorted(q_syn[tok]):
                    if exp not in all_doc_tokens:
                        continue
                    regions = 0.0
                    if exp in doc["heading_tokens"]:
                        regions = max(regions, 5.0)
                    if exp in doc["title_tokens"]:
                        title_token_hit = True
                        regions = max(regions, 3.0)
                    if exp in doc["tag_tokens"]:
                        regions = max(regions, 0.9)
                    if exp in doc["module_tokens"]:
                        regions = max(regions, 0.7)
                    count = doc["body_tokens"].count(exp)
                    if count:
                        body_weight = 1.25 + min(count, 3) * 0.18
                        regions = max(regions, body_weight)
                    weighted = regions * self._idf(exp)
                    if weighted > best_weighted:
                        best_weighted = weighted
                        best_idf = self._idf(exp)
                if best_weighted > 0:
                    # Single very common words should not carry an answer alone.
                    if len(q_set) == 1 and best_idf < 0.65:
                        best_weighted *= 0.45
                    score += best_weighted
                    matched.append(tok)

            # Alias matching for glossary and FAQ items.
            title_all = False
            heading_all = False
            if doc["kind"] in {"glossary", "faq"}:
                for alias in doc.get("aliases", []):
                    toks = [t for t in alias if t]
                    if not toks:
                        continue
                    if len(toks) == 1:
                        # A one-word alias is strong only if that word is in the query.
                        if toks[0] in q_set:
                            b = 10.0 if doc["kind"] == "glossary" else 7.0
                            if len(q_set) == 1:
                                b += 3.0
                            alias_bonus = max(alias_bonus, b)
                    else:
                        # Every content word of the alias is in the question.
                        alias_content = [t for t in toks if t not in STOPWORDS]
                        if alias_content and all(t in q_set for t in alias_content):
                            b = 7.0 + 1.0 * min(len(alias_content), 4)
                            if _has_phrase(phrase_tokens, [t for t in toks if t not in STOPWORDS]):
                                b += 5.0
                            if doc["kind"] == "faq":
                                b += 8.0
                            alias_bonus = max(alias_bonus, b)
                if doc["kind"] == "faq" and alias_bonus > 0 and len(q_set) >= 2:
                    # A short comparison question that exactly matches a FAQ alias
                    # should prefer the quick answer over a lesson section.
                    if any(len(alias_toks) >= 2 and q_set.issubset(set(alias_toks))
                           for alias_toks in doc.get("aliases", [])):
                        alias_bonus += 8.0
                score += alias_bonus

            # Phrase bonus: all content words of a lesson title or heading appear in the query.
            if doc["kind"] == "lesson":
                title_content = [t for t in content_tokens(doc["title"])]
                if title_content and all(t in q_set for t in title_content):
                    score += 6.5
                    title_all = True
                heading_content = [t for t in content_tokens(doc["heading"])]
                if len(heading_content) >= 2 and all(t in q_set for t in heading_content):
                    score += 5.0
                    heading_all = True
                # Exact word sequence in the heading adds precision.
                if heading_content and _has_phrase(phrase_tokens, heading_content):
                    score += 3.0

            if score > 0:
                strong = bool(
                    alias_bonus > 0 or title_all or heading_all
                    or len(matched) >= 2 or title_token_hit
                )
                results.append(SearchResult(
                    score=round(score, 3),
                    kind=doc["kind"],
                    title=doc["title"],
                    text=doc["text"],
                    item_id=doc["item_id"],
                    heading=doc["heading"],
                    subtitle=doc["subtitle"],
                    order=doc["order"],
                    matched=matched,
                    strong=strong,
                ))

        results.sort(key=lambda r: (-r.score, r.order))
        return results[:limit]

    def answer_query(self, query: str, min_score: float = 7.2) -> str | None:
        all_results = self.search(query, limit=10)
        results = [r for r in all_results if r.strong]
        if not results or results[0].score < min_score:
            return None
        top = results[0]

        if top.kind == "faq":
            return top.text.strip()

        wide_results = None

        if top.kind == "glossary":
            out = f"**{top.title}**\n{top.text.strip()}"
            # Add one short lesson passage that is clearly about the same term.
            # Use a wider search here so a lower-scoring but exact lesson
            # (for example "proof of work" vs "proof of stake") is not missed.
            wide_results = [r for r in self.search(query, limit=60) if r.strong]
            term_tokens = set(content_tokens(top.title))
            preferred = None
            best_overlap = 0
            fallback = None
            for res in wide_results:
                if res is top or res.kind != "lesson" or res.score < max(5.0, top.score * 0.16):
                    continue
                if fallback is None:
                    fallback = res
                lesson = self.lesson_by_id.get(res.item_id)
                if lesson is None:
                    continue
                lesson_terms = set(content_tokens(lesson.title + " " + " ".join(lesson.tags)))
                overlap = len(term_tokens & lesson_terms)
                if overlap > best_overlap or (
                    overlap == best_overlap and overlap > 0 and preferred is not None and res.score > preferred.score
                ):
                    best_overlap = overlap
                    preferred = res
            detail = preferred or fallback
            if detail is not None and detail.score >= max(5.0, top.score * 0.16):
                out += f"\n\n**More detail** (from the lesson \"{detail.title}\")\n{detail.text.strip()}"
            return out

        # Lesson: take the best section, then one more from the same lesson if relevant.
        lesson = self.lesson_by_id.get(top.item_id)
        chosen = [top]
        if wide_results is None:
            wide_results = [r for r in self.search(query, limit=60) if r.strong]
        for res in wide_results:
            if res is top:
                continue
            if res.kind == "lesson" and res.item_id == top.item_id:
                if res.score >= max(4.5, top.score * 0.45) and len(chosen) < 2:
                    chosen.append(res)
        chosen.sort(key=lambda r: r.order)
        subtitle = top.subtitle
        out = f"**{top.title}** ({subtitle})"
        for res in chosen:
            out += f"\n\n### {res.heading}\n{res.text.strip()}"
        if lesson and lesson.takeaways:
            out += "\n\n**Key takeaways**\n" + "\n".join(f"- {t}" for t in lesson.takeaways)
        return out

    # ---------- lesson lookup ----------
    def find_lessons(self, query: str, limit: int = 5) -> list[Lesson]:
        q = query.strip().lower()
        if not q:
            return []
        if q in self.lesson_by_id:
            return [self.lesson_by_id[q]]
        found: list[Lesson] = []
        q_tokens = set(content_tokens(q))
        for lesson in self.lessons:
            hay_title = lesson.title.lower()
            hay_tags = " ".join(lesson.tags).lower()
            hay_module = lesson.module_title.lower()
            hay_id = lesson.id.lower()
            if q == hay_id or q in hay_title or (len(q) >= 3 and q in hay_tags) or q == hay_module:
                found.append(lesson)
        if found:
            return found[:limit]
        # Fallback to ranked text search, returning unique lessons.
        seen: set[str] = set()
        for res in self.search(query, limit=40):
            if not res.strong:
                continue
            if res.kind == "lesson" and res.item_id not in seen:
                seen.add(res.item_id)
                if res.item_id in self.lesson_by_id:
                    found.append(self.lesson_by_id[res.item_id])
            if len(found) >= limit:
                break
        return found

    def module_lessons(self, module_number: int) -> list[Lesson]:
        return [l for l in self.lessons if l.module_number == module_number]

    def sources_text(self) -> str:
        lines = ["**Free research sources and official links**", ""]
        for group in self.sources:
            lines.append(f"**{group.get('category', 'Sources')}**")
            for src in group.get("items", []):
                name = src.get("name", "")
                url = src.get("url", "")
                note = src.get("note", "")
                lines.append(f"- {name}: {url}" + (f" - {note}" if note else ""))
            lines.append("")
        lines.append("Use official websites. Type a web address yourself when possible. Do not trust links from strangers or direct messages.")
        return "\n".join(lines).strip()
