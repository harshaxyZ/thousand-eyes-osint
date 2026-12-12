"""News and blogging platform intelligence.

Bloggers and writers often use real names on publishing platforms.

Sources:
  1. Medium (keyless!):
     GET https://medium.com/@{handle}
     og:title: "{Name} – Medium"

  2. Substack (keyless!):
     GET https://{handle}.substack.com
     og:title: "{Name} | Substack" or "{Publication} by {Name}"

  3. Ghost (keyless!):
     GET https://{handle}.ghost.io
     og:title: varies by theme

  4. WordPress.com (keyless!):
     GET https://{handle}.wordpress.com
     og:title: "{Blog Title} – {Name}" or just blog title

  5. Blogger / Blogspot (keyless!):
     GET https://{handle}.blogspot.com
     og:title: blog title

STRATEGY: Medium (name in og:title), Substack (publication + author), WordPress.com
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


async def news_media_intel(client: Client, seed: str) -> ModuleResult:
    """News/blog platform intel: Medium, Substack, Ghost, WordPress.com, Blogger."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="news_media_intel: no handle")

    findings: list[Finding] = []

    # 1. Medium
    try:
        med_resp = await client.get(
            "https://medium.com/@" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if med_resp.status_code == 200:
            html = med_resp.text
            og_title_m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html, re.IGNORECASE)
            og_title = og_title_m.group(1).strip() if og_title_m else ""
            # Format: "{Name} – Medium"
            med_name = re.sub(r'\s*[–-]\s*Medium.*$', '', og_title, flags=re.IGNORECASE).strip()

            if med_name and med_name.lower() != handle.lower() and "medium" not in med_name.lower():
                findings.append(Finding(
                    kind="identity", source="news_media_intel",
                    title="Medium: @" + handle + " → " + med_name,
                    url="https://medium.com/@" + handle,
                    snippet="Medium: handle=" + handle + " name=" + med_name,
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "medium",
                          "value": handle,
                          "real_name": med_name},
                ))
    except Exception:
        pass

    # 2. Substack
    try:
        sub_resp = await client.get(
            "https://" + handle + ".substack.com",
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if sub_resp.status_code == 200:
            html2 = sub_resp.text
            og_title_m2 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html2, re.IGNORECASE)
            og_title2 = og_title_m2.group(1).strip() if og_title_m2 else ""
            # Could be "Publication Name" or "Publication by Name"
            sub_name = re.sub(r'\s*\|\s*Substack.*$', '', og_title2, flags=re.IGNORECASE).strip()

            if sub_name and "substack" not in sub_name.lower():
                findings.append(Finding(
                    kind="account", source="news_media_intel",
                    title="Substack: @" + handle + " → " + sub_name,
                    url="https://" + handle + ".substack.com",
                    snippet="Substack: handle=" + handle + " publication=" + sub_name,
                    evidence="page_check", tier=2,
                    data={"class": "account", "platform": "substack",
                          "value": handle,
                          "publication": sub_name},
                ))
    except Exception:
        pass

    # 3. Ghost.io
    try:
        ghost_resp = await client.get(
            "https://" + handle + ".ghost.io",
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if ghost_resp.status_code == 200:
            html3 = ghost_resp.text
            og_title_m3 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html3, re.IGNORECASE)
            og_title3 = og_title_m3.group(1).strip() if og_title_m3 else ""
            ghost_name = re.sub(r'\s*\|\s*Ghost.*$', '', og_title3, flags=re.IGNORECASE).strip()

            if ghost_name and "ghost" not in ghost_name.lower():
                findings.append(Finding(
                    kind="account", source="news_media_intel",
                    title="Ghost.io: @" + handle + " → " + ghost_name,
                    url="https://" + handle + ".ghost.io",
                    snippet="Ghost.io: handle=" + handle + " blog=" + ghost_name,
                    evidence="page_check", tier=2,
                    data={"class": "account", "platform": "ghost",
                          "value": handle,
                          "publication": ghost_name},
                ))
    except Exception:
        pass

    # 4. WordPress.com
    try:
        wp_resp = await client.get(
            "https://" + handle + ".wordpress.com",
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if wp_resp.status_code == 200:
            html4 = wp_resp.text
            og_title_m4 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html4, re.IGNORECASE)
            og_title4 = og_title_m4.group(1).strip() if og_title_m4 else ""
            wp_name = re.sub(r'\s*[–-]\s*WordPress\.com.*$', '', og_title4, flags=re.IGNORECASE).strip()

            if wp_name and "wordpress" not in wp_name.lower() and "just another" not in wp_name.lower():
                findings.append(Finding(
                    kind="account", source="news_media_intel",
                    title="WordPress.com: @" + handle + " → " + wp_name,
                    url="https://" + handle + ".wordpress.com",
                    snippet="WordPress.com: handle=" + handle + " blog=" + wp_name,
                    evidence="page_check", tier=2,
                    data={"class": "account", "platform": "wordpress",
                          "value": handle,
                          "publication": wp_name},
                ))
    except Exception:
        pass

    # 5. Blogger / Blogspot
    try:
        bl_resp = await client.get(
            "https://" + handle + ".blogspot.com",
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if bl_resp.status_code == 200:
            html5 = bl_resp.text
            og_title_m5 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html5, re.IGNORECASE)
            og_title5 = og_title_m5.group(1).strip() if og_title_m5 else ""

            if og_title5 and "blogger" not in og_title5.lower() and og_title5.lower() != handle.lower():
                findings.append(Finding(
                    kind="account", source="news_media_intel",
                    title="Blogspot: @" + handle + " → " + og_title5,
                    url="https://" + handle + ".blogspot.com",
                    snippet="Blogspot: handle=" + handle + " blog=" + og_title5,
                    evidence="page_check", tier=2,
                    data={"class": "account", "platform": "blogger",
                          "value": handle,
                          "publication": og_title5},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="news_media_intel: no data for @" + handle)
    return ModuleResult(findings=findings)
