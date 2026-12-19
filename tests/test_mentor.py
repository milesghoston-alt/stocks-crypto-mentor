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
from types import SimpleNamespace
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from mentor import CONTACT_EMAIL, __version__, live, update  # noqa: E402
from mentor import alerts as alerts_mod  # noqa: E402
from mentor import alpaca  # noqa: E402
from mentor import cli as cli_mod  # noqa: E402
from mentor import feedback as feedback_mod  # noqa: E402
from mentor import planning, research, training  # noqa: E402
from mentor import trading  # noqa: E402
from mentor import watchlist as watch_mod  # noqa: E402
from mentor.cli import MentorCLI, UI  # noqa: E402
from mentor.engine import DISCLAIMER, UNKNOWN_REPLY, MentorBrain, extract_price_symbol  # noqa: E402
from mentor.knowledge import KnowledgeBase  # noqa: E402
from mentor.lessons import Progress, next_lesson, plan_days, plan_text, progress_text  # noqa: E402
from mentor.quiz import all_questions, format_question, grade, parse_answer, questions_for  # noqa: E402
from mentor.storage import save_json  # noqa: E402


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
            for name in ["Install-Mac.command", "mentor.py", "VERSION", "README.md", "INSTALL-GUIDE.md", "TRAINING-REPORT.md", "LICENSE"]:
                shutil.copy2(ROOT / name, pkg / name)
            for name in ["mentor", "knowledge", "training_data"]:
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
        for text in (guide, readme):
            self.assertIn("1.1.0", text)
            self.assertIn("/trade", text)
            self.assertIn("/alerts", text)
            self.assertIn("practice", text.lower())
        email_text = (ROOT / "EMAIL-TO-FRIEND.md").read_text(encoding="utf-8")
        self.assertIn("Subject:", email_text)
        self.assertIn("To: [friend's email address]", email_text)
        self.assertIn("Hi [friend's name],", email_text)
        self.assertIn("[Your name]", email_text)
        self.assertIn("Moonbuff1.0@outlook.com", email_text)
        self.assertNotIn("example.com", email_text)
        self.assertIn("practice", email_text.lower())
        self.assertIn("/alerts setup", email_text)
        self.assertIn("Alpaca", email_text)

    def test_all_expected_source_files_exist(self):
        expected = [
            "mentor.py", "VERSION", "README.md", "INSTALL-GUIDE.md", "EMAIL-TO-FRIEND.md", "LICENSE",
            "Install-Mac.command", "Install-Windows.bat", "install/install-windows.ps1",
            "knowledge/lessons/m01-money-foundations.md", "knowledge/quizzes.json",
            "knowledge/plan.json", "knowledge/glossary.json", "knowledge/reference.json",
            "mentor/trading.py", "mentor/alpaca.py", "mentor/alerts.py", "mentor/private.py",
            "mentor/strategy.py", "mentor/training.py", "training_data/market_history.json",
            "TRAINING-REPORT.md", "training_results.json", "tools/build_release.py",
            "tools/run_training.py", "tools/fetch_training_data.py", "tests/test_mentor.py",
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


def _quote(symbol, price, asset_type="stock"):
    return live.Quote(ok=True, asset_type=asset_type, symbol=symbol.upper(), name=symbol.upper() + " Test",
                      price=float(price), change_pct=0.0, as_of="test", source="Test source")


def _price_fn(prices):
    def lookup(symbol):
        key = str(symbol).upper()
        if key in prices:
            return _quote(key, prices[key], "crypto" if key in {"BTC", "ETH", "SOL", "BTC-USD"} else "stock")
        return live.Quote(ok=False, error="No test quote.")
    return lookup


class FakeBrokerClient:
    def __init__(self, account=None, positions=None):
        self._account = account or {"equity": "100000", "last_equity": "100000", "buying_power": "90000", "status": "ACTIVE"}
        self._positions = list(positions or [])
        self.orders = []

    def account(self):
        return dict(self._account)

    def positions(self):
        return [dict(row) for row in self._positions]

    def submit_order(self, payload):
        self.orders.append(dict(payload))
        return {"id": "test-order-1", "status": "accepted"}


class FakeSMTP:
    instances = []
    fail = False

    def __init__(self, host, port, timeout=None):
        self.host = host
        self.port = port
        self.timeout = timeout
        self.ehlo_count = 0
        self.tls = False
        self.login_args = None
        self.sent = []
        self.quit_called = False
        if FakeSMTP.fail:
            raise OSError("Test SMTP failure")
        FakeSMTP.instances.append(self)

    def ehlo(self):
        self.ehlo_count += 1

    def starttls(self):
        self.tls = True

    def login(self, user, password):
        self.login_args = (user, password)

    def send_message(self, message):
        self.sent.append(message)

    def quit(self):
        self.quit_called = True


class TradingTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="scm-trade-")
        self.data = Path(self.tmp.name) / "data"

    def tearDown(self):
        self.tmp.cleanup()

    def test_default_rules_and_validation(self):
        rules = trading.load_rules(self.data)
        self.assertEqual(rules["max_position_pct"], 10.0)
        self.assertEqual(rules["stop_loss_pct"], 8.0)
        self.assertEqual(rules["daily_loss_limit_pct"], 3.0)
        self.assertEqual(rules["max_invested_pct"], 90.0)
        old, new = trading.set_rules(self.data, {"max_position": 20, "stop_loss": "6", "daily_loss": 2.5})
        self.assertEqual(old["max_position_pct"], 10.0)
        self.assertEqual(new["max_position_pct"], 20.0)
        self.assertEqual(new["stop_loss_pct"], 6.0)
        self.assertEqual(trading.load_rules(self.data)["daily_loss_limit_pct"], 2.5)
        with self.assertRaises(trading.TradingError):
            trading.set_rules(self.data, {"max_position": 26})  # hard cap: no all-in
        with self.assertRaises(trading.TradingError):
            trading.set_rules(self.data, {"max_position": 25, "max_invested": 20})
        with self.assertRaises(trading.TradingError):
            trading.set_rules(self.data, {"does_not_exist": 1})
        with self.assertRaises(trading.TradingError):
            trading.set_rules(self.data, {"stop_loss": "abc"})
        text = trading.format_rules(new)
        self.assertIn("25%", text)
        self.assertIn("stop-loss", text.lower())

    def test_paper_buy_sell_limits_reasons_and_journal(self):
        account = trading.PaperAccount(self.data, price_fn=lambda s: 100.0)
        reason = "Research rule: price above 50-day average and thesis holds"
        with self.assertRaises(trading.TradingError):
            account.buy("AAPL", 20000, reason, price=100.0)  # 20% > 10% cap
        with self.assertRaises(trading.TradingError):
            account.buy("AAPL", 1000, "too short", price=100.0)
        trade = account.buy("AAPL", 10000, reason, price=100.0, today="2026-12-19")
        self.assertEqual(trade["qty"], 100.0)
        self.assertAlmostEqual(trade["stop_loss"], 92.0)
        data = account.load()
        self.assertAlmostEqual(data["cash"], 90000.0)
        self.assertEqual(data["positions"]["AAPL"]["thesis"], reason)
        self.assertEqual(data["trades"][0]["reason"], reason)
        with self.assertRaises(trading.TradingError):
            account.buy("AAPL", 100, reason, price=100.0)  # would exceed 10%
        # Invested limit test with a fresh date and a 15% max invested rule.
        trading.set_rules(self.data, {"max_invested_pct": 15.0})
        fresh = trading.PaperAccount(self.data, price_fn=lambda s: 100.0)
        fresh.buy("MSFT", 5000, "Second position with a clear written reason", price=100.0, today="2026-12-20")
        with self.assertRaises(trading.TradingError):
            fresh.buy("KO", 1000, "Third position with a clear written reason", price=100.0, today="2026-12-20")
        with self.assertRaises(trading.TradingError):
            fresh.sell("MSFT", "all", "short", price=100.0)
        with self.assertRaises(trading.TradingError):
            fresh.sell("MSFT", 999, "Selling too many shares with a valid reason", price=100.0)
        sold = fresh.sell("MSFT", "all", "Trend broke and my research thesis changed", price=110.0, today="2026-12-20")
        self.assertAlmostEqual(sold["realized_pnl"], 500.0)
        self.assertNotIn("MSFT", fresh.load()["positions"])
        journal = self.data / "trading" / "journal.jsonl"
        self.assertTrue(journal.is_file())
        self.assertIn(reason, journal.read_text(encoding="utf-8"))
        self.assertIn("Trend broke", journal.read_text(encoding="utf-8"))
        self.assertIn("Research rule", trading.format_history(fresh.load()["trades"]))

    def test_daily_loss_limit_blocks_buys_but_allows_risk_reducing_sell(self):
        account = trading.PaperAccount(self.data, price_fn=lambda s: 100.0)
        account.buy("AAPL", 10000, "Research rule: index fund trend and plan intact", price=100.0, today="2026-12-19")
        data = account.load()
        account.start_day(data, "2026-12-20", {"AAPL": 100.0})
        account.save(data)
        data = account.load()
        data["last_prices"]["AAPL"] = 60.0
        account.save(data)
        self.assertTrue(account.daily_loss_reached(account.load()))
        with self.assertRaises(trading.TradingError) as ctx:
            account.buy("MSFT", 1000, "Research rule: another good idea to buy", price=60.0, today="2026-12-20")
        self.assertIn("Daily loss limit", str(ctx.exception))
        sold = account.sell("AAPL", "all", "Stop-loss triggered at 60 dollars", price=60.0, today="2026-12-20")
        self.assertAlmostEqual(sold["realized_pnl"], -4000.0)
        dashboard = trading.format_dashboard(account.load(), account.rules())
        self.assertIn("Practice (paper) account", dashboard)
        self.assertIn("Daily loss limit", dashboard)

    def test_reset_archives_account_and_keeps_rules(self):
        trading.set_rules(self.data, {"max_position_pct": 15.0})
        account = trading.PaperAccount(self.data, price_fn=lambda s: 100.0)
        account.buy("AAPL", 1000, "Research rule: a valid reason to buy", price=100.0)
        account.reset()
        data = account.load()
        self.assertEqual(data["cash"], 100000.0)
        self.assertEqual(data["positions"], {})
        self.assertEqual(trading.load_rules(self.data)["max_position_pct"], 15.0)
        self.assertEqual(len(list((self.data / "trading").glob("paper-backup-*.json"))), 1)


class BrokerTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="scm-broker-")
        self.data = Path(self.tmp.name) / "data"
        self.reason = "Research rule: trend and quality checks passed"

    def tearDown(self):
        self.tmp.cleanup()

    def test_keys_are_local_private_and_masked(self):
        info = alpaca.save_keys(self.data, "paper", "PKTEST123456", "paper-secret-value")
        self.assertEqual(info["key_id_masked"], "PKTE...56")
        path = self.data / "private" / "alpaca.json"
        self.assertTrue(path.is_file())
        if os.name != "nt":
            self.assertEqual(path.stat().st_mode & 0o777, 0o600)
        summary = alpaca.keys_summary(self.data)
        self.assertIn("PKTE...56", summary)
        self.assertNotIn("PKTEST123456", summary)
        self.assertNotIn("paper-secret-value", summary)
        self.assertIn("Real-money mode: OFF", summary)
        with self.assertRaises(alpaca.AlpacaError):
            alpaca.save_keys(self.data, "paper", "bad key!", "x")
        with self.assertRaises(alpaca.AlpacaError):
            alpaca.save_keys(self.data, "live", "okkey", "bad secret!")

    def test_paper_broker_order_and_transport_headers(self):
        alpaca.save_keys(self.data, "paper", "PKTEST123456", "paper-secret-value")
        calls = []

        def transport(method, url, headers, payload):
            calls.append((method, url, headers, payload))
            if url.endswith("/v2/account"):
                return {"equity": "100000", "last_equity": "100000", "buying_power": "90000", "status": "ACTIVE"}
            if url.endswith("/v2/positions"):
                return []
            if method == "POST" and url.endswith("/v2/orders"):
                return {"id": "ord-123", "status": "accepted"}
            return {}

        record = alpaca.execute_broker_order(
            self.data, "paper", "buy", "AAPL", "1000", self.reason,
            confirm_fn=lambda s: "CONFIRM" if "Type CONFIRM" in s else "no", transport=transport,
        )
        self.assertEqual(record["order_id"], "ord-123")
        self.assertIn("paper-api.alpaca.markets", calls[0][1])
        self.assertEqual(calls[0][2]["APCA-API-KEY-ID"], "PKTEST123456")
        post = [call for call in calls if call[0] == "POST"][0]
        self.assertEqual(post[3]["notional"], "1000.00")
        self.assertEqual(post[3]["side"], "buy")
        self.assertEqual(post[3]["type"], "market")
        self.assertNotIn("paper-secret-value", alpaca.format_broker_result(record))
        self.assertNotIn("PKTEST123456", alpaca.format_broker_result(record))
        self.assertIn("Order sent", alpaca.format_broker_result(record))
        journal = (self.data / "trading" / "broker_journal.jsonl").read_text(encoding="utf-8")
        self.assertIn("ord-123", journal)
        self.assertIn(self.reason, journal)
        self.assertNotIn("paper-secret-value", journal)

    def test_real_money_requires_keys_phrase_and_per_order_confirmation(self):
        alpaca.save_keys(self.data, "paper", "PKTEST123456", "paper-secret-value")
        client = FakeBrokerClient()
        with self.assertRaises(alpaca.AlpacaError):
            alpaca.execute_broker_order(self.data, "live", "buy", "AAPL", "50", self.reason,
                                        confirm_fn=lambda s: "CONFIRM", client=client)  # no live keys yet
        alpaca.save_keys(self.data, "live", "LIVEKEY123456", "live-secret-value")
        self.assertFalse(alpaca.real_enabled(self.data))
        with self.assertRaises(alpaca.AlpacaError):
            alpaca.set_real_enabled(self.data, True, "yes")
        self.assertFalse(alpaca.real_enabled(self.data))
        with self.assertRaises(alpaca.AlpacaError):
            alpaca.execute_broker_order(self.data, "live", "buy", "AAPL", "50", self.reason,
                                        confirm_fn=lambda s: "CONFIRM", client=client)
        self.assertEqual(client.orders, [])
        self.assertTrue(alpaca.set_real_enabled(self.data, True, alpaca.REAL_PHRASE))
        with self.assertRaises(alpaca.AlpacaError):
            alpaca.execute_broker_order(self.data, "live", "buy", "AAPL", "50", self.reason, client=client)
        with self.assertRaises(alpaca.AlpacaError):
            alpaca.execute_broker_order(self.data, "live", "buy", "AAPL", "50", self.reason,
                                        confirm_fn=lambda s: "no", client=client)
        self.assertEqual(client.orders, [])
        seen_summaries = []

        def confirm(summary):
            seen_summaries.append(summary)
            return "CONFIRM"

        record = alpaca.execute_broker_order(self.data, "live", "buy", "AAPL", "50", self.reason,
                                             confirm_fn=confirm, client=client)
        self.assertTrue(record["real_confirmed"])
        self.assertEqual(len(client.orders), 1)
        self.assertEqual(client.orders[0]["notional"], "50.00")
        self.assertIn("REAL-MONEY ORDER", seen_summaries[0])
        self.assertIn("Market orders can fill at a different price", seen_summaries[0])
        alpaca.set_real_enabled(self.data, False)
        self.assertFalse(alpaca.real_enabled(self.data))
        alpaca.remove_keys(self.data)
        self.assertFalse(alpaca.has_keys(self.data, "paper") or alpaca.has_keys(self.data, "live"))
        self.assertIn("not saved", alpaca.keys_summary(self.data).lower())

    def test_broker_risk_rules_and_local_limit(self):
        alpaca.save_keys(self.data, "paper", "PKTEST123456", "paper-secret-value")
        held = [{"symbol": "NVDA", "qty": "10", "avg_entry_price": "1000", "current_price": "1000",
                 "market_value": "10000", "unrealized_pl": "0", "unrealized_plpc": "0"}]
        client = FakeBrokerClient(positions=held)
        with self.assertRaises(alpaca.AlpacaError) as ctx:
            alpaca.execute_broker_order(self.data, "paper", "buy", "NVDA", "1000", self.reason,
                                        confirm_fn=lambda s: "CONFIRM", client=client)
        self.assertIn("Position limit", str(ctx.exception))
        self.assertEqual(client.orders, [])
        daily = FakeBrokerClient(account={"equity": "96000", "last_equity": "100000", "buying_power": "90000", "status": "ACTIVE"})
        with self.assertRaises(alpaca.AlpacaError) as ctx:
            alpaca.execute_broker_order(self.data, "paper", "buy", "AAPL", "1000", self.reason,
                                        confirm_fn=lambda s: "CONFIRM", client=daily)
        self.assertIn("Daily loss limit", str(ctx.exception))
        self.assertEqual(daily.orders, [])
        # Selling to reduce risk is allowed even after a daily loss.
        sell_client = FakeBrokerClient(account={"equity": "96000", "last_equity": "100000", "buying_power": "0", "status": "ACTIVE"},
                                       positions=[{"symbol": "NVDA", "qty": "10", "avg_entry_price": "1000",
                                                   "current_price": "960", "market_value": "9600"}])
        record = alpaca.execute_broker_order(self.data, "paper", "sell", "NVDA", "all", self.reason,
                                             confirm_fn=lambda s: "CONFIRM", client=sell_client)
        self.assertEqual(record["side"], "sell")
        self.assertEqual(sell_client.orders[0]["qty"], "10")
        # Crypto is supported in paper trading, not through the stock/ETF broker path.
        with self.assertRaises(alpaca.AlpacaError) as ctx:
            alpaca.execute_broker_order(self.data, "paper", "buy", "BTC", "100", self.reason,
                                        confirm_fn=lambda s: "CONFIRM", client=FakeBrokerClient())
        self.assertIn("US stocks and ETFs only", str(ctx.exception))
        # Real-order dollar limit.
        alpaca.save_keys(self.data, "live", "LIVEKEY123456", "live-secret-value")
        alpaca.set_real_enabled(self.data, True, alpaca.REAL_PHRASE)
        live_client = FakeBrokerClient()
        with self.assertRaises(alpaca.AlpacaError) as ctx:
            alpaca.execute_broker_order(self.data, "live", "buy", "AAPL", "500", self.reason,
                                        confirm_fn=lambda s: "CONFIRM", client=live_client)
        self.assertIn("Real-order limit", str(ctx.exception))
        self.assertEqual(live_client.orders, [])

    def test_account_and_positions_formatting(self):
        account = {"equity": "101000", "last_equity": "100000", "cash": "50000", "buying_power": "50000",
                   "status": "ACTIVE", "account_number": "PA123"}
        text = alpaca.format_account(account, "paper")
        self.assertIn("Alpaca PAPER account", text)
        self.assertIn("fake money", text.lower())
        live_text = alpaca.format_account(account, "live")
        self.assertIn("REAL", live_text)
        self.assertIn("REAL MONEY IS AT RISK", live_text)
        positions = [{"symbol": "AAPL", "qty": "2", "avg_entry_price": "100", "current_price": "110",
                      "market_value": "220", "unrealized_pl": "20", "unrealized_plpc": "0.1"}]
        pt = alpaca.format_positions(positions, "paper")
        self.assertIn("AAPL", pt)
        self.assertIn("$20.00", pt)


class AlertTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="scm-alerts-")
        self.data = Path(self.tmp.name) / "data"
        FakeSMTP.instances = []
        FakeSMTP.fail = False

    def tearDown(self):
        self.tmp.cleanup()

    def _buy_nvda(self, price=100.0):
        account = trading.PaperAccount(self.data, price_fn=lambda s: price)
        account.buy("NVDA", 10000, "Research rule: trend and quality checks pass", price=price, today="2026-12-19")
        return account

    def _watch_nvda(self, level="95", with_note=True, with_research=True):
        if with_note:
            watch_mod.add_symbol("NVDA", "Data center demand and strong margins", self.data)
        else:
            watch_mod.add_symbol("NVDA", "", self.data)
        if with_research:
            research.create_research_template("NVDA", self.data, quote=None)
        watch_mod.set_level("NVDA", level, None, self.data)

    def test_stop_loss_sell_blocks_conflicting_buy_candidate(self):
        self._buy_nvda()
        self._watch_nvda()
        result = alerts_mod.evaluate_market(self.data, price_fn=_price_fn({"NVDA": 90.0}),
                                            today="2026-12-19", include_broker=False)
        levels = [(a["level"], a["symbol"]) for a in result["alerts"]]
        self.assertIn(("SELL", "NVDA"), levels)
        self.assertNotIn(("BUY", "NVDA"), levels)
        sell = next(a for a in result["alerts"] if a["level"] == "SELL" and a["symbol"] == "NVDA")
        self.assertIn("Stop-loss hit", sell["reason"])
        self.assertIn("92.00", sell["reason"])
        self.assertIn("/trade sell NVDA all", sell["action"])
        self.assertIn("Do not average down", sell["action"])
        text = alerts_mod.format_alert_text(result["alerts"], "2026-12-19")
        self.assertIn("[SELL] NVDA", text)
        self.assertIn("Why:", text)
        self.assertIn("Do now:", text)

    def test_held_symbol_at_buy_level_is_no_buy_not_add(self):
        self._buy_nvda()
        self._watch_nvda()
        result = alerts_mod.evaluate_market(self.data, price_fn=_price_fn({"NVDA": 94.0}),
                                            today="2026-12-20", include_broker=False)
        buys = [a for a in result["alerts"] if a["level"] == "BUY" and a["symbol"] == "NVDA"]
        self.assertEqual(buys, [])
        no_buy = [a for a in result["alerts"] if a["level"] == "NO BUY" and a["symbol"] == "NVDA"]
        self.assertEqual(len(no_buy), 1)
        self.assertIn("already hold", no_buy[0]["reason"])
        self.assertIn("not an add signal", no_buy[0]["reason"])

    def test_watchlist_buy_candidate_needs_reason_research_and_level(self):
        self._watch_nvda()
        result = alerts_mod.evaluate_market(self.data, price_fn=_price_fn({"NVDA": 94.0}),
                                            today="2026-12-19", include_broker=False)
        buy = [a for a in result["alerts"] if a["level"] == "BUY"]
        self.assertEqual(len(buy), 1)
        self.assertEqual(buy[0]["symbol"], "NVDA")
        self.assertIn("Data center demand", buy[0]["reason"])
        self.assertIn("Research note is on file", buy[0]["reason"])
        self.assertIn("/trade buy NVDA", buy[0]["action"])
        self.assertIn("stop-loss", buy[0]["action"].lower())
        self.assertIn("not a promise", buy[0]["action"].lower())
        # Price above the level: no alert.
        result = alerts_mod.evaluate_market(self.data, price_fn=_price_fn({"NVDA": 101.0}),
                                            today="2026-12-20", include_broker=False)
        self.assertEqual([a for a in result["alerts"] if a["level"] == "BUY"], [])

    def test_missing_note_or_research_gives_research_first(self):
        with tempfile.TemporaryDirectory() as tmp:
            data = Path(tmp) / "data"
            watch_mod.add_symbol("NVDA", "", data)
            research.create_research_template("NVDA", data, quote=None)
            watch_mod.set_level("NVDA", "95", None, data)
            result = alerts_mod.evaluate_market(data, price_fn=_price_fn({"NVDA": 94.0}),
                                                today="2026-12-19", include_broker=False)
            self.assertTrue(any(a["level"] == "RESEARCH FIRST" for a in result["alerts"]))
            self.assertFalse(any(a["level"] == "BUY" for a in result["alerts"]))
        with tempfile.TemporaryDirectory() as tmp:
            data = Path(tmp) / "data"
            watch_mod.add_symbol("NVDA", "Good reason for watching this business", data)
            watch_mod.set_level("NVDA", "95", None, data)
            result = alerts_mod.evaluate_market(data, price_fn=_price_fn({"NVDA": 94.0}),
                                                today="2026-12-19", include_broker=False)
            self.assertTrue(any(a["level"] == "RESEARCH FIRST" for a in result["alerts"]))
            self.assertFalse(any(a["level"] == "BUY" for a in result["alerts"]))

    def test_daily_loss_alert_and_no_buy(self):
        self._buy_nvda(price=100.0)
        watch_mod.add_symbol("MSFT", "Cloud growth and strong balance sheet", self.data)
        research.create_research_template("MSFT", self.data, quote=None)
        watch_mod.set_level("MSFT", "100", None, self.data)
        result = alerts_mod.evaluate_market(
            self.data, price_fn=_price_fn({"NVDA": 60.0, "MSFT": 90.0}),
            today="2026-12-20", include_broker=False,
        )
        levels = [(a["level"], a["symbol"]) for a in result["alerts"]]
        self.assertIn(("RISK LIMIT", ""), levels)
        self.assertIn(("NO BUY", "MSFT"), levels)
        self.assertNotIn(("BUY", "MSFT"), levels)
        risk = next(a for a in result["alerts"] if a["level"] == "RISK LIMIT")
        self.assertIn("daily loss limit", risk["reason"].lower())
        self.assertIn("Do not open new positions", risk["action"])

    def test_alert_settings_email_privacy_and_blocked_ghost_inbox(self):
        own = "friend@ownmail.net"
        settings = alerts_mod.load_alert_settings(self.data)
        settings.update({
            "email": own, "smtp_host": "smtp.gmail.com", "smtp_port": 587,
            "smtp_user": own, "smtp_password": "app password secret", "smtp_security": "starttls",
        })
        saved = alerts_mod.save_alert_settings(self.data, settings)
        self.assertEqual(saved["email"], own)
        path = self.data / "private" / "alerts.json"
        if os.name != "nt":
            self.assertEqual(path.stat().st_mode & 0o777, 0o600)
        shown = alerts_mod.format_alert_settings(saved)
        self.assertIn(own, shown)
        self.assertIn("smtp.gmail.com", shown)
        self.assertNotIn("app password secret", shown)
        self.assertIn("never go to Moon Buff", shown)
        with self.assertRaises(alerts_mod.AlertError):
            alerts_mod.validate_alert_email(CONTACT_EMAIL)
        with self.assertRaises(alerts_mod.AlertError):
            alerts_mod.validate_alert_email("not-an-email")
        bad = dict(saved); bad["email"] = CONTACT_EMAIL
        with self.assertRaises(alerts_mod.AlertError):
            alerts_mod.save_alert_settings(self.data, bad)
        bad = dict(saved); bad["smtp_user"] = CONTACT_EMAIL
        with self.assertRaises(alerts_mod.AlertError):
            alerts_mod.save_alert_settings(self.data, bad)
        with self.assertRaises(alerts_mod.AlertError):
            alerts_mod.send_alert_email(bad, "Subject", "Body", smtp_factory=FakeSMTP)
        self.assertEqual(FakeSMTP.instances, [])

    def test_send_alert_email_uses_own_address_and_smtp(self):
        own = "friend@ownmail.net"
        settings = {
            "email": own, "smtp_host": "smtp.gmail.com", "smtp_port": 587,
            "smtp_user": own, "smtp_password": "app password secret", "smtp_security": "starttls",
            "desktop_enabled": True,
        }
        alerts_mod.send_alert_email(settings, "Test subject", "Test body", smtp_factory=FakeSMTP)
        self.assertEqual(len(FakeSMTP.instances), 1)
        server = FakeSMTP.instances[0]
        self.assertEqual(server.host, "smtp.gmail.com")
        self.assertEqual(server.port, 587)
        self.assertTrue(server.tls)
        self.assertEqual(server.login_args, (own, "app password secret"))
        self.assertTrue(server.quit_called)
        self.assertEqual(len(server.sent), 1)
        message = server.sent[0]
        self.assertEqual(message["To"], own)
        self.assertEqual(message["From"], own)
        self.assertEqual(message["Subject"], "Test subject")
        self.assertIn("Test body", message.get_content())
        self.assertNotIn(CONTACT_EMAIL, message["To"])

    def test_market_check_delivery_dedupe_desktop_and_smtp_fallback(self):
        self._watch_nvda()
        notes = []

        def notify(title, message):
            notes.append((title, message))
            return True

        result = alerts_mod.run_market_check(self.data, price_fn=_price_fn({"NVDA": 94.0}),
                                             today="2026-12-20", notify_fn=notify, include_broker=False)
        self.assertEqual(len(result["new_alerts"]), 1)
        self.assertTrue(result["desktop_sent"])
        self.assertFalse(result["email_sent"])
        self.assertIn("file", result["channels"])
        self.assertIn("desktop", result["channels"])
        self.assertEqual(len(notes), 1)
        latest = (self.data / "alerts" / "latest.txt").read_text(encoding="utf-8")
        self.assertIn("[BUY] NVDA", latest)
        self.assertIn("Data center demand", latest)
        # Same alert on the same day is not sent again.
        second = alerts_mod.run_market_check(self.data, price_fn=_price_fn({"NVDA": 94.0}),
                                             today="2026-12-20", notify_fn=notify, include_broker=False)
        self.assertEqual(second["new_alerts"], [])
        self.assertEqual(len(notes), 1)
        self.assertIn("no new alerts", second["text"].lower())
        # Next day it can alert again.
        third = alerts_mod.run_market_check(self.data, price_fn=_price_fn({"NVDA": 94.0}),
                                            today="2026-12-21", notify_fn=notify, include_broker=False)
        self.assertEqual(len(third["new_alerts"]), 1)
        self.assertEqual(len(notes), 2)
        # Configure own SMTP email, then test successful delivery to the own address.
        own = "friend@ownmail.net"
        settings = alerts_mod.load_alert_settings(self.data)
        settings.update({"email": own, "smtp_host": "smtp.gmail.com", "smtp_port": 587,
                         "smtp_user": own, "smtp_password": "app password secret"})
        alerts_mod.save_alert_settings(self.data, settings)
        day = "2026-12-22"
        result = alerts_mod.run_market_check(self.data, price_fn=_price_fn({"NVDA": 94.0}), today=day,
                                             notify_fn=notify, include_broker=False, smtp_factory=FakeSMTP)
        self.assertTrue(result["email_sent"])
        self.assertIn("email", result["channels"])
        self.assertEqual(FakeSMTP.instances[0].sent[0]["To"], own)
        body = FakeSMTP.instances[0].sent[0].get_content()
        self.assertIn("[BUY] NVDA", body)
        self.assertIn("never goes to Moon Buff", body)
        self.assertNotIn(CONTACT_EMAIL, FakeSMTP.instances[0].sent[0]["To"])
        # SMTP failure falls back to desktop and still saves the alert.
        FakeSMTP.fail = True
        before = len(notes)
        result = alerts_mod.run_market_check(self.data, price_fn=_price_fn({"NVDA": 94.0}), today="2026-12-23",
                                             notify_fn=notify, include_broker=False, smtp_factory=FakeSMTP)
        self.assertFalse(result["email_sent"])
        self.assertTrue(result["email_error"])
        self.assertTrue(result["desktop_sent"])
        self.assertEqual(len(notes), before + 1)
        self.assertIn("Email not sent", result["text"])

    def test_test_alert_and_desktop_notifications(self):
        notes = []
        result = alerts_mod.send_test_alert(self.data, notify_fn=lambda t, m: (notes.append((t, m)) or True))
        self.assertTrue(result["desktop_sent"])
        self.assertIn("Test alert", result["text"])
        self.assertIn("never go to Moon Buff", result["text"])
        self.assertEqual(len(notes), 1)
        self.assertTrue((self.data / "alerts" / "latest.txt").is_file())
        cmd = alerts_mod.desktop_command("darwin", "Title", "Hello")
        self.assertEqual(cmd[0], "osascript")
        self.assertIn("display notification", cmd[2])
        win_cmd = alerts_mod.desktop_command("win32", "Title", "It's ok")
        self.assertEqual(win_cmd[0], "powershell")
        import base64 as _base64
        decoded = _base64.b64decode(win_cmd[-1]).decode("utf-16le")
        self.assertIn("Title", decoded)
        self.assertIn("It''s ok", decoded)
        calls = []
        ok = alerts_mod.notify_desktop("T", "M", platform_name="darwin",
                                       runner=lambda c, **kw: (calls.append(c) or SimpleNamespace(returncode=0)))
        self.assertTrue(ok)
        self.assertEqual(calls[0][0], "osascript")
        with mock.patch.dict(os.environ, {"STOCKS_MENTOR_NO_DESKTOP": "1"}):
            self.assertFalse(alerts_mod.notify_desktop("T", "M", platform_name="darwin"))

    def test_alert_schedule_helpers(self):
        plist = alerts_mod.build_launch_agent(self.data, python_exe="/usr/bin/python3", app_dir=Path("/tmp/A&B <app>"))
        self.assertIn("--alerts-check", plist)
        self.assertIn("<integer>1800</integer>", plist)
        self.assertIn("A&amp;B &lt;app&gt;", plist)
        plist_path = self.data / "test.plist"
        calls = []

        def runner(cmd, **kwargs):
            calls.append(cmd)
            return SimpleNamespace(returncode=0)

        with mock.patch("mentor.alerts.launch_agent_path", return_value=plist_path):
            msg = alerts_mod.schedule_install(self.data, platform_name="darwin", runner=runner)
            self.assertIn("ON", msg)
            self.assertTrue(plist_path.is_file())
            self.assertIn("--alerts-check", plist_path.read_text(encoding="utf-8"))
            self.assertIn("ON", alerts_mod.schedule_status(platform_name="darwin"))
            self.assertEqual(calls[0][0], "launchctl")
            alerts_mod.schedule_remove(platform_name="darwin", runner=runner)
            self.assertFalse(plist_path.exists())
        win_cmd = alerts_mod.build_windows_task_command(python_exe="C:\\Py\\python.exe", app_dir=Path("C:\\App"))
        self.assertEqual(win_cmd[0], "schtasks")
        self.assertTrue(any("--alerts-check" in part for part in win_cmd))
        win_calls = []
        alerts_mod.schedule_install(self.data, platform_name="win32",
                                    runner=lambda c, **kw: (win_calls.append(c) or SimpleNamespace(returncode=0)))
        self.assertIn("schtasks", win_calls[0][0])
        with self.assertRaises(alerts_mod.AlertError):
            alerts_mod.schedule_install(self.data, platform_name="linux")


