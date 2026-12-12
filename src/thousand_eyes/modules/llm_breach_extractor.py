"""LLM breach mention extractor — identifies breach metadata from paste sites.

For pages returning unstructured text with potential breach data mentions,
uses LLM to identify:
  - breach_source: name of the breached site/service
  - year: year of the breach (if stated)
  - fields_leaked: data types exposed (email, username, IP address, etc.)

IMPORTANT: This module NEVER extracts actual passwords, hashes, or credential
values — only metadata that informs the user of their exposure risk.
"""
from __future__ import annotations

import json
import re

from ..http import Client
from ..llm_extract import _load_api_key, call_llm
from ..models import Finding, ModuleResult


async def llm_breach_extractor(client: Client, seed: str) -> ModuleResult:
    """LLM-powered breach mention detection from public paste aggregators."""
    if not seed or "@" not in seed:
        return ModuleResult(skipped="llm_breach_extractor: requires email seed")

    if not _load_api_key():
        return ModuleResult(skipped="llm_breach_extractor: no llm api key")

    email = seed.strip()
    findings: list[Finding] = []

    # psbdmp.ws is a keyless public paste search aggregator
    paste_sources = [
        (f"https://psbdmp.ws/api/search/{email.replace('@', '%40')}", "psbdmp"),
    ]

    for url, source_name in paste_sources:
        try:
            r = await client.get(url)
            if r.status_code != 200 or not r.text or len(r.text) < 50:
                continue

            page_text = r.text[:4000]

            prompt = (
                "You are an OSINT breach analyst. "
                "Analyze this paste site search result for the email address.\n"
                "Identify any breach data mentions. "
                "For each breach found, extract ONLY metadata — never passwords or hashes:\n"
                "  - breach_source: name of the breached site or service\n"
                "  - year: year of the breach (if mentioned, else null)\n"
                "  - fields_leaked: list of data types exposed "
                "(email, username, IP address, phone, etc.) — NEVER passwords or hashes\n\n"
                "Return a JSON array: "
                '[{"breach_source": str, "year": str|null, "fields_leaked": [str]}]\n'
                "If no breaches are found, return [].\n"
                "ONLY valid JSON, no explanation.\n\n"
                f"Search results for {email}:\n{page_text}"
            )

            raw = await call_llm(client, prompt)
            if not raw:
                continue

            breaches: list = []
            try:
                breaches = json.loads(raw)
            except Exception:
                m = re.search(r"\[.*\]", raw, re.DOTALL)
                if m:
                    try:
                        breaches = json.loads(m.group())
                    except Exception:
                        pass

            if not isinstance(breaches, list):
                continue

            for breach in breaches[:10]:
                if not isinstance(breach, dict):
                    continue
                src = str(breach.get("breach_source") or "").strip()
                if not src:
                    continue
                year = str(breach.get("year") or "").strip()
                raw_fields = breach.get("fields_leaked") or []
                leaked_fields: list[str] = (
                    [str(f) for f in raw_fields if f]
                    if isinstance(raw_fields, list)
                    else []
                )

                label = src + (f" ({year})" if year else "")
                fields_str = ", ".join(leaked_fields) if leaked_fields else "unknown"

                findings.append(Finding(
                    kind="breach", source="llm_breach_extractor",
                    title=f"Breach mention: {label}",
                    url=url,
                    snippet=f"LLM found breach mention: {src} — leaked: {fields_str}",
                    evidence="inferred", tier=2,
                    data={
                        "class": "breach",
                        "breach_source": src,
                        "year": year,
                        "fields_leaked": leaked_fields,
                    },
                ))

        except Exception:
            continue

    if not findings:
        return ModuleResult(error=f"llm_breach_extractor: no breach data found for: {seed[:40]}")
    return ModuleResult(findings=findings)
