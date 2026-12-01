
import re
from difflib import SequenceMatcher


def normalize_question(question: str) -> str:
    question = question.lower().strip()
    question = re.sub(r"[^a-z0-9\s]", "", question)
    question = re.sub(r"\s+", " ", question)
    return question


def is_duplicate(new_question: str, previous_questions: list) -> bool:
    new_normalized = normalize_question(new_question)

    for old_question in previous_questions:
        old_normalized = normalize_question(old_question)

        if new_normalized == old_normalized:
            return True

        similarity = SequenceMatcher(
            None,
            new_normalized,
            old_normalized
        ).ratio()

        # A lower ratio rejects unrelated puzzles that share a common wording
        # pattern (for example, several arithmetic questions). Only near-verbatim
        # repeats are filtered here; exact duplicates are still always rejected.
        if similarity >= 0.94:
            return True

    return False


def filter_duplicate_puzzles(puzzles: list, previous_questions: list):
    unique_puzzles = []
    seen_questions = list(previous_questions)

    for puzzle in puzzles:
        question = puzzle.get("question", "")

        if not is_duplicate(question, seen_questions):
            unique_puzzles.append(puzzle)
            seen_questions.append(question)

    return unique_puzzles
