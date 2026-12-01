import asyncio
import json
import logging
import os
import re
import time

from database import puzzle_collection
from services.answer_checker import SIMPLE_SUM, deterministic_answer, numeric_value
from services.ai_provider import AI_PROVIDER, AI_TIMEOUT_SECONDS, MODEL_NAME, chat_completion
from services.builtin_puzzle_bank import build_builtin_puzzles
from services.puzzle_uniqueness import filter_duplicate_puzzles
from services.puzzle_validator import verify_puzzle_batch

OLLAMA_TIMEOUT_SECONDS = AI_TIMEOUT_SECONDS
GENERATION_TIMEOUT_SECONDS = float(os.getenv("GENERATION_TIMEOUT_SECONDS", "360"))
MAX_ATTEMPTS = 2
BATCH_SIZE = 5
_generation_lock = asyncio.Lock()
logger = logging.getLogger("enigmaquest.puzzle_generation")

DIFFICULTY_GUIDE = {
    "Easy": "Use direct clues, single-step arithmetic, and familiar logic.",
    "Medium": "Use two or three linked deductions or arithmetic steps.",
    "Hard": "Use several linked deductions, careful constraints, or multi-step arithmetic.",
}

SEQUENCE_CUE = re.compile(
    r"\b(?:sequence|number sequence|pattern)\b|\bwhat\s+(?:is\s+)?the\s+next\s+(?:number|term)\b",
    re.IGNORECASE,
)
NUMBER_LIST = re.compile(r"\b\d+(?:\s*(?:,|;|→|->)\s*\d+){1,}(?:\s*(?:,|;|→|->)\s*\?)?")
UNSOLVED_VARIABLE = re.compile(r"\b(?:value\s+of\s+)?([a-z])\b", re.IGNORECASE)
VARIABLE_ASK = re.compile(r"\b(?:what\s+is|find|solve\s+for|value\s+of)\s+(?:the\s+)?([a-z])\b", re.IGNORECASE)
RATIO = re.compile(r"\b\d+(?:\s*:\s*\d+){2,}\b")
RATIO_QUANTITY_ASK = re.compile(r"\b(?:how\s+many|how\s+much|quantity|cups?)\b", re.IGNORECASE)
RATIO_MAPPING = re.compile(
    r"\b(?:first|second|third|fourth|last|\d+(?:st|nd|rd|th))\s+(?:ratio\s+)?(?:part|term|ingredient|quantity)\s+(?:is|equals|represents|corresponds\s+to)\b|"
    r"\b(?:corresponds\s+to|represents|matches)\s+the\s+(?:first|second|third|fourth|last|\d+(?:st|nd|rd|th))\s+(?:part|term)\b",
    re.IGNORECASE,
)
HINT_REPEAT_STOPWORDS = {"a", "an", "the", "is", "are", "to", "of", "in", "on", "what", "if", "and", "with", "how"}
ARITHMETIC_RATE = re.compile(r"\b(\d+)\s+([a-z][a-z -]{1,35}?)\s+per\s+day\b", re.IGNORECASE)
ARITHMETIC_DAYS = re.compile(r"\b(\d+)\s+days?\b", re.IGNORECASE)
MISSING_CONTEXT = re.compile(
    r"\bwhat\s+(?:is\s+)?written\b|"
    r"\bread\s+(?:the\s+)?(?:label|sign|note|map|diagram|chart|image|picture|screen)\b|"
    r"\b(?:in|on|from)\s+(?:the\s+)?(?:image|picture|diagram|map|chart|photo|photograph|illustration)\b|"
    r"\b(?:shown|pictured|depicted|visible)\s+(?:in|on|above|below)\b|"
    r"\b(?:label|writing|text)\s+on\s+(?:the\s+)?(?:vial|bottle|container|sign|screen)\b|"
    r"\b(?:look at|inspect|check)\s+(?:the\s+)?(?:image|picture|diagram|map|chart|photo|label|vial|bottle)\b",
    re.IGNORECASE,
)
MISSING_DATA_REFERENCE = re.compile(
    r"\b(?:the|this|that|following|above|below|given)\s+"
    r"(?:sample|samples|table|dataset|data|list|chart|record|records|row|rows|entry|entries|label|labels|document|report|file|ledger|schedule|register|log)\b|"
    r"\b(?:sample|record|row|entry)\s+(?:with|whose)\s+(?:the\s+)?(?:label|id|code|value)\b|"
    r"\b(?:following|given)\s+(?:information|material|details|content)\b",
    re.IGNORECASE,
)
DATA_EVIDENCE = re.compile(
    r"\b(?:sample|record|row|entry)\s+(?:#|number\s*)?[A-Z]?\d+\s+"
    r"(?:has|is|contains|lists?)\s+(?:an?\s+)?(?:id|label|code|value)\s*(?:of\s*)?[:=]?\s*['\"]?[A-Za-z0-9]+|"
    r"\b(?:id|label|code|value)\s*(?:is|was|=|:)\s*['\"]?[A-Za-z0-9]+|"
    r"\b(?:sample|record)\s+(?:named|called|labeled|labelled)\s+['\"]?[A-Za-z0-9]+",
    re.IGNORECASE,
)
UNSUPPORTED_HINT_NUMBER = re.compile(r"\b\d+\b")
HINT_SOURCE_TERMS = (
    "sample", "table", "dataset", "data", "list", "chart", "record", "row",
    "entry", "label", "document", "report", "file", "ledger", "schedule", "register", "log",
)
UNDERSPECIFIED_QUESTION = re.compile(
    r"\b(?:what|which)\s+(?:is|was)\s+(?:the\s+)?(?:code|answer|number|value|word)\s*\??$|"
    r"\bwhat\s+comes\s+next\s*\??$",
    re.IGNORECASE,
)


