"""LLM profile scraper — Groq LLM enriches Instagram and LinkedIn profiles.

When normal scraping returns a wall of JS or a login redirect, this arm fetches
the raw HTML and passes it to Groq's Llama-3.3-70B for structured extraction.

Instagram extraction: full name, bio, email, website, post count, follower count.
LinkedIn extraction:  name, job title, company, location.

Both platforms block automated scrapers aggressively; LLM extraction works on
whatever HTML is actually returned (OG tags, JSON-LD, embedded scripts) rather
than relying on a stable DOM selector.

Config: ~/.thousand-eyes/config.json → groq_api_key
"""
from __future__ import annotations

import json
import os
import re

from ..http import Client
from ..models import Finding, ModuleResult


def _load_groq_key() -> str:
    """Load Groq API key from config file."""
    config_path = os.path.join(os.path.expanduser("~"), ".thousand-eyes", "config.json")
    try:
        with open(config_path, encoding="utf-8") as f:
            config = json.load(f)
        return config.get("groq_api_key") or config.get("groq_key") or ""
    except Exception:
        return ""


async def _groq_extract(client: Client, groq_key: str, html: str, prompt: str) -> dict:
    """Send HTML snippet to Groq and parse JSON response."""
    truncated = html[:8000]
    try:
        resp = await client.get(
            "https://api.groq.com/openai/v1/chat/completions",
            method="POST",
            headers={
                "Authorization": "Bearer " + groq_key,
                "Content-Type": "application/json",
            },
            json_body={
                "model": "llama-3.3-70b-versatile",
                "messages": [{"role": "user", "content": prompt + "\n\nHTML:\n" + truncated}],
                "max_tokens": 500,
            },
        )
        if resp.status_code != 200:
            return {}
        data = resp.json()
        content = data.get("choices", [{}])[0].get("message", {}).get("content", "")
        # Find the first JSON object in the response
        m = re.search(r'\{[^{}]*\}', content, re.DOTALL)
        if m:
            return json.loads(m.group(0))
    except Exception:
        pass
    return {}


