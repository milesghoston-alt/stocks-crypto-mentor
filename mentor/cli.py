"""Interactive terminal interface for Stocks and Crypto Mentor."""

from __future__ import annotations

import os
import re
import sys
import webbrowser
from pathlib import Path

from . import APP_NAME, CONTACT_EMAIL, REPO_URL, __version__
from . import feedback as feedback_mod
from . import live, planning, research, update
from . import watchlist as watch_mod
from .engine import COMPANY_HINTS, DISCLAIMER, MentorBrain, extract_price_symbol, subject_hint
from .knowledge import KnowledgeBase
from .lessons import Progress, lesson_text, next_lesson, plan_text, progress_text
from .paths import ensure_data_dir, is_installed_layout
from .quiz import format_question, grade, parse_answer, questions_for

HELP_TEXT = """**How to use this mentor**

Commands start with /. You can also just ask a question in your own words.

**LEARN**
  /learn              Start the next lesson in your 12-week plan
  /learn <topic>      Pick a lesson by topic, title, or ID (for example: /learn etfs)
  /plan               See the full 12-week plan and your progress
  /quiz               Take a 3-question mixed quiz
  /quiz <topic>       Take a quiz on one topic (for example: /quiz crypto)
  /quiz final         Take a 10-question final review
  /progress           See completed lessons and quiz results

**ASK**
  Just type a question  (for example: "What is a PE ratio?" or "How do wallets work?")
  /ask <question>     Same thing, with an explicit command
  /price <symbol>     Try a free live price (for example: /price BTC or /price AAPL)

**RESEARCH AND PLANNING**
  /research <symbol>  Save a research checklist for a stock or coin
  /watchlist add <symbol> [reason]
  /watchlist list
  /watchlist remove <symbol>
  /risk               Run a beginner risk-readiness check
  /size               Use the position-size calculator

**SAFETY, FEEDBACK, UPDATES**
  /scam <message>     Check an offer or message for common scam warning signs
  /feedback [text]    Save feedback and open an email draft to Moon Buff
  /contact            Show how to send feedback or questions
  /sources            Show free research sources and official links
  /update             Get the newest version from GitHub
  /disclaimer         Read the education-only notice
  /quit               Exit
"""

USAGE = f"""{APP_NAME} v{__version__}

Usage:
  python3 mentor.py                 Start the interactive mentor
  python3 mentor.py --ask "..."     Ask one question and print the answer
  python3 mentor.py --version       Show the version
  python3 mentor.py --help          Show this help

Core features work offline. Live prices are optional and need internet.
Website: {REPO_URL}
"""


class UI:
    """Small terminal UI helper. Colors are used only in a real terminal."""

    CODES = {"bold": "1", "cyan": "36", "green": "32", "yellow": "33", "red": "31", "dim": "2"}

    def __init__(self) -> None:
        self.color = bool(getattr(sys.stdout, "isatty", lambda: False)()) and not os.environ.get("NO_COLOR")
        if os.name == "nt" and self.color:
            os.system("")

    def paint(self, text: str, style: str) -> str:
        if not self.color:
            return text
        return f"\033[{self.CODES.get(style, '0')}m{text}\033[0m"

    def render(self, text: str) -> str:
        if self.color:
            text = re.sub(r"\*\*(.+?)\*\*", lambda m: self.paint(m.group(1), "bold"), text)
            return text
        return text.replace("**", "")

    def say(self, text: str = "") -> None:
        print(self.render(text))

    def prompt(self, text: str) -> str:
        return input(self.paint(text, "green"))


