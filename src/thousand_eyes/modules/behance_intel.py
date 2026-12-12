"""Behance intelligence — creative portfolio profile.

Sources:
  1. behance.net/{handle} — og:title: "Name on Behance" → real name
     og:description → location, job title, bio
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


async def behance_intel(client: Client, seed: str) -> ModuleResult:
    """Behance: handle → real name + location + job title from og: tags."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="behance_intel: no handle")

    findings: list[Finding] = []

    try:
        resp = await client.get(
            "https://www.behance.net/" + handle,
            headers={
                "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                              "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Safari/537.36",
                "Accept-Language": "en-US,en;q=0.9",
            },
        )
        if resp.status_code == 404:
            return ModuleResult(error="behance_intel: @" + handle + " not found")
        if resp.status_code != 200:
            return ModuleResult(error="behance_intel: status " + str(resp.status_code))

        html = resp.text

        # og:title: "Name on Behance"
        def _og(prop: str) -> str:
            m = re.search(
                r'<meta[^>]+property=["\']' + re.escape(prop) + r'["\'][^>]+content=["\']([^"\']{1,200})["\']',
                html, re.IGNORECASE)
            if not m:
                m = re.search(
                    r'<meta[^>]+content=["\']([^"\']{1,200})["\'][^>]+property=["\']' + re.escape(prop) + r'["\']',
                    html, re.IGNORECASE)
            return m.group(1).strip() if m else ""

        og_title = _og("og:title")
        og_desc = _og("og:description")

        # Strip " on Behance" suffix variants
        real_name = re.sub(r'\s+on\s+Behance\s*$', '', og_title, flags=re.IGNORECASE)
        real_name = re.sub(r'\s*[-–|]\s*Behance.*$', '', real_name, flags=re.IGNORECASE).strip()
        if real_name.lower() == handle.lower() or "behance" in real_name.lower():
            real_name = ""

        bio = og_desc[:120] if og_desc else ""

        # Attempt to extract job title from bio ("Designer at Google, SF" → "Designer at Google")
        job_title = ""
        if bio:
            at_m = re.search(r'\b(\w[\w\s]+?(?:Designer|Developer|Artist|Director|Manager|Engineer|'
                             r'Photographer|Illustrator|Creative|Art)[\w\s]*?(?:\s+at\s+[\w\s]+)?)\b',
                             bio, re.IGNORECASE)
            if at_m:
                job_title = at_m.group(1).strip()[:80]

        if real_name:
            snippet_parts = ["name=" + real_name]
            if job_title:
                snippet_parts.append("title=" + job_title)
            if bio and len(bio) > 10:
                snippet_parts.append("bio=" + bio[:60])

            findings.append(Finding(
                kind="identity", source="behance_intel",
                title="Behance: @" + handle + " → " + real_name,
                url="https://www.behance.net/" + handle,
                snippet="Behance: " + " | ".join(snippet_parts),
                evidence="page_check", tier=1,
                data={"class": "identity", "platform": "behance",
                      "value": handle, "real_name": real_name,
                      "job_title": job_title, "bio": bio},
            ))
        else:
            findings.append(Finding(
                kind="account", source="behance_intel",
                title="Behance: @" + handle + " — account exists",
                url="https://www.behance.net/" + handle,
                snippet="Behance account @" + handle + " found (og:title=" + og_title[:60] + ")",
                evidence="page_check", tier=2,
                data={"class": "account", "platform": "behance", "value": handle},
            ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="behance_intel: no data for @" + handle)
    return ModuleResult(findings=findings)
