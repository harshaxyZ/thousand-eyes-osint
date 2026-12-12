"""Wattpad / FanFiction.net / Archive of Our Own OSINT — creative writing platforms.

These platforms reveal pen names (sometimes real names), country, story count.
  - Wattpad: og:title "{Name}" — large YA/fan fiction community
  - FanFiction.net: og:title "{Name}'s Profile" — classic fan fic hub
  - Archive of Our Own (AO3): og:title "{Name}" — large transformative works archive

No API key required.
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


async def wattpad_bookshelf_intel(client: Client, seed: str) -> ModuleResult:
    """Check Wattpad, FanFiction.net, and AO3 for pen/real name and story count."""
    handle = seed.strip().lstrip("@").split("/")[0]
    if not handle:
        return ModuleResult(skipped="wattpad_bookshelf_intel: no handle")

    findings: list[Finding] = []

    # 1. Wattpad
    try:
        wp_resp = await client.get(
            f"https://www.wattpad.com/user/{handle}",
            headers={"User-Agent": "Mozilla/5.0 (compatible; bot)"},
        )
        if wp_resp.status_code == 200:
            html = wp_resp.text
            m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html, re.IGNORECASE)
            if m:
                og_title = m.group(1).strip()
                # Wattpad: may show "Name | Wattpad" or just "Name"
                name = re.sub(r'\s*[|–-]\s*Wattpad.*$', '', og_title, flags=re.IGNORECASE).strip()
                if name and name.lower() not in (handle.lower(), "wattpad"):
                    findings.append(Finding(
                        kind="identity", source="wattpad_bookshelf_intel",
                        title=f"Wattpad name: {name}",
                        url=f"https://www.wattpad.com/user/{handle}",
                        snippet=f"Wattpad og:title → {name}",
                        evidence="body_named", tier=2,
                        data={"class": "name", "value": name, "platform": "wattpad"},
                    ))
                findings.append(Finding(
                    kind="account", source="wattpad_bookshelf_intel",
                    title=f"Wattpad: @{handle}",
                    url=f"https://www.wattpad.com/user/{handle}",
                    snippet=name if name else "Wattpad profile found",
                    evidence="handle_only", tier=2,
                    data={"class": "account", "platform": "wattpad", "value": handle},
                ))

                # Bio/description
                m2 = re.search(r'<meta[^>]+property="og:description"[^>]+content="([^"]+)"', html, re.IGNORECASE)
                if m2:
                    desc = m2.group(1).strip()
                    if desc and len(desc) > 5:
                        findings.append(Finding(
                            kind="signal", source="wattpad_bookshelf_intel",
                            title="Wattpad bio",
                            url=f"https://www.wattpad.com/user/{handle}",
                            snippet=desc[:200],
                            evidence="handle_only", tier=3,
                            data={"class": "bio", "value": desc[:300], "platform": "wattpad"},
                        ))

                # Story count from page
                story_match = re.search(r'(\d+)\s+(?:stories?|works?)', html[:5000], re.IGNORECASE)
                if story_match:
                    findings.append(Finding(
                        kind="signal", source="wattpad_bookshelf_intel",
                        title=f"Wattpad stories: {story_match.group(1)}",
                        url=f"https://www.wattpad.com/user/{handle}",
                        snippet=f"Wattpad: {story_match.group(1)} stories published",
                        evidence="handle_only", tier=3,
                        data={"class": "metric", "value": f"stories={story_match.group(1)}", "platform": "wattpad"},
                    ))
    except Exception:
        pass

    # 2. FanFiction.net
    try:
        ff_resp = await client.get(
            f"https://www.fanfiction.net/u/{handle}/",
            headers={"User-Agent": "Mozilla/5.0 (compatible; bot)"},
        )
        if ff_resp.status_code == 200:
            html2 = ff_resp.text
            m3 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html2, re.IGNORECASE)
            if m3:
                og_title3 = m3.group(1).strip()
                # Format: "{Name}'s Profile - FanFiction.Net"
                name3 = re.sub(r"\s*'s\s+Profile.*$", '', og_title3, flags=re.IGNORECASE).strip()
                name3 = re.sub(r'\s*[-–]\s*FanFiction.*$', '', name3, flags=re.IGNORECASE).strip()
                if name3 and name3.lower() not in (handle.lower(), "fanfiction"):
                    findings.append(Finding(
                        kind="identity", source="wattpad_bookshelf_intel",
                        title=f"FanFiction.net name: {name3}",
                        url=f"https://www.fanfiction.net/u/{handle}/",
                        snippet=f"FanFiction.net og:title → {name3}",
                        evidence="body_named", tier=2,
                        data={"class": "name", "value": name3, "platform": "fanfiction.net"},
                    ))
                findings.append(Finding(
                    kind="account", source="wattpad_bookshelf_intel",
                    title=f"FanFiction.net: {handle}",
                    url=f"https://www.fanfiction.net/u/{handle}/",
                    snippet=name3 if name3 else "FanFiction.net profile found",
                    evidence="handle_only", tier=2,
                    data={"class": "account", "platform": "fanfiction.net", "value": handle},
                ))
    except Exception:
        pass

    # 3. Archive of Our Own (AO3)
    try:
        ao3_resp = await client.get(
            f"https://archiveofourown.org/users/{handle}/profile",
            headers={"User-Agent": "Mozilla/5.0 (compatible; bot)"},
        )
        if ao3_resp.status_code == 200:
            html3 = ao3_resp.text
            m4 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html3, re.IGNORECASE)
            if m4:
                og_title4 = m4.group(1).strip()
                name4 = re.sub(r'\s*[-–]\s*(Archive of Our Own|AO3).*$', '', og_title4, flags=re.IGNORECASE).strip()
                if name4 and name4.lower() not in (handle.lower(), "archive of our own", "ao3"):
                    findings.append(Finding(
                        kind="identity", source="wattpad_bookshelf_intel",
                        title=f"AO3 name: {name4}",
                        url=f"https://archiveofourown.org/users/{handle}/profile",
                        snippet=f"AO3 og:title → {name4}",
                        evidence="body_named", tier=2,
                        data={"class": "name", "value": name4, "platform": "ao3"},
                    ))
                findings.append(Finding(
                    kind="account", source="wattpad_bookshelf_intel",
                    title=f"Archive of Our Own: {handle}",
                    url=f"https://archiveofourown.org/users/{handle}/profile",
                    snippet=name4 if name4 else "AO3 profile found",
                    evidence="handle_only", tier=2,
                    data={"class": "account", "platform": "ao3", "value": handle},
                ))

            # Country from AO3 profile
            country_match = re.search(r'(?:Location|Country)[^<]{0,50}?>([A-Za-z ,]+)</(?:dd|span|td|p)', html3[:8000])
            if country_match:
                country = country_match.group(1).strip()
                if country and len(country) > 1:
                    findings.append(Finding(
                        kind="signal", source="wattpad_bookshelf_intel",
                        title=f"AO3 location: {country}",
                        url=f"https://archiveofourown.org/users/{handle}/profile",
                        snippet=f"AO3 location: {country}",
                        evidence="body_named", tier=2,
                        data={"class": "geo", "value": country, "platform": "ao3"},
                    ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error=f"wattpad_bookshelf_intel: no data for @{handle}")
    return ModuleResult(findings=findings)
