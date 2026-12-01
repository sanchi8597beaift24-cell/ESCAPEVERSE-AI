"""Environment-selected AI provider for local and hosted deployments."""

import asyncio
import os
from types import SimpleNamespace

import httpx
import ollama

AI_PROVIDER = os.getenv("AI_PROVIDER", "ollama").strip().lower()
if AI_PROVIDER not in {"ollama", "cloudflare", "builtin"}:
    raise RuntimeError("AI_PROVIDER must be 'ollama', 'cloudflare', or 'builtin'.")

OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "llama3.2:3b")
CLOUDFLARE_MODEL = os.getenv(
    "CLOUDFLARE_AI_MODEL", "@cf/meta/llama-3.1-8b-instruct-fast"
)
MODEL_NAME = (
    OLLAMA_MODEL if AI_PROVIDER == "ollama"
    else "built-in puzzle set" if AI_PROVIDER == "builtin"
    else CLOUDFLARE_MODEL
)
AI_TIMEOUT_SECONDS = float(
    os.getenv("AI_TIMEOUT_SECONDS", os.getenv("OLLAMA_TIMEOUT_SECONDS", "120"))
)
AI_CONNECT_TIMEOUT_SECONDS = float(
    os.getenv(
        "AI_CONNECT_TIMEOUT_SECONDS",
        os.getenv("OLLAMA_CONNECT_TIMEOUT_SECONDS", "5"),
    )
)

_ollama = ollama.AsyncClient(
    host=os.getenv("OLLAMA_HOST", "http://127.0.0.1:11434"),
    timeout=httpx.Timeout(
        AI_TIMEOUT_SECONDS, connect=AI_CONNECT_TIMEOUT_SECONDS
    ),
)


def provider_configuration():
    """Return non-secret configuration status for diagnostics and health output."""
    if AI_PROVIDER == "builtin":
        return {
            "provider": AI_PROVIDER,
            "model": MODEL_NAME,
            "configured": True,
        }
    if AI_PROVIDER == "ollama":
        return {
            "provider": AI_PROVIDER,
            "model": MODEL_NAME,
            "configured": True,
        }
    configured = bool(
        os.getenv("CLOUDFLARE_ACCOUNT_ID", "").strip()
        and os.getenv("CLOUDFLARE_API_TOKEN", "").strip()
    )
    return {
        "provider": AI_PROVIDER,
        "model": MODEL_NAME,
        "configured": configured,
    }


async def chat_completion(*, messages, format=None, options=None, keep_alive=None):
    """Call the configured provider and return a response-shaped object.

    Ollama remains the default and uses its existing structured-output contract.
    Workers AI accepts JSON mode rather than Ollama's full JSON Schema format;
    deterministic Python validation remains responsible for the schema details.
    """
    options = options or {}
    if AI_PROVIDER == "builtin":
        raise RuntimeError("Built-in puzzle mode does not make AI provider requests.")
    if AI_PROVIDER == "ollama":
        return await _ollama.chat(
            model=MODEL_NAME,
            messages=messages,
            format=format,
            options=options,
            keep_alive=keep_alive,
        )

    account_id = os.getenv("CLOUDFLARE_ACCOUNT_ID", "").strip()
    api_token = os.getenv("CLOUDFLARE_API_TOKEN", "").strip()
    if not account_id or not api_token:
        raise RuntimeError(
            "Cloudflare Workers AI is selected, but its account ID or API token is missing."
        )

    payload = {
        "messages": messages,
        "temperature": options.get("temperature", 0.55),
        "max_tokens": options.get("num_predict", 1024),
        "stream": False,
    }
    if format is not None:
        payload["response_format"] = {"type": "json_object"}

    url = (
        "https://api.cloudflare.com/client/v4/accounts/"
        f"{account_id}/ai/run/{MODEL_NAME}"
    )
    timeout = httpx.Timeout(
        AI_TIMEOUT_SECONDS, connect=AI_CONNECT_TIMEOUT_SECONDS
    )
    try:
        async with httpx.AsyncClient(timeout=timeout) as client:
            response = await client.post(
                url,
                headers={"Authorization": f"Bearer {api_token}"},
                json=payload,
            )
    except httpx.TimeoutException as error:
        raise TimeoutError("Cloudflare Workers AI request timed out.") from error
    response.raise_for_status()
    try:
        body = response.json()
    except ValueError as error:
        raise ValueError("Cloudflare Workers AI returned an invalid JSON response.") from error
    if not isinstance(body, dict):
        raise ValueError("Cloudflare Workers AI returned an invalid response object.")
    if body.get("success") is False:
        errors = body.get("errors") or []
        if not isinstance(errors, list):
            errors = []
        codes = ", ".join(
            str(item.get("code", "unknown"))
            for item in errors
            if isinstance(item, dict)
        )
        raise RuntimeError(
            "Cloudflare Workers AI rejected the request"
            + (f" (error codes: {codes})." if codes else ".")
        )

    result = body.get("result")
    if not isinstance(result, dict):
        raise ValueError("Cloudflare Workers AI returned an invalid result object.")
    content = result.get("response")
    if not isinstance(content, str) or not content.strip():
        raise ValueError("Cloudflare Workers AI returned no text response.")
    usage = result.get("usage") if isinstance(result, dict) else {}
    usage = usage if isinstance(usage, dict) else {}
    return SimpleNamespace(
        message=SimpleNamespace(content=content),
        eval_count=usage.get("completion_tokens"),
        prompt_eval_count=usage.get("prompt_tokens"),
        total_duration=0,
        prompt_eval_duration=0,
        eval_duration=0,
        load_duration=0,
    )


async def provider_health():
    """Probe local Ollama; report hosted-provider configuration without spending quota."""
    configuration = provider_configuration()
    if AI_PROVIDER == "builtin":
        return {
            "status": "ready",
            "models": [],
            "configured_model": MODEL_NAME,
        }
    if AI_PROVIDER == "cloudflare":
        return {
            "status": "configured" if configuration["configured"] else "misconfigured",
            "models": [],
            "configured_model": MODEL_NAME,
        }

    try:
        result = await asyncio.wait_for(_ollama.list(), timeout=4)
        models = [model.model for model in result.models]
        return {
            "status": "connected",
            "models": models,
            "configured_model": MODEL_NAME,
        }
    except Exception:
        return {
            "status": "disconnected",
            "models": [],
            "configured_model": MODEL_NAME,
        }
