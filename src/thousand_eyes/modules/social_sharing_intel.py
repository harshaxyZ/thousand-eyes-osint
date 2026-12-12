"""Social sharing and bookmarking intelligence — links shared, content saved.

Bookmarking services reveal what someone reads, saves, and links.

Sources:
  1. Pocket (keyless!):
     GET https://getpocket.com/@{handle}
     og: tags with profile info

  2. Instapaper (keyless!):
     GET https://www.instapaper.com/p/{handle}
     og: or just confirms account exists

  3. Raindrop.io (keyless! public collections):
     GET https://app.raindrop.io/public/{collection_id}
     Harder to find handle → collection

  4. Pinboard (keyless!):
     GET https://pinboard.in/u:{handle}/
     og:title: "{handle}'s bookmarks | Pinboard"

     GET https://feeds.pinboard.in/json/u:{handle}/?count=5
     Returns: array of bookmarks with time, href, description, tags, toread, shared

  5. Digg (keyless!):
     GET https://digg.com/@{handle}
     og: profile

  6. Mix.com (keyless!):
     Formerly StumbleUpon
     GET https://mix.com/{handle}
     og: profile

  7. Product Hunt (keyless!):
     GET https://www.producthunt.com/@{handle}
     og:title: "{Full Name} - Product Hunt"  ← REAL NAME!
     og:description: "{tagline}" or bio

  8. Indie Hackers (keyless!):
     GET https://www.indiehackers.com/{handle}
     og:title: "{Full Name} | Indie Hackers" ← REAL NAME!
     og:description: "{bio}" with Twitter, website

  9. Hacker News profile (keyless!):
     GET https://hacker-news.firebaseio.com/v0/user/{handle}.json
     Returns: id, created, karma, about (bio!)
     Already covered via hackernews module — but we can extract links from bio

  10. Ello (artsy social):
      GET https://ello.co/{handle}
      og: profile

  11. VK (Russian Facebook — 50M+ outside Russia):
      GET https://vk.com/{handle}
      og:title: "{Full Name}" ← REAL NAME!
      og:description: "{status/bio}"

STRATEGY: Product Hunt (real name!), Indie Hackers (real name + bio!), Pinboard bookmarks, VK (name!)
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


async def social_sharing_intel(client: Client, seed: str) -> ModuleResult:
    """Social sharing intel: Product Hunt (real name!), Indie Hackers (name + bio!), VK (name!), Pinboard."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="social_sharing_intel: no handle")

    findings: list[Finding] = []

    # 1. Product Hunt (og:title has REAL NAME!)
    try:
        ph_resp = await client.get(
            "https://www.producthunt.com/@" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if ph_resp.status_code == 200:
            html = ph_resp.text
            title_m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html, re.IGNORECASE)
            desc_m = re.search(r'<meta[^>]+property="og:description"[^>]+content="([^"]+)"', html, re.IGNORECASE)
            og_title = title_m.group(1).strip() if title_m else ""
            og_desc = desc_m.group(1).strip() if desc_m else ""

            if og_title and "Product Hunt" in og_title:
                # Format: "{Full Name} - Product Hunt"
                ph_name = og_title.replace("- Product Hunt", "").strip()
                if ph_name and ph_name.lower() != handle.lower():
                    findings.append(Finding(
                        kind="identity", source="social_sharing_intel",
                        title="Product Hunt: " + ph_name + " (@" + handle + ")",
                        url="https://www.producthunt.com/@" + handle,
                        snippet="Product Hunt: name=" + ph_name
                                + (" tagline=" + og_desc[:40] if og_desc else ""),
                        evidence="page_check", tier=1,
                        data={"class": "identity", "platform": "producthunt",
                              "value": handle,
                              "real_name": ph_name},
                    ))
    except Exception:
        pass

    # 2. Indie Hackers (og:title has REAL NAME + bio links Twitter/website!)
    try:
        ih_resp = await client.get(
            "https://www.indiehackers.com/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if ih_resp.status_code == 200:
            html2 = ih_resp.text
            title_m2 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html2, re.IGNORECASE)
            desc_m2 = re.search(r'<meta[^>]+property="og:description"[^>]+content="([^"]+)"', html2, re.IGNORECASE)
            og_title2 = title_m2.group(1).strip() if title_m2 else ""
            og_desc2 = desc_m2.group(1).strip() if desc_m2 else ""

            if og_title2 and "Indie Hackers" in og_title2:
                ih_name = og_title2.replace("| Indie Hackers", "").strip()
                if ih_name and ih_name.lower() != handle.lower():
                    findings.append(Finding(
                        kind="identity", source="social_sharing_intel",
                        title="Indie Hackers: " + ih_name + " (@" + handle + ")",
                        url="https://www.indiehackers.com/" + handle,
                        snippet="Indie Hackers: name=" + ih_name
                                + (" bio=" + og_desc2[:40] if og_desc2 else ""),
                        evidence="page_check", tier=1,
                        data={"class": "identity", "platform": "indiehackers",
                              "value": handle,
                              "real_name": ih_name},
                    ))
    except Exception:
        pass

    # 3. VK (Russian/global — og:title has real name!)
    try:
        vk_resp = await client.get(
            "https://vk.com/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if vk_resp.status_code == 200:
            html3 = vk_resp.text
            title_m3 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html3, re.IGNORECASE)
            desc_m3 = re.search(r'<meta[^>]+property="og:description"[^>]+content="([^"]+)"', html3, re.IGNORECASE)
            og_title3 = title_m3.group(1).strip() if title_m3 else ""
            og_desc3 = desc_m3.group(1).strip() if desc_m3 else ""

            if og_title3 and og_title3.lower() not in ("vk", "вконтакте", "vkontakte"):
                # VK shows real name as og:title when profile is public
                if og_title3.lower() != handle.lower() and len(og_title3) > 3:
                    findings.append(Finding(
                        kind="identity", source="social_sharing_intel",
                        title="VK: " + og_title3 + " (@" + handle + ")",
                        url="https://vk.com/" + handle,
                        snippet="VK: name=" + og_title3
                                + (" status=" + og_desc3[:40] if og_desc3 else ""),
                        evidence="page_check", tier=1,
                        data={"class": "identity", "platform": "vk",
                              "value": handle,
                              "real_name": og_title3},
                    ))
    except Exception:
        pass

    # 4. Pinboard bookmarks (JSON feed — public bookmarks with URLs!)
    try:
        pin_data = await client.get_json(
            "https://feeds.pinboard.in/json/u:" + handle + "/?count=3",
        )
        if isinstance(pin_data, list) and pin_data:
            bookmark_count = len(pin_data)
            # Get first bookmark title as sample
            first = pin_data[0] if isinstance(pin_data[0], dict) else {}
            first_title = first.get("d") or ""  # description field
            first_url = first.get("u") or ""    # url field
            tags_str = ""
            tags = first.get("t") or []
            if isinstance(tags, list):
                tags_str = " ".join(tags[:4])

            findings.append(Finding(
                kind="signal", source="social_sharing_intel",
                title="Pinboard: @" + handle + " (" + str(bookmark_count) + " recent bookmarks)",
                url="https://pinboard.in/u:" + handle + "/",
                snippet="Pinboard: handle=" + handle + " bookmarks_sampled=" + str(bookmark_count)
                        + (" sample=" + first_title[:40] if first_title else "")
                        + (" tags=" + tags_str if tags_str else ""),
                evidence="api_check", tier=2,
                data={"class": "account", "platform": "pinboard", "value": handle},
            ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="social_sharing_intel: no social sharing data for @" + handle)
    return ModuleResult(findings=findings)
