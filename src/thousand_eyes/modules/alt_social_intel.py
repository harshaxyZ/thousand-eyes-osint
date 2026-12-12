"""Alternative social media platform intelligence.

Beyond the mainstream, many people use niche/alt social platforms:
- Mewe (Facebook alternative)
- Minds (blockchain social)
- Parler (right-wing, gone)
- Gab (right-wing)
- MeWe
- Clubhouse (audio)
- BeReal (authentic photo sharing)
- Path (closed in 2018)
- Ello (artist social)
- WeAre8 (sustainability social)
- Vero (subscription social)
- Spoutible
- Counter.social (Mastodon fork)
- Bluesky (already covered)

Sources:
  1. Gab (keyless!):
     GET https://gab.com/{handle}
     og:title: "{Full Name} (@{handle})" ← REAL NAME!
     og:description: "{bio}"

  2. Minds (blockchain social — keyless!):
     GET https://www.minds.com/{handle}
     og:title: "{Full Name} | Minds" ← REAL NAME!
     og:description: "{bio}"

  3. MeWe:
     GET https://mewe.com/i/{handle}
     og: profile

  4. Ello (artist):
     GET https://ello.co/{handle}
     og:title: "{handle} - Ello"
     API:
     GET https://ello.co/api/v2/users/username/{handle}
     Returns: username, name (real name!), short_bio, location!, links (website, twitter!)

  5. Vero (subscription social):
     GET https://vero.co/{handle}
     og: profile

  6. ClubHouse (audio social — went public in 2021):
     API: GET https://www.joinclubhouse.com/@{handle}
     og:title: "{Full Name} - Clubhouse"

  7. Spoutible (keyless!):
     GET https://spoutible.com/{handle}
     og: profile

  8. Rumble (video):
     GET https://rumble.com/c/{handle}
     og:title: "{Full Name} - Rumble" ← sometimes REAL NAME!

  9. Odysee (LBRY, decentralized video):
     GET https://odysee.com/@{handle}
     og:title: "@{handle} - Odysee" or "{Display Name} - Odysee"
     API: GET https://api.na-backend.odysee.com/api/v1/proxy?m=resolve&params={"urls":["@{handle}"]}&method=resolve

STRATEGY: Ello API (real name + location + website!), Clubhouse (real name!), Rumble, Odysee
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


async def alt_social_intel(client: Client, seed: str) -> ModuleResult:
    """Alt social intel: Ello API (real name + location!), Clubhouse (name!), Rumble, Odysee, Gab."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="alt_social_intel: no handle")

    findings: list[Finding] = []

    # 1. Ello API (keyless! — real name + location + website!)
    try:
        ello_data = await client.get_json(
            "https://ello.co/api/v2/users/username/" + handle,
            headers={"User-Agent": "Mozilla/5.0",
                     "Accept": "application/json"},
        )
        if isinstance(ello_data, dict) and ello_data.get("username"):
            ello_name = ello_data.get("name") or ""
            ello_username = ello_data.get("username") or handle
            ello_bio = ello_data.get("short_bio") or ""
            ello_location = ello_data.get("location") or ""
            ello_links = ello_data.get("links") or {}
            # Links structure: {"website": {"href": "..."}, "twitter": {...}}
            ello_website = ""
            if isinstance(ello_links, dict):
                website_link = ello_links.get("website") or {}
                if isinstance(website_link, dict):
                    ello_website = website_link.get("href") or ""

            if ello_name or ello_location:
                findings.append(Finding(
                    kind="identity" if ello_name else "account",
                    source="alt_social_intel",
                    title="Ello: " + (ello_name or ello_username)
                          + (" [" + ello_location + "]" if ello_location else ""),
                    url="https://ello.co/" + ello_username,
                    snippet="Ello: username=" + ello_username
                            + (" name=" + ello_name if ello_name else "")
                            + (" location=" + ello_location if ello_location else "")
                            + (" bio=" + ello_bio[:30] if ello_bio else "")
                            + (" website=" + ello_website[:30] if ello_website else ""),
                    evidence="api_check", tier=1,
                    data={"class": "identity", "platform": "ello",
                          "value": ello_username,
                          "real_name": ello_name,
                          "location": ello_location},
                ))
    except Exception:
        pass

    # 2. Clubhouse (audio social — og:title has real name!)
    try:
        ch_resp = await client.get(
            "https://www.joinclubhouse.com/@" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if ch_resp.status_code == 200:
            html = ch_resp.text
            title_m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html, re.IGNORECASE)
            desc_m = re.search(r'<meta[^>]+property="og:description"[^>]+content="([^"]+)"', html, re.IGNORECASE)
            og_title = title_m.group(1).strip() if title_m else ""
            og_desc = desc_m.group(1).strip() if desc_m else ""

            if og_title and "Clubhouse" in og_title:
                # Format: "{Full Name} - Clubhouse"
                ch_name = og_title.replace("- Clubhouse", "").strip()
                if ch_name and ch_name.lower() != handle.lower():
                    findings.append(Finding(
                        kind="identity", source="alt_social_intel",
                        title="Clubhouse: " + ch_name + " (@" + handle + ")",
                        url="https://www.joinclubhouse.com/@" + handle,
                        snippet="Clubhouse: name=" + ch_name
                                + (" bio=" + og_desc[:40] if og_desc else ""),
                        evidence="page_check", tier=1,
                        data={"class": "identity", "platform": "clubhouse",
                              "value": handle,
                              "real_name": ch_name},
                    ))
    except Exception:
        pass

    # 3. Rumble (video — og:title sometimes has real name!)
    try:
        rum_resp = await client.get(
            "https://rumble.com/c/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if rum_resp.status_code == 200:
            html2 = rum_resp.text
            title_m2 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html2, re.IGNORECASE)
            og_title2 = title_m2.group(1).strip() if title_m2 else ""

            if og_title2 and "Rumble" in og_title2:
                rum_name = og_title2.replace("- Rumble", "").strip()
                if rum_name and rum_name.lower() != handle.lower():
                    findings.append(Finding(
                        kind="signal", source="alt_social_intel",
                        title="Rumble: " + rum_name + " (@" + handle + ")",
                        url="https://rumble.com/c/" + handle,
                        snippet="Rumble: channel=" + handle + " name=" + rum_name,
                        evidence="page_check", tier=2,
                        data={"class": "account", "platform": "rumble", "value": handle},
                    ))
    except Exception:
        pass

    # 4. Odysee (LBRY decentralized video)
    try:
        odysee_resp = await client.get(
            "https://odysee.com/@" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if odysee_resp.status_code == 200:
            html3 = odysee_resp.text
            title_m3 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html3, re.IGNORECASE)
            desc_m3 = re.search(r'<meta[^>]+property="og:description"[^>]+content="([^"]+)"', html3, re.IGNORECASE)
            og_title3 = title_m3.group(1).strip() if title_m3 else ""
            og_desc3 = desc_m3.group(1).strip() if desc_m3 else ""

            if og_title3 and "Odysee" in og_title3:
                odysee_name = og_title3.replace("- Odysee", "").replace("@" + handle, "").strip().strip("-").strip()
                if odysee_name and len(odysee_name) > 1:
                    findings.append(Finding(
                        kind="signal", source="alt_social_intel",
                        title="Odysee: " + odysee_name + " (@" + handle + ")",
                        url="https://odysee.com/@" + handle,
                        snippet="Odysee: handle=" + handle + " name=" + odysee_name
                                + (" desc=" + og_desc3[:30] if og_desc3 else ""),
                        evidence="page_check", tier=2,
                        data={"class": "account", "platform": "odysee", "value": handle},
                    ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="alt_social_intel: no alt-social data for @" + handle)
    return ModuleResult(findings=findings)
