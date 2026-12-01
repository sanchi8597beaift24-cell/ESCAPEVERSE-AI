"""Second-pass review for puzzles that already passed deterministic checks."""

import json
import logging
import os
import time

import httpx
import ollama

MODEL_NAME = os.getenv("OLLAMA_MODEL", "llama3.2:3b")
logger = logging.getLogger("enigmaquest.puzzle_review")
_client = ollama.AsyncClient(
    host=os.getenv("OLLAMA_HOST", "http://127.0.0.1:11434"),
    timeout=httpx.Timeout(float(os.getenv("PUZZLE_REVIEW_TIMEOUT_SECONDS", "20")), connect=5),
)


async def verify_puzzle_batch(puzzles):
    """Return one verdict per puzzle using a separate, strict reviewer call."""
    if not puzzles:
        return []
    schema = {
        "type": "object",
        "properties": {
            "reviews": {
                "type": "array",
                "items": {
                    "type": "object",
                    "properties": {
                        "valid": {"type": "boolean"},
                        "reason": {"type": "string"},
                    },
                    "required": ["valid", "reason"],
                    "additionalProperties": False,
                },
                "minItems": len(puzzles),
                "maxItems": len(puzzles),
            }
        },
        "required": ["reviews"],
        "additionalProperties": False,
    }
    content = json.dumps(puzzles, ensure_ascii=False)
    prompt = f"""Review each puzzle independently for missing information, ambiguous answers, unsupported hints, and whether its explanation supports the supplied answer. Do not assume images, tables, records, or facts that are not in the question. For math, calculate the answer yourself. Mark invalid if any necessary clue is missing or more than one reasonable answer exists. Keep array order and return one verdict for each input puzzle.
Puzzles: {content}"""
    started = time.perf_counter()
    response = await _client.chat(
        model=MODEL_NAME,
        messages=[
            {"role": "system", "content": "You are a strict puzzle quality reviewer. Judge only the supplied puzzle text."},
            {"role": "user", "content": prompt},
        ],
        format=schema,
        options={"temperature": 0, "num_predict": 100 * len(puzzles)},
        keep_alive="10m",
    )
    response_content = response.message.content if hasattr(response, "message") else response["message"]["content"]
    result = json.loads(response_content)
    reviews = result.get("reviews")
    if not isinstance(reviews, list) or len(reviews) != len(puzzles):
        raise ValueError("AI puzzle reviewer returned an incomplete result.")
    total_duration = getattr(response, "total_duration", 0) / 1_000_000_000
    prompt_duration = getattr(response, "prompt_eval_duration", 0) / 1_000_000_000
    generation_duration = getattr(response, "eval_duration", 0) / 1_000_000_000
    logger.info(
        "Ollama review timing wall=%.3fs server_total=%.3fs model_load=%.3fs "
        "prompt_eval=%.3fs generation=%.3fs prompt_tokens=%s output_tokens=%s puzzles=%d rejected=%d",
        time.perf_counter() - started,
        total_duration,
        getattr(response, "load_duration", 0) / 1_000_000_000,
        prompt_duration,
        generation_duration,
        getattr(response, "prompt_eval_count", None),
        getattr(response, "eval_count", None),
        len(puzzles),
        sum(item.get("valid") is not True for item in reviews),
    )
    return [item.get("valid") is True for item in reviews]
