"""Automated checks for the Stocks and Crypto Mentor package.

Run with: python3 -m unittest discover -s tests -v
All tests are offline. They use temporary folders for user data.
"""

from __future__ import annotations

import io
import json
import os
import random
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
import zipfile
from contextlib import redirect_stdout
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from mentor import CONTACT_EMAIL, __version__, live, update  # noqa: E402
from mentor import feedback as feedback_mod  # noqa: E402
from mentor import planning, research  # noqa: E402
from mentor import watchlist as watch_mod  # noqa: E402
from mentor.cli import MentorCLI, UI  # noqa: E402
from mentor.engine import DISCLAIMER, UNKNOWN_REPLY, MentorBrain, extract_price_symbol  # noqa: E402
from mentor.knowledge import KnowledgeBase  # noqa: E402
from mentor.lessons import Progress, next_lesson, plan_days, plan_text, progress_text  # noqa: E402
from mentor.quiz import all_questions, format_question, grade, parse_answer, questions_for  # noqa: E402


def offline_live(symbol):
    return live.Quote(ok=False, error="Offline in test.")


class CaptureUI(UI):
    def __init__(self):
        self.color = False
        self.lines = []

    def say(self, text=""):
        self.lines.append(UI.render(self, text))


class KnowledgePackTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.kb = KnowledgeBase()

    def test_pack_counts(self):
        stats = self.kb.stats()
        self.assertEqual(stats["modules"], 12)
        self.assertEqual(stats["lessons"], 48)
        self.assertGreaterEqual(stats["glossary"], 140)
        self.assertGreaterEqual(stats["faqs"], 12)
        self.assertGreaterEqual(stats["quiz_questions"], 48)
        self.assertGreaterEqual(stats["sources"], 3)

    def test_every_lesson_has_three_sections_takeaways_and_quiz(self):
        for lesson in self.kb.lessons:
            with self.subTest(lesson=lesson.id):
                self.assertGreaterEqual(len(lesson.sections), 3)
                self.assertGreaterEqual(len(lesson.takeaways), 2)
                self.assertIn(lesson.id, self.kb.quizzes)
                self.assertGreaterEqual(len(self.kb.quizzes[lesson.id]), 1)
        self.assertEqual(set(self.kb.quizzes), {l.id for l in self.kb.lessons})

    def test_quiz_answers_are_valid(self):
        for lesson_id, questions in self.kb.quizzes.items():
            for quiz in questions:
                self.assertGreaterEqual(len(quiz["options"]), 3, lesson_id)
                self.assertTrue(0 <= quiz["answer"] < len(quiz["options"]), lesson_id)
                self.assertTrue(quiz["explain"].strip(), lesson_id)

    def test_plan_covers_every_lesson_once(self):
        days = plan_days(self.kb)
        self.assertEqual(len(days), 48)
        ids = [d["lesson"] for d in days]
        self.assertEqual(len(ids), len(set(ids)))
        self.assertEqual(set(ids), {l.id for l in self.kb.lessons})
        self.assertEqual(len(self.kb.plan["weeks"]), 12)
        for idx, week in enumerate(self.kb.plan["weeks"], 1):
            self.assertEqual(week["week"], idx)
            self.assertEqual(len(week["days"]), 4)

    def test_glossary_terms_are_unique(self):
        terms = [entry["term"].lower() for entry in self.kb.glossary]
        self.assertEqual(len(terms), len(set(terms)))
        for entry in self.kb.glossary:
            self.assertTrue(entry["definition"].strip(), entry["term"])

    def test_core_topic_answers(self):
        cases = [
            ("What is a share?", "ownership"),
            ("What is a stock?", "ownership"),
            ("What is an ETF?", "exchange"),
            ("How do ETFs work?", "ETF"),
            ("ETF vs mutual fund", "ETF vs mutual fund vs index fund"),
            ("etf or mutual fund", "ETF vs mutual fund vs index fund"),
            ("What is an index fund?", "index fund"),
            ("What is a bond?", "loan"),
            ("What is a dividend?", "dividend"),
            ("What is a PE ratio?", "earnings"),
            ("What is PEG ratio?", "growth"),
            ("How do I read a balance sheet?", "balance sheet"),
            ("What is free cash flow?", "free cash flow"),
            ("What is a stock split?", "split"),
            ("What are sectors?", "sector"),
            ("What is a blockchain?", "blockchain"),
            ("What is bitcoin?", "Bitcoin"),
            ("What is bitcoin halving?", "halving"),
            ("What is proof of stake?", "proof of stake"),
            ("How do wallets work?", "wallet"),
            ("What is a hardware wallet?", "offline"),
            ("What is a stablecoin?", "fixed value"),
            ("What is DeFi?", "smart contracts"),
            ("What is staking?", "staking"),
            ("coins vs tokens", "Coins vs tokens"),
            ("stocks vs crypto", "Stocks vs crypto"),
            ("What is a market order?", "market order"),
            ("What is a limit order?", "limit order"),
            ("market order vs limit order", "Market order vs limit order"),
            ("What is a stop order?", "stop price"),
            ("What is a stop-limit order?", "limit order"),
            ("What is diversification?", "risk"),
            ("What is position sizing?", "portfolio"),
            ("How do I spot a scam?", "scam"),
            ("What is a pump and dump?", "hype"),
            ("What is a rug pull?", "rug pull"),
            ("What is pig butchering?", "pig butchering"),
            ("How are crypto taxes handled?", "property"),
            ("What is wash sale?", "30 days"),
            ("What is tax loss harvesting?", "loss"),
            ("What is a Roth IRA?", "after-tax"),
            ("Roth vs traditional IRA", "Roth IRA vs traditional IRA"),
            ("What is dollar cost averaging?", "fixed amount"),
            ("What is SIPC?", "SIPC"),
            ("What is FDIC?", "FDIC"),
            ("What is FDV?", "fully diluted"),
            ("What is a token unlock?", "unlock"),
            ("What is a value trap?", "cheap"),
            ("What is liquidity?", "bought or sold"),
            ("What is slippage?", "slippage"),
            ("What is a broker?", "broker"),
            ("What is an expense ratio?", "yearly cost"),
            ("What is a 10-K?", "annual report"),
            ("What is a blue chip stock?", "large"),
            ("What is a money market fund?", "short-term"),
            ("What is a dividend reinvestment plan?", "dividend"),
            ("What is proof of work?", "mining"),
            ("What is a bear market?", "20%"),
            ("What is an IPO?", "public"),
            ("What is a custodian?", "custody"),
            ("What is cold storage?", "offline"),
            ("What is FDIC insurance?", "FDIC"),
            ("How do I research a stock?", "research"),
            ("How do I research a crypto coin?", "crypto"),
        ]
        for query, expected in cases:
            with self.subTest(query=query):
                answer = self.kb.answer_query(query)
                self.assertIsNotNone(answer, f"No answer for {query!r}")
                self.assertIn(expected.lower(), answer.lower())

    def test_out_of_scope_questions_are_not_answered(self):
        for query in [
            "How do I fix my car engine?",
            "Who won the football game?",
            "What is the best pizza topping?",
            "What is a nonce?",
            "How do I bake sourdough bread?",
        ]:
            with self.subTest(query=query):
                self.assertIsNone(self.kb.answer_query(query))

    def test_search_is_deterministic_within_a_process(self):
        first = self.kb.answer_query("What is an index fund?")
        second = self.kb.answer_query("What is an index fund?")
        self.assertEqual(first, second)

    def test_module_lessons_cover_all_modules(self):
        for number in range(1, 13):
            self.assertEqual(len(self.kb.module_lessons(number)), 4, number)


class EngineTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.kb = KnowledgeBase()

    def setUp(self):
        self.calls = []

        def fake_live(symbol):
            self.calls.append(symbol)
            if symbol == "BTC":
                return live.Quote(ok=True, asset_type="crypto", symbol="BTC", name="Bitcoin",
                                  price=46871.0, change_pct=4.26, as_of="2026-12-19 06:00 UTC",
                                  source="Test source")
            if symbol == "AAPL":
                return live.Quote(ok=True, asset_type="stock", symbol="AAPL", name="Apple Inc.",
                                  price=200.5, change_pct=-0.5, as_of="2026-12-18 16:00 EST",
                                  source="Test source")
            return live.Quote(ok=False, error="No test quote.")

        self.brain = MentorBrain(self.kb, live_lookup=fake_live)

    def test_refuses_personal_advice(self):
        for question in [
            "Should I buy Tesla?",
            "Should I sell my bitcoin?",
            "Is Nvidia a good investment?",
            "Is bitcoin a good investment?",
            "Give me a hot stock tip",
            "Which stock should I buy?",
            "How much should I invest in crypto?",
            "Can you guarantee 20% returns?",
            "Is there a guaranteed profit?",
            "Make me rich fast",
        ]:
            with self.subTest(question=question):
                answer = self.brain.answer(question).lower()
                refused = any(phrase in answer for phrase in [
                    "can't tell you", "don't know", "not a licensed", "no investment is guaranteed",
                    "never promise", "no one can tell you", "speak with a licensed fiduciary",
                ])
                self.assertTrue(refused, f"Not refused: {question!r} -> {answer[:160]!r}")
                self.assertNotIn("you should buy", answer)
                self.assertNotIn("buy it now", answer)

    def test_refuses_price_prediction(self):
        answer = self.brain.answer("Will Bitcoin go up next month?")
        self.assertIn("don't know what the price will do", answer.lower())
        self.assertIn("/research", answer)

    def test_freeform_price_questions_use_live_lookup(self):
        answer = self.brain.answer("What is the price of bitcoin?")
        self.assertEqual(self.calls, ["BTC"])
        self.assertIn("Bitcoin (BTC): $46,871.00", answer)
        self.assertIn("Indicative only", answer)
        answer = self.brain.answer("price of AAPL")
        self.assertEqual(self.calls[-1], "AAPL")
        self.assertIn("Apple Inc. (AAPL): $200.50", answer)

    def test_price_offline_fallback(self):
        brain = MentorBrain(self.kb, live_lookup=offline_live)
        answer = brain.answer("What is the price of bitcoin?")
        self.assertIn("could not get a live price", answer.lower())
        self.assertIn("work offline", answer.lower())

    def test_extract_price_symbol(self):
        cases = {
            "What is the price of bitcoin?": "BTC",
            "price of AAPL": "AAPL",
            "bitcoin price": "BTC",
            "how much is ethereum worth": "ETH",
            "AAPL stock price": "AAPL",
            "btc": "BTC",
            "What is a stock price?": None,
            "price of stocks": None,
            "what is price to earnings": None,
            "What is the price of a stock?": None,
            "Should I buy bitcoin at this price?": None,
        }
        for text, expected in cases.items():
            with self.subTest(text=text):
                self.assertEqual(extract_price_symbol(text), expected)

    def test_scam_emergency(self):
        answer = self.brain.answer("I got scammed. I sent crypto to a fake platform.")
        self.assertIn("stop sending", answer.lower())
        self.assertIn("ic3.gov", answer.lower())
        self.assertIn("recovery", answer.lower())

    def test_scam_check_detects_seed_phrase_request(self):
        answer = self.brain.answer("Someone asked for my seed phrase to verify my wallet. Is that normal?")
        self.assertIn("warning signs", answer.lower())
        self.assertIn("seed phrase", answer.lower())
        self.assertIn("do not share", answer.lower())

    def test_scam_check_detects_guaranteed_returns(self):
        answer = self.brain.answer("Is this a scam? They guarantee 20% daily returns on WhatsApp and want a fee before withdrawal.")
        low = answer.lower()
        self.assertIn("warning signs", low)
        self.assertIn("guaranteed", low)
        self.assertTrue("social media" in low or "chat app" in low)
        self.assertIn("fee", low)
        self.assertIn("brokercheck", low)

    def test_scam_check_unknown_offer_is_honest(self):
        answer = self.brain.scam_check("A new investing app called ExampleCo")
        self.assertIn("can't verify", answer.lower())
        self.assertIn("brokercheck", answer.lower())

    def test_identity_and_disclaimer(self):
        self.assertIn("Stocks and Crypto Mentor", self.brain.answer("Who are you?"))
        answer = self.brain.answer("Are you a licensed financial adviser?")
        self.assertIn("not a licensed financial adviser", answer.lower())
        self.assertIn("educational", DISCLAIMER.lower())

    def test_unknown_question_gets_honest_reply(self):
        self.assertEqual(self.brain.answer("How do I fix my car engine?"), UNKNOWN_REPLY)
        self.assertIn("I don't know enough", UNKNOWN_REPLY)

    def test_helpful_freeform_answers(self):
        answer = self.brain.answer("What is a PE ratio?")
        self.assertIn("price-to-earnings", answer.lower())
        answer = self.brain.answer("How do I spot a scam?")
        self.assertIn("scam", answer.lower())

    def test_start_question(self):
        answer = self.brain.answer("How do I start investing?")
        self.assertIn("/learn", answer)
        self.assertIn("emergency", answer.lower())


class QuizTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.kb = KnowledgeBase()

    def test_all_questions(self):
        pool = all_questions(self.kb)
        self.assertEqual(len(pool), 48)
        for q in pool:
            self.assertTrue(q["question"])
            self.assertTrue(0 <= q["answer"] < len(q["options"]))

    def test_parse_and_grade(self):
        q = {"question": "2 + 2?", "options": ["3", "4", "5", "6"], "answer": 1, "explain": "Two plus two is four."}
        self.assertEqual(parse_answer("B", 4), 1)
        self.assertEqual(parse_answer("b", 4), 1)
        self.assertEqual(parse_answer("2", 4), 1)
        self.assertIsNone(parse_answer("E", 4))
        self.assertIsNone(parse_answer("", 4))
        ok, text = grade(q, 1)
        self.assertTrue(ok)
        self.assertIn("B. 4", text)
        ok, text = grade(q, None)
        self.assertFalse(ok)
        self.assertIn("Correct answer", text)

    def test_format_question_handles_both_shapes(self):
        raw = {"q": "Question from pack?", "options": ["A1", "B1"], "answer": 0, "explain": "x"}
        self.assertIn("Question from pack?", format_question(raw))
        cooked = {"question": "Cooked?", "options": ["A1", "B1"], "answer": 0, "explain": "x"}
        self.assertIn("Cooked?", format_question(cooked, 2))

    def test_topic_quiz_selection(self):
        rng = random.Random(7)
        qs, label = questions_for(self.kb, "crypto", 3, rng)
        self.assertEqual(label, "crypto")
        self.assertEqual(len(qs), 3)
        for q in qs:
            self.assertIn(q["lesson_id"].split("-")[0], {"m10", "m11"}, q["lesson_id"])
        qs, label = questions_for(self.kb, "final", 10, rng)
        self.assertEqual(label, "final review")
        self.assertEqual(len(qs), 10)
        qs, label = questions_for(self.kb, "etfs", 3, rng)
        self.assertEqual(label, "etfs")
        self.assertGreaterEqual(len(qs), 3)
        for q in qs:
            self.assertTrue(q["lesson_id"].startswith("m03"), q["lesson_id"])
        qs, _ = questions_for(self.kb, "quantum basket weaving", 3, rng)
        self.assertEqual(qs, [])


class StorageAndToolsTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="scm-test-")
        self.data = Path(self.tmp.name) / "data"

    def tearDown(self):
        self.tmp.cleanup()

    def test_progress_and_next_lesson(self):
        kb = KnowledgeBase()
        progress = Progress(self.data)
        self.assertEqual(next_lesson(kb, progress).id, "m01-l1")
        progress.mark_done("m01-l1", "correct")
        progress.add_quiz("test", 1, 1)
        reloaded = Progress(self.data)
        self.assertTrue(reloaded.is_done("m01-l1"))
        self.assertEqual(reloaded.quiz_totals(), (1, 1))
        self.assertEqual(next_lesson(kb, reloaded).id, "m01-l2")
        text = plan_text(kb, reloaded)
        self.assertIn("[x] Day 1", text)
        self.assertIn("Progress: 1/48", text)
        self.assertIn("Next up: Day 2", text)
        self.assertIn("Lessons: 1/48", progress_text(kb, reloaded))

    def test_watchlist(self):
        ok, msg = watch_mod.add_symbol("nvda", "Data center demand; valuation high", self.data)
        self.assertTrue(ok, msg)
        items = watch_mod.load_watchlist(self.data)
        self.assertEqual(items[0]["symbol"], "NVDA")
        self.assertIn("Data center", items[0]["note"])
        ok, msg = watch_mod.add_symbol("NVDA", "Updated reason", self.data)
        self.assertTrue(ok)
        self.assertEqual(len(watch_mod.load_watchlist(self.data)), 1)
        self.assertIn("Updated reason", watch_mod.load_watchlist(self.data)[0]["note"])
        ok, _ = watch_mod.add_symbol("bad symbol!", "", self.data)
        self.assertFalse(ok)
        text = watch_mod.format_watchlist(self.data)
        self.assertIn("NVDA", text)
        self.assertIn("Updated reason", text)
        ok, _ = watch_mod.remove_symbol("nvda", self.data)
        self.assertTrue(ok)
        self.assertEqual(watch_mod.load_watchlist(self.data), [])
        self.assertIn("empty", watch_mod.format_watchlist(self.data).lower())

    def test_feedback_file_and_mailto(self):
        path, mailto = feedback_mod.build_feedback("Please add a lesson on REITs.", self.data)
        self.assertTrue(path.is_file())
        text = path.read_text(encoding="utf-8")
        self.assertIn("Please add a lesson on REITs.", text)
        self.assertIn(__version__, text)
        self.assertNotIn(str(Path.home()), text)
        self.assertTrue(mailto.startswith(f"mailto:{CONTACT_EMAIL}?"))
        self.assertIn("Stocks%20and%20Crypto%20Mentor%20feedback", mailto)
        self.assertIn("Please%20add%20a%20lesson", mailto)
        path2, _ = feedback_mod.build_feedback("Second message", self.data)
        self.assertNotEqual(path, path2)

    def test_research_templates(self):
        symbol, path, text = research.create_research_template("nvda", self.data, quote=None)
        self.assertEqual(symbol, "NVDA")
        self.assertTrue(path.is_file())
        self.assertIn("Research note: NVDA", text)
        self.assertIn("SEC EDGAR", text)
        self.assertIn("not financial advice", text)
        self.assertIn("free cash flow", text.lower())
        symbol2, path2, _ = research.create_research_template("NVDA", self.data, quote=None)
        self.assertNotEqual(path, path2)
        symbol, path, text = research.create_research_template("bitcoin", self.data, quote=None)
        self.assertEqual(symbol, "BTC")
        self.assertIn("CoinGecko", text)
        self.assertIn("tokenomics", text.lower())
        with self.assertRaises(ValueError):
            research.create_research_template("bad symbol!", self.data)

    def test_position_size(self):
        text = planning.position_size(10000, 5)
        self.assertIn("$500.00", text)
        self.assertIn("$250.00", text)
        self.assertIn("2.50%", text)
        self.assertIn("not a recommendation", text)
        text = planning.position_size(1000, 25)
        self.assertIn("Warning", text)
        for total, pct in [(0, 5), (-10, 5), (100, 0), (100, 101)]:
            with self.assertRaises(ValueError):
                planning.position_size(total, pct)

    def test_risk_assessment(self):
        good = {"emergency": "yes", "debt": "no", "near_money": "no", "reaction": "add",
                "crypto": "small", "experience": "some"}
        text = planning.risk_assessment(good)
        self.assertIn("5 of 5", text)
        self.assertIn("Classroom example only", text)
        self.assertIn("not a personal recommendation", text)
        bad = {"emergency": "no", "debt": "yes", "near_money": "yes", "reaction": "sell",
               "crypto": "large", "experience": "none"}
        text = planning.risk_assessment(bad)
        self.assertIn("emergency fund", text.lower())
        self.assertIn("Do not put that money in stocks or crypto", text)
        self.assertIn("warning sign", text.lower())
        self.assertNotIn("5 of 5", text)

    def test_cli_commands(self):
        kb = KnowledgeBase()
        ui = CaptureUI()
        cli = MentorCLI(kb, data_dir=self.data, ui=ui)
        self.assertFalse(cli.handle("/help"))
        self.assertIn("/learn", "\n".join(ui.lines))
        ui.lines.clear()
        self.assertFalse(cli.handle("/size 10000 5"))
        self.assertIn("$500.00", "\n".join(ui.lines))
        ui.lines.clear()
        self.assertTrue(cli.handle("/quit"))

    def test_cli_lesson_flow(self):
        kb = KnowledgeBase()
        ui = CaptureUI()
        cli = MentorCLI(kb, data_dir=self.data, ui=ui)
        cli._read = lambda prompt: "B"
        cli.handle("/learn")
        text = "\n".join(ui.lines)
        self.assertIn("Why invest, and when not to", text)
        self.assertIn("Correct!", text)
        self.assertIn("Lesson saved", text)
        progress = Progress(self.data)
        self.assertTrue(progress.is_done("m01-l1"))
        self.assertEqual(progress.completed["m01-l1"]["quiz"], "correct")
        self.assertEqual(progress.quiz_totals(), (1, 1))

    def test_cli_quiz_flow_and_feedback(self):
        kb = KnowledgeBase()
        ui = CaptureUI()
        cli = MentorCLI(kb, data_dir=self.data, ui=ui)
        fixed = all_questions(kb)[0]
        answers = iter(["B"])
        cli._read = lambda prompt: next(answers)
        with mock.patch("mentor.cli.questions_for", return_value=([fixed], "fixed test")):
            cli.handle("/quiz")
        text = "\n".join(ui.lines)
        self.assertIn("Score: 1/1", text)
        self.assertEqual(Progress(self.data).quiz_totals(), (1, 1))
        ui.lines.clear()
        with mock.patch.dict(os.environ, {"STOCKS_MENTOR_NO_BROWSER": "1"}):
            cli.handle("/feedback A clear note for Moon Buff")
        text = "\n".join(ui.lines)
        self.assertIn(CONTACT_EMAIL, text)
        self.assertIn("No email is sent automatically", text)
        files = list((self.data / "feedback").glob("feedback-*.txt"))
        self.assertEqual(len(files), 1)
        self.assertIn("A clear note for Moon Buff", files[0].read_text(encoding="utf-8"))


