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


_UA = {"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36"}


def _h(seed: str) -> str:
    return seed.split("@")[0].lower() if "@" in seed else seed.lower()


def _og(html: str) -> str:
    m = re.search(
        r'<meta[^>]+(?:property=["\']og:title["\'][^>]+content=["\']([^"\']+)["\']'
        r'|content=["\']([^"\']+)["\'][^>]+property=["\']og:title["\'])',
        html, re.I,
    )
    return (m.group(1) or m.group(2) or "").strip() if m else ""


def _strip(title: str, *suffixes: str) -> str:
    for suf in suffixes:
        title = re.sub(re.escape(suf) + r"$", "", title, flags=re.I).strip()
    return title


async def signal_intel(client: Client, seed: str) -> ModuleResult:
    """Signal link profile lookup."""
    h = _h(seed)
    url = f"https://signal.link/c/0/{h}"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _og(r.text)
        if not og:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="signal_intel",
            title=f"Signal: {og}",
            url=url, snippet=f"Signal link: {og}",
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "signal", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()


async def matrix_org_intel(client: Client, seed: str) -> ModuleResult:
    """Matrix.org user profile lookup."""
    h = _h(seed)
    url = f"https://matrix.to/#/@{h}:matrix.org"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _og(r.text)
        if not og:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="matrix_org_intel",
            title=f"Matrix: {og}",
            url=url, snippet=f"Matrix user: {og}",
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "matrix", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()


async def element_io_intel(client: Client, seed: str) -> ModuleResult:
    """Element.io (Matrix client) user profile lookup."""
    h = _h(seed)
    url = f"https://app.element.io/#/user/@{h}:matrix.org"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _og(r.text)
        if not og:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="element_io_intel",
            title=f"Element: {og}",
            url=url, snippet=f"Element.io Matrix user: {og}",
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "element_io", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()


async def wire_intel(client: Client, seed: str) -> ModuleResult:
    """Wire messenger profile lookup."""
    h = _h(seed)
    url = f"https://wire.com/en/users/{h}/"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _og(r.text)
        if not og:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="wire_intel",
            title=f"Wire: {og}",
            url=url, snippet=f"Wire messenger profile: {og}",
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "wire", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()


async def threema_intel(client: Client, seed: str) -> ModuleResult:
    """Threema.id profile lookup."""
    h = _h(seed)
    url = f"https://threema.id/{h}"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _og(r.text)
        if not og:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="threema_intel",
            title=f"Threema: {og}",
            url=url, snippet=f"Threema profile: {og}",
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "threema", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()


async def mewe_intel(client: Client, seed: str) -> ModuleResult:
    """MeWe social network profile lookup."""
    h = _h(seed)
    url = f"https://mewe.com/i/{h}"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _strip(_og(r.text), " - MeWe", " | MeWe")
        if not og:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="mewe_intel",
            title=f"MeWe: {og}",
            url=url, snippet=f"MeWe profile: {og}",
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "mewe", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()


async def minds_intel(client: Client, seed: str) -> ModuleResult:
    """Minds blockchain social network profile lookup."""
    h = _h(seed)
    url = f"https://www.minds.com/{h}/"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _strip(_og(r.text), " | Minds")
        if not og:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="minds_intel",
            title=f"Minds: {og}",
            url=url, snippet=f"Minds profile: {og}",
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "minds", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()


async def gab_intel(client: Client, seed: str) -> ModuleResult:
    """Gab social network profile lookup."""
    h = _h(seed)
    url = f"https://gab.com/{h}"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _og(r.text)
        if not og:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="gab_intel",
            title=f"Gab: {og}",
            url=url, snippet=f"Gab profile: {og}",
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "gab", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()


async def parler_intel(client: Client, seed: str) -> ModuleResult:
    """Parler social network profile lookup."""
    h = _h(seed)
    url = f"https://parler.com/profile/{h}/"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _strip(_og(r.text), " | Parler", " - Parler")
        if not og:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="parler_intel",
            title=f"Parler: {og}",
            url=url, snippet=f"Parler profile: {og}",
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "parler", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()


async def gettr_intel(client: Client, seed: str) -> ModuleResult:
    """GETTR social network profile lookup."""
    h = _h(seed)
    url = f"https://gettr.com/user/{h}"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _strip(_og(r.text), " | GETTR", " - GETTR")
        if not og:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="gettr_intel",
            title=f"GETTR: {og}",
            url=url, snippet=f"GETTR profile: {og}",
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "gettr", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()


