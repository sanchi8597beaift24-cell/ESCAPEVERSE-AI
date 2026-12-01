"""Conservative answer normalization for words, numeric values, and units."""

import re
from decimal import Decimal, InvalidOperation

WORD_NUMBERS = {
    "zero": 0, "one": 1, "two": 2, "three": 3, "four": 4, "five": 5,
    "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10,
    "eleven": 11, "twelve": 12, "thirteen": 13, "fourteen": 14,
    "fifteen": 15, "sixteen": 16, "seventeen": 17, "eighteen": 18,
    "nineteen": 19, "twenty": 20, "thirty": 30, "forty": 40,
    "fifty": 50, "sixty": 60, "seventy": 70, "eighty": 80, "ninety": 90,
}
UNIT_ALIASES = {
    "s": "second", "sec": "second", "secs": "second", "second": "second", "seconds": "second",
    "m": "minute", "min": "minute", "mins": "minute", "minute": "minute", "minutes": "minute",
    "h": "hour", "hr": "hour", "hrs": "hour", "hour": "hour", "hours": "hour",
    "cm": "centimeter", "centimeter": "centimeter", "centimeters": "centimeter",
    "mm": "millimeter", "millimeter": "millimeter", "millimeters": "millimeter",
    "km": "kilometer", "kilometer": "kilometer", "kilometers": "kilometer",
    "miles": "mile", "mile": "mile", "kg": "kilogram", "kilogram": "kilogram", "kilograms": "kilogram",
    "g": "gram", "gram": "gram", "grams": "gram", "lb": "pound", "lbs": "pound", "pound": "pound", "pounds": "pound",
    "cup": "cup", "cups": "cup", "appointment": "appointment", "appointments": "appointment",
}
UNIT_IN_CONTEXT = re.compile(r"\b(seconds?|secs?|s|minutes?|mins?|m|hours?|hrs?|h|centimeters?|cm|millimeters?|mm|kilometers?|km|miles?|kilograms?|kg|grams?|g|pounds?|lbs?|cups?|appointments?)\b", re.IGNORECASE)
SIMPLE_SUM = re.compile(
    r"\b(?:sum\s+of|add)\s+(\d+)\s+(?:and|to)\s+(\d+)\b|"
    r"\b(\d+)\s+plus\s+(\d+)\b|"
    r"\b(\d+)\s*\+\s*(\d+)\b",
    re.IGNORECASE,
)


def _parse_number(text):
    cleaned = text.strip().lower().replace(",", "")
    try:
        return Decimal(cleaned)
    except InvalidOperation:
        pass
    words = re.sub(r"[^a-z -]", " ", cleaned).replace("-", " ").split()
    if len(words) == 2 and words[0] in WORD_NUMBERS and WORD_NUMBERS[words[0]] >= 20 and WORD_NUMBERS[words[0]] % 10 == 0 and words[1] in WORD_NUMBERS and WORD_NUMBERS[words[1]] < 10:
        return Decimal(WORD_NUMBERS[words[0]] + WORD_NUMBERS[words[1]])
    if len(words) == 1 and words[0] in WORD_NUMBERS:
        return Decimal(WORD_NUMBERS[words[0]])
    return None


def numeric_value(answer):
    """Return the numeric value of an answer with an optional unit."""
    match = re.fullmatch(r"\s*([+-]?(?:\d+(?:,\d{3})*|\d+)(?:\.\d+)?)\s*[A-Za-z]*\s*[.!?]*\s*", str(answer))
    if match:
        return _parse_number(match.group(1))
    match = re.fullmatch(r"\s*((?:[a-z]+[ -]?){1,3})\s*[.!?]*\s*", str(answer), re.IGNORECASE)
    if match:
        words = match.group(1).strip()
        for unit in sorted(UNIT_ALIASES, key=len, reverse=True):
            words = re.sub(rf"\b{re.escape(unit)}\b", " ", words, flags=re.IGNORECASE)
        return _parse_number(words)
    return None


