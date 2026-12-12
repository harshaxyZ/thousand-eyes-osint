from __future__ import annotations
import re
from ..http import Client
from ..models import Finding, ModuleResult


async def twitter_advanced_intel(client: Client, seed: str) -> ModuleResult:
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="twitter_advanced_intel: no handle")
    findings: list[Finding] = []

    # Twitter/X — og:title scrape (no API key needed)
    try:
        resp = await client.get(
            f"https://x.com/{handle}",
            headers={"User-Agent": "Twitterbot/1.0"},
        )
        if resp.status_code == 200:
            html = resp.text
            m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html, re.IGNORECASE)
            if m:
                name = m.group(1).strip()
                # og:title is usually "Name (@handle)" or just "Name"
                name = re.sub(r'\s*\(@[^)]+\)\s*$', '', name).strip()
                if name and len(name) > 2 and "twitter" not in name.lower() and "x.com" not in name.lower():
                    findings.append(Finding(
                        kind="identity", source="twitter_advanced_intel",
                        title=f"X (Twitter): @{handle} → {name}",
                        url=f"https://x.com/{handle}",
                        snippet=f"Twitter/X: real_name={name}",
                        evidence="page_check", tier=1,
                        data={"class": "identity", "platform": "twitter", "value": handle, "real_name": name},
                    ))
            # Also check og:description for bio
            md = re.search(r'<meta[^>]+property="og:description"[^>]+content="([^"]+)"', html, re.IGNORECASE)
            if md:
                bio = md.group(1).strip()
                if bio and len(bio) > 10:
                    # Look for email in bio
                    em = re.search(r'[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}', bio)
                    if em:
                        findings.append(Finding(
                            kind="email", source="twitter_advanced_intel",
                            title=f"Twitter bio email: @{handle} → {em.group(0)}",
                            url=f"https://x.com/{handle}",
                            snippet=f"Email in Twitter bio: {em.group(0)}",
                            evidence="page_check", tier=1,
                            data={"class": "email", "value": em.group(0)},
                            emit_lead={"kind": "email", "value": em.group(0)},
                        ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error=f"twitter_advanced_intel: no data for @{handle}")
    return ModuleResult(findings=findings)
