"""VK (VKontakte) intelligence — Russian social network profile.

Sources:
  1. vk.com/{handle} — og:title for real name (Russian + English transliteration)
     og:description for location, age, brief info
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


def _og(html: str, prop: str) -> str:
    m = re.search(
        r'<meta[^>]+property=["\']' + re.escape(prop) + r'["\'][^>]+content=["\']([^"\']{1,300})["\']',
        html, re.IGNORECASE)
    if not m:
        m = re.search(
            r'<meta[^>]+content=["\']([^"\']{1,300})["\'][^>]+property=["\']' + re.escape(prop) + r'["\']',
            html, re.IGNORECASE)
    return m.group(1).strip() if m else ""


async def vk_intel(client: Client, seed: str) -> ModuleResult:
    """VK: profile page og:title (real name, Cyrillic + Latin) + og:description (location, age)."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="vk_intel: no handle")

    findings: list[Finding] = []

    try:
        resp = await client.get(
            "https://vk.com/" + handle,
            headers={
                # Russian-compatible User-Agent to avoid redirects
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                              "AppleWebKit/537.36 (KHTML, like Gecko) "
                              "Chrome/120.0.0.0 Safari/537.36",
                "Accept-Language": "ru-RU,ru;q=0.9,en-US;q=0.8,en;q=0.7",
                "Accept": "text/html,application/xhtml+xml",
            },
        )
        if resp.status_code == 404:
            return ModuleResult(error="vk_intel: @" + handle + " not found")
        if resp.status_code != 200:
            return ModuleResult(error="vk_intel: status " + str(resp.status_code))

        html = resp.text
        og_title = _og(html, "og:title")
        og_desc = _og(html, "og:description")

        # VK og:title is usually just the person's name or "Name | VK"
        real_name = re.sub(r'\s*\|\s*VK.*$', '', og_title, flags=re.IGNORECASE).strip()
        real_name = re.sub(r'\s*[-–]\s*VK.*$', '', real_name, flags=re.IGNORECASE).strip()
        # Skip if it's literally "VK" or matches the handle
        if real_name.lower() in ("vk", handle.lower(), ""):
            real_name = ""

        description = og_desc[:150] if og_desc else ""

        # Try to extract location from description
        # VK descriptions often contain city name or age
        location = ""
        if description:
            # Try to find a city/location mention
            loc_patterns = [
                r'(?:City|город|г\.|Location)[\s:]+([^\n,]{3,40})',
                r'([A-Z][a-zA-Z\s]{3,30}),\s*(?:Russia|РФ|Россия)',
            ]
            for pat in loc_patterns:
                loc_m = re.search(pat, description, re.IGNORECASE)
                if loc_m:
                    location = loc_m.group(1).strip()[:50]
                    break

        if real_name:
            snippet_parts = ["name=" + real_name]
            if location:
                snippet_parts.append("location=" + location)
            if description and len(description) > 5:
                snippet_parts.append("desc=" + description[:60])

            findings.append(Finding(
                kind="identity", source="vk_intel",
                title="VK: @" + handle + " → " + real_name,
                url="https://vk.com/" + handle,
                snippet="VK: " + " | ".join(snippet_parts),
                evidence="page_check", tier=1,
                data={"class": "identity", "platform": "vk",
                      "value": handle, "real_name": real_name,
                      "location": location, "bio": description},
            ))
            if location:
                findings.append(Finding(
                    kind="identity", source="vk_intel",
                    title="VK location: " + location,
                    url="https://vk.com/" + handle,
                    snippet="VK @" + handle + " location=" + location,
                    evidence="page_check", tier=2,
                    data={"class": "geo", "value": location, "platform": "vk"},
                ))
        else:
            findings.append(Finding(
                kind="account", source="vk_intel",
                title="VK: @" + handle + " — account exists",
                url="https://vk.com/" + handle,
                snippet="VK account @" + handle + " found (title=" + og_title[:60] + ")",
                evidence="page_check", tier=2,
                data={"class": "account", "platform": "vk", "value": handle},
            ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="vk_intel: no data for @" + handle)
    return ModuleResult(findings=findings)
