"""Professional network and business profile arms.

Checks professional networks, conference speaker profiles,
corporate directories, and business verification services.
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


async def speakerdeck_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Speaker Deck presentation profiles."""
        h = _h(seed)
        url = f"https://speakerdeck.com/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " on Speaker Deck", " | Speaker Deck")
        if not title or "speaker deck" in title.lower():
            return ModuleResult()
        # Count decks
        count_m = re.search(r'(\d+)\s+(?:talks?|presentations?|decks?)', r.text, re.I)
        snippet = f"Speaker Deck: {title}"
        if count_m:
            snippet += f" — {count_m.group(1)} presentations"
        return ModuleResult(findings=[Finding(
            kind="account", source="speakerdeck_intel",
            title=f"Speaker Deck: {h}",
            url=url,
            snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "speakerdeck", "value": h,
                  "url": url, "display_name": title,
                  "real_name": title if " " in title else ""},
        )])
    except Exception:
        return ModuleResult()

async def slideshare_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """SlideShare presentation profiles."""
        h = _h(seed)
        url = f"https://www.slideshare.net/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " | SlideShare", " | slideshare")
        if not title or "slideshare" in title.lower():
            return ModuleResult()
        count_m = re.search(r'(\d+)\s+(?:presentations?|slides?|slideshows?)', r.text, re.I)
        snippet = f"SlideShare: {title}"
        if count_m:
            snippet += f" — {count_m.group(1)} presentations"
        return ModuleResult(findings=[Finding(
            kind="account", source="slideshare_intel",
            title=f"SlideShare: {h}",
            url=url,
            snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "slideshare", "value": h,
                  "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()

async def sessionize_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Sessionize conference speaker profile."""
        h = _h(seed)
        url = f"https://sessionize.com/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " | Sessionize", " - Sessionize")
        if not title or "sessionize" in title.lower():
            return ModuleResult()
        snippet = f"Sessionize speaker: {title}"
        # Look for sessions/talks count
        sessions_m = re.search(r'(\d+)\s+sessions?', r.text, re.I)
        if sessions_m:
            snippet += f" — {sessions_m.group(1)} sessions"
        return ModuleResult(findings=[Finding(
            kind="account", source="sessionize_intel",
            title=f"Sessionize: {h}",
            url=url,
            snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "sessionize", "value": h,
                  "url": url, "display_name": title,
                  "real_name": title if " " in title else ""},
        )])
    except Exception:
        return ModuleResult()

async def lanyrd_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Lanyrd conference profile (archived)."""
        h = _h(seed)
        url = f"https://lanyrd.com/profile/{h}/"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " on Lanyrd", " | Lanyrd")
        if not title or "lanyrd" in title.lower():
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="lanyrd_intel",
            title=f"Lanyrd: {h}",
            url=url,
            snippet=f"Lanyrd conference profile: {title}",
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "lanyrd", "value": h,
                  "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()

async def papercall_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """PaperCall CFP speaker profile."""
        h = _h(seed)
        url = f"https://www.papercall.io/speakers/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " | PaperCall.io", " - PaperCall.io")
        if not title or "papercall" in title.lower():
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="papercall_intel",
            title=f"PaperCall: {h}",
            url=url,
            snippet=f"PaperCall CFP speaker: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "papercall", "value": h,
                  "url": url, "display_name": title,
                  "real_name": title if " " in title else ""},
        )])
    except Exception:
        return ModuleResult()

async def crunchbase_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Crunchbase person or organization profile."""
        h = _h(seed)
        url = f"https://www.crunchbase.com/person/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code == 200 and len(r.text) > 500:
            title = _strip(_og(r.text), " - Crunchbase", " | Crunchbase")
            if title and "crunchbase" not in title.lower():
                snippet = f"Crunchbase person: {title}"
                return ModuleResult(findings=[Finding(
                    kind="account", source="crunchbase_intel",
                    title=f"Crunchbase: {h}",
                    url=url,
                    snippet=snippet,
                    evidence="profile_page", tier=1,
                    data={"class": "account", "platform": "crunchbase", "value": h,
                          "url": url, "display_name": title,
                          "real_name": title if " " in title else ""},
                )])
        # Try organization
        org_url = f"https://www.crunchbase.com/organization/{h}"
        r2 = await client.get(org_url, headers=_UA)
        if r2.status_code != 200 or len(r2.text) < 500:
            return ModuleResult()
        title = _strip(_og(r2.text), " - Crunchbase", " | Crunchbase")
        if not title or "crunchbase" in title.lower():
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="crunchbase_intel",
            title=f"Crunchbase org: {h}",
            url=org_url,
            snippet=f"Crunchbase organization: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "crunchbase_org", "value": h,
                  "url": org_url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()

async def angel_list_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """AngelList/Wellfound startup investor or founder profile."""
        h = _h(seed)
        url = f"https://wellfound.com/u/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " | Wellfound", " - Wellfound", " | AngelList")
        if not title or title.lower() in ("wellfound", "angellist"):
            return ModuleResult()
        snippet = f"Wellfound/AngelList: {title}"
        return ModuleResult(findings=[Finding(
            kind="account", source="angel_list_intel",
            title=f"Wellfound: {h}",
            url=url,
            snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "wellfound", "value": h,
                  "url": url, "display_name": title,
                  "real_name": title if " " in title else ""},
        )])
    except Exception:
        return ModuleResult()

async def producthunt_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Product Hunt maker/founder profile."""
        h = _h(seed)
        url = f"https://www.producthunt.com/@{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " — Product Hunt", " | Product Hunt", " - Product Hunt")
        if not title or "product hunt" in title.lower():
            return ModuleResult()
        # Extract follower count
        followers_m = re.search(r'"follower_count"\s*:\s*(\d+)', r.text)
        snippet = f"Product Hunt: {title}"
        if followers_m:
            snippet += f" — {followers_m.group(1)} followers"
        return ModuleResult(findings=[Finding(
            kind="account", source="producthunt_intel",
            title=f"Product Hunt: {h}",
            url=url,
            snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "producthunt", "value": h,
                  "url": url, "display_name": title,
                  "real_name": title if " " in title else ""},
        )])
    except Exception:
        return ModuleResult()

async def indiehackers_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Indie Hackers founder community profile."""
        h = _h(seed)
        url = f"https://www.indiehackers.com/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " — Indie Hackers", " | Indie Hackers")
        if not title or "indie hackers" in title.lower():
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="indiehackers_intel",
            title=f"Indie Hackers: {h}",
            url=url,
            snippet=f"Indie Hackers maker: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "indiehackers", "value": h,
                  "url": url, "display_name": title,
                  "real_name": title if " " in title else ""},
        )])
    except Exception:
        return ModuleResult()

async def makerlog_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Makerlog daily maker streak profile."""
        h = _h(seed)
        url = f"https://getmakerlog.com/@{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " — Makerlog", " | Makerlog")
        if not title or "makerlog" in title.lower():
            return ModuleResult()
        # Streak
        streak_m = re.search(r'(\d+)\s*day\s*streak', r.text, re.I)
        snippet = f"Makerlog maker: {title}"
        if streak_m:
            snippet += f" — {streak_m.group(1)}-day streak"
        return ModuleResult(findings=[Finding(
            kind="account", source="makerlog_intel",
            title=f"Makerlog: {h}",
            url=url,
            snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "makerlog", "value": h,
                  "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()