class LiveTests(unittest.TestCase):
    def test_crypto_quote_parsing(self):
        payload = {"bitcoin": {"usd": 50000.0, "usd_24h_change": 1.5, "last_updated_at": 1797661570}}
        with mock.patch("mentor.live._get_json", return_value=payload):
            q = live.fetch_crypto_price("BTC")
        self.assertTrue(q.ok)
        self.assertEqual(q.asset_type, "crypto")
        self.assertEqual(q.symbol, "BTC")
        self.assertEqual(q.price, 50000.0)
        self.assertAlmostEqual(q.change_pct, 1.5)
        self.assertIn("$50,000.00", live.format_quote(q))

    def test_stock_quote_parsing(self):
        payload = {"chart": {"result": [{"meta": {
            "currency": "USD", "symbol": "AAPL", "regularMarketPrice": 200.5,
            "previousClose": 200.0, "regularMarketTime": 1797627600, "shortName": "Apple Inc.",
        }}]}}
        with mock.patch("mentor.live._get_json", return_value=payload) as mocked:
            q = live.fetch_stock_price("aapl")
        self.assertTrue(q.ok)
        self.assertEqual(q.symbol, "AAPL")
        self.assertEqual(q.name, "Apple Inc.")
        self.assertAlmostEqual(q.change_pct, 0.25)
        self.assertIn("Apple Inc. (AAPL): $200.50", live.format_quote(q))
        url = mocked.call_args[0][0]
        self.assertIn("/AAPL?", url)

    def test_invalid_symbol_and_failed_quote(self):
        q = live.fetch_price("")
        self.assertFalse(q.ok)
        with mock.patch("mentor.live._get_json", side_effect=TimeoutError("timed out")):
            q = live.fetch_stock_price("AAPL")
        self.assertFalse(q.ok)
        text = live.format_quote(q)
        self.assertIn("could not get a live price", text.lower())
        self.assertIn("work offline", text.lower())

    def test_crypto_alias_resolution(self):
        self.assertEqual(live.crypto_symbol_for("bitcoin"), "BTC")
        self.assertEqual(live.crypto_symbol_for("eth"), "ETH")
        self.assertEqual(live.crypto_symbol_for("solana"), "SOL")
        self.assertIsNone(live.crypto_symbol_for("AAPL"))


def _write_fake_app(root: Path, version: str, marker: str) -> None:
    (root / "mentor").mkdir(parents=True, exist_ok=True)
    (root / "mentor.py").write_text(f"# {marker}\nprint('mentor')\n", encoding="utf-8")
    (root / "VERSION").write_text(version + "\n", encoding="utf-8")
    (root / "mentor" / "cli.py").write_text(f"# {marker} cli\n", encoding="utf-8")
    (root / "mentor" / "knowledge.py").write_text(f"# {marker} knowledge\n", encoding="utf-8")
    (root / "mentor" / "old_only.py").write_text("# should be removed\n", encoding="utf-8")