def deterministic_answer(question):
    """Calculate simple explicit sums when the question itself supplies both terms."""
    match = SIMPLE_SUM.search(str(question))
    if not match:
        return None
    first, second = (int(value) for value in match.groups() if value is not None)
    return Decimal(first + second)


def _quantity(answer):
    text = str(answer).strip().lower()
    # HH:MM and HH:MM:SS are durations when the puzzle is time-related.
    time_match = re.fullmatch(r"(\d{1,3}):(\d{2})(?::(\d{2}))?", text)
    if time_match:
        hours, minutes = int(time_match.group(1)), int(time_match.group(2))
        seconds = int(time_match.group(3) or 0)
        return Decimal(hours * 3600 + minutes * 60 + seconds), "time-seconds"
    match = re.fullmatch(r"\s*([+-]?(?:\d+(?:,\d{3})*|\d+)(?:\.\d+)?|(?:[a-z]+(?:[ -][a-z]+){0,2}))\s*([a-z]+)?\s*[.!?]*\s*", text)
    if not match:
        return None
    number = _parse_number(match.group(1))
    if number is None:
        return None
    raw_unit = (match.group(2) or "").lower()
    return number, UNIT_ALIASES.get(raw_unit, raw_unit) if raw_unit else ""


def _context_unit(context):
    match = UNIT_IN_CONTEXT.search(context or "")
    return UNIT_ALIASES.get(match.group(1).lower(), "") if match else ""


def answer_match_details(expected, submitted, context=""):
    """Return canonical values and a comparison result for safe debug logging."""
    expected_quantity = _quantity(expected)
    submitted_quantity = _quantity(submitted)
    if expected_quantity is not None and submitted_quantity is not None:
        expected_value, expected_unit = expected_quantity
        submitted_value, submitted_unit = submitted_quantity
        context_unit = _context_unit(context)
        unit = expected_unit or context_unit
        if unit == "minute":
            if expected_unit == "minute" or (not expected_unit and context_unit == "minute"):
                expected_value *= 60
            if submitted_unit == "minute" or (not submitted_unit and context_unit == "minute"):
                submitted_value *= 60
            if submitted_unit in ("", "minute"):
                submitted_unit = "time-seconds"
            if expected_unit in ("", "minute"):
                expected_unit = "time-seconds"
        elif unit == "hour":
            if expected_unit == "hour" or (not expected_unit and context_unit == "hour"):
                expected_value *= 3600
            if submitted_unit == "hour" or (not submitted_unit and context_unit == "hour"):
                submitted_value *= 3600
            if submitted_unit in ("", "hour"):
                submitted_unit = "time-seconds"
            if expected_unit in ("", "hour"):
                expected_unit = "time-seconds"
        elif unit == "second":
            expected_unit = "time-seconds"
            submitted_unit = "time-seconds"
        elif unit:
            expected_unit = expected_unit or unit
            submitted_unit = submitted_unit or unit
        return {
            "expected_normalized": {"value": str(expected_value), "unit": expected_unit},
            "submitted_normalized": {"value": str(submitted_value), "unit": submitted_unit},
            "matched": expected_value == submitted_value and expected_unit == submitted_unit,
        }

    expected_text = re.sub(r"\s+", " ", re.sub(r"[^a-z0-9 ]", " ", str(expected).casefold())).strip()
    submitted_text = re.sub(r"\s+", " ", re.sub(r"[^a-z0-9 ]", " ", str(submitted).casefold())).strip()
    return {
        "expected_normalized": expected_text,
        "submitted_normalized": submitted_text,
        "matched": bool(expected_text) and expected_text == submitted_text,
    }


def answers_match(expected, submitted, context=""):
    """Compare answers, permitting equivalent numeric spellings and relevant units."""
    return answer_match_details(expected, submitted, context)["matched"]
