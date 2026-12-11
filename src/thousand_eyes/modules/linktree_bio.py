"""Linktree + Beacons + other link-in-bio OSINT — the wildfire multiplier.

Link-in-bio platforms aggregate ALL of a person's social profiles in one place.
This is the single most powerful wildfire pivot: one URL → 10+ platform handles.

Linktree API (keyless):
  https://linktr.ee/api/profiles/{handle}
  Returns: profile_title, description, links[] each with url + title + type
  - Explicit platform links: Instagram, Twitter, TikTok, YouTube, etc.
  - Website links → domain arm trigger
  - Email links → email arm trigger

Beacons.ai:
  Next.js app, JSON in __NEXT_DATA__
  Returns: username, display_name, bio, links[], contact info

Campsite.bio:
  https://campsite.bio/{handle} → HTML scrape → platform links

About.me:
  https://about.me/{handle} → og:title, structured links

Carrd.co:
  https://{handle}.carrd.co → HTML scrape → email, social links

Solo.to:
  https://solo.to/{handle} → HTML scrape → links

The goal: extract EVERY platform link and emit_lead for each one.
This triggers the wildfire — each handle found spawns new arm runs.
"""
from __future__ import annotations

import re
from urllib.parse import urlparse

from ..http import Client, describe
from ..models import Finding, ModuleResult

# Map domain → platform key for emit_lead
_PLATFORM_MAP = {
    "instagram.com": "instagram", "twitter.com": "twitter", "x.com": "twitter",
    "tiktok.com": "tiktok", "youtube.com": "youtube", "github.com": "github",
    "linkedin.com": "linkedin", "facebook.com": "facebook",
    "spotify.com": "spotify", "soundcloud.com": "soundcloud",
    "twitch.tv": "twitch", "discord.gg": "discord", "discord.com": "discord",
    "telegram.me": "telegram", "t.me": "telegram",
    "patreon.com": "patreon", "ko-fi.com": "kofi",
    "substack.com": "substack", "medium.com": "medium",
    "pinterest.com": "pinterest", "snapchat.com": "snapchat",
    "reddit.com": "reddit", "tumblr.com": "tumblr",
    "behance.net": "behance", "dribbble.com": "dribbble",
    "artstation.com": "artstation", "deviantart.com": "deviantart",
    "cash.app": "cashapp", "venmo.com": "venmo",
    "etsy.com": "etsy", "gumroad.com": "gumroad",
}


def _extract_handle_from_url(url: str, platform: str) -> str:
    """Extract handle from a platform URL."""
    try:
        path = urlparse(url).path.strip("/")
        parts = path.split("/")
        if platform in ("instagram", "twitter", "tiktok", "github", "linkedin_in"):
            return parts[0] if parts else ""
        elif platform == "youtube":
            for p in parts:
                if p.startswith("@"):
                    return p.lstrip("@")
                elif p in ("channel", "c", "user") and len(parts) > parts.index(p) + 1:
                    return parts[parts.index(p) + 1]
        return parts[-1] if parts else ""
    except Exception:
        return ""


