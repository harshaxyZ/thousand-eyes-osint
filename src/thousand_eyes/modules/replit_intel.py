"""Replit OSINT — profile page + public API.

Replit exposes:
  - Profile page og:title: "{Name} - Replit"
  - Public API: fullName, bio, followingCount, following, public repls count
  - GitHub and Twitter links in profile

No API key required.
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


async def replit_intel(client: Client, seed: str) -> ModuleResult:
    """Replit profile + API: real name, bio, public repl count."""
    handle = seed.strip().lstrip("@").split("/")[0]
    if not handle:
        return ModuleResult(skipped="replit_intel: no handle")

    findings: list[Finding] = []
    profile_url = f"https://replit.com/@{handle}"

    # 1. Profile page — og:title contains real name
    try:
        resp = await client.get(
            profile_url,
            headers={"User-Agent": "Mozilla/5.0 (compatible; bot)"},
        )
        if resp.status_code == 200:
            html = resp.text
            m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html, re.IGNORECASE)
            if m:
                og_title = m.group(1).strip()
                # Format: "{Name} - Replit"
                name = re.sub(r'\s*[-–]\s*Replit\s*$', '', og_title, flags=re.IGNORECASE).strip()
                if name and name.lower() not in (handle.lower(), "replit"):
                    findings.append(Finding(
                        kind="identity", source="replit_intel",
                        title=f"Replit real name: {name}",
                        url=profile_url,
                        snippet=f"Replit og:title → {name}",
                        evidence="body_named", tier=1,
                        data={"class": "name", "value": name, "platform": "replit"},
                    ))
            m2 = re.search(r'<meta[^>]+property="og:description"[^>]+content="([^"]+)"', html, re.IGNORECASE)
            if m2:
                desc = m2.group(1).strip()
                if desc and len(desc) > 5:
                    findings.append(Finding(
                        kind="signal", source="replit_intel",
                        title=f"Replit: @{handle}",
                        url=profile_url,
                        snippet=desc[:160],
                        evidence="handle_only", tier=2,
                        data={"class": "account", "platform": "replit", "value": handle},
                    ))
    except Exception:
        pass

    # 2. Replit user API
    try:
        api_resp = await client.get(
            f"https://replit.com/api/v0/users/{handle}",
            headers={"Accept": "application/json"},
        )
        if api_resp.status_code == 200:
            data = api_resp.json() or {}
            full_name = (data.get("fullName") or "").strip()
            bio = (data.get("bio") or "").strip()
            following_count = data.get("followingCount") or 0
            # repls count
            repls_count = (data.get("publicRepls") or {}).get("totalCount") or 0

            if full_name and full_name.lower() != handle.lower():
                findings.append(Finding(
                    kind="identity", source="replit_intel",
                    title=f"Replit API fullName: {full_name}",
                    url=profile_url,
                    snippet=f"Replit API: fullName={full_name}",
                    evidence="body_named", tier=1,
                    data={"class": "name", "value": full_name, "platform": "replit"},
                ))

            if bio:
                findings.append(Finding(
                    kind="signal", source="replit_intel",
                    title=f"Replit bio",
                    url=profile_url,
                    snippet=bio[:200],
                    evidence="handle_only", tier=2,
                    data={"class": "bio", "value": bio[:300], "platform": "replit"},
                ))

            if repls_count or following_count:
                findings.append(Finding(
                    kind="signal", source="replit_intel",
                    title=f"Replit stats: {repls_count} repls, {following_count} following",
                    url=profile_url,
                    snippet=f"repls={repls_count} following={following_count}",
                    evidence="handle_only", tier=3,
                    data={"class": "metric", "value": f"repls={repls_count}", "platform": "replit"},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error=f"replit_intel: no data for @{handle}")
    return ModuleResult(findings=findings)
