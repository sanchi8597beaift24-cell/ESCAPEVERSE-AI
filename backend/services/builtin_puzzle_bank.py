"""Deterministic, self-contained puzzles for deployments without hosted AI."""

import random


_SCENARIOS = (
    ("archive", "brass keys", "Keypad Sum"),
    ("laboratory", "sample vials", "Supply Total"),
    ("control room", "signal tokens", "Signal Count"),
    ("observatory", "star markers", "Marker Count"),
    ("vault", "access cards", "Card Total"),
)


def build_builtin_puzzles(theme: str, difficulty: str, count: int) -> list[dict]:
    """Build a requested-size set from transparent, math-checked templates.

    These are deliberately identified as built-in puzzles by the caller. They
    are not model output and use no external or visual clues.
    """
    limits = {"Easy": (2, 9), "Medium": (7, 24), "Hard": (16, 55)}
    if difficulty not in limits:
        raise ValueError("Invalid difficulty.")
    low, high = limits[difficulty]
    rng = random.SystemRandom()
    puzzles = []

    for index in range(count):
        scenario, objects, title = _SCENARIOS[index % len(_SCENARIOS)]
        # Keep the data small enough to solve mentally while varying it between
        # games. The answer is computed from the same explicit operands shown.
        left = rng.randint(low, high) + index
        right = rng.randint(low, high) + (index % 7)
        kind = index % 4

        if kind == 0:
            answer = left + right
            question = (
                f"In the {theme} {scenario}, a tray holds {left} {objects} and "
                f"receives {right} more. What is the sum of {left} and {right}?"
            )
            hint = "Combine the two stated quantities."
            explanation = f"Adding {left} and {right} gives {answer}."
            title_text = f"{title} {index + 1:02d}"
        elif kind == 1:
            days = 2 + index % 6
            answer = left * days
            question = (
                f"In the {theme} {scenario}, a console logs {left} {objects} per day "
                f"for {days} days. How many are logged?"
            )
            hint = "Multiply the daily rate by the number of days."
            explanation = f"{left} per day for {days} days gives {answer}."
            title_text = f"Daily Log {index + 1:02d}"
        elif kind == 2:
            step = 2 + index % 6
            terms = [left + step * position for position in range(4)]
            answer = terms[-1] + step
            question = (
                f"In the {theme} {scenario}, the sequence counter reads "
                f"{terms[0]}, {terms[1]}, {terms[2]}, {terms[3]}, ?. "
                f"It increases by {step} each time. "
                "What number comes next?"
            )
            hint = "Apply the stated increase to the last term."
            explanation = f"The terms rise by {step}, so the next number is {answer}."
            title_text = f"Counter Pattern {index + 1:02d}"
        else:
            rows = 2 + index % 9
            per_row = 2 + right % 11
            answer = rows * per_row
            question = (
                f"In the {theme} {scenario}, {rows} rows contain {per_row} {objects} "
                "each. How many are there altogether?"
            )
            hint = "Multiply the number of rows by the amount in each row."
            explanation = f"{rows} rows with {per_row} each gives {answer}."
            title_text = f"Row Count {index + 1:02d}"

        puzzles.append({
            "title": title_text,
            "question": question,
            "answer": str(answer),
            "hint": hint,
            "explanation": explanation,
        })

    return puzzles