async def truth_social_intel(client: Client, seed: str) -> ModuleResult:
    """Truth Social profile lookup."""
    h = _h(seed)
    url = f"https://truthsocial.com/@{h}"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _strip(_og(r.text), " - Truth Social", " | Truth Social")
        if not og:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="truth_social_intel",
            title=f"Truth Social: {og}",
            url=url, snippet=f"Truth Social profile: {og}",
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "truth_social", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()


async def rumble_profile_intel(client: Client, seed: str) -> ModuleResult:
    """Rumble video platform profile lookup."""
    h = _h(seed)
    url = f"https://rumble.com/user/{h}"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _strip(_og(r.text), " - Rumble", " | Rumble")
        if not og:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="rumble_profile_intel",
            title=f"Rumble: {og}",
            url=url, snippet=f"Rumble profile: {og}",
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "rumble", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()


async def clouthub_intel(client: Client, seed: str) -> ModuleResult:
    """CloutHub social network profile lookup."""
    h = _h(seed)
    url = f"https://clouthub.com/{h}"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _strip(_og(r.text), " | CloutHub", " - CloutHub")
        if not og:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="clouthub_intel",
            title=f"CloutHub: {og}",
            url=url, snippet=f"CloutHub profile: {og}",
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "clouthub", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()


async def spreely_intel(client: Client, seed: str) -> ModuleResult:
    """Spreely social network profile lookup."""
    h = _h(seed)
    url = f"https://spreely.com/{h}"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _strip(_og(r.text), " | Spreely", " - Spreely")
        if not og:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="spreely_intel",
            title=f"Spreely: {og}",
            url=url, snippet=f"Spreely profile: {og}",
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "spreely", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()


async def franksocial_intel(client: Client, seed: str) -> ModuleResult:
    """Frank Social network profile lookup."""
    h = _h(seed)
    url = f"https://franksocial.com/{h}"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _strip(_og(r.text), " | Frank Social", " - Frank Social")
        if not og:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="franksocial_intel",
            title=f"Frank Social: {og}",
            url=url, snippet=f"Frank Social profile: {og}",
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "frank_social", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()


_UA2 = {"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36"}


def _h2(seed: str) -> str:
    return seed.split("@")[0].lower() if "@" in seed else seed.lower()


def _og2(html: str) -> str:
    m = re.search(
        r'<meta[^>]+(?:property=["\']og:title["\'][^>]+content=["\']([^"\']+)["\']'
        r'|content=["\']([^"\']+)["\'][^>]+property=["\']og:title["\'])',
        html, re.I,
    )
    return (m.group(1) or m.group(2) or "").strip() if m else ""


async def signal_intel(client: Client, seed: str) -> ModuleResult:
    """Signal messenger community profile."""
    h = _h2(seed)
    url = f"https://signal.group/#invites/{h}"
    try:
        r = await client.get(url, headers=_UA2)
        if r.status_code != 200 or len(r.text) < 200:
            return ModuleResult()
        og = _og2(r.text)
        if not og:
            return ModuleResult()
        return ModuleResult(findings=[Finding(kind="account", source="signal_intel", title=f"Signal: {og}", url=url, snippet=f"Signal group: {og}", evidence="profile_page", tier=2, data={"class": "account", "platform": "signal", "value": h, "url": url})])
    except Exception:
        return ModuleResult()


async def matrix_org_intel(client: Client, seed: str) -> ModuleResult:
    """Matrix.org federated messaging."""
    h = _h2(seed)
    url = f"https://matrix.to/#/@{h}:matrix.org"
    try:
        r = await client.get(url, headers=_UA2)
        if r.status_code != 200 or len(r.text) < 200:
            return ModuleResult()
        og = _og2(r.text)
        if not og:
            return ModuleResult()
        return ModuleResult(findings=[Finding(kind="account", source="matrix_org_intel", title=f"Matrix: {og}", url=url, snippet=f"Matrix user: {og}", evidence="profile_page", tier=2, data={"class": "account", "platform": "matrix_org", "value": h, "url": url})])
    except Exception:
        return ModuleResult()


async def element_io_intel(client: Client, seed: str) -> ModuleResult:
    """Element.io Matrix client profile."""
    h = _h2(seed)
    url = f"https://app.element.io/#/user/@{h}:matrix.org"
    try:
        r = await client.get(url, headers=_UA2)
        if r.status_code != 200 or len(r.text) < 200:
            return ModuleResult()
        og = _og2(r.text)
        if not og:
            return ModuleResult()
        return ModuleResult(findings=[Finding(kind="account", source="element_io_intel", title=f"Element: {og}", url=url, snippet=f"Element.io user: {og}", evidence="profile_page", tier=2, data={"class": "account", "platform": "element_io", "value": h, "url": url})])
    except Exception:
        return ModuleResult()


