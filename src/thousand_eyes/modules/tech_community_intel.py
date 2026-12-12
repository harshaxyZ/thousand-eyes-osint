"""Tech community platform intelligence.

Tech forums expose real identities through profiles, karma, and bios.

Sources:
  1. Hacker News (keyless! — JSON API):
     GET https://hacker-news.firebaseio.com/v0/user/{handle}.json
     Returns: { id, about, karma, created, submitted }

  2. Lobsters (keyless! — JSON API):
     GET https://lobste.rs/u/{handle}.json
     Returns: { username, about, karma, invited_by_user, created_at }

  3. Indie Hackers (keyless!):
     GET https://www.indiehackers.com/{handle}
     og:title: "{Name} - Indie Hackers"

  4. Stack Overflow (keyless!):
     GET https://stackoverflow.com/users/{handle}
     og:title: "{Name} - Stack Overflow" ← REAL NAME!
     Note: handle here is numeric ID or username

  5. Product Hunt (keyless!):
     GET https://www.producthunt.com/@{handle}
     og:title: "{Name} - Product Hunt"

STRATEGY: HN JSON gives bio + karma, Lobsters gives bio, SO og:title gives real name
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


def _strip_html(text: str) -> str:
    """Remove basic HTML tags from a string."""
    return re.sub(r'<[^>]+>', '', text).strip()


async def tech_community_intel(client: Client, seed: str) -> ModuleResult:
    """Tech community intel: HN (bio+karma), Lobsters (bio), Stack Overflow (real name), Product Hunt."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="tech_community_intel: no handle")

    findings: list[Finding] = []

    # 1. Hacker News (JSON API — keyless!)
    try:
        hn_data = await client.get_json(
            "https://hacker-news.firebaseio.com/v0/user/" + handle + ".json",
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if isinstance(hn_data, dict) and hn_data.get("id"):
            hn_karma = hn_data.get("karma") or 0
            hn_about = _strip_html(hn_data.get("about") or "")
            hn_created = hn_data.get("created") or 0

            findings.append(Finding(
                kind="account", source="tech_community_intel",
                title="HackerNews: @" + handle + " karma=" + str(hn_karma),
                url="https://news.ycombinator.com/user?id=" + handle,
                snippet="HN: handle=" + handle
                        + " karma=" + str(hn_karma)
                        + (" about=" + hn_about[:80] if hn_about else ""),
                evidence="api_check", tier=2,
                data={"class": "account", "platform": "hackernews",
                      "value": handle,
                      "karma": hn_karma,
                      "bio": hn_about},
            ))
    except Exception:
        pass

    # 2. Lobsters (JSON API — keyless!)
    try:
        lob_data = await client.get_json(
            "https://lobste.rs/u/" + handle + ".json",
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if isinstance(lob_data, dict) and lob_data.get("username"):
            lob_about = lob_data.get("about") or ""
            lob_karma = lob_data.get("karma") or 0

            findings.append(Finding(
                kind="account", source="tech_community_intel",
                title="Lobsters: @" + handle + " karma=" + str(lob_karma),
                url="https://lobste.rs/u/" + handle,
                snippet="Lobsters: handle=" + handle
                        + " karma=" + str(lob_karma)
                        + (" about=" + lob_about[:80] if lob_about else ""),
                evidence="api_check", tier=2,
                data={"class": "account", "platform": "lobsters",
                      "value": handle,
                      "karma": lob_karma,
                      "bio": lob_about},
            ))
    except Exception:
        pass

    # 3. Indie Hackers (keyless!)
    try:
        ih_resp = await client.get(
            "https://www.indiehackers.com/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if ih_resp.status_code == 200:
            html = ih_resp.text
            og_title_m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html, re.IGNORECASE)
            og_title = og_title_m.group(1).strip() if og_title_m else ""
            ih_name = re.sub(r'\s*[-–]\s*Indie Hackers.*$', '', og_title, flags=re.IGNORECASE).strip()

            if ih_name and ih_name.lower() != handle.lower() and "indie hackers" not in ih_name.lower():
                findings.append(Finding(
                    kind="identity", source="tech_community_intel",
                    title="IndieHackers: @" + handle + " → " + ih_name,
                    url="https://www.indiehackers.com/" + handle,
                    snippet="IndieHackers: handle=" + handle + " name=" + ih_name,
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "indiehackers",
                          "value": handle,
                          "real_name": ih_name},
                ))
    except Exception:
        pass

    # 4. Stack Overflow (og:title has real name — keyless!)
    try:
        so_resp = await client.get(
            "https://stackoverflow.com/users/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if so_resp.status_code == 200:
            html2 = so_resp.text
            og_title_m2 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html2, re.IGNORECASE)
            og_title2 = og_title_m2.group(1).strip() if og_title_m2 else ""
            # Format: "{Name} - Stack Overflow"
            so_name = re.sub(r'\s*[-–]\s*Stack Overflow.*$', '', og_title2, flags=re.IGNORECASE).strip()

            if so_name and so_name.lower() != handle.lower() and "stack overflow" not in so_name.lower():
                findings.append(Finding(
                    kind="identity", source="tech_community_intel",
                    title="StackOverflow: " + handle + " → " + so_name,
                    url="https://stackoverflow.com/users/" + handle,
                    snippet="StackOverflow: handle=" + handle + " name=" + so_name,
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "stackoverflow",
                          "value": handle,
                          "real_name": so_name},
                ))
    except Exception:
        pass

    # 5. Product Hunt (keyless!)
    try:
        ph_resp = await client.get(
            "https://www.producthunt.com/@" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if ph_resp.status_code == 200:
            html3 = ph_resp.text
            og_title_m3 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html3, re.IGNORECASE)
            og_title3 = og_title_m3.group(1).strip() if og_title_m3 else ""
            ph_name = re.sub(r'\s*[-–]\s*Product Hunt.*$', '', og_title3, flags=re.IGNORECASE).strip()

            if ph_name and ph_name.lower() != handle.lower() and "product hunt" not in ph_name.lower():
                findings.append(Finding(
                    kind="identity", source="tech_community_intel",
                    title="ProductHunt: @" + handle + " → " + ph_name,
                    url="https://www.producthunt.com/@" + handle,
                    snippet="ProductHunt: handle=" + handle + " name=" + ph_name,
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "producthunt",
                          "value": handle,
                          "real_name": ph_name},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="tech_community_intel: no data for @" + handle)
    return ModuleResult(findings=findings)