def puzzle_output_schema(count: int):
    item = {
        "type": "object",
        "properties": {
            "title": {"type": "string", "minLength": 2, "maxLength": 80},
            "question": {"type": "string", "minLength": 20, "maxLength": 600},
            "answer": {"type": "string", "minLength": 1, "maxLength": 100},
            "hint": {"type": "string", "minLength": 5, "maxLength": 180},
            "explanation": {"type": "string", "minLength": 10, "maxLength": 300},
        },
        "required": ["title", "question", "answer", "hint", "explanation"],
        "additionalProperties": False,
    }
    return {
        "type": "object",
        "properties": {"puzzles": {"type": "array", "items": item, "minItems": count, "maxItems": count}},
        "required": ["puzzles"],
        "additionalProperties": False,
    }


async def get_previous_questions():
    started = time.perf_counter()
    questions = []
    cursor = puzzle_collection.find({}, {"puzzles.question": 1}).sort("created_at", -1).limit(30)
    async for game in cursor:
        for puzzle in game.get("puzzles", []):
            question = puzzle.get("question", "")
            if question:
                questions.append(question[:300])
    result = questions[-60:]
    logger.info("Stage timing: mongo_history=%.3fs games=30 questions=%d", time.perf_counter() - started, len(result))
    return result


async def generate_ai_batch(theme, difficulty, count, excluded_questions):
    prompt = f"""Write {count} complete, distinct escape-room puzzles.
Theme: {theme}. Difficulty: {difficulty} ({DIFFICULTY_GUIDE[difficulty]})
Mix riddles, logic and maths. Each must be self-contained with one definite answer; no external objects, images, maps, diagrams, labels, tables, datasets or outside facts. Include every record or clue in the question itself. Never ask what is written on an unseen object. If a puzzle asks about a sequence or pattern, include the actual complete sequence numbers in that question. Never ask for a missing next number without showing the sequence. Avoid questions with unconstrained variables or ratios whose parts are not mapped to quantities. Check the answer by solving the question before returning it. Make the explanation state the decisive rule and calculation or deduction. Make the hint give a useful first solving step grounded in the question without stating the answer. Include a unit in numeric answers when the question asks for a measured quantity. Keep each question under 45 words, hint under 12 words, explanation under 20 words. Give each a distinct title of 2-5 words. Match the theme naturally.
Avoid repeating these recent questions: {json.dumps([q[:160] for q in excluded_questions[-5:]], ensure_ascii=False)}
Return only JSON: {{"puzzles":[{{"title":"...","question":"...","answer":"...","hint":"...","explanation":"..."}}]}}"""

    logger.info("AI generation started: provider=%s model=%s theme=%s difficulty=%s count=%d", AI_PROVIDER, MODEL_NAME, theme, difficulty, count)
    started = time.monotonic()
    response = await chat_completion(
        messages=[
            {"role": "system", "content": "Return only the requested JSON. Keep every field concise and complete."},
            {"role": "user", "content": prompt},
        ],
        format=puzzle_output_schema(count),
        options={"temperature": 0.55, "num_predict": max(500, 100 + 130 * count), "num_ctx": 2048},
        keep_alive="10m",
    )
    content = response.message.content if hasattr(response, "message") else response["message"]["content"]
    elapsed = time.monotonic() - started
    metrics = getattr(response, "eval_count", None)
    prompt_tokens = getattr(response, "prompt_eval_count", None)
    server_seconds = getattr(response, "total_duration", 0) / 1_000_000_000
    logger.info(
        "Stage timing: ai_provider_request=%.3fs server_total=%.3fs client_overhead=%.3fs "
        "model_load=%.3fs prompt_eval=%.3fs generation=%.3fs prompt_tokens=%s output_tokens=%s",
        elapsed,
        server_seconds,
        max(0, elapsed - server_seconds),
        getattr(response, "load_duration", 0) / 1_000_000_000,
        getattr(response, "prompt_eval_duration", 0) / 1_000_000_000,
        getattr(response, "eval_duration", 0) / 1_000_000_000,
        prompt_tokens,
        metrics,
    )
    logger.info("AI response parsed from %d characters", len(content))
    parse_started = time.perf_counter()
    data = json.loads(content)
    puzzles = data.get("puzzles", [])
    if not isinstance(puzzles, list):
        raise ValueError("AI returned an invalid puzzle list.")
    logger.info("Stage timing: json_parse=%.4fs returned=%d", time.perf_counter() - parse_started, len(puzzles))
    return puzzles


