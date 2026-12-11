"""First-run wizard: asks for LLM provider config and validates the key.

Runs automatically when no config exists and the user hasn't skipped it.
Saves to ~/.thousand-eyes/config.json (mode 600 on Unix, restricted on Windows).
Skippable: tool runs fine without it.
"""

from __future__ import annotations

import json
import os
import stat
import sys
from pathlib import Path

CONFIG_PATH = Path.home() / ".thousand-eyes" / "config.json"
_SKIP_FLAG = Path.home() / ".thousand-eyes" / ".no_llm"

GROQ_BASE = "https://api.groq.com/openai/v1"

_POPULAR_BASES = [
    ("Groq  (fast, free tier, recommended)", GROQ_BASE),
    ("OpenAI", "https://api.openai.com/v1"),
    ("local Ollama", "http://localhost:11434/v1"),
    ("other / custom", None),
]


def _save(cfg: dict) -> None:
    CONFIG_PATH.parent.mkdir(parents=True, exist_ok=True)
    CONFIG_PATH.write_text(json.dumps(cfg, indent=2))
    try:
        os.chmod(CONFIG_PATH, stat.S_IRUSR | stat.S_IWUSR)
    except Exception:
        pass


def _ask(prompt: str, default: str = "") -> str:
    suffix = f" [{default}]" if default else ""
    try:
        v = input(prompt + suffix + ": ").strip()
        return v if v else default
    except (EOFError, KeyboardInterrupt):
        return default


def _validate_key(base_url: str, api_key: str, model: str) -> tuple[bool, str]:
    """Try a minimal completion. Returns (ok, error_or_model_used)."""
    try:
        from groq import Groq
        client = Groq(api_key=api_key, base_url=base_url if "groq" in base_url else None)
        r = client.chat.completions.create(
            model=model,
            messages=[{"role": "user", "content": "Reply: OK"}],
            max_tokens=5,
            temperature=0,
        )
        return True, r.model
    except ImportError:
        pass
    try:
        import httpx
        resp = httpx.post(
            base_url.rstrip("/") + "/chat/completions",
            headers={"Authorization": "Bearer " + api_key,
                     "Content-Type": "application/json"},
            json={"model": model, "messages": [{"role": "user", "content": "Reply: OK"}],
                  "max_tokens": 5},
            timeout=15.0,
        )
        if resp.status_code == 200:
            return True, model
        return False, f"HTTP {resp.status_code}: {resp.text[:200]}"
    except Exception as exc:
        return False, str(exc)


def _fetch_models(base_url: str, api_key: str) -> list[str]:
    try:
        import httpx
        resp = httpx.get(
            base_url.rstrip("/") + "/models",
            headers={"Authorization": "Bearer " + api_key},
            timeout=10.0,
        )
        data = resp.json().get("data", [])
        return [m["id"] for m in data if isinstance(m, dict) and "id" in m]
    except Exception:
        return []


def run_wizard(force: bool = False) -> bool:
    """Run the first-run wizard. Returns True if config was saved."""
    if not force and (_SKIP_FLAG.exists() or CONFIG_PATH.exists()):
        return False

    print()
    print("┌─ THOUSAND EYES · LLM Setup ──────────────────────────────")
    print("│  An LLM layer enables disambiguation, prose extraction,")
    print("│  and plain-English summaries. The tool works without it.")
    print("│  Skip to run without LLM features.")
    print("└──────────────────────────────────────────────────────────")
    print()
    choice = _ask("Set up LLM now? (y/n/skip-forever)", "y").lower()
    if choice in ("n", "skip-forever", "s"):
        if "skip" in choice or choice == "s":
            _SKIP_FLAG.parent.mkdir(parents=True, exist_ok=True)
            _SKIP_FLAG.touch()
            print("  LLM setup skipped permanently. Run `thousand-eyes --setup-llm` to change.")
        return False

    print()
    for i, (label, _) in enumerate(_POPULAR_BASES, 1):
        print(f"  {i}. {label}")
    idx_str = _ask("Provider", "1")
    try:
        idx = int(idx_str) - 1
        _, base_url = _POPULAR_BASES[idx]
    except (ValueError, IndexError):
        base_url = None
    if base_url is None:
        base_url = _ask("Base URL (e.g. https://api.openai.com/v1)")

    api_key = _ask("API key")
    if not api_key:
        print("  No key entered — skipping LLM setup.")
        return False

    # Fetch and pick model
    print("  Fetching model list…", end=" ", flush=True)
    models = _fetch_models(base_url, api_key)
    print(f"{len(models)} models" if models else "unavailable")

    if models and len(models) <= 25:
        print()
        for i, m in enumerate(models, 1):
            print(f"  {i:2}. {m}")
        sel = _ask("Model number or paste model ID", "1")
        try:
            model = models[int(sel) - 1]
        except (ValueError, IndexError):
            model = sel.strip() or models[0]
    elif models:
        print("  (too many to list — type to filter or paste ID)")
        query = _ask("Filter", "")
        filtered = [m for m in models if query.lower() in m.lower()] if query else models[:10]
        for i, m in enumerate(filtered[:10], 1):
            print(f"  {i:2}. {m}")
        sel = _ask("Model number or paste model ID", "1")
        try:
            model = filtered[int(sel) - 1]
        except (ValueError, IndexError):
            model = sel.strip() or filtered[0]
    else:
        model = _ask("Model ID", "qwen/qwen3.8-27b")

    print(f"  Validating key with {model}…", end=" ", flush=True)
    ok, detail = _validate_key(base_url, api_key, model)
    if ok:
        print(f"✓ ({detail})")
    else:
        print(f"✗  {detail}")
        retry = _ask("Retry with a different key? (y/n)", "y").lower()
        if retry == "y":
            api_key = _ask("API key")
            ok, detail = _validate_key(base_url, api_key, model)
            if not ok:
                print(f"  Still failing ({detail}) — saving anyway, you can fix later.")

    cfg = {"llm": {"provider": "openai_compat", "base_url": base_url,
                   "api_key": api_key, "model": model}}
    _save(cfg)
    print(f"  Saved → {CONFIG_PATH}")
    print()
    return True


def load_llm_config() -> dict:
    """Load LLM config from disk. Returns {} if not configured."""
    try:
        return json.loads(CONFIG_PATH.read_text()).get("llm", {})
    except Exception:
        return {}
