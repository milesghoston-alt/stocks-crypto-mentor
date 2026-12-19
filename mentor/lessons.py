"""Learning plan, progress tracking, and lesson display."""

from __future__ import annotations

from datetime import date
from pathlib import Path

from .knowledge import KnowledgeBase, Lesson
from .paths import ensure_data_dir
from .storage import load_json, save_json


class Progress:
    """Local progress store in the user's data folder."""

    def __init__(self, data_dir: Path | None = None) -> None:
        self.data_dir = Path(data_dir) if data_dir else ensure_data_dir()
        self.path = self.data_dir / "progress.json"
        self.data = load_json(self.path, {"completed": {}, "quiz_history": []})
        if not isinstance(self.data, dict):
            self.data = {"completed": {}, "quiz_history": []}
        self.data.setdefault("completed", {})
        self.data.setdefault("quiz_history", [])

    def _save(self) -> None:
        save_json(self.path, self.data)

    @property
    def completed(self) -> dict:
        return self.data["completed"]

    def is_done(self, lesson_id: str) -> bool:
        return lesson_id in self.completed

    def mark_done(self, lesson_id: str, quiz_result: str = "skipped") -> None:
        self.completed[lesson_id] = {
            "date": date.today().isoformat(),
            "quiz": quiz_result,
        }
        self._save()

    def add_quiz(self, topic: str, correct: int, total: int) -> None:
        self.data["quiz_history"].append({
            "date": date.today().isoformat(),
            "topic": topic,
            "correct": correct,
            "total": total,
        })
        # Keep the history file small.
        self.data["quiz_history"] = self.data["quiz_history"][-100:]
        self._save()

    def quiz_totals(self) -> tuple[int, int]:
        history = self.data.get("quiz_history", [])
        return sum(h.get("correct", 0) for h in history), sum(h.get("total", 0) for h in history)


def plan_days(kb: KnowledgeBase) -> list[dict]:
    days: list[dict] = []
    for week in kb.plan.get("weeks", []):
        for entry in week.get("days", []):
            days.append({
                "day": entry.get("day", len(days) + 1),
                "lesson": entry.get("lesson", ""),
                "week": week.get("week"),
                "theme": week.get("theme", ""),
            })
    return days


def next_lesson(kb: KnowledgeBase, progress: Progress) -> Lesson | None:
    for entry in plan_days(kb):
        lesson_id = entry.get("lesson", "")
        if lesson_id and not progress.is_done(lesson_id) and lesson_id in kb.lesson_by_id:
            return kb.lesson_by_id[lesson_id]
    return None


def progress_bar(done: int, total: int, width: int = 24) -> str:
    if total <= 0:
        return ""
    filled = min(width, int(round(width * done / total)))
    return "[" + "#" * filled + "-" * (width - filled) + "]"


def plan_text(kb: KnowledgeBase, progress: Progress) -> str:
    days = plan_days(kb)
    total = len(days)
    done = sum(1 for d in days if progress.is_done(d["lesson"]))
    lines = [
        f"**{kb.plan.get('title', 'Your learning plan')}**",
        f"Progress: {done}/{total} lessons  {progress_bar(done, total)}",
        "",
    ]
    for week in kb.plan.get("weeks", []):
        week_days = week.get("days", [])
        week_done = sum(1 for d in week_days if progress.is_done(d.get("lesson", "")))
        lines.append(f"Week {week.get('week')}: {week.get('theme', '')}  ({week_done}/{len(week_days)})")
        goal = week.get("goal", "")
        if goal:
            lines.append(f"  Goal: {goal}")
        for entry in week_days:
            lesson = kb.lesson_by_id.get(entry.get("lesson", ""))
            if not lesson:
                continue
            mark = "[x]" if progress.is_done(lesson.id) else "[ ]"
            lines.append(f"  {mark} Day {entry.get('day')}: {lesson.title} ({lesson.minutes} min)")
        lines.append("")
    next_one = next_lesson(kb, progress)
    if next_one:
        lines.append(f"Next up: Day {next_day_number(kb, progress)} - {next_one.title}. Type /learn to start.")
    else:
        lines.append("You finished the whole plan. Great work. Use /quiz final to test yourself, or review any topic with /learn <topic>.")
    return "\n".join(lines).strip()


def next_day_number(kb: KnowledgeBase, progress: Progress) -> int | str:
    for entry in plan_days(kb):
        if not progress.is_done(entry["lesson"]):
            return entry["day"]
    return "-"


def progress_text(kb: KnowledgeBase, progress: Progress) -> str:
    total = len(kb.lessons)
    done = sum(1 for lesson in kb.lessons if progress.is_done(lesson.id))
    correct, answered = progress.quiz_totals()
    lines = [
        "**Your progress**",
        f"- Lessons: {done}/{total}  {progress_bar(done, total)}",
    ]
    if answered:
        lines.append(f"- Quiz questions answered: {answered}, correct: {correct} ({round(100 * correct / answered)}%)")
    else:
        lines.append("- Quiz questions answered: none yet")
    next_one = next_lesson(kb, progress)
    if next_one:
        lines.append(f"- Next lesson: {next_one.title}. Type /learn to start.")
    elif done >= total:
        lines.append("- You completed every lesson. Try /quiz final or review a topic.")
    else:
        lines.append("- Next step: type /learn to follow the plan.")
    lines.append("- All progress is saved on this computer only.")
    return "\n".join(lines)


def lesson_text(lesson: Lesson) -> str:
    lines = [
        "=" * 64,
        f"{lesson.title}",
        f"{lesson.module}  |  About {lesson.minutes} min",
        "=" * 64,
        "",
    ]
    for heading, body in lesson.sections:
        lines.append(heading)
        lines.append(body.strip())
        lines.append("")
    if lesson.takeaways:
        lines.append("Key takeaways")
        for item in lesson.takeaways:
            lines.append(f"- {item}")
        lines.append("")
    return "\n".join(lines).rstrip()