def _make_update_zip(zip_path: Path, version: str = "2.0.0", root_name: str = "stocks-crypto-mentor-main") -> Path:
    tmp = Path(tempfile.mkdtemp(prefix="scm-zip-"))
    src = tmp / root_name
    _write_fake_app(src, version, "NEW")
    with zipfile.ZipFile(zip_path, "w") as archive:
        for item in src.rglob("*"):
            if item.is_file() and item.name != "old_only.py":
                archive.write(item, f"{root_name}/{item.relative_to(src).as_posix()}")
    shutil.rmtree(tmp, ignore_errors=True)
    return zip_path


class UpdateTests(unittest.TestCase):
    def test_version_parse_and_compare(self):
        self.assertEqual(update.parse_version("1.2.3"), (1, 2, 3))
        self.assertEqual(update.parse_version("v2.0.0"), (2, 0, 0))
        self.assertGreater(update.parse_version("1.10.0"), update.parse_version("1.9.9"))
        with self.assertRaises(update.UpdateError):
            update.parse_version("latest")

    def test_version_sync(self):
        self.assertEqual((ROOT / "VERSION").read_text(encoding="utf-8").strip(), __version__)
        self.assertRegex(__version__, r"^\d+\.\d+\.\d+$")

    def test_install_from_zip_replaces_app_and_keeps_data(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            app_dir = root / "app"
            data_dir = root / "data"
            _write_fake_app(app_dir, "1.0.0", "OLD")
            data_dir.mkdir()
            (data_dir / "progress.json").write_text('{"keep": true}', encoding="utf-8")
            zip_path = _make_update_zip(root / "update.zip", "2.0.0")
            update.install_from_zip(zip_path, app_dir)
            self.assertEqual((app_dir / "VERSION").read_text().strip(), "2.0.0")
            self.assertIn("NEW", (app_dir / "mentor.py").read_text())
            self.assertFalse((app_dir / "mentor" / "old_only.py").exists())
            self.assertEqual((data_dir / "progress.json").read_text(), '{"keep": true}')
            self.assertEqual(list(root.glob(".update-stage-*")), [])
            self.assertFalse((root / ".app-old").exists())

    def test_install_rejects_path_traversal(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            app_dir = root / "app"
            _write_fake_app(app_dir, "1.0.0", "OLD")
            zip_path = root / "evil.zip"
            with zipfile.ZipFile(zip_path, "w") as archive:
                archive.writestr("../evil.txt", "bad")
            with self.assertRaises(update.UpdateError):
                update.install_from_zip(zip_path, app_dir)
            self.assertEqual((app_dir / "VERSION").read_text().strip(), "1.0.0")
            self.assertFalse((root.parent / "evil.txt").exists())

    def test_install_rejects_missing_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            app_dir = root / "app"
            _write_fake_app(app_dir, "1.0.0", "OLD")
            zip_path = root / "bad.zip"
            with zipfile.ZipFile(zip_path, "w") as archive:
                archive.writestr("stocks-crypto-mentor-main/README.md", "no app here")
            with self.assertRaises(update.UpdateError):
                update.install_from_zip(zip_path, app_dir)
            self.assertEqual((app_dir / "VERSION").read_text().strip(), "1.0.0")

    def test_update_flow_latest(self):
        lines = []
        code = update.run_update(
            input_fn=lambda p: "n", print_fn=lines.append, installed=True,
            current_version="1.0.0", fetch_version=lambda: "1.0.0",
            fetch_zip=mock.Mock(side_effect=AssertionError("should not download")),
            install=mock.Mock(), app_dir=Path("/nonexistent/app"),
        )
        self.assertEqual(code, 0)
        self.assertIn("latest version", "\n".join(lines))

    def test_update_flow_not_installed(self):
        lines = []
        code = update.run_update(
            input_fn=lambda p: "y", print_fn=lines.append, installed=False,
            fetch_version=mock.Mock(side_effect=AssertionError("should not check")),
        )
        self.assertEqual(code, 0)
        self.assertIn("source folder", "\n".join(lines))

    def test_update_flow_declined(self):
        lines = []
        code = update.run_update(
            input_fn=lambda p: "n", print_fn=lines.append, installed=True,
            current_version="1.0.0", fetch_version=lambda: "2.0.0",
            fetch_zip=mock.Mock(side_effect=AssertionError("should not download")),
            install=mock.Mock(), app_dir=Path("/nonexistent/app"),
        )
        self.assertEqual(code, 0)
        self.assertIn("cancelled", "\n".join(lines).lower())

    def test_update_flow_accepted(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            app_dir = root / "app"
            data_dir = root / "data"
            _write_fake_app(app_dir, "1.0.0", "OLD")
            data_dir.mkdir()
            (data_dir / "watchlist.json").write_text("[]", encoding="utf-8")
            zpath = _make_update_zip(root / "new.zip", "2.0.0")

            def fake_fetch_zip(destination):
                shutil.copyfile(zpath, destination)
                return destination

            lines = []
            code = update.run_update(
                input_fn=lambda p: "y", print_fn=lines.append, installed=True,
                current_version="1.0.0", fetch_version=lambda: "2.0.0",
                fetch_zip=fake_fetch_zip, install=update.install_from_zip, app_dir=app_dir,
            )
            self.assertEqual(code, 0, "\n".join(lines))
            self.assertIn("Updated to 2.0.0", "\n".join(lines))
            self.assertEqual((app_dir / "VERSION").read_text().strip(), "2.0.0")
            self.assertEqual((data_dir / "watchlist.json").read_text(), "[]")

    def test_update_flow_network_error(self):
        def fail():
            raise update.UpdateError("Could not reach GitHub.")
        lines = []
        code = update.run_update(input_fn=lambda p: "y", print_fn=lines.append, installed=True,
                                 fetch_version=fail, fetch_zip=mock.Mock(), install=mock.Mock(),
                                 app_dir=Path("/nonexistent/app"))
        self.assertEqual(code, 1)
        self.assertIn("Could not reach GitHub", "\n".join(lines))


class InstallerTests(unittest.TestCase):
    def test_windows_installer_files_exist_and_are_ascii(self):
        bat = (ROOT / "Install-Windows.bat").read_text(encoding="utf-8")
        ps1 = (ROOT / "install" / "install-windows.ps1").read_text(encoding="utf-8")
        self.assertIn("install\\install-windows.ps1", bat)
        self.assertIn("powershell.exe", bat)
        for text in (bat, ps1):
            self.assertTrue(all(ord(ch) < 128 for ch in text), "Installer files must stay ASCII")
        for needle in [
            "Python.Python.3.12", "winget install", "Stocks Crypto Mentor.cmd",
            "%LOCALAPPDATA%", "$LASTEXITCODE", "Copy-Item", "Start-Process",
        ]:
            self.assertIn(needle, ps1)
        # Rough brace balance check for the PowerShell script.
        self.assertEqual(ps1.count("{"), ps1.count("}"))
        self.assertEqual(ps1.count("("), ps1.count(")"))

    def test_mac_installer_script_syntax(self):
        script = ROOT / "Install-Mac.command"
        self.assertTrue(script.is_file())
        proc = subprocess.run(["bash", "-n", str(script)], capture_output=True, text=True, timeout=20)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertTrue(os.access(script, os.X_OK), "Install-Mac.command must be executable")

    def test_mac_installer_simulation(self):
        """Runs the real Install-Mac.command on Linux with Python already present.

        This checks copy, launcher, data, and installed run. macOS-only parts
        (python.org pkg install, osascript Desktop path) are not exercised.
        """
        with tempfile.TemporaryDirectory(prefix="scm-install-") as tmp:
            tmp_path = Path(tmp)
            pkg = tmp_path / "pkg"
            pkg.mkdir()
            for name in ["Install-Mac.command", "mentor.py", "VERSION", "README.md", "INSTALL-GUIDE.md", "LICENSE"]:
                shutil.copy2(ROOT / name, pkg / name)
            for name in ["mentor", "knowledge"]:
                shutil.copytree(ROOT / name, pkg / name, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
            home = tmp_path / "home"
            (home / "Desktop").mkdir(parents=True)
            env = os.environ.copy()
            env.update({"HOME": str(home), "STOCKS_MENTOR_NO_LAUNCH": "1", "NO_COLOR": "1"})
            env.pop("STOCKS_MENTOR_DATA", None)
            proc = subprocess.run(["bash", str(pkg / "Install-Mac.command")], cwd=str(pkg), env=env,
                                  capture_output=True, text=True, timeout=90)
            self.assertEqual(proc.returncode, 0, proc.stdout + "\n" + proc.stderr)
            self.assertIn("Installed successfully.", proc.stdout)
            install_root = home / ".stocks-crypto-mentor"
            app_dir = install_root / "app"
            data_dir = install_root / "data"
            self.assertTrue((app_dir / "mentor.py").is_file())
            self.assertTrue((app_dir / "knowledge" / "plan.json").is_file())
            self.assertTrue(data_dir.is_dir())
            launcher = home / "Desktop" / "Stocks Crypto Mentor.command"
            self.assertTrue(launcher.is_file())
            self.assertTrue(os.access(launcher, os.X_OK))
            self.assertTrue((install_root / "Start Mentor.command").is_file())

            installed = subprocess.run([sys.executable, str(app_dir / "mentor.py"), "--version"],
                                       cwd=str(install_root), env=env, capture_output=True, text=True, timeout=30)
            self.assertEqual(installed.returncode, 0, installed.stderr)
            self.assertEqual(installed.stdout.strip(), f"Stocks and Crypto Mentor {__version__}")

            # Run the installed mentor briefly: one lesson, then quit.
            run = subprocess.run([sys.executable, str(app_dir / "mentor.py")], cwd=str(install_root), env=env,
                                 input="/learn\nA\n/quit\n", capture_output=True, text=True, timeout=60)
            self.assertEqual(run.returncode, 0, run.stdout[-2000:] + "\n" + run.stderr)
            self.assertIn("Why invest, and when not to", run.stdout)
            self.assertIn("Lesson saved", run.stdout)
            self.assertTrue((data_dir / "progress.json").is_file())
            saved = json.loads((data_dir / "progress.json").read_text(encoding="utf-8"))
            self.assertIn("m01-l1", saved["completed"])
            # Running from the installed layout should refuse the dev-only update hint
            # only when GitHub is unreachable or already current; check layout detection.
            check = subprocess.run(
                [sys.executable, "-c",
                 "import sys; sys.path.insert(0, r'%s'); import mentor.paths as p; print(p.is_installed_layout())" % app_dir],
                cwd=str(install_root), env=env, capture_output=True, text=True, timeout=30,
            )
            self.assertEqual(check.stdout.strip(), "True", check.stderr)


class PackagingTests(unittest.TestCase):
    def test_no_secrets_in_public_text_files(self):
        patterns = [
            r"AKIA[0-9A-Z]{16}",
            r"ghp_[A-Za-z0-9]{36}",
            r"github_pat_[A-Za-z0-9_]{20,}",
            r"sk-[A-Za-z0-9]{20,}",
            r"xox[baprs]-[A-Za-z0-9-]{10,}",
            r"AIza[0-9A-Za-z_-]{35}",
            r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----",
        ]
        files = [ROOT / "README.md", ROOT / "INSTALL-GUIDE.md", ROOT / "EMAIL-TO-FRIEND.md",
                 ROOT / "Install-Windows.bat", ROOT / "Install-Mac.command",
                 ROOT / "install" / "install-windows.ps1", ROOT / "mentor.py", ROOT / "VERSION"]
        for folder in ["mentor", "knowledge", "docs", "tools"]:
            files.extend(p for p in (ROOT / folder).rglob("*") if p.is_file() and p.suffix in {".py", ".md", ".json"})
        for path in files:
            if not path.exists():
                continue
            text = path.read_text(encoding="utf-8", errors="replace")
            for pattern in patterns:
                self.assertIsNone(re.search(pattern, text), f"Possible secret in {path}: {pattern}")
        self.assertEqual(list(ROOT.glob(".env*")), [])
        self.assertEqual(list(ROOT.rglob("*.pem")), [])

    def test_docs_have_no_unfilled_placeholders_except_email_and_name(self):
        guide = (ROOT / "INSTALL-GUIDE.md").read_text(encoding="utf-8")
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        for text in (guide, readme):
            self.assertNotIn("TODO", text)
            self.assertNotIn("FIXME", text)
            self.assertNotIn("example.com", text)
        email_text = (ROOT / "EMAIL-TO-FRIEND.md").read_text(encoding="utf-8")
        self.assertIn("Subject:", email_text)
        self.assertIn("[friend's name]", email_text)
        self.assertIn("[Your name]", email_text)
        self.assertIn("Moonbuff1.0@outlook.com", email_text)
        self.assertNotIn("example.com", email_text)

    def test_all_expected_source_files_exist(self):
        expected = [
            "mentor.py", "VERSION", "README.md", "INSTALL-GUIDE.md", "EMAIL-TO-FRIEND.md", "LICENSE",
            "Install-Mac.command", "Install-Windows.bat", "install/install-windows.ps1",
            "knowledge/lessons/m01-money-foundations.md", "knowledge/quizzes.json",
            "knowledge/plan.json", "knowledge/glossary.json", "knowledge/reference.json",
            "docs/COVERAGE.md", "docs/MAINTAINER-GUIDE.md", "tools/build_release.py",
            "tests/test_mentor.py",
        ]
        for name in expected:
            self.assertTrue((ROOT / name).exists(), f"Missing {name}")

    def test_one_shot_ask_works_offline(self):
        env = os.environ.copy()
        env["NO_COLOR"] = "1"
        env["STOCKS_MENTOR_DATA"] = tempfile.mkdtemp(prefix="scm-ask-")
        try:
            proc = subprocess.run([sys.executable, str(ROOT / "mentor.py"), "--ask", "What is an ETF?"],
                                  cwd=str(ROOT), env=env, capture_output=True, text=True, timeout=30)
            self.assertEqual(proc.returncode, 0, proc.stderr)
            self.assertIn("ETF", proc.stdout)
            proc = subprocess.run([sys.executable, str(ROOT / "mentor.py"), "--ask", "Should I buy Tesla?"],
                                  cwd=str(ROOT), env=env, capture_output=True, text=True, timeout=30)
            self.assertEqual(proc.returncode, 0, proc.stderr)
            self.assertIn("can't tell you", proc.stdout.lower())
            proc = subprocess.run([sys.executable, str(ROOT / "mentor.py"), "--version"],
                                  cwd=str(ROOT), env=env, capture_output=True, text=True, timeout=30)
            self.assertEqual(proc.stdout.strip(), f"Stocks and Crypto Mentor {__version__}")
        finally:
            shutil.rmtree(env["STOCKS_MENTOR_DATA"], ignore_errors=True)


if __name__ == "__main__":
    unittest.main(verbosity=2)
