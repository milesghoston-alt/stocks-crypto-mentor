"""Quiz selection, display, and grading."""

from __future__ import annotations

import random
import re
from typing import Any

from .knowledge import KnowledgeBase, content_tokens


def all_questions(kb: KnowledgeBase) -> list[dict]:
    pool: list[dict] = []
    for lesson in kb.lessons:
        for idx, quiz in enumerate(kb.quizzes.get(lesson.id, [])):
            options = quiz.get("options", [])
            if len(options) < 2:
                continue
            pool.append({
                "id": f"{lesson.id}-{idx + 1}",
                "lesson_id": lesson.id,
                "lesson_title": lesson.title,
                "question": quiz.get("q", "").strip(),
                "options": options,
                "answer": int(quiz.get("answer", 0)),
                "explain": quiz.get("explain", "").strip(),
                "tags": lesson.tags,
            })
    return pool


def questions_for(kb: KnowledgeBase, topic: str | None = None, count: int = 3,
                  rng: random.Random | None = None) -> tuple[list[dict], str]:
    """Return quiz questions and a label for the chosen topic."""
    rng = rng or random.Random()
    pool = all_questions(kb)
    if not pool:
        return [], topic or "quiz"
    label = "mixed topics"
    if topic:
        cleaned = topic.strip().lower()
        if cleaned in {"final", "exam", "everything", "all"}:
            chosen_pool = pool
            label = "final review"
        else:
            lessons = kb.find_lessons(topic)
            lesson_ids = {l.id for l in lessons}
            chosen_pool = [q for q in pool if q["lesson_id"] in lesson_ids]
            # Prefer lessons whose title or module title contains the topic.
            # If those are too few, add the rest of their module(s), then any
            # other direct match. This stops a 'crypto' quiz from pulling in
            # unrelated lessons that merely mention crypto fees in a tag list.
            topic_tokens = set(content_tokens(cleaned))
            module_lessons = [
                l for l in lessons
                if topic_tokens & set(content_tokens(l.module_title))
            ]
            handled = False
            if module_lessons:
                module_ids = {l.module_number for l in module_lessons}
                module_pool = [q for q in pool if q["lesson_id"] in {l.id for l in kb.lessons if l.module_number in module_ids}]
                if len(module_pool) >= count:
                    chosen_pool = module_pool
                    handled = True
            title_lessons = [
                l for l in lessons
                if topic_tokens & set(content_tokens(l.title + " " + l.module_title))
            ]
            if not handled and title_lessons:
                module_ids = {l.module_number for l in title_lessons}
                expanded_ids = {l.id for l in title_lessons} | {l.id for l in kb.lessons if l.module_number in module_ids}
                expanded_pool = [q for q in pool if q["lesson_id"] in expanded_ids]
                if len(expanded_pool) < count:
                    extra_ids = {l.id for l in lessons}
                    expanded_pool += [q for q in pool if q["lesson_id"] in extra_ids and q not in expanded_pool]
                chosen_pool = expanded_pool
            if not chosen_pool:
                # Fall back to matching words in question text or tags.
                words = set(re.findall(r"[a-z0-9]+", cleaned))
                chosen_pool = [
                    q for q in pool
                    if words & set(q["question"].lower().replace("?", "").split())
                    or any(w in q["lesson_title"].lower() for w in words if len(w) >= 4)
                ]
            if not chosen_pool:
                return [], topic
            label = topic.strip()
    else:
        chosen_pool = pool
    count = max(1, min(count, len(chosen_pool)))
    return rng.sample(chosen_pool, count), label


def format_question(question: dict, number: int | None = None) -> str:
    prefix = f"Question {number}: " if number is not None else ""
    lines = [f"{prefix}{question.get('question') or question.get('q', '')}"]
    for idx, option in enumerate(question["options"]):
        lines.append(f"  {chr(65 + idx)}. {option}")
    return "\n".join(lines)


def parse_answer(text: str, option_count: int) -> int | None:
    cleaned = text.strip().lower()
    if not cleaned:
        return None
    if len(cleaned) == 1 and cleaned.isalpha():
        idx = ord(cleaned) - ord("a")
        return idx if 0 <= idx < option_count else None
    if cleaned.isdigit():
        idx = int(cleaned) - 1
        return idx if 0 <= idx < option_count else None
    return None


def grade(question: dict, answer_index: int | None) -> tuple[bool, str]:
    correct = answer_index is not None and answer_index == question["answer"]
    letter = chr(65 + question["answer"])
    correct_option = question["options"][question["answer"]]
    text = f"Correct answer: {letter}. {correct_option}"
    if question.get("explain"):
        text += f"\n{question['explain']}"
    return correct, text