async def linktree_bio(client: Client, seed: str) -> ModuleResult:
    """Linktree + Beacons + About.me link-in-bio wildfire expansion."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="linktree_bio: no handle")

    findings: list[Finding] = []
    all_links: list[str] = []

    # 1. Linktree API
    try:
        lt_data = await client.get_json(
            "https://linktr.ee/api/profiles/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
            timeout=5.0,
        )
        if isinstance(lt_data, dict) and lt_data.get("id"):
            profile_title = lt_data.get("profile_title") or handle
            description = lt_data.get("description") or ""
            links = lt_data.get("links") or []
            avatar = lt_data.get("avatar_url") or ""

            findings.append(Finding(
                kind="account", source="linktree_bio",
                title="Linktree: " + profile_title,
                url="https://linktr.ee/" + handle,
                snippet="Linktree profile=" + profile_title + " links=" + str(len(links)),
                evidence="profile_page", tier=2,
                data={"class": "account", "platform": "linktree"},
            ))

            if profile_title and profile_title.lower() != handle.lower():
                findings.append(Finding(
                    kind="identity", source="linktree_bio",
                    title="Linktree name: " + profile_title,
                    url="https://linktr.ee/" + handle,
                    snippet="Linktree display name=" + profile_title,
                    evidence="profile_page", tier=1,
                    data={"class": "name", "value": profile_title},
                ))

            for link in links:
                url_val = link.get("url") or ""
                if url_val:
                    all_links.append(url_val)
    except Exception:
        pass

    # 2. Beacons.ai (Next.js __NEXT_DATA__)
    try:
        bc_resp = await client.get(
            "https://beacons.ai/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
            timeout=5.0,
            follow_redirects=True,
        )
        if bc_resp.status_code == 200:
            html = bc_resp.text
            bc_title_m = re.search(r'<meta property="og:title" content="([^"]{3,80})"', html)
            bc_desc_m = re.search(r'<meta property="og:description" content="([^"]{5,300})"', html)
            links_ms = re.findall(r'"url"\s*:\s*"(https?://[^"]{5,150})"', html)
            all_links.extend(links_ms)
            if bc_title_m:
                bc_name = bc_title_m.group(1).replace(" | beacons.ai", "").strip()
                if bc_name and bc_name.lower() != handle.lower():
                    findings.append(Finding(
                        kind="account", source="linktree_bio",
                        title="Beacons.ai: " + bc_name,
                        url="https://beacons.ai/" + handle,
                        snippet="Beacons.ai=" + bc_name,
                        evidence="profile_page", tier=2,
                        data={"class": "account", "platform": "beacons"},
                    ))
    except Exception:
        pass

    # 3. About.me
    try:
        am_resp = await client.get(
            "https://about.me/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
            timeout=4.0,
            follow_redirects=True,
        )
        if am_resp.status_code == 200:
            html = am_resp.text
            am_title_m = re.search(r'<meta property="og:title" content="([^"]{3,80})"', html)
            am_desc_m = re.search(r'<meta property="og:description" content="([^"]{5,300})"', html)
            social_ms = re.findall(r'href="(https?://(?:twitter|instagram|github|linkedin|facebook)[^"]{5,100})"', html)
            all_links.extend(social_ms)
            if am_title_m:
                am_name = am_title_m.group(1).replace(" | about.me", "").strip()
                if am_name and am_name.lower() != handle.lower():
                    findings.append(Finding(
                        kind="account", source="linktree_bio",
                        title="About.me: " + am_name,
                        url="https://about.me/" + handle,
                        snippet="About.me=" + am_name + (" — " + am_desc_m.group(1)[:60] if am_desc_m else ""),
                        evidence="profile_page", tier=2,
                        data={"class": "account", "platform": "aboutme"},
                    ))
                    if re.match(r'^[A-Z][a-z]+ [A-Z][a-z]+$', am_name):
                        findings.append(Finding(
                            kind="identity", source="linktree_bio",
                            title="About.me real name: " + am_name,
                            url="https://about.me/" + handle,
                            snippet="About.me name=" + am_name,
                            evidence="profile_page", tier=1,
                            data={"class": "name", "value": am_name},
                        ))
    except Exception:
        pass

    # 4. Campsite.bio
    try:
        cb_resp = await client.get(
            "https://campsite.bio/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
            timeout=4.0,
            follow_redirects=True,
        )
        if cb_resp.status_code == 200:
            html = cb_resp.text
            links_ms = re.findall(r'href="(https?://[^"]{5,150})"', html)
            all_links.extend([l for l in links_ms if "campsite.bio" not in l])
    except Exception:
        pass

    # Process all collected links — emit platform pivots
    seen_platforms: set[str] = set()
    seen_domains: set[str] = set()
    for url_val in all_links:
        try:
            parsed = urlparse(url_val)
            domain = parsed.netloc.lower().lstrip("www.")
            platform = _PLATFORM_MAP.get(domain, "")

            if platform and platform not in seen_platforms:
                seen_platforms.add(platform)
                ph = _extract_handle_from_url(url_val, platform)
                findings.append(Finding(
                    kind="signal", source="linktree_bio",
                    title="Link-in-bio → " + platform + ("/@" + ph if ph else ""),
                    url=url_val,
                    snippet="Link-in-bio platform: " + platform + " url=" + url_val[:80],
                    evidence="profile_page", tier=1,
                    data={"class": "account", "platform": platform,
                          "value": ph or url_val},
                ))
            elif not platform and domain not in seen_domains and len(domain) > 4:
                seen_domains.add(domain)
                # Email link
                if url_val.startswith("mailto:"):
                    em = url_val[7:].split("?")[0].lower()
                    findings.append(Finding(
                        kind="identity", source="linktree_bio",
                        title="Email from bio: " + em,
                        url="https://" + domain,
                        snippet="mailto: link in bio=" + em,
                        evidence="profile_page", tier=1,
                        data={"class": "email", "value": em},
                        emit_lead={"kind": "email", "value": em},
                    ))
                elif domain not in ("linktr.ee", "beacons.ai", "about.me", "campsite.bio"):
                    findings.append(Finding(
                        kind="signal", source="linktree_bio",
                        title="Bio website: " + domain,
                        url=url_val,
                        snippet="Website link in bio: " + url_val[:80],
                        evidence="profile_page", tier=2,
                        data={"class": "webmention", "value": domain},
                        emit_lead={"kind": "domain", "value": domain},
                    ))
        except Exception:
            continue

    if not findings:
        return ModuleResult(error="linktree_bio: not found on Linktree, Beacons, or About.me")
    return ModuleResult(findings=findings)
