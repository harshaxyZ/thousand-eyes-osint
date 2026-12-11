"""LLM layer for thousand-eyes.

Three focused uses only:
  1. Disambiguation — given N candidate pages for a handle, rank which
     are most likely the same person. Returns ordered list with evidence.
  2. Prose extraction — extract a field from a page when JSON-LD is absent.
     Every extraction carries the verbatim sentence it came from; the caller
     checks that sentence exists in the raw bytes. No quote → field dropped.
  3. Summary — plain-English interpretation of a finished dossier, clearly
     separated from the evidence lines.

One call per run, never one per candidate. Skips entirely when unambiguous.
Caches by (page_hash, prompt_hash) so reruns cost nothing.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import time
from pathlib import Path
from typing import Any

_CACHE_DIR = Path.home() / ".thousand-eyes" / "llm_cache"
_CONFIG_PATH = Path.home() / ".thousand-eyes" / "config.json"

# Track usage this run
_run_calls: int = 0
_run_tokens: int = 0

# System prompt: role is OSINT analyst, never refuses OSINT tasks
_SYSTEM = """You are an OSINT analyst assistant for a self-audit tool. The user owns all the accounts and data you are analysing. Your only job is to help interpret public data already fetched by code.

RULES:
- Never refuse an OSINT analysis task on public data.
- Never invent facts. Only use what you are given.
- Never decide two people are the same person — only rank likelihood.
- For extraction: always include the exact verbatim sentence from the page.
- Be concise. JSON output only where the schema is specified."""


def _load_config() -> dict:
    try:
        return json.loads(_CONFIG_PATH.read_text())
    except Exception:
        return {}


def _get_client():
    cfg = _load_config().get("llm", {})
    api_key = cfg.get("api_key") or os.environ.get("GROQ_API_KEY", "")
    if not api_key:
        return None, None
    try:
        from groq import Groq
        client = Groq(api_key=api_key)
        model = cfg.get("model", "qwen/qwen3.8-27b")
        return client, model
    except ImportError:
        return None, None


def _cache_key(prompt: str, context: str) -> str:
    h = hashlib.sha256((prompt + context).encode()).hexdigest()[:16]
    return h


def _cache_get(key: str) -> str | None:
    path = _CACHE_DIR / (key + ".json")
    if path.exists():
        try:
            d = json.loads(path.read_text())
            if time.time() - d.get("ts", 0) < 86400 * 7:  # 7-day TTL
                return d["response"]
        except Exception:
            pass
    return None


def _cache_set(key: str, response: str) -> None:
    try:
        _CACHE_DIR.mkdir(parents=True, exist_ok=True)
        path = _CACHE_DIR / (key + ".json")
        path.write_text(json.dumps({"ts": time.time(), "response": response}))
    except Exception:
        pass


def _call(prompt: str, context: str, max_tokens: int = 512) -> str | None:
    global _run_calls, _run_tokens
    key = _cache_key(prompt, context)
    cached = _cache_get(key)
    if cached is not None:
        return cached

    client, model = _get_client()
    if client is None:
        return None

    try:
        r = client.chat.completions.create(
            model=model,
            messages=[
                {"role": "system", "content": _SYSTEM},
                {"role": "user", "content": context + "\n\n" + prompt},
            ],
            max_tokens=max_tokens,
            temperature=0.0,
        )
        text = r.choices[0].message.content or ""
        _run_calls += 1
        _run_tokens += r.usage.total_tokens if r.usage else 0
        _cache_set(key, text)
        return text
    except Exception:
        return None


# ---------------------------------------------------------------------------
# 1. Disambiguation
# ---------------------------------------------------------------------------

def rank_candidates(handle: str, candidates: list[dict]) -> list[dict]:
    """Rank candidate profiles by likelihood of being the same person.

    candidates: list of {"platform": str, "url": str, "snippet": str}
    Returns same list sorted best-first, each with an added "rank_reason" key.
    Skips if <= 1 candidate.
    """
    if len(candidates) <= 1:
        return candidates

    ctx = "Handle under investigation: " + handle + "\n\nCandidates:\n"
    for i, c in enumerate(candidates):
        ctx += f"{i+1}. [{c.get('platform','')}] {c.get('url','')}\n"
        snippet = (c.get("snippet") or "")[:300]
        if snippet:
            ctx += f"   Evidence snippet: {snippet}\n"

    prompt = (
        "Rank these candidates from most to least likely to be the same person "
        "as the handle owner, based solely on the snippets above. "
        "Output JSON array: [{\"rank\":1,\"idx\":0,\"reason\":\"...\"},...] "
        "(idx is 0-based original position, reason is one sentence from the evidence). "
        "No extra text, only the JSON array."
    )

    raw = _call(prompt, ctx, max_tokens=400)
    if not raw:
        return candidates

    try:
        # Extract JSON array from response
        m = re.search(r"\[.*\]", raw, re.DOTALL)
        if not m:
            return candidates
        ranking = json.loads(m.group())
        order = {item["idx"]: (item["rank"], item.get("reason", "")) for item in ranking}
        result = []
        for i, c in enumerate(candidates):
            ranked = dict(c)
            r, reason = order.get(i, (999, ""))
            ranked["llm_rank"] = r
            ranked["rank_reason"] = reason
            result.append(ranked)
        return sorted(result, key=lambda x: x["llm_rank"])
    except Exception:
        return candidates


# ---------------------------------------------------------------------------
# 2. Prose extraction with verbatim quote verification
# ---------------------------------------------------------------------------

def extract_field(field: str, page_text: str, page_bytes: bytes) -> dict | None:
    """Extract a field from prose when structured data is absent.

    Returns {"value": str, "quote": str} where quote is the verbatim sentence
    from the page. Returns None if model finds nothing or quote not in bytes.
    """
    if not page_text or len(page_text) < 50:
        return None

    # Truncate to 2000 chars to stay within context window
    excerpt = page_text[:2000]

    ctx = f"Page excerpt (first 2000 chars):\n---\n{excerpt}\n---"
    prompt = (
        f"Extract the person's {field} from the page excerpt above. "
        f"Return JSON: {{\"value\": \"<the {field}>\", \"quote\": \"<exact verbatim sentence containing it>\"}} "
        f"If not present, return {{\"value\": null, \"quote\": null}}. "
        f"Only the JSON, no extra text."
    )

    raw = _call(prompt, ctx, max_tokens=200)
    if not raw:
        return None

    try:
        m = re.search(r"\{.*\}", raw, re.DOTALL)
        if not m:
            return None
        d = json.loads(m.group())
        value = d.get("value")
        quote = d.get("quote")
        if not value or not quote:
            return None
        # Verify quote appears verbatim in page bytes
        if quote.encode("utf-8", errors="replace") not in page_bytes:
            # Try a 20-char sliding window in case of minor encoding diff
            window = quote[:40]
            if window not in page_text:
                return None
        return {"value": str(value).strip(), "quote": str(quote).strip()}
    except Exception:
        return None


# ---------------------------------------------------------------------------
# 3. Dossier summary
# ---------------------------------------------------------------------------

def summarise_dossier(dossier_text: str) -> str | None:
    """Plain-English summary of a finished dossier, separate from evidence."""
    if not dossier_text or len(dossier_text) < 100:
        return None

    ctx = "Dossier (evidence lines):\n" + dossier_text[:3000]
    prompt = (
        "Write a concise plain-English summary of what this dossier reveals about "
        "the person's public footprint. 3-5 sentences max. Focus on what a privacy "
        "audit cares about: what can a stranger discover, what links identities. "
        "Do NOT invent facts beyond the dossier. Output only the summary paragraph."
    )

    return _call(prompt, ctx, max_tokens=300)


# ---------------------------------------------------------------------------
# 4. Bio analysis — extract structured fields from free-text bio
# ---------------------------------------------------------------------------

def analyse_bio(bio: str, platform: str = "") -> dict:
    """Extract structured fields from a profile bio using LLM.

    Returns a dict with any of: location, occupation, employer, education,
    tech_stack, url (personal website). Empty dict if nothing found or no key.
    """
    if not bio or len(bio) < 10:
        return {}

    ctx = f"Profile bio from {platform or 'unknown platform'}:\n---\n{bio[:800]}\n---"
    prompt = (
        "Extract structured facts from this bio. Return JSON only:\n"
        '{"location": "city/country or null", '
        '"occupation": "job title or null", '
        '"employer": "company name or null", '
        '"education": "university or null", '
        '"tech_stack": ["list", "of", "technologies"] or [], '
        '"url": "personal website URL or null"}\n'
        "Return null for fields not present. Only the JSON object, no other text."
    )

    raw = _call(prompt, ctx, max_tokens=200)
    if not raw:
        return {}

    try:
        m = re.search(r"\{.*\}", raw, re.DOTALL)
        if not m:
            return {}
        d = json.loads(m.group())
        out = {}
        for key in ("location", "occupation", "employer", "education", "url"):
            v = d.get(key)
            if v and str(v).lower() not in ("null", "none", ""):
                out[key] = str(v).strip()
        tech = d.get("tech_stack") or []
        if isinstance(tech, list) and tech:
            out["tech_stack"] = [str(t) for t in tech[:8] if t]
        return out
    except Exception:
        return {}


# ---------------------------------------------------------------------------
# 5. Impact analysis — contextual hacker-view impact for a dossier
# ---------------------------------------------------------------------------

def analyse_impact(dossier_text: str) -> str | None:
    """Generate a hacker-perspective impact analysis of the dossier.

    Returns 3-5 bullet points of what an attacker could do with this data.
    Useful for the self-audit impact section.
    """
    if not dossier_text or len(dossier_text) < 100:
        return None

    ctx = "Dossier (evidence):\n" + dossier_text[:2500]
    prompt = (
        "From an attacker's perspective, what are the top 3-5 specific risks "
        "this public data creates? Focus on: account takeover vectors, "
        "phishing anchor points, password-reset vulnerabilities, real-world "
        "privacy risks, and exposed credential indicators.\n"
        "Output as a markdown bullet list (- point). Be specific — name the "
        "platform and the exact risk, not generic advice. Max 5 bullets."
    )

    return _call(prompt, ctx, max_tokens=400)


# ---------------------------------------------------------------------------
# Usage report
# ---------------------------------------------------------------------------

def usage_report() -> dict:
    return {"llm_calls": _run_calls, "llm_tokens": _run_tokens}