async def wire_intel(client: Client, seed: str) -> ModuleResult:
    """Wire encrypted messenger profile."""
    h = _h2(seed)
    url = f"https://wire.com/en/download/"
    try:
        r = await client.get(f"https://wire.com/en/resources/@{h}/", headers=_UA2)
        if r.status_code != 200 or len(r.text) < 200:
            return ModuleResult()
        og = _og2(r.text)
        if not og:
            return ModuleResult()
        return ModuleResult(findings=[Finding(kind="account", source="wire_intel", title=f"Wire: {og}", url=url, snippet=f"Wire user: {og}", evidence="profile_page", tier=2, data={"class": "account", "platform": "wire", "value": h})])
    except Exception:
        return ModuleResult()


async def threema_intel(client: Client, seed: str) -> ModuleResult:
    """Threema Work ID profile."""
    h = _h2(seed)
    url = f"https://threema.id/{h}"
    try:
        r = await client.get(url, headers=_UA2)
        if r.status_code != 200 or len(r.text) < 200:
            return ModuleResult()
        og = _og2(r.text)
        if not og:
            return ModuleResult()
        return ModuleResult(findings=[Finding(kind="account", source="threema_intel", title=f"Threema: {og}", url=url, snippet=f"Threema ID: {og}", evidence="profile_page", tier=2, data={"class": "account", "platform": "threema", "value": h, "url": url})])
    except Exception:
        return ModuleResult()


async def mewe_intel(client: Client, seed: str) -> ModuleResult:
    """MeWe social network profile."""
    h = _h2(seed)
    url = f"https://mewe.com/i/{h}"
    try:
        r = await client.get(url, headers=_UA2)
        if r.status_code != 200 or len(r.text) < 200:
            return ModuleResult()
        og = _og2(r.text)
        if not og:
            return ModuleResult()
        return ModuleResult(findings=[Finding(kind="account", source="mewe_intel", title=f"MeWe: {og}", url=url, snippet=f"MeWe profile: {og}", evidence="profile_page", tier=2, data={"class": "account", "platform": "mewe", "value": h, "url": url})])
    except Exception:
        return ModuleResult()


async def minds_intel(client: Client, seed: str) -> ModuleResult:
    """Minds blockchain social profile."""
    h = _h2(seed)
    url = f"https://www.minds.com/{h}"
    try:
        r = await client.get(url, headers=_UA2)
        if r.status_code != 200 or len(r.text) < 200:
            return ModuleResult()
        og = re.sub(r"\s*\|\s*Minds$", "", _og2(r.text), flags=re.I).strip()
        if not og:
            return ModuleResult()
        return ModuleResult(findings=[Finding(kind="account", source="minds_intel", title=f"Minds: {og}", url=url, snippet=f"Minds social: {og}", evidence="profile_page", tier=2, data={"class": "account", "platform": "minds", "value": h, "url": url})])
    except Exception:
        return ModuleResult()


async def gab_intel(client: Client, seed: str) -> ModuleResult:
    """Gab social network profile."""
    h = _h2(seed)
    url = f"https://gab.com/{h}"
    try:
        r = await client.get(url, headers=_UA2)
        if r.status_code != 200 or len(r.text) < 200:
            return ModuleResult()
        og = _og2(r.text)
        if not og:
            return ModuleResult()
        return ModuleResult(findings=[Finding(kind="account", source="gab_intel", title=f"Gab: {og}", url=url, snippet=f"Gab profile: {og}", evidence="profile_page", tier=2, data={"class": "account", "platform": "gab", "value": h, "url": url})])
    except Exception:
        return ModuleResult()


async def parler_intel(client: Client, seed: str) -> ModuleResult:
    """Parler social network profile."""
    h = _h2(seed)
    url = f"https://parler.com/{h}"
    try:
        r = await client.get(url, headers=_UA2)
        if r.status_code != 200 or len(r.text) < 200:
            return ModuleResult()
        og = _og2(r.text)
        if not og:
            return ModuleResult()
        return ModuleResult(findings=[Finding(kind="account", source="parler_intel", title=f"Parler: {og}", url=url, snippet=f"Parler profile: {og}", evidence="profile_page", tier=2, data={"class": "account", "platform": "parler", "value": h, "url": url})])
    except Exception:
        return ModuleResult()