class MentorCLI:
    def __init__(self, kb: KnowledgeBase, brain: MentorBrain | None = None,
                 progress: Progress | None = None, data_dir: Path | None = None,
                 ui: UI | None = None) -> None:
        self.kb = kb
        self.data_dir = Path(data_dir) if data_dir else ensure_data_dir()
        self.brain = brain or MentorBrain(kb)
        self.progress = progress or Progress(self.data_dir)
        self.ui = ui or UI()

    # ---------- input helpers ----------
    def _read(self, prompt: str) -> str | None:
        try:
            return self.ui.prompt(prompt)
        except EOFError:
            print("")
            return None
        except KeyboardInterrupt:
            print("")
            return None

    def _ask_option(self, question: str, options: list[tuple[str, str]]) -> str | None:
        letters = [chr(65 + i) for i in range(len(options))]
        self.ui.say(question)
        for letter, (_, label) in zip(letters, options):
            self.ui.say(f"  {letter}. {label}")
        while True:
            raw = self._read("Your answer (letter, or Enter to cancel): ")
            if raw is None:
                return None
            cleaned = raw.strip().upper()
            if cleaned == "":
                return None
            if cleaned in letters:
                return options[letters.index(cleaned)][0]
            if cleaned.isdigit() and 1 <= int(cleaned) <= len(options):
                return options[int(cleaned) - 1][0]
            self.ui.say("Please type one of the letters shown, or press Enter to cancel.")

    def _ask_float(self, prompt: str) -> float | None:
        while True:
            raw = self._read(prompt)
            if raw is None:
                return None
            cleaned = raw.strip().replace(",", "").replace("$", "").replace("%", "")
            if not cleaned:
                return None
            try:
                return float(cleaned)
            except ValueError:
                self.ui.say("Please type a number, like 10000 or 5. Press Enter to cancel.")

    # ---------- main loop ----------
    def run(self) -> int:
        self.ui.say("")
        self.ui.say(self.ui.paint("=" * 68, "cyan"))
        self.ui.say(self.ui.paint(f"  {APP_NAME.upper()}  |  v{__version__}", "cyan"))
        self.ui.say(self.ui.paint("  Learn the basics. Build good habits. Spot the risks.", "cyan"))
        self.ui.say(self.ui.paint("=" * 68, "cyan"))
        first_run = not self.progress.path.exists()
        if first_run:
            self.ui.say("")
            self.ui.say("Welcome! I am your Stocks and Crypto Mentor.")
            self.ui.say("I teach stocks and crypto in plain words, warn you about risk, and help you research.")
            self.ui.say("I am not a licensed financial adviser. I never promise profits and never tell you to put all your money in one thing.")
            self.ui.say("Core lessons work offline. Your progress and notes stay on this computer. No sign-in, no keys, no spending.")
            self.ui.say("")
            self.ui.say("First step: type /learn for a short lesson and one quiz question.")
            self.ui.say("See all commands: /help. Or just ask a question in your own words.")
        else:
            nxt = next_lesson(self.kb, self.progress)
            if nxt:
                self.ui.say(f"Welcome back. Next lesson: {nxt.title}. Type /learn to continue, or ask a question.")
            else:
                self.ui.say("Welcome back. You finished the plan. Try /quiz final, review with /learn <topic>, or ask a question.")
        self.ui.say("")

        while True:
            try:
                raw = self.ui.prompt("You: ")
            except EOFError:
                self.ui.say("")
                break
            except KeyboardInterrupt:
                self.ui.say("")
                self.ui.say("Type /quit to exit.")
                continue
            text = raw.strip()
            if not text:
                continue
            should_quit = self.handle(text)
            if should_quit:
                break
        self.ui.say("Goodbye. Keep learning, keep asking questions, and never invest money you cannot afford to lose.")
        return 0

    def handle(self, text: str) -> bool:
        """Handle one line of input. Returns True when the app should exit."""
        command, rest = self._parse(text)
        if command is None:
            self.ui.say("")
            self.ui.say(self.brain.answer(text))
            self.ui.say("")
            return False
        if command in {"quit", "exit"}:
            return True
        if command == "help":
            self.ui.say("")
            self.ui.say(HELP_TEXT)
            return False
        if command in {"learn", "lesson"}:
            self._handle_learn(rest)
        elif command == "plan":
            self.ui.say("")
            self.ui.say(plan_text(self.kb, self.progress))
        elif command == "progress":
            self.ui.say("")
            self.ui.say(progress_text(self.kb, self.progress))
        elif command == "quiz":
            self._handle_quiz(rest)
        elif command in {"price", "quote"}:
            self._handle_price(rest)
        elif command == "research":
            self._handle_research(rest)
        elif command in {"watchlist", "watch"}:
            self._handle_watchlist(rest)
        elif command == "risk":
            self._handle_risk()
        elif command == "size":
            self._handle_size(rest)
        elif command == "feedback":
            self._handle_feedback(rest)
        elif command == "contact":
            self._handle_contact()
        elif command == "update":
            self._handle_update(rest)
        elif command == "sources":
            self.ui.say("")
            self.ui.say(self.kb.sources_text())
        elif command == "disclaimer":
            self.ui.say("")
            self.ui.say(DISCLAIMER)
        elif command == "scam":
            self._handle_scam(rest)
        elif command == "ask":
            self._handle_ask(rest)
        else:
            self.ui.say(f"I do not know the command '/{command}'. Type /help to see the command list.")
        return False

    def _parse(self, text: str) -> tuple[str | None, str]:
        if text.startswith("/"):
            body = text[1:].strip()
            if not body:
                return "help", ""
            parts = body.split(maxsplit=1)
            return parts[0].lower(), (parts[1].strip() if len(parts) > 1 else "")
        parts = text.split(maxsplit=1)
        first = parts[0].lower().strip("?!.,")
        rest = parts[1].strip() if len(parts) > 1 else ""
        with_args = {"learn", "lesson", "quiz", "price", "quote", "research", "watchlist", "watch",
                     "feedback", "update", "scam", "ask"}
        exact = {"quit", "exit", "help", "plan", "progress", "risk", "sources", "disclaimer", "contact"}
        if first in {"q"} and not rest:
            return "quit", ""
        if first in exact and not rest:
            return first, ""
        if first in with_args:
            return first, rest
        return None, text

    # ---------- learning ----------
    def _handle_learn(self, rest: str) -> None:
        lesson = None
        if rest:
            matches = self.kb.find_lessons(rest)
            if not matches:
                self.ui.say(f"I could not find a lesson on \"{rest}\". Try a simpler topic, like /learn etfs or /learn crypto. Type /plan to see every lesson.")
                return
            if len(matches) == 1:
                lesson = matches[0]
            else:
                self.ui.say(f"I found {len(matches)} lessons. Which one do you want?")
                shown = matches[:5]
                for idx, item in enumerate(shown, 1):
                    mark = "[done]" if self.progress.is_done(item.id) else ""
                    self.ui.say(f"  {idx}. {item.title} ({item.minutes} min) {mark}".rstrip())
                raw = self._read("Pick a number, or press Enter for 1: ")
                if raw is None:
                    return
                choice = raw.strip() or "1"
                if not choice.isdigit() or not (1 <= int(choice) <= len(shown)):
                    self.ui.say("That was not one of the choices, so I selected the first lesson.")
                    choice = "1"
                lesson = shown[int(choice) - 1]
        else:
            lesson = next_lesson(self.kb, self.progress)
            if lesson is None:
                self.ui.say("You completed every lesson in the plan. Great work!")
                self.ui.say("Try /quiz final for a 10-question review, or review any topic with /learn <topic>.")
                return
        self._run_lesson(lesson)

    def _run_lesson(self, lesson) -> None:
        self.ui.say("")
        self.ui.say(lesson_text(lesson))
        quiz_list = self.kb.quizzes.get(lesson.id, [])
        if not quiz_list:
            self.progress.mark_done(lesson.id, "skipped")
            self.ui.say("")
            self.ui.say("Lesson complete.")
            return
        q = dict(quiz_list[0])
        q["lesson_id"] = lesson.id
        q["lesson_title"] = lesson.title
        q["id"] = f"{lesson.id}-1"
        q["tags"] = lesson.tags
        self.ui.say("")
        self.ui.say("Quick check")
        self.ui.say(format_question(q))
        raw = self._read("Your answer (A-D, or Enter to skip): ")
        if raw is None:
            self.ui.say("Lesson stopped before the quick check. Run /learn to see the next lesson again.")
            return
        answer_text = raw.strip()
        attempts = 0
        while answer_text and parse_answer(answer_text, len(q["options"])) is None and attempts < 2:
            attempts += 1
            self.ui.say("Please type A, B, C, or D. Press Enter to skip.")
            raw = self._read("Your answer: ")
            if raw is None:
                self.ui.say("Lesson stopped before the quick check. Run /learn to see the next lesson again.")
                return
            answer_text = raw.strip()

        if not answer_text:
            _, explanation = grade(q, None)
            self.progress.mark_done(lesson.id, "skipped")
            self.ui.say("Skipped. " + explanation)
        else:
            idx = parse_answer(answer_text, len(q["options"]))
            if idx is None:
                _, explanation = grade(q, None)
                self.progress.mark_done(lesson.id, "skipped")
                self.ui.say("I did not recognize that letter, so this one is skipped. " + explanation)
            else:
                correct, explanation = grade(q, idx)
                self.progress.mark_done(lesson.id, "correct" if correct else "wrong")
                self.progress.add_quiz(lesson.title, 1 if correct else 0, 1)
                self.ui.say("Correct!" if correct else "Not quite. That is okay - mistakes help learning.")
                self.ui.say(explanation)
        self.ui.say("")
        nxt = next_lesson(self.kb, self.progress)
        if nxt:
            self.ui.say(f"Lesson saved. Next up: {nxt.title}. Type /learn when you are ready.")
        else:
            self.ui.say("Lesson saved. You finished every lesson in the plan! Try /quiz final to review.")

    def _handle_quiz(self, rest: str) -> None:
        topic = rest.strip() or None
        count = 3
        if topic and topic.lower() in {"final", "exam", "everything", "all"}:
            count = 10
        questions, label = questions_for(self.kb, topic, count)
        if not questions:
            self.ui.say(f"I could not find quiz questions on \"{rest}\". Try /quiz for mixed questions, or /quiz crypto, /quiz etfs, /quiz taxes, or /quiz final.")
            return
        self.ui.say("")
        self.ui.say(f"**Quiz: {label}** ({len(questions)} question{'s' if len(questions) != 1 else ''})")
        self.ui.say("Type A, B, C, or D. Press Enter to skip a question.")
        self.ui.say("")
        correct = 0
        for number, q in enumerate(questions, 1):
            self.ui.say(format_question(q, number))
            while True:
                raw = self._read("Your answer: ")
                if raw is None:
                    self.ui.say("Quiz stopped. No score was saved.")
                    return
                text = raw.strip()
                if text == "":
                    _, explanation = grade(q, None)
                    self.ui.say("Skipped. " + explanation)
                    break
                idx = parse_answer(text, len(q["options"]))
                if idx is None:
                    self.ui.say("Please type A, B, C, or D, or press Enter to skip.")
                    continue
                ok, explanation = grade(q, idx)
                if ok:
                    correct += 1
                    self.ui.say("Correct! " + explanation)
                else:
                    self.ui.say("Not quite. " + explanation)
                break
            self.ui.say("")
        self.progress.add_quiz(label, correct, len(questions))
        self.ui.say(f"Score: {correct}/{len(questions)} ({round(100 * correct / len(questions))}%)")
        if correct == len(questions):
            self.ui.say("Excellent. You know this material well. Try a harder topic or /quiz final.")
        elif correct >= max(1, int(len(questions) * 0.7)):
            self.ui.say("Solid work. Review the ones you missed with /learn <topic>.")
        else:
            self.ui.say("Good start. Learning takes repetition. Review this topic with /learn <topic>, then try again.")

    # ---------- research and planning ----------
    def _handle_price(self, rest: str) -> None:
        raw = rest.strip()
        if not raw:
            answer = self._read("Symbol or crypto name (for example BTC, ETH, AAPL, VOO): ")
            if not answer or not answer.strip():
                return
            raw = answer.strip()
        symbol = extract_price_symbol(raw) or raw.split()[0]
        self.ui.say("Checking a free price source. This needs internet...")
        quote = live.fetch_price(symbol)
        self.ui.say("")
        self.ui.say(live.format_quote(quote))

    def _handle_research(self, rest: str) -> None:
        raw = rest.strip()
        if not raw:
            answer = self._read("Ticker or crypto name (for example NVDA, VOO, BTC): ")
            if not answer or not answer.strip():
                return
            raw = answer.strip()
        first = raw.split()[0].lstrip("$")
        resolved = live.crypto_symbol_for(raw) or live.crypto_symbol_for(first)
        if not resolved:
            resolved = COMPANY_HINTS.get(first.lower(), first)
        if not live.SYMBOL_RE.match(resolved):
            self.ui.say("That does not look like a ticker. Try a symbol like NVDA, VOO, or BTC.")
            return
        self.ui.say("Checking for a free live price (optional) and preparing your research note...")
        quote = live.fetch_price(resolved)
        try:
            clean, path, _ = research.create_research_template(resolved, self.data_dir, quote=quote)
        except ValueError as exc:
            self.ui.say(str(exc))
            return
        kind = "crypto" if live.crypto_symbol_for(clean) else "stock"
        self.ui.say("")
        self.ui.say(research.research_summary(clean, path, kind))
        if quote.ok:
            self.ui.say("")
            self.ui.say(live.format_quote(quote))

    def _handle_watchlist(self, rest: str) -> None:
        parts = rest.strip().split(maxsplit=2)
        if not parts or parts[0].lower() == "list":
            self.ui.say("")
            self.ui.say(watch_mod.format_watchlist(self.data_dir))
            return
        action = parts[0].lower()
        if action == "add":
            if len(parts) < 2:
                self.ui.say("Use: /watchlist add SYMBOL optional reason")
                return
            symbol = parts[1]
            mapped = live.crypto_symbol_for(symbol)
            if mapped:
                symbol = mapped
            note = parts[2] if len(parts) > 2 else ""
            ok, message = watch_mod.add_symbol(symbol, note, self.data_dir)
            self.ui.say(message if ok else "Error: " + message)
        elif action in {"remove", "rm", "delete"}:
            if len(parts) < 2:
                self.ui.say("Use: /watchlist remove SYMBOL")
                return
            symbol = parts[1]
            mapped = live.crypto_symbol_for(symbol)
            if mapped:
                symbol = mapped
            _, message = watch_mod.remove_symbol(symbol, self.data_dir)
            self.ui.say(message)
        else:
            self.ui.say("Use: /watchlist add SYMBOL optional reason | /watchlist list | /watchlist remove SYMBOL")

    def _handle_size(self, rest: str) -> None:
        parts = rest.replace(",", " ").replace("$", "").replace("%", "").split()
        total: float | None = None
        percent: float | None = None
        if len(parts) >= 2:
            try:
                total = float(parts[0])
                percent = float(parts[1])
            except ValueError:
                self.ui.say("Use: /size [portfolio value] [percent], for example: /size 10000 5")
                return
        else:
            self.ui.say("Position-size check. Use numbers only. Press Enter to cancel.")
            total = self._ask_float("Total portfolio value in dollars (for example 10000): ")
            if total is None:
                self.ui.say("Cancelled.")
                return
            percent = self._ask_float("Most you would put in this one position, in percent (for example 5): ")
            if percent is None:
                self.ui.say("Cancelled.")
                return
        try:
            self.ui.say("")
            self.ui.say(planning.position_size(total, percent))
        except ValueError as exc:
            self.ui.say(str(exc))

    def _handle_risk(self) -> None:
        self.ui.say("")
        self.ui.say("**Beginner risk-readiness check**")
        self.ui.say("Six quick questions. Nothing is saved. Press Enter at any question to cancel.")
        self.ui.say("")
        answers: dict[str, str] = {}
        questions = [
            ("emergency", "1. Do you have an emergency fund covering 3-6 months of essential costs in an insured savings account?",
             [("yes", "Yes"), ("no", "No"), ("unsure", "Not sure")]),
            ("debt", "2. Do you carry high-interest debt, such as credit cards or payday loans?",
             [("no", "No"), ("yes", "Yes"), ("unsure", "Not sure")]),
            ("near_money", "3. Do you plan to use this invested money within the next 3 years?",
             [("no", "No"), ("yes", "Yes"), ("unsure", "Not sure")]),
            ("reaction", "4. Your portfolio falls 30% in a year. What would you most likely do?",
             [("sell", "Sell everything to stop the pain"), ("hold", "Feel worried, but hold"), ("add", "Hold, or add a little if I can")]),
            ("crypto", "5. How much of your investable savings would you put in crypto?",
             [("small", "None, or 0-5%"), ("medium", "5-20%"), ("large", "More than 20%")]),
            ("experience", "6. How much investing experience do you have?",
             [("none", "None yet"), ("some", "Some: I have bought stocks or funds"), ("lots", "A lot: several years and different assets")]),
        ]
        for key, question, options in questions:
            self.ui.say("")
            value = self._ask_option(question, options)
            if value is None:
                self.ui.say("Check cancelled. Nothing was saved.")
                return
            answers[key] = value
        self.ui.say("")
        self.ui.say(planning.risk_assessment(answers))

    # ---------- safety, feedback, updates ----------
    def _handle_scam(self, rest: str) -> None:
        message = rest.strip()
        if not message:
            self.ui.say("Paste the offer or message on one line. I will point out common warning signs. Do not include passwords or seed phrases.")
            answer = self._read("Message: ")
            if answer is None or not answer.strip():
                return
            message = answer.strip()
        self.ui.say("")
        self.ui.say(self.brain.scam_check(message))

    def _handle_ask(self, rest: str) -> None:
        question = rest.strip()
        if not question:
            answer = self._read("Your question: ")
            if answer is None or not answer.strip():
                return
            question = answer.strip()
        self.ui.say("")
        self.ui.say(self.brain.answer(question))

    def _handle_feedback(self, rest: str) -> None:
        message = rest.strip()
        if not message:
            self.ui.say(f"Send feedback or a question to Moon Buff ({CONTACT_EMAIL}).")
            answer = self._read("Type your message on one line: ")
            if answer is None or not answer.strip():
                self.ui.say("Nothing sent.")
                return
            message = answer.strip()
        path, mailto = feedback_mod.build_feedback(message, self.data_dir)
        self.ui.say("")
        self.ui.say(f"Saved your feedback on this computer:\n  {path}")
        self.ui.say(f"Send it to: {CONTACT_EMAIL}")
        opened = False
        if not os.environ.get("STOCKS_MENTOR_NO_BROWSER"):
            try:
                opened = bool(webbrowser.open(mailto))
            except Exception:  # noqa: BLE001
                opened = False
        if opened:
            self.ui.say("I opened an email draft in your email app. Add a subject if needed, and send it. If you can, attach the saved feedback file too.")
        else:
            self.ui.say("Your email app did not open automatically. Open your email app and send the message to the address above. You can attach the saved file if you like.")
        self.ui.say("No email is sent automatically. You stay in control.")

    def _handle_contact(self) -> None:
        self.ui.say("")
        self.ui.say("**Feedback and help**")
        self.ui.say(f"Email Moon Buff: {CONTACT_EMAIL}")
        self.ui.say("Use /feedback to save a feedback file and open an email draft. You can also use /update to get the newest version.")
        self.ui.say(f"Project page: {REPO_URL}")
        self.ui.say("Never send passwords, seed phrases, private keys, bank details, or account numbers in feedback.")

    def _handle_update(self, rest: str) -> None:
        force = rest.strip().lower() in {"force", "reinstall", "--force"}
        self.ui.say("")
        update.run_update(
            input_fn=lambda prompt: self._read(prompt) or "",
            print_fn=self.ui.say,
            force=force,
        )


def main(argv: list[str] | None = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    if "--version" in args:
        print(f"{APP_NAME} {__version__}")
        return 0
    if "-h" in args or "--help" in args:
        print(USAGE.strip())
        return 0
    if args and args[0] == "--ask":
        if len(args) < 2 or not " ".join(args[1:]).strip():
            print('Usage: python3 mentor.py --ask "What is an ETF?"')
            return 2
        try:
            kb = KnowledgeBase()
        except Exception as exc:  # noqa: BLE001
            print(f"Could not load the knowledge pack: {exc}")
            return 1
        print(MentorBrain(kb).answer(" ".join(args[1:])))
        return 0
    if args:
        print(f"Unknown option: {' '.join(args)}\n")
        print(USAGE.strip())
        return 2

    try:
        kb = KnowledgeBase()
    except Exception as exc:  # noqa: BLE001
        print(f"Could not load the knowledge pack: {exc}")
        print("Reinstall the app or run /update from the installed copy.")
        return 1
    data_dir = ensure_data_dir()
    cli = MentorCLI(kb, data_dir=data_dir)
    try:
        return cli.run()
    except KeyboardInterrupt:
        print("\nGoodbye.")
        return 0