async def llm_profile_scraper(client: Client, seed: str) -> ModuleResult:
    """Groq LLM enriches Instagram and LinkedIn profiles when normal scraping fails."""
    if not seed or len(seed) < 2:
        return ModuleResult(skipped="llm_profile_scraper: no seed")

    groq_key = _load_groq_key()
    if not groq_key:
        return ModuleResult(skipped="llm_profile_scraper: no groq_api_key in config")

    findings: list[Finding] = []

    # --- Instagram ---
    ig_html = ""
    try:
        ig_resp = await client.get("https://www.instagram.com/" + seed + "/")
        if ig_resp.status_code == 200:
            ig_html = ig_resp.text or ""
    except Exception:
        pass

    if ig_html and len(ig_html) > 200:
        ig_prompt = (
            'Extract from this Instagram profile HTML: '
            '1) Full real name, 2) Bio text, 3) Any email addresses, '
            '4) Any website URLs, 5) Post count, 6) Follower count. '
            'Return JSON only: {"name": str, "bio": str, "email": str|null, '
            '"website": str|null, "posts": int|null, "followers": int|null}'
        )
        ig_data = await _groq_extract(client, groq_key, ig_html, ig_prompt)
        if ig_data:
            if ig_data.get("name") and isinstance(ig_data["name"], str):
                findings.append(Finding(
                    kind="identity", source="llm_profile_scraper",
                    title="Instagram name: " + ig_data["name"][:60],
                    url="https://www.instagram.com/" + seed + "/",
                    snippet="Groq LLM extracted Instagram name: " + ig_data["name"],
                    evidence="inferred", tier=1,
                    data={"class": "name", "value": ig_data["name"]},
                ))
            if ig_data.get("bio") and isinstance(ig_data["bio"], str):
                findings.append(Finding(
                    kind="signal", source="llm_profile_scraper",
                    title="Instagram bio: " + ig_data["bio"][:60],
                    url="https://www.instagram.com/" + seed + "/",
                    snippet="Groq LLM extracted Instagram bio: " + ig_data["bio"][:200],
                    evidence="inferred", tier=2,
                    data={"class": "bio", "value": ig_data["bio"]},
                ))
            if ig_data.get("email") and "@" in str(ig_data["email"]):
                findings.append(Finding(
                    kind="identity", source="llm_profile_scraper",
                    title="Instagram email: " + str(ig_data["email"])[:60],
                    url="https://www.instagram.com/" + seed + "/",
                    snippet="Groq LLM extracted email from Instagram: " + str(ig_data["email"]),
                    evidence="inferred", tier=1,
                    data={"class": "email", "value": ig_data["email"]},
                    emit_lead={"kind": "email", "value": ig_data["email"]},
                ))
            if ig_data.get("website") and isinstance(ig_data["website"], str):
                findings.append(Finding(
                    kind="signal", source="llm_profile_scraper",
                    title="Instagram website: " + ig_data["website"][:60],
                    url=ig_data["website"],
                    snippet="Groq LLM extracted website from Instagram: " + ig_data["website"],
                    evidence="inferred", tier=1,
                    data={"class": "url", "value": ig_data["website"]},
                ))
            if ig_data.get("followers") and isinstance(ig_data["followers"], int):
                findings.append(Finding(
                    kind="signal", source="llm_profile_scraper",
                    title="Instagram followers: " + str(ig_data["followers"]),
                    url="https://www.instagram.com/" + seed + "/",
                    snippet="Groq LLM extracted follower count: " + str(ig_data["followers"]),
                    evidence="inferred", tier=3,
                    data={"class": "stat", "key": "followers", "value": ig_data["followers"]},
                ))

    # --- LinkedIn ---
    li_html = ""
    try:
        li_resp = await client.get("https://www.linkedin.com/in/" + seed + "/")
        if li_resp.status_code == 200:
            li_html = li_resp.text or ""
    except Exception:
        pass

    if li_html and len(li_html) > 200:
        li_prompt = (
            'Extract from this LinkedIn profile HTML: '
            '1) Full real name, 2) Job title, 3) Company/employer, 4) Location. '
            'Return JSON only: {"name": str, "title": str|null, '
            '"company": str|null, "location": str|null}'
        )
        li_data = await _groq_extract(client, groq_key, li_html, li_prompt)
        if li_data:
            if li_data.get("name") and isinstance(li_data["name"], str):
                findings.append(Finding(
                    kind="identity", source="llm_profile_scraper",
                    title="LinkedIn name: " + li_data["name"][:60],
                    url="https://www.linkedin.com/in/" + seed + "/",
                    snippet="Groq LLM extracted LinkedIn name: " + li_data["name"],
                    evidence="inferred", tier=1,
                    data={"class": "name", "value": li_data["name"]},
                ))
            if li_data.get("title") and isinstance(li_data["title"], str):
                findings.append(Finding(
                    kind="signal", source="llm_profile_scraper",
                    title="LinkedIn title: " + li_data["title"][:60],
                    url="https://www.linkedin.com/in/" + seed + "/",
                    snippet="Groq LLM extracted LinkedIn job title: " + li_data["title"],
                    evidence="inferred", tier=2,
                    data={"class": "role", "value": li_data["title"]},
                ))
            if li_data.get("company") and isinstance(li_data["company"], str):
                findings.append(Finding(
                    kind="signal", source="llm_profile_scraper",
                    title="LinkedIn company: " + li_data["company"][:60],
                    url="https://www.linkedin.com/in/" + seed + "/",
                    snippet="Groq LLM extracted LinkedIn company: " + li_data["company"],
                    evidence="inferred", tier=2,
                    data={"class": "employer", "value": li_data["company"]},
                ))
            if li_data.get("location") and isinstance(li_data["location"], str):
                findings.append(Finding(
                    kind="signal", source="llm_profile_scraper",
                    title="LinkedIn location: " + li_data["location"][:60],
                    url="https://www.linkedin.com/in/" + seed + "/",
                    snippet="Groq LLM extracted LinkedIn location: " + li_data["location"],
                    evidence="inferred", tier=2,
                    data={"class": "location", "value": li_data["location"]},
                ))

    if not findings:
        return ModuleResult(error="llm_profile_scraper: no data extracted for: " + seed[:40])
    return ModuleResult(findings=findings)