async def gettr_intel(client: Client, seed: str) -> ModuleResult:
    """GETTR social network profile."""
    h = _h2(seed)
    url = f"https://gettr.com/user/{h}"
    try:
        r = await client.get(url, headers=_UA2)
        if r.status_code != 200 or len(r.text) < 200:
            return ModuleResult()
        og = _og2(r.text)
        if not og:
            return ModuleResult()
        return ModuleResult(findings=[Finding(kind="account", source="gettr_intel", title=f"GETTR: {og}", url=url, snippet=f"GETTR profile: {og}", evidence="profile_page", tier=2, data={"class": "account", "platform": "gettr", "value": h, "url": url})])
    except Exception:
        return ModuleResult()


async def truth_social_intel(client: Client, seed: str) -> ModuleResult:
    """Truth Social profile."""
    h = _h2(seed)
    url = f"https://truthsocial.com/@{h}"
    try:
        r = await client.get(url, headers=_UA2)
        if r.status_code != 200 or len(r.text) < 200:
            return ModuleResult()
        og = _og2(r.text)
        if not og:
            return ModuleResult()
        return ModuleResult(findings=[Finding(kind="account", source="truth_social_intel", title=f"Truth Social: {og}", url=url, snippet=f"Truth Social profile: {og}", evidence="profile_page", tier=2, data={"class": "account", "platform": "truth_social", "value": h, "url": url})])
    except Exception:
        return ModuleResult()


async def rumble_profile_intel(client: Client, seed: str) -> ModuleResult:
    """Rumble video platform channel."""
    h = _h2(seed)
    url = f"https://rumble.com/c/{h}"
    try:
        r = await client.get(url, headers=_UA2)
        if r.status_code != 200 or len(r.text) < 200:
            return ModuleResult()
        og = re.sub(r"\s*-\s*Rumble$", "", _og2(r.text), flags=re.I).strip()
        if not og:
            return ModuleResult()
        return ModuleResult(findings=[Finding(kind="account", source="rumble_profile_intel", title=f"Rumble: {og}", url=url, snippet=f"Rumble channel: {og}", evidence="profile_page", tier=2, data={"class": "account", "platform": "rumble", "value": h, "url": url})])
    except Exception:
        return ModuleResult()


async def clouthub_intel(client: Client, seed: str) -> ModuleResult:
    """CloutHub social network profile."""
    h = _h2(seed)
    url = f"https://app.clouthub.com/#/users/u/{h}/posts"
    try:
        r = await client.get(url, headers=_UA2)
        if r.status_code != 200 or len(r.text) < 200:
            return ModuleResult()
        og = _og2(r.text)
        if not og:
            return ModuleResult()
        return ModuleResult(findings=[Finding(kind="account", source="clouthub_intel", title=f"CloutHub: {og}", url=url, snippet=f"CloutHub profile: {og}", evidence="profile_page", tier=2, data={"class": "account", "platform": "clouthub", "value": h, "url": url})])
    except Exception:
        return ModuleResult()


async def spreely_intel(client: Client, seed: str) -> ModuleResult:
    """Spreely social network profile."""
    h = _h2(seed)
    url = f"https://www.spreely.com/{h}"
    try:
        r = await client.get(url, headers=_UA2)
        if r.status_code != 200 or len(r.text) < 200:
            return ModuleResult()
        og = _og2(r.text)
        if not og:
            return ModuleResult()
        return ModuleResult(findings=[Finding(kind="account", source="spreely_intel", title=f"Spreely: {og}", url=url, snippet=f"Spreely profile: {og}", evidence="profile_page", tier=2, data={"class": "account", "platform": "spreely", "value": h, "url": url})])
    except Exception:
        return ModuleResult()


async def franksocial_intel(client: Client, seed: str) -> ModuleResult:
    """Frank Social profile."""
    h = _h2(seed)
    url = f"https://franksocial.com/u/{h}"
    try:
        r = await client.get(url, headers=_UA2)
        if r.status_code != 200 or len(r.text) < 200:
            return ModuleResult()
        og = _og2(r.text)
        if not og:
            return ModuleResult()
        return ModuleResult(findings=[Finding(kind="account", source="franksocial_intel", title=f"FrankSocial: {og}", url=url, snippet=f"FrankSocial profile: {og}", evidence="profile_page", tier=2, data={"class": "account", "platform": "franksocial", "value": h, "url": url})])
    except Exception:
        return ModuleResult()
