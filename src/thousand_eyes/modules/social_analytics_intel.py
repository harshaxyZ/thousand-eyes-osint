"""Social media analytics and cross-platform aggregator arms.

Checks social analytics dashboards, link-in-bio aggregators, and
cross-platform presence trackers — all public profile pages.
"""

from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult

_UA = {"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36"}


def _h(seed: str) -> str:
    return seed.split("@")[0].lower() if "@" in seed else seed.lower()


def _og(html: str) -> str:
    m = re.search(
        r'<meta[^>]+(?:property=["\']og:title["\'][^>]+content=["\']([^"\']+)["\']'
        r'|content=["\']([^"\']+)["\'][^>]+property=["\']og:title["\'])',
        html, re.I
    )
    return (m.group(1) or m.group(2) or "").strip() if m else ""


def _strip(title: str, *suffixes) -> str:
    for suf in suffixes:
        title = re.sub(re.escape(suf) + r"$", "", title, flags=re.I).strip()
    return title


async def linktree_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Linktree link-in-bio aggregator profile."""
        h = _h(seed)
        url = f"https://linktr.ee/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        # Extract display name from og:title
        title = _strip(_og(r.text), " | Linktree", " | linktree")
        if not title:
            return ModuleResult()
        # Extract link count from page
        link_count_m = re.search(r'"links"\s*:\s*(\[.*?\])', r.text, re.S)
        link_count = 0
        if link_count_m:
            try:
                import json
                links = json.loads(link_count_m.group(1))
                link_count = len(links)
            except Exception:
                pass
        snippet = f"Linktree: {title}"
        if link_count:
            snippet += f" — {link_count} links"
        return ModuleResult(findings=[Finding(
            kind="account", source="linktree_intel",
            title=f"Linktree: {h}",
            url=url,
            snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "linktree", "value": h,
                  "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()

async def beacons_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Beacons link-in-bio profile."""
        h = _h(seed)
        url = f"https://beacons.ai/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " | Beacons", " - Beacons")
        if not title or title.lower() == "beacons":
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="beacons_intel",
            title=f"Beacons: {h}",
            url=url,
            snippet=f"Beacons link-in-bio: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "beacons", "value": h,
                  "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()

async def later_media_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Later.com link-in-bio profile."""
        h = _h(seed)
        url = f"https://later.com/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " | Later", " - Later")
        if not title or title.lower() == "later":
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="later_media_intel",
            title=f"Later.com: {h}",
            url=url,
            snippet=f"Later link-in-bio: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "later", "value": h,
                  "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()

async def campsite_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Campsite.bio link-in-bio profile."""
        h = _h(seed)
        url = f"https://campsite.bio/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " — Campsite", " | Campsite", " - Campsite")
        if not title or title.lower() == "campsite":
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="campsite_intel",
            title=f"Campsite.bio: {h}",
            url=url,
            snippet=f"Campsite link-in-bio: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "campsite", "value": h,
                  "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()

async def bio_link_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Bio.link profile aggregator."""
        h = _h(seed)
        url = f"https://bio.link/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " — Bio Link", " | Bio.link")
        if not title or title.lower() in ("bio link", "bio.link"):
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="bio_link_intel",
            title=f"Bio.link: {h}",
            url=url,
            snippet=f"Bio.link aggregator: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "bio_link", "value": h,
                  "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()

async def allmylinks_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """AllMyLinks aggregator profile."""
        h = _h(seed)
        url = f"https://allmylinks.com/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " — AllMyLinks", " | AllMyLinks")
        if not title or "allmylinks" in title.lower():
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="allmylinks_intel",
            title=f"AllMyLinks: {h}",
            url=url,
            snippet=f"AllMyLinks profile: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "allmylinks", "value": h,
                  "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()

async def carrd_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Carrd one-page personal site."""
        h = _h(seed)
        url = f"https://{h}.carrd.co"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " — Carrd", " | Carrd")
        if not title:
            # Try page title
            title_m = re.search(r'<title>([^<]+)</title>', r.text)
            if title_m:
                title = title_m.group(1).strip()
        if not title:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="carrd_intel",
            title=f"Carrd: {h}",
            url=url,
            snippet=f"Carrd one-page site: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "carrd", "value": h,
                  "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()

async def about_me_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """About.me personal profile page."""
        h = _h(seed)
        url = f"https://about.me/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " | about.me", " - about.me")
        if not title or title.lower() in ("about.me", ""):
            return ModuleResult()
        # Extract bio
        bio_m = re.search(r'<meta name="description" content="([^"]{20,200})"', r.text)
        snippet = f"about.me: {title}"
        if bio_m:
            snippet += f" — {bio_m.group(1)[:80]}"
        return ModuleResult(findings=[Finding(
            kind="account", source="about_me_intel",
            title=f"about.me: {h}",
            url=url,
            snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "about_me", "value": h,
                  "url": url, "display_name": title,
                  "real_name": title if " " in title else ""},
        )])
    except Exception:
        return ModuleResult()

async def gravatar_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Gravatar profile (email-keyed, works best with email)."""
        import hashlib
        h = seed.lower().strip()
        if "@" in h:
            md5 = hashlib.md5(h.encode()).hexdigest()
            evidence = "email_keyed"
        else:
            md5 = h.lower()[:32]
            evidence = "profile_page"
        url = f"https://www.gravatar.com/{md5}.json"
        r = await client.get(url, headers={"Accept": "application/json"})
        if r.status_code != 200:
            return ModuleResult()
        d = r.json() or {}
        entries = d.get("entry", [])
        if not entries:
            return ModuleResult()
        entry = entries[0]
        display = entry.get("displayName") or entry.get("preferredUsername") or h
        name = entry.get("name", {})
        real_name = name.get("formatted") or ""
        profile_url = entry.get("profileUrl") or f"https://www.gravatar.com/{md5}"
        snippet = f"Gravatar: {display}"
        if real_name:
            snippet += f" ({real_name})"
        return ModuleResult(findings=[Finding(
            kind="account", source="gravatar_intel",
            title=f"Gravatar: {display}",
            url=profile_url,
            snippet=snippet,
            evidence=evidence, tier=1,
            data={"class": "account", "platform": "gravatar", "value": md5,
                  "url": profile_url, "display_name": display,
                  "real_name": real_name},
        )])
    except Exception:
        return ModuleResult()

async def keybase_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Keybase cryptographic identity (JSON API)."""
        h = _h(seed)
        r = await client.get(
            f"https://keybase.io/_/api/1.0/user/lookup.json?username={h}",
            headers={"Accept": "application/json"}
        )
        if r.status_code != 200:
            return ModuleResult()
        d = r.json() or {}
        if d.get("status", {}).get("code") != 0:
            return ModuleResult()
        them = d.get("them", [])
        if not them:
            return ModuleResult()
        user = them[0]
        basics = user.get("basics") or {}
        profile = user.get("profile") or {}
        name = basics.get("username") or h
        full_name = profile.get("full_name") or ""
        location = profile.get("location") or ""
        bio = profile.get("bio") or ""
        # Count proofs
        proofs = user.get("proofs_summary", {}).get("all", [])
        url = f"https://keybase.io/{name}"
        snippet = f"Keybase: {name}"
        if full_name:
            snippet += f" ({full_name})"
        if proofs:
            snippet += f" — {len(proofs)} verified proofs"
        return ModuleResult(findings=[Finding(
            kind="account", source="keybase_intel",
            title=f"Keybase: {name}",
            url=url,
            snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "keybase", "value": name,
                  "url": url, "display_name": name,
                  "real_name": full_name},
        )])
    except Exception:
        return ModuleResult()