def validate_puzzle(puzzle, index):
    if not isinstance(puzzle, dict):
        raise ValueError(f"Puzzle {index} is invalid.")
    values = {}
    for field in ("title", "question", "answer", "hint", "explanation"):
        value = puzzle.get(field)
        if not isinstance(value, str) or not value.strip():
            raise ValueError(f"Puzzle {index} is missing {field}.")
        values[field] = value.strip()
    if not 20 <= len(values["question"]) <= 600:
        raise ValueError(f"Puzzle {index} has an incomplete or oversized question.")
    if len(values["title"]) > 80 or len(values["hint"]) > 180 or len(values["explanation"]) > 300:
        raise ValueError(f"Puzzle {index} contains an oversized title, hint, or explanation.")
    question = values["question"]
    hint = values["hint"]
    question_and_hint = f"{question} {hint}"
    if MISSING_CONTEXT.search(question_and_hint):
        raise ValueError(f"Puzzle {index} depends on missing visual or physical context.")
    if MISSING_DATA_REFERENCE.search(question) and not DATA_EVIDENCE.search(question):
        raise ValueError(f"Puzzle {index} refers to data that is not included in the question.")
    if MISSING_DATA_REFERENCE.search(hint) and not DATA_EVIDENCE.search(question):
        raise ValueError(f"Puzzle {index} hint refers to data that is not included in the question.")
    for source in HINT_SOURCE_TERMS:
        if re.search(rf"\b{source}s?\b", hint, re.IGNORECASE) and not re.search(rf"\b{source}s?\b", question, re.IGNORECASE):
            raise ValueError(f"Puzzle {index} hint refers to an absent {source} source.")
    question_numbers = set(UNSUPPORTED_HINT_NUMBER.findall(question))
    if set(UNSUPPORTED_HINT_NUMBER.findall(hint)) - question_numbers:
        raise ValueError(f"Puzzle {index} hint introduces numbers that are absent from the question.")
    if SEQUENCE_CUE.search(question) and not NUMBER_LIST.search(question):
        raise ValueError(f"Puzzle {index} asks about a sequence but does not provide its numbers.")
    if SEQUENCE_CUE.search(question) and NUMBER_LIST.search(question) and re.search(r"\b(?:next|comes\s+next|next\s+number|next\s+term)\b", question, re.IGNORECASE):
        sequence_text = NUMBER_LIST.search(question).group(0)
        terms = [int(value) for value in re.findall(r"\d+", sequence_text)]
        if len(terms) >= 3:
            differences = [right - left for left, right in zip(terms, terms[1:])]
            arithmetic = len(set(differences)) == 1
            geometric = terms[0] != 0 and all(left != 0 and right % left == 0 for left, right in zip(terms, terms[1:]))
            if geometric:
                ratios = [right // left for left, right in zip(terms, terms[1:])]
                geometric = len(set(ratios)) == 1
            if arithmetic == geometric:
                raise ValueError(f"Puzzle {index} sequence does not establish one standard continuation rule.")
            expected_term = terms[-1] + differences[0] if arithmetic else terms[-1] * ratios[0]
            if numeric_value(values["answer"]) != expected_term:
                raise ValueError(f"Puzzle {index} answer does not match its sequence.")
    if UNDERSPECIFIED_QUESTION.search(question.strip()) and not (SEQUENCE_CUE.search(question) and NUMBER_LIST.search(question)):
        raise ValueError(f"Puzzle {index} asks for an answer without enough clues to determine it.")
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9 .,:'/-]*", values["answer"]):
        raise ValueError(f"Puzzle {index} has an unsupported answer format.")
    variable_asks = list(VARIABLE_ASK.finditer(question))
    if variable_asks:
        variable = variable_asks[-1].group(1)
        equation = re.search(rf"\b{re.escape(variable)}\s*(?:=|\+|-|\*|/|×|÷|<|>)|(?:=|\+|-|\*|/|×|÷|<|>)\s*{re.escape(variable)}\b", question, re.IGNORECASE)
        if not equation:
            raise ValueError(f"Puzzle {index} asks for an unconstrained variable.")
    if RATIO.search(question) and RATIO_QUANTITY_ASK.search(question) and not RATIO_MAPPING.search(question):
        raise ValueError(f"Puzzle {index} asks for a ratio quantity without mapping its parts.")
    calculated_answer = deterministic_answer(question)
    if calculated_answer is not None and numeric_value(values["answer"]) != calculated_answer:
        raise ValueError(f"Puzzle {index} answer does not match the arithmetic in its question.")
    if not HINT_REPEAT_STOPWORDS.intersection(set(re.findall(r"[a-z]+", hint.casefold()))) and hint.casefold() in question.casefold():
        raise ValueError(f"Puzzle {index} hint only repeats the question.")
    question_terms = set(re.findall(r"[a-z]+", question.casefold())) - HINT_REPEAT_STOPWORDS
    hint_terms = set(re.findall(r"[a-z]+", hint.casefold())) - HINT_REPEAT_STOPWORDS
    if hint_terms and hint_terms <= question_terms:
        raise ValueError(f"Puzzle {index} hint only repeats the question.")
    if len(question_terms) > 4 and len(hint_terms & question_terms) / len(hint_terms) > 0.9:
        raise ValueError(f"Puzzle {index} hint only repeats the question.")
    rate_match = ARITHMETIC_RATE.search(question)
    days_match = ARITHMETIC_DAYS.search(question)
    if rate_match and days_match and re.search(r"\bhow\s+many\b", question, re.IGNORECASE):
        expected_value = int(rate_match.group(1)) * int(days_match.group(1))
        if numeric_value(values["answer"]) != expected_value:
            raise ValueError(f"Puzzle {index} answer does not match the arithmetic in its clues.")
        if not re.search(rf"\b{expected_value}\b|\b{number_words(expected_value)}\b", values["explanation"].casefold()):
            raise ValueError(f"Puzzle {index} explanation does not support its answer.")
    if len(values["hint"]) < 5 or len(values["explanation"]) < 10:
        raise ValueError(f"Puzzle {index} has an incomplete hint or explanation.")
    return values


def number_words(value):
    small = ["zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten", "eleven", "twelve", "thirteen", "fourteen", "fifteen", "sixteen", "seventeen", "eighteen", "nineteen"]
    if value < len(small):
        return small[value]
    tens = {20: "twenty", 30: "thirty", 40: "forty", 50: "fifty", 60: "sixty", 70: "seventy", 80: "eighty", 90: "ninety"}
    if value < 100:
        return tens[value // 10 * 10] + (" " + small[value % 10] if value % 10 else "")
    return str(value)


def _mentions_number(text, value):
    text = re.sub(r"[^a-z0-9 ]", " ", text.casefold()).replace("-", " ")
    text = re.sub(r"\s+", " ", text).strip()
    number = str(value)
    words = re.sub(r"\s+", " ", number_words(value).replace("-", " ")).strip()
    return bool(re.search(rf"\b{re.escape(number)}\b", text) or (words != number and re.search(rf"\b{re.escape(words)}\b", text)))


def _sequence_answer(question):
    if not SEQUENCE_CUE.search(question):
        return None
    matches = list(NUMBER_LIST.finditer(question))
    if len(matches) != 1:
        return None
    match = matches[0]
    terms = [int(value) for value in re.findall(r"\d+", match.group(0))]
    if len(terms) < 3:
        return None
    differences = [right - left for left, right in zip(terms, terms[1:])]
    arithmetic = len(set(differences)) == 1
    geometric = terms[0] != 0 and all(left != 0 and right % left == 0 for left, right in zip(terms, terms[1:]))
    ratios = []
    if geometric:
        ratios = [right // left for left, right in zip(terms, terms[1:])]
        geometric = len(set(ratios)) == 1
    if arithmetic == geometric:
        return None
    if arithmetic:
        return terms[-1] + differences[0], "arithmetic"
    return terms[-1] * ratios[0], "geometric"


def needs_ai_review(puzzle):
    """Use the second model pass only when local checks cannot establish quality."""
    question = puzzle["question"]
    answer = puzzle["answer"]
    hint = puzzle["hint"].casefold()
    explanation = puzzle["explanation"]
    expected = numeric_value(answer)

    sums = list(SIMPLE_SUM.finditer(question))
    summed = deterministic_answer(question)
    if len(sums) == 1 and summed is not None and expected == summed:
        operands = [int(value) for value in re.findall(r"\d+", sums[0].group(0))]
        if any(term in hint for term in ("add", "sum", "plus", "total")) and all(_mentions_number(explanation, n) for n in (*operands, int(summed))):
            return False

    sequence = _sequence_answer(question)
    if sequence is not None and expected == sequence[0]:
        rule = "double" in hint or "multiply" in hint if sequence[1] == "geometric" else any(term in hint for term in ("add", "increase", "difference"))
        if rule and _mentions_number(explanation, sequence[0]) and re.search(r"\b(?:next|term|pattern|increase|double|twice)\b", explanation, re.IGNORECASE):
            return False

    rate = ARITHMETIC_RATE.search(question)
    days = ARITHMETIC_DAYS.search(question)
    if rate and days and len(ARITHMETIC_RATE.findall(question)) == 1 and len(ARITHMETIC_DAYS.findall(question)) == 1:
        rate_value, days_value = int(rate.group(1)), int(days.group(1))
        product = rate_value * days_value
        if expected == product and any(term in hint for term in ("multiply", "times", "product")) and all(_mentions_number(explanation, n) for n in (rate_value, days_value, product)):
            return False
    return True


async def generate_puzzles(theme: str, difficulty: str, count: int):
    theme = theme.strip()
    if not theme or len(theme) > 100:
        raise ValueError("Choose a valid room theme.")
    if difficulty not in DIFFICULTY_GUIDE:
        raise ValueError("Invalid difficulty.")
    if count not in (5, 10, 15, 20):
        raise ValueError("Puzzle count must be 5, 10, 15 or 20.")

    if AI_PROVIDER == "builtin":
        puzzles = build_builtin_puzzles(theme, difficulty, count)
        validated = []
        for index, candidate in enumerate(puzzles, start=1):
            validated.append(validate_puzzle(candidate, index))
        if len(validated) != count:
            raise RuntimeError("The built-in puzzle set did not meet the requested count.")
        for puzzle in validated:
            puzzle["theme"] = theme
            puzzle["difficulty"] = difficulty
            puzzle["generation_source"] = "builtin"
        logger.info(
            "Built-in puzzle set ready: theme=%s difficulty=%s count=%d source=builtin",
            theme, difficulty, count,
        )
        return validated

    service_started = time.perf_counter()
    lock_requested = time.perf_counter()
    lock_wait_seconds = 0.0
    history_seconds = 0.0
    ai_wall_seconds = 0.0
    validation_seconds = 0.0
    review_seconds = 0.0
    duplicate_seconds = 0.0
    review_calls = 0
    # Local Ollama inference is memory/CPU intensive; serialize generations so
    # replacements cannot create an unbounded request queue for either provider.
    async with _generation_lock:
        lock_wait_seconds = time.perf_counter() - lock_requested
        deadline = time.monotonic() + GENERATION_TIMEOUT_SECONDS
        logger.info("Generation lock acquired: theme=%s difficulty=%s count=%d", theme, difficulty, count)
        try:
            validate_started = time.perf_counter()
            excluded = await asyncio.wait_for(get_previous_questions(), timeout=5)
            history_seconds = time.perf_counter() - validate_started
        except Exception as error:
            logger.exception("Could not load recent puzzle exclusions")
            raise RuntimeError("MongoDB could not load recent puzzle history. Check the database connection.") from error
        logger.info("Loaded %d recent puzzle questions", len(excluded))
        selected = []
        logger.info("Stage timing: validation_setup=%.4fs", time.perf_counter() - validate_started)
        calls = 0
        empty_attempts = 0
        last_error = None
        max_calls = count + MAX_ATTEMPTS
        while len(selected) < count and calls < max_calls and time.monotonic() < deadline:
            needed = count - len(selected)
            batch_count = min(BATCH_SIZE, needed)
            remaining_time = deadline - time.monotonic()
            if remaining_time <= 0:
                break
            calls += 1
            candidates = []
            try:
                ai_started = time.perf_counter()
                try:
                    raw = await asyncio.wait_for(
                        generate_ai_batch(theme, difficulty, batch_count, excluded),
                        timeout=min(OLLAMA_TIMEOUT_SECONDS + 5, remaining_time),
                    )
                finally:
                    ai_wall_seconds += time.perf_counter() - ai_started
                validation_started = time.perf_counter()
                rejected_count = 0
                for index, item in enumerate(raw, start=1):
                    try:
                        candidates.append(validate_puzzle(item, index))
                    except ValueError as error:
                        rejected_count += 1
                        logger.info("Puzzle %d rejected during structural validation: %s", index, error)
                structural_elapsed = time.perf_counter() - validation_started
                validation_seconds += structural_elapsed
                logger.info("Stage timing: structural_validation=%.4fs valid=%d rejected=%d", structural_elapsed, len(candidates), rejected_count)
                review_candidates = [candidate for candidate in candidates if needs_ai_review(candidate)]
                skipped_reviews = len(candidates) - len(review_candidates)
                if review_candidates:
                    review_started = time.perf_counter()
                    review_calls += 1
                    try:
                        verdicts = await asyncio.wait_for(verify_puzzle_batch(review_candidates), timeout=25)
                        if len(verdicts) == len(review_candidates):
                            rejected = sum(not valid for valid in verdicts)
                            accepted_review_ids = {id(candidate) for candidate, valid in zip(review_candidates, verdicts) if valid}
                            review_ids = {id(candidate) for candidate in review_candidates}
                            candidates = [candidate for candidate in candidates if id(candidate) not in review_ids or id(candidate) in accepted_review_ids]
                            logger.info("AI second-pass review: checked=%d accepted=%d rejected=%d skipped_deterministic=%d", len(review_candidates), len(review_candidates) - rejected, rejected, skipped_reviews)
                        else:
                            logger.warning("AI second-pass review returned mismatched verdict count; retained candidates")
                    except Exception as error:
                        logger.warning("AI second-pass review unavailable; retained candidates: %s", error)
                    review_elapsed = time.perf_counter() - review_started
                    review_seconds += review_elapsed
                    logger.info("Stage timing: ai_second_pass=%.3fs", review_elapsed)
                elif candidates:
                    logger.info("AI second-pass review skipped: all %d candidates passed deterministic review", skipped_reviews)
                dedup_started = time.perf_counter()
                candidates = filter_duplicate_puzzles(candidates, excluded)
                titles = set()
                unique_titles = []
                for puzzle in candidates:
                    title_key = puzzle["title"].casefold()
                    if title_key not in titles:
                        titles.add(title_key)
                        unique_titles.append(puzzle)
                selected_titles = {item["title"].casefold() for item in selected}
                candidates = [item for item in unique_titles if item["title"].casefold() not in selected_titles]
                duplicate_elapsed = time.perf_counter() - dedup_started
                duplicate_seconds += duplicate_elapsed
                logger.info("Stage timing: duplicate_check=%.4fs candidates=%d", duplicate_elapsed, len(candidates))
            except asyncio.TimeoutError as error:
                last_error = error
                empty_attempts += 1
                logger.warning("AI batch timed out; request %d/%d", calls, max_calls)
                if time.monotonic() >= deadline:
                    raise RuntimeError("AI puzzle generation exceeded its time limit. Check the configured AI provider and retry.") from error
                if empty_attempts >= MAX_ATTEMPTS:
                    break
                continue
            except Exception as error:
                last_error = error
                empty_attempts += 1
                logger.warning("Puzzle generation request %d failed: %s", calls, error)
                if empty_attempts >= MAX_ATTEMPTS:
                    break
                continue

            for puzzle in candidates:
                if len(selected) >= count:
                    break
                selected.append(puzzle)
                excluded.append(puzzle["question"])
            if candidates:
                empty_attempts = 0
            else:
                empty_attempts += 1
            logger.info("Generation progress: puzzles=%d/%d calls=%d", len(selected), count, calls)

    logger.info(
        "Generation stage summary total=%.3fs lock_wait=%.3fs mongo_history=%.3fs "
        "generation_calls=%d generation_wall=%.3fs ai_review_calls=%d ai_review_wall=%.3fs "
        "structural_validation=%.4fs duplicate_check=%.4fs replacement_calls=%d valid=%d/%d",
        time.perf_counter() - service_started,
        lock_wait_seconds,
        history_seconds,
        calls,
        ai_wall_seconds,
        review_calls,
        review_seconds,
        validation_seconds,
        duplicate_seconds,
        max(0, calls - ((count + BATCH_SIZE - 1) // BATCH_SIZE)),
        len(selected),
        count,
    )
    if len(selected) != count:
        logger.error("Generation ended with %d/%d valid puzzles after %d AI calls", len(selected), count, calls)
        cause = f" Last error: {type(last_error).__name__}: {last_error}" if last_error else ""
        raise RuntimeError(
            f"The AI produced {len(selected)} of {count} valid puzzles. "
            f"No incomplete game was saved. Check the configured AI provider and retry.{cause}"
        )
    for puzzle in selected:
        puzzle["theme"] = theme
        puzzle["difficulty"] = difficulty
        puzzle["generation_source"] = "ai"
    logger.info("Generated exact puzzle count successfully: %d", count)
    return selected
