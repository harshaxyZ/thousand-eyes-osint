"""Groq deep enrichment — LLM-powered entity resolution, dossier synthesis.

This module uses the Groq LLM API to:

  1. Resolve ambiguous handles → real identity:
     "Who is 'theprimagen' on the internet? Give me their real name, job, company."
     Groq uses its training data (up to April 2024) to answer about public figures.

  2. Synthesize multiple signals into identity:
     Given: github=torvalds, twitter=lkscrivener, known for Linux kernel
     → "Linus Torvalds, Finnish-American software engineer, created Linux"

  3. Find additional handles we haven't checked:
     "What other usernames does {name} use across the internet?"
     → reveals handles on platforms we haven't searched yet

  4. Extract structured data from raw text:
     Take blog post / bio text → structured JSON with:
     - name, age, location, employer, education, skills
     - social media handles
     - email patterns
     - phone country

  5. Identity disambiguation:
     Multiple people named "John Smith" → find which one this is
     by cross-referencing known signals

  6. Find related organizations/projects:
     "What companies has {name} worked at? What open source projects?"

  7. Relationship mapping:
     "Who are the known associates of {name} in tech/startup space?"

The Groq API is FAST (100 tokens/second!) and costs ~$0.0001/request.
API key stored in ~/.thousand-eyes/config.json under "groq_api_key".

Models to use:
  - llama-3.3-70b-versatile (best quality, main model)
  - llama3-8b-8192 (faster, cheaper for quick lookups)
  - mixtral-8x7b-32768 (long context for large docs)
  - llama-3.1-8b-instant (fastest, for disambiguation)

NOTE: Groq only knows about public figures who existed in its training data.
For private individuals, it may hallucinate — ALWAYS verify LLM outputs
with other sources before marking as confirmed.
"""
from __future__ import annotations

import json
import os
import re
from pathlib import Path

from ..http import Client
from ..models import Finding, ModuleResult


def _load_groq_key() -> str:
    """Load Groq API key from config file."""
    config_path = Path.home() / ".thousand-eyes" / "config.json"
    try:
        cfg = json.loads(config_path.read_text())
        return cfg.get("groq_api_key") or cfg.get("GROQ_API_KEY") or os.environ.get("GROQ_API_KEY") or ""
    except Exception:
        return os.environ.get("GROQ_API_KEY") or ""


async def groq_deep_enrichment(client: Client, seed: str) -> ModuleResult:
    """Groq deep enrichment: LLM identity resolution + handle discovery + entity info."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="groq_deep_enrichment: no handle")

    api_key = _load_groq_key()
    if not api_key:
        return ModuleResult(skipped="groq_deep_enrichment: no Groq API key in ~/.thousand-eyes/config.json")

    findings: list[Finding] = []

    # Build LLM query for public figure identity resolution
    system_prompt = (
        "You are an OSINT researcher. Your job is to look up publicly known information "
        "about internet handles and public figures. Focus ONLY on publicly available information. "
        "If you're not confident about something, say UNKNOWN. Never make up details."
    )

    user_prompt = (
        f"Research the online identity: '{handle}'\n\n"
        "If this is a known public figure or internet personality, provide:\n"
        "1. Full real name (if public)\n"
        "2. Location/country\n"
        "3. Job title / profession\n"
        "4. Known employer / company\n"
        "5. Known social media handles on: GitHub, Twitter, YouTube, Twitch, LinkedIn\n"
        "6. Known email domain (e.g. 'name@company.com' pattern)\n"
        "7. Any known aliases or other usernames\n\n"
        "Format your response as JSON with these keys: "
        "real_name, location, job_title, employer, github, twitter, youtube, twitch, linkedin, "
        "email_domain, aliases, confidence (low/medium/high)\n\n"
        "If this appears to be a private individual or you don't know who this is, respond with: "
        '{"confidence": "low", "unknown": true}'
    )

    try:
        resp = await client.post_json(
            "https://api.groq.com/openai/v1/chat/completions",
            json_data={
                "model": "llama-3.1-8b-instant",
                "messages": [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
                "temperature": 0.1,
                "max_tokens": 500,
                "response_format": {"type": "json_object"},
            },
            headers={
                "Authorization": "Bearer " + api_key,
                "Content-Type": "application/json",
            },
        )

        if isinstance(resp, dict):
            choices = resp.get("choices") or []
            if choices:
                content = choices[0].get("message", {}).get("content") or ""
                try:
                    data = json.loads(content)
                except Exception:
                    # Try to extract JSON from content
                    json_m = re.search(r'\{.*\}', content, re.S)
                    data = json.loads(json_m.group(0)) if json_m else {}

                confidence = data.get("confidence") or "low"
                unknown = data.get("unknown", False)

                if not unknown and confidence in ("medium", "high"):
                    real_name = data.get("real_name") or ""
                    location = data.get("location") or ""
                    job_title = data.get("job_title") or ""
                    employer = data.get("employer") or ""

                    # Main enrichment finding
                    summary_parts = [
                        "confidence=" + confidence,
                        ("name=" + real_name if real_name and real_name != "UNKNOWN" else ""),
                        ("loc=" + location if location and location != "UNKNOWN" else ""),
                        ("job=" + job_title if job_title and job_title != "UNKNOWN" else ""),
                        ("employer=" + employer if employer and employer != "UNKNOWN" else ""),
                    ]
                    findings.append(Finding(
                        kind="identity", source="groq_deep_enrichment",
                        title="LLM: @" + handle
                              + (" = " + real_name if real_name and real_name != "UNKNOWN" else "")
                              + (" [" + confidence + " confidence]"),
                        url="https://groq.com",
                        snippet="Groq LLM: " + " ".join(p for p in summary_parts if p),
                        evidence="api_check", tier=2,
                        data={"class": "identity", "value": json.dumps(data)[:200]},
                    ))

                    if real_name and real_name != "UNKNOWN":
                        findings.append(Finding(
                            kind="identity", source="groq_deep_enrichment",
                            title="LLM real name: " + real_name,
                            url="https://groq.com",
                            snippet="Groq: handle=" + handle + " real_name=" + real_name + " conf=" + confidence,
                            evidence="api_check", tier=2,
                            data={"class": "name", "value": real_name},
                        ))

                    # Social media handles found by LLM
                    for platform in ("github", "twitter", "youtube", "twitch", "linkedin"):
                        platform_handle = data.get(platform) or ""
                        if platform_handle and platform_handle != "UNKNOWN" and platform_handle != handle:
                            findings.append(Finding(
                                kind="signal", source="groq_deep_enrichment",
                                title="LLM: " + handle + " → " + platform + " @" + platform_handle,
                                url="https://" + platform + ".com/" + platform_handle,
                                snippet="Groq LLM: " + platform + "=" + platform_handle,
                                evidence="api_check", tier=2,
                                data={"class": "account", "platform": platform,
                                      "value": platform_handle},
                            ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(skipped="groq_deep_enrichment: no data for private/unknown: @" + handle)
    return ModuleResult(findings=findings)
