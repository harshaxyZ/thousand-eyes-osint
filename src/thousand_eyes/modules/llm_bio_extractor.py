"""LLM bio extractor arm — extracts structured data from GitHub/Twitter bios.

Bios often contain rich data like:
  "Software Engineer at Google | Mumbai | Python | React"
  "🛸 Building @acme | Previously @big-co | PhD candidate"

Regex can't parse these reliably. This arm uses LLM to extract structured
fields: name, job_title, employer, location, email, website, tech_stack.
"""
from __future__ import annotations

import re

from ..http import Client
from ..llm_extract import _load_api_key, extract_fields
from ..models import Finding, ModuleResult


async def llm_bio_extractor(client: Client, seed: str) -> ModuleResult:
    """LLM-powered bio/about extraction from GitHub and Nitter profile pages."""
    if not seed or len(seed) < 2:
        return ModuleResult(skipped="llm_bio_extractor: no seed")

    if not _load_api_key():
        return ModuleResult(skipped="llm_bio_extractor: no llm api key")

    handle = seed.split("@")[0] if "@" in seed else seed
    handle = handle.strip()
    if not handle:
        return ModuleResult(skipped="llm_bio_extractor: empty handle")

    findings: list[Finding] = []

    # Platforms to try: (platform_key, url, display_name)
    sources = [
        ("github", f"https://github.com/{handle}", "GitHub"),
        ("nitter", f"https://nitter.net/{handle}", "Twitter/X"),
    ]

    fields = ["name", "job_title", "employer", "location", "email", "website", "tech_stack"]

    for _platform_key, url, platform_name in sources:
        try:
            r = await client.get(url)
            if r.status_code != 200 or not r.text or len(r.text) < 200:
                continue

            # Try to surface the bio/meta-description first; fall back to full text
            page_text = r.text
            m = re.search(
                r'<meta[^>]+name=["\']description["\'][^>]+content=["\'](.*?)["\']',
                page_text, re.I | re.S,
            )
            if m:
                bio_text = m.group(1) + "\n\n" + page_text[:2000]
            else:
                bio_text = page_text

            extracted = await extract_fields(
                client, bio_text, fields,
                context=f"{platform_name} profile for handle: {handle}",
            )
            if not extracted:
                continue

            # Simple fields with (field_name, data_class, tier)
            for field, data_class, tier in [
                ("name",      "name",     1),
                ("job_title", "role",     2),
                ("employer",  "employer", 2),
                ("location",  "location", 2),
                ("website",   "url",      1),
            ]:
                val = extracted.get(field)
                if val and isinstance(val, str) and val.lower() not in ("null", "none", ""):
                    findings.append(Finding(
                        kind="identity" if tier == 1 else "signal",
                        source="llm_bio_extractor",
                        title=f"{platform_name} LLM {field}: {val[:60]}",
                        url=url,
                        snippet=f"LLM extracted {field} from {platform_name} bio: {val}",
                        evidence="inferred", tier=tier,
                        data={"class": data_class, "value": val},
                    ))

            if extracted.get("email") and "@" in str(extracted["email"]):
                email_val = str(extracted["email"])
                findings.append(Finding(
                    kind="identity", source="llm_bio_extractor",
                    title=f"{platform_name} LLM email: {email_val[:60]}",
                    url=url,
                    snippet=f"LLM extracted email from {platform_name} bio: {email_val}",
                    evidence="inferred", tier=1,
                    data={"class": "email", "value": email_val},
                    emit_lead={"kind": "email", "value": email_val},
                ))

            tech = extracted.get("tech_stack")
            if isinstance(tech, list) and tech:
                tech_str = ", ".join(str(t) for t in tech[:8] if t)
                if tech_str:
                    findings.append(Finding(
                        kind="signal", source="llm_bio_extractor",
                        title=f"{platform_name} LLM tech stack: {tech_str[:60]}",
                        url=url,
                        snippet=f"LLM extracted tech stack from {platform_name} bio: {tech_str}",
                        evidence="inferred", tier=3,
                        data={"class": "tech_stack", "value": list(tech[:8])},
                    ))

        except Exception:
            continue

    if not findings:
        return ModuleResult(error=f"llm_bio_extractor: no data extracted for: {seed[:40]}")
    return ModuleResult(findings=findings)
