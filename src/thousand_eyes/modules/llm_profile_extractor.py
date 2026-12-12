"""LLM profile extractor arm — tries personal websites for handle/email seeds.

Fetches the most likely personal websites (handle.com, handle.io, handle.me,
handle.dev) and uses LLM field extraction to pull structured profile data from
pages that resist normal DOM/regex parsing.

Fields extracted: name, job_title, employer, city, social_links, email.
"""
from __future__ import annotations

from ..http import Client
from ..llm_extract import _load_api_key, extract_fields
from ..models import Finding, ModuleResult


async def llm_profile_extractor(client: Client, seed: str) -> ModuleResult:
    """LLM-powered personal website extraction for handle or email seeds."""
    if not seed or len(seed) < 2:
        return ModuleResult(skipped="llm_profile_extractor: no seed")

    # Short-circuit before any HTTP calls when no API key is configured.
    if not _load_api_key():
        return ModuleResult(skipped="llm_profile_extractor: no llm api key")

    handle = seed.split("@")[0] if "@" in seed else seed
    handle = handle.strip().lower()
    if not handle:
        return ModuleResult(skipped="llm_profile_extractor: empty handle")

    findings: list[Finding] = []

    for domain in [f"{handle}.com", f"{handle}.io", f"{handle}.me", f"{handle}.dev"]:
        url = f"https://{domain}"
        try:
            r = await client.get(url)
            if r.status_code != 200 or not r.text or len(r.text) < 500:
                continue

            fields = ["name", "job_title", "employer", "city", "social_links", "email"]
            extracted = await extract_fields(
                client, r.text, fields,
                context=f"Personal website for handle: {handle}",
            )
            if not extracted:
                continue

            if extracted.get("name") and isinstance(extracted["name"], str):
                findings.append(Finding(
                    kind="identity", source="llm_profile_extractor",
                    title=f"Personal site name: {extracted['name'][:60]}",
                    url=url,
                    snippet=f"LLM extracted name from {domain}: {extracted['name']}",
                    evidence="inferred", tier=1,
                    data={"class": "name", "value": extracted["name"]},
                ))

            if extracted.get("job_title") and isinstance(extracted["job_title"], str):
                findings.append(Finding(
                    kind="signal", source="llm_profile_extractor",
                    title=f"Personal site job: {extracted['job_title'][:60]}",
                    url=url,
                    snippet=f"LLM extracted job title from {domain}: {extracted['job_title']}",
                    evidence="inferred", tier=2,
                    data={"class": "role", "value": extracted["job_title"]},
                ))

            if extracted.get("employer") and isinstance(extracted["employer"], str):
                findings.append(Finding(
                    kind="signal", source="llm_profile_extractor",
                    title=f"Personal site employer: {extracted['employer'][:60]}",
                    url=url,
                    snippet=f"LLM extracted employer from {domain}: {extracted['employer']}",
                    evidence="inferred", tier=2,
                    data={"class": "employer", "value": extracted["employer"]},
                ))

            if extracted.get("city") and isinstance(extracted["city"], str):
                findings.append(Finding(
                    kind="signal", source="llm_profile_extractor",
                    title=f"Personal site city: {extracted['city'][:60]}",
                    url=url,
                    snippet=f"LLM extracted city from {domain}: {extracted['city']}",
                    evidence="inferred", tier=2,
                    data={"class": "location", "value": extracted["city"]},
                ))

            if extracted.get("email") and "@" in str(extracted["email"]):
                findings.append(Finding(
                    kind="identity", source="llm_profile_extractor",
                    title=f"Personal site email: {str(extracted['email'])[:60]}",
                    url=url,
                    snippet=f"LLM extracted email from {domain}: {extracted['email']}",
                    evidence="inferred", tier=1,
                    data={"class": "email", "value": str(extracted["email"])},
                    emit_lead={"kind": "email", "value": str(extracted["email"])},
                ))

            links = extracted.get("social_links")
            if isinstance(links, list):
                for link in links[:5]:
                    if isinstance(link, str) and link.startswith("http"):
                        findings.append(Finding(
                            kind="signal", source="llm_profile_extractor",
                            title=f"Personal site social: {link[:60]}",
                            url=link,
                            snippet=f"LLM extracted social link from {domain}: {link}",
                            evidence="inferred", tier=2,
                            data={"class": "url", "value": link},
                        ))
            elif isinstance(links, str) and links.startswith("http"):
                findings.append(Finding(
                    kind="signal", source="llm_profile_extractor",
                    title=f"Personal site social: {links[:60]}",
                    url=links,
                    snippet=f"LLM extracted social link from {domain}: {links}",
                    evidence="inferred", tier=2,
                    data={"class": "url", "value": links},
                ))

            if findings:
                # Data found on this domain — stop trying further TLDs.
                break

        except Exception:
            continue

    if not findings:
        return ModuleResult(error=f"llm_profile_extractor: no data extracted for: {seed[:40]}")
    return ModuleResult(findings=findings)
