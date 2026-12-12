"""LLM-powered field extraction from HTML pages.

Used when regex/structured parsing fails: paste the page text into the LLM
and ask it to extract specific fields. Falls back gracefully when the LLM
is unavailable (no API key, rate limit, etc.).

The core design constraint: ALL functions return empty/None when no API key
is configured. This means tests with a mock client and no key pass silently.
"""
from __future__ import annotations

import json
import os
import re

from .http import Client

GROQ_URL = "https://api.groq.com/openai/v1/chat/completions"
GROQ_MODEL = "llama-3.3-70b-versatile"


def _load_api_key() -> str:
    """Load API key from config file or environment variable.

    Checks:
      1. ~/.thousand-eyes/config.json  → groq_api_key | llm_api_key | groq_key
      2. ~/.config/thousand-eyes/config.json  (same keys)
      3. GROQ_API_KEY environment variable
    """
    paths = [
        os.path.expanduser("~/.thousand-eyes/config.json"),
        os.path.expanduser("~/.config/thousand-eyes/config.json"),
    ]
    for p in paths:
        try:
            with open(p, encoding="utf-8") as f:
                d = json.load(f)
            key = d.get("groq_api_key") or d.get("llm_api_key") or d.get("groq_key") or ""
            if key:
                return str(key).strip()
        except Exception:
            pass
    return os.environ.get("GROQ_API_KEY", "")


async def call_llm(client: Client, prompt: str) -> str:
    """Call the Groq LLM API with a single-turn prompt.

    Returns the model's text response, or "" on any failure (no key,
    network error, non-200 status, parse error, etc.).

    Never raises.
    """
    key = _load_api_key()
    if not key:
        return ""
    try:
        r = await client.get(
            GROQ_URL,
            method="POST",
            headers={
                "Authorization": f"Bearer {key}",
                "Content-Type": "application/json",
            },
            json_body={
                "model": GROQ_MODEL,
                "messages": [{"role": "user", "content": prompt}],
                "max_tokens": 500,
                "temperature": 0,
            },
            cache=False,
        )
        if r.status_code != 200:
            return ""
        d = r.json() or {}
        return (d.get("choices") or [{}])[0].get("message", {}).get("content", "") or ""
    except Exception:
        return ""


async def extract_fields(
    client: Client,
    page_text: str,
    fields: list[str],
    context: str = "",
) -> dict:
    """Extract named fields from page text using the Groq LLM.

    Args:
        client:    Async HTTP client (the same one used by all arms).
        page_text: Raw page text. Truncated to 3000 chars internally.
        fields:    Field names to extract, e.g. ["name", "employer", "city"].
        context:   Optional hint for the LLM (e.g. "GitHub profile for torvalds").

    Returns:
        A dict mapping field names to extracted string values.
        Returns {} on any failure (no key, LLM error, bad JSON, etc.).

    The function never raises.
    """
    if not page_text or not fields:
        return {}
    # Short-circuit before making any HTTP call when key is absent —
    # this is the fast path that lets the test suite pass without network access.
    key = _load_api_key()
    if not key:
        return {}

    truncated = page_text[:3000]
    fields_str = ", ".join(fields)

    ctx_line = f"Context: {context}\n\n" if context else ""
    prompt = (
        "You are an OSINT extraction assistant. "
        "Extract the following fields from this web page text.\n"
        "Return ONLY a JSON object with the requested fields. "
        "If a field is not found, omit it from the JSON.\n"
        "DO NOT invent data. Only extract what is explicitly stated.\n\n"
        f"Fields to extract: {fields_str}\n\n"
        f"{ctx_line}"
        f"Page text:\n{truncated}\n\n"
        "Respond with ONLY valid JSON, no explanation."
    )

    raw = await call_llm(client, prompt)
    if not raw:
        return {}

    # Try parsing the whole response as JSON first
    try:
        result = json.loads(raw)
        if isinstance(result, dict):
            return result
    except Exception:
        pass

    # Fall back to extracting a JSON object from prose
    try:
        m = re.search(r"\{.*\}", raw, re.DOTALL)
        if m:
            result = json.loads(m.group())
            if isinstance(result, dict):
                return result
    except Exception:
        pass

    return {}