class TrainingTests(unittest.TestCase):
    def test_saved_training_data_has_market_conditions(self):
        data = training.load_dataset()
        self.assertEqual(len(data["scenarios"]), 8)
        conditions = " ".join(sc["condition"].lower() for sc in data["scenarios"])
        for word in ("up", "down", "volatile", "calm"):
            self.assertIn(word, conditions)
        self.assertIn("Yahoo", data["meta"]["source"])
        for scenario in data["scenarios"]:
            self.assertTrue(scenario["symbols"])
            self.assertTrue(scenario["bars"])
            self.assertTrue((scenario.get("benchmark") or []), scenario["id"])
            for symbol in scenario["benchmark"]:
                self.assertIn(symbol, scenario["bars"])

    def test_one_training_session_is_strict_and_offline(self):
        dataset = training.load_dataset()
        scenario = next(s for s in dataset["scenarios"] if s["id"] == "calm_2017")
        session = training.run_session(scenario, "standard")
        self.assertTrue(session["passed"], session["audit_notes"])
        self.assertEqual(session["rule_violations"], 0)
        self.assertEqual(session["stop_loss_failures"], 0)
        self.assertEqual(session["position_limit_breaches"], 0)
        self.assertEqual(session["invested_limit_breaches"], 0)
        self.assertEqual(session["daily_loss_breaches"], 0)
        self.assertEqual(session["reason_failures"], 0)
        self.assertTrue(session["stop_losses_honored"])
        self.assertTrue(session["position_limits_honored"])
        self.assertTrue(session["daily_loss_rule_honored"])
        self.assertGreater(session["trades"], 0)
        self.assertGreater(session["closed_trades"], 0)
        self.assertEqual(session["benchmark_symbol"], "SPY")
        self.assertAlmostEqual(session["benchmark_return_pct"], 20.78, places=1)
        self.assertGreaterEqual(session["score"], 70.0)
        self.assertLessEqual(session["score"], 100.0)
        self.assertFalse(session["badly_lost"])
        text = training.format_training_summary({"summary": training.summarize_sessions([session]), "sessions": [session]})
        self.assertIn("Practice-mode training summary", text)
        self.assertIn("Rule violations: 0", text)

    def test_compact_training_and_scoring(self):
        result = training.run_training(profiles=["conservative"], scenario_ids=["volatile_2018"])
        self.assertEqual(result["summary"]["sessions"], 1)
        self.assertEqual(result["summary"]["total_rule_violations"], 0)
        self.assertEqual(result["summary"]["passed_sessions"], 1)
        self.assertIn("Sessions: 1", training.format_training_summary(result))
        with self.assertRaises(ValueError):
            training.run_training(profiles=["not-a-profile"], scenario_ids=["volatile_2018"])
        clean = training._score_session(0.0, 0.0, 5.0, 0)
        violation = training._score_session(0.0, 0.0, 5.0, 1)
        self.assertGreater(clean, violation)
        self.assertLessEqual(clean, 100.0)
        self.assertGreaterEqual(violation, 0.0)

    def test_final_training_report_logs_every_session(self):
        results_path = ROOT / "training_results.json"
        report_path = ROOT / "TRAINING-REPORT.md"
        self.assertTrue(results_path.is_file())
        self.assertTrue(report_path.is_file())
        results = json.loads(results_path.read_text(encoding="utf-8"))
        summary = results["summary"]
        self.assertEqual(summary["sessions"], 24)
        self.assertEqual(summary["passed_sessions"], 24)
        self.assertEqual(summary["total_rule_violations"], 0)
        self.assertEqual(summary["stop_loss_failures"], 0)
        self.assertEqual(summary["position_limit_breaches"], 0)
        self.assertEqual(summary["daily_loss_breaches"], 0)
        self.assertEqual(summary["badly_lost_sessions"], 0)
        self.assertLessEqual(summary["worst_drawdown_pct"], 15.0)
        self.assertGreater(summary["avg_score"], 70.0)
        self.assertEqual(len(results["sessions"]), 24)
        report = report_path.read_text(encoding="utf-8")
        self.assertIn("Round 1 baseline", report)
        self.assertIn("Final round", report)
        self.assertIn("What the agent learned and what was fixed", report)
        self.assertIn("0 total", report)
        self.assertIn("24 / 24", report)
        self.assertIn("does not promise profits", report.lower())
        self.assertNotIn("TODO", report)
        for session in results["sessions"]:
            self.assertRegex(report, r"\| " + re.escape(session["scenario_id"]) + r" \|.*\| " + re.escape(session["profile"]) + r" \|")
        # Every Round 1 baseline session is also logged.
        for sid in ("calm_2017", "volatile_2018", "covid_2020", "bear_2022", "crypto_winter_2022",
                    "recovery_2023", "rally_2024", "sideways_2015"):
            self.assertIn(f"| {sid} |", report)


class CLITradingAlertsTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="scm-cli2-")
        self.data = Path(self.tmp.name) / "data"
        self.kb = KnowledgeBase()

    def tearDown(self):
        self.tmp.cleanup()

    def _cli(self):
        ui = CaptureUI()
        return MentorCLI(self.kb, data_dir=self.data, ui=ui), ui

    def _fake_price(self, symbol):
        price = 500.0 if str(symbol).upper() == "VOO" else 100.0
        return _quote(str(symbol), price)

    def test_cli_paper_trade_rules_history_and_reset(self):
        cli, ui = self._cli()
        with mock.patch("mentor.live.fetch_price", side_effect=self._fake_price):
            cli.handle("/trade")
            self.assertIn("Practice (paper) account", "\n".join(ui.lines))
            ui.lines.clear()
            cli.handle("/trade buy VOO 5000 Broad index fund and a long-term plan.")
            text = "\n".join(ui.lines)
            self.assertIn("PAPER BUY filled", text)
            self.assertIn("Stop-loss set at", text)
            ui.lines.clear()
            cli.handle("/trade buy VOO 20000 Too much money in one idea for the rules.")
            self.assertIn("Trade blocked", "\n".join(ui.lines))
            ui.lines.clear()
            cli.handle("/trade sell VOO all Trend broke and my thesis changed.")
            self.assertIn("PAPER SELL filled", "\n".join(ui.lines))
            self.assertIn("Realized profit/loss", "\n".join(ui.lines))
            ui.lines.clear()
            cli.handle("/trade buy VOO 5000 Another research reason to buy the index.")
            ui.lines.clear()
            cli.handle("/trade history")
            self.assertIn("Broad index fund", "\n".join(ui.lines))
        ui.lines.clear()
        cli.handle("/trade rules set max_position 30")
        self.assertIn("Rules not changed", "\n".join(ui.lines))
        ui.lines.clear()
        cli.handle("/trade rules set max_position 20 stop_loss 6")
        self.assertIn("Risk rules updated", "\n".join(ui.lines))
        self.assertEqual(trading.load_rules(self.data)["max_position_pct"], 20.0)
        cli._read = lambda prompt: "RESET"
        cli.handle("/trade reset")
        self.assertEqual(trading.load_account(self.data)["cash"], 100000.0)
        self.assertEqual(trading.load_rules(self.data)["max_position_pct"], 20.0)

    def test_cli_keys_and_real_mode_gates(self):
        cli, ui = self._cli()
        cli._read = lambda prompt: "PKTEST123456"
        cli._read_secret = lambda prompt: "paper-secret-value"
        cli.handle("/trade connect")
        text = "\n".join(ui.lines)
        self.assertTrue(alpaca.has_keys(self.data, "paper"))
        self.assertIn("PKTE...56", text)
        self.assertNotIn("paper-secret-value", text)
        ui.lines.clear()
        cli.handle("/trade keys")
        self.assertIn("Paper keys saved", "\n".join(ui.lines))
        self.assertNotIn("paper-secret-value", "\n".join(ui.lines))
        with mock.patch("mentor.cli.alpaca.get_account_summary", return_value="PAPER ACCOUNT SUMMARY"):
            cli.handle("/trade account")
            self.assertIn("PAPER ACCOUNT SUMMARY", "\n".join(ui.lines))
        cli._read = lambda prompt: "LIVEKEY123456"
        cli._read_secret = lambda prompt: "live-secret-value"
        cli.handle("/trade real keys")
        self.assertTrue(alpaca.has_keys(self.data, "live"))
        self.assertFalse(alpaca.real_enabled(self.data))
        ui.lines.clear()
        cli._read = lambda prompt: "not the phrase"
        cli.handle("/trade real on")
        self.assertFalse(alpaca.real_enabled(self.data))
        self.assertIn("not turned on", "\n".join(ui.lines).lower())
        ui.lines.clear()
        cli._read = lambda prompt: alpaca.REAL_PHRASE
        cli.handle("/trade real on")
        self.assertTrue(alpaca.real_enabled(self.data))
        self.assertIn("REAL-MONEY WARNING", "\n".join(ui.lines))
        cli.handle("/trade real off")
        self.assertFalse(alpaca.real_enabled(self.data))
        cli._read = lambda prompt: "yes"
        cli.handle("/trade disconnect")
        self.assertFalse(alpaca.has_keys(self.data, "paper") or alpaca.has_keys(self.data, "live"))
        self.assertFalse(alpaca.real_enabled(self.data))

    def test_cli_real_order_requires_confirmation_and_handles_errors(self):
        cli, ui = self._cli()
        alpaca.save_keys(self.data, "live", "LIVEKEY123456", "live-secret-value")
        alpaca.set_real_enabled(self.data, True, alpaca.REAL_PHRASE)
        answer = {"value": "CONFIRM"}
        cli._read = lambda prompt: answer["value"]
        record = {"kind": "live", "side": "buy", "symbol": "AAPL", "notional": 50.0, "qty": None,
                  "reason": "Research rule: trend and quality checks passed", "order_id": "ord-9",
                  "status": "accepted", "real_confirmed": True}
        captured = {}

        def fake_execute(data_dir, kind, side, symbol, size, reason, confirm_fn=None):
            captured["summary"] = "LIVE ORDER SUMMARY\nType CONFIRM to send this real-money order, or anything else to cancel."
            confirm_fn(captured["summary"])
            captured["answer"] = answer["value"]
            return record

        with mock.patch("mentor.cli.alpaca.execute_broker_order", side_effect=fake_execute):
            cli.handle("/trade real-buy AAPL 50 Research rule: trend and quality checks passed")
        out = "\n".join(ui.lines)
        self.assertIn("LIVE ORDER SUMMARY", out)
        self.assertIn("Order sent to LIVE", out)
        self.assertEqual(captured["answer"], "CONFIRM")
        ui.lines.clear()
        with mock.patch("mentor.cli.alpaca.execute_broker_order", side_effect=alpaca.AlpacaError("Real-money mode is OFF.")):
            cli.handle("/trade real-buy AAPL 50 Research rule: trend and quality checks passed")
        self.assertIn("Order not sent", "\n".join(ui.lines))

    def test_cli_watchlist_level_alerts_setup_and_clear(self):
        cli, ui = self._cli()
        cli.handle("/watchlist level NVDA 120 Wait for a better price")
        self.assertIn("Buy-below alert level set", "\n".join(ui.lines))
        ui.lines.clear()
        cli.handle("/watchlist list")
        self.assertIn("Buy-below alert level: $120.00", "\n".join(ui.lines))
        ui.lines.clear()
        cli.handle(f"/alerts email {CONTACT_EMAIL}")
        self.assertIn("never to Moon Buff", "\n".join(ui.lines))
        ui.lines.clear()
        cli.handle("/alerts email friend@ownmail.net")
        self.assertEqual(alerts_mod.load_alert_settings(self.data)["email"], "friend@ownmail.net")
        answers = iter(["friend@ownmail.net", "", "", ""])
        cli._read = lambda prompt: next(answers)
        cli._read_secret = lambda prompt: "my app password"
        ui.lines.clear()
        cli.handle("/alerts setup")
        out = "\n".join(ui.lines)
        self.assertIn("smtp.gmail.com", out)
        self.assertNotIn("my app password", out)
        saved = alerts_mod.load_alert_settings(self.data)
        self.assertEqual(saved["smtp_port"], 587)
        self.assertEqual(saved["smtp_password"], "my app password")
        ui.lines.clear()
        cli.handle("/alerts")
        out = "\n".join(ui.lines)
        self.assertIn("friend@ownmail.net", out)
        self.assertIn("never go to Moon Buff", out)
        self.assertNotIn("my app password", out)
        ui.lines.clear()
        cli._read = lambda prompt: "YES"
        cli.handle("/alerts clear")
        self.assertEqual(alerts_mod.load_alert_settings(self.data)["email"], "")
        ui.lines.clear()
        with mock.patch("mentor.cli.alerts_mod.send_test_alert", return_value={"text": "TEST ALERT TEXT"}):
            cli.handle("/alerts test")
        self.assertIn("TEST ALERT TEXT", "\n".join(ui.lines))

    def test_cli_training_summary_and_headless_alert_check(self):
        cli, ui = self._cli()
        cli.handle("/training")
        self.assertIn("not been run", "\n".join(ui.lines).lower())
        ui.lines.clear()
        cli.handle("/training run nonsense")
        self.assertIn("Use: /training run", "\n".join(ui.lines))
        save_json(self.data / "training" / "last_run.json", json.loads((ROOT / "training_results.json").read_text(encoding="utf-8")))
        ui.lines.clear()
        cli.handle("/training")
        self.assertIn("Practice-mode training summary", "\n".join(ui.lines))
        buf = io.StringIO()
        with mock.patch("mentor.cli.ensure_data_dir", return_value=self.data), \
             mock.patch("mentor.cli.alerts_mod.run_market_check", return_value={"text": "HEADLESS ALERT OK"}):
            with redirect_stdout(buf):
                code = cli_mod.main(["--alerts-check"])
        self.assertEqual(code, 0)
        self.assertIn("HEADLESS ALERT OK", buf.getvalue())


if __name__ == "__main__":
    unittest.main(verbosity=2)
