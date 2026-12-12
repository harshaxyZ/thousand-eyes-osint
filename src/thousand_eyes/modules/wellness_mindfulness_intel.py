"""Mental health, mindfulness, wellness, and self-improvement platform arms.

Passive public profile detection for wellness and self-improvement platforms.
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
        html, re.I,
    )
    return (m.group(1) or m.group(2) or "").strip() if m else ""


def _strip(title: str, *suffixes: str) -> str:
    for suf in suffixes:
        title = re.sub(re.escape(suf) + r"$", "", title, flags=re.I).strip()
    return title


async def headspace_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Headspace meditation profile public detection."""
        h = _h(seed)
        url = f"https://www.headspace.com/profiles/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _strip(_og(r.text), " | Headspace", " - Headspace")
        if not og:
            return ModuleResult()
        snippet = f"Headspace: {og}"
        return ModuleResult(findings=[Finding(
            kind="account", source="headspace_intel",
            title=f"Headspace: {og}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "headspace", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()

async def calm_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Calm meditation app profile detection."""
        h = _h(seed)
        url = f"https://www.calm.com/users/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _strip(_og(r.text), " | Calm", " - Calm")
        if not og:
            return ModuleResult()
        snippet = f"Calm: {og}"
        return ModuleResult(findings=[Finding(
            kind="account", source="calm_intel",
            title=f"Calm: {og}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "calm", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()

async def insight_timer_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Insight Timer meditation community profile."""
        h = _h(seed)
        url = f"https://insighttimer.com/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _strip(_og(r.text), " on Insight Timer", " | Insight Timer")
        if not og:
            return ModuleResult()
        # Extract follower count
        follower_m = re.search(r'([\d,]+)\s*followers?', r.text, re.I)
        snippet = f"Insight Timer: {og}"
        if follower_m:
            snippet += f" — {follower_m.group(1)} followers"
        return ModuleResult(findings=[Finding(
            kind="account", source="insight_timer_intel",
            title=f"Insight Timer: {og}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "insight_timer", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()

async def habitica_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Habitica gamified habit tracker (JSON API)."""
        h = _h(seed)
        r = await client.get(
            f"https://habitica.com/api/v3/members/{h}",
            headers={"Accept": "application/json",
                     "x-client": "thousand-eyes-osint"}
        )
        if r.status_code != 200:
            return ModuleResult()
        d = r.json() or {}
        if not d.get("success"):
            return ModuleResult()
        data = d.get("data") or {}
        profile = data.get("profile") or {}
        auth = data.get("auth") or {}
        local_auth = auth.get("local") or {}
        username = local_auth.get("username") or h
        name = profile.get("name") or ""
        blurb = profile.get("blurb") or ""
        stats = data.get("stats") or {}
        level = stats.get("lvl") or 0
        gp = int(stats.get("gp") or 0)
        url = f"https://habitica.com/profile/{h}"
        snippet = f"Habitica: {name or username}"
        if level:
            snippet += f" — level {level}"
        if blurb:
            snippet += f" / {blurb[:60]}"
        return ModuleResult(findings=[Finding(
            kind="account", source="habitica_intel",
            title=f"Habitica: {name or username}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "habitica", "value": h,
                  "url": url, "display_name": username, "real_name": name,
                  "level": level},
        )])
    except Exception:
        return ModuleResult()

async def streaks_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Streaks productivity app profile."""
        h = _h(seed)
        url = f"https://streaksapp.com/users/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _strip(_og(r.text), " | Streaks", " - Streaks")
        if not og:
            return ModuleResult()
        snippet = f"Streaks: {og}"
        return ModuleResult(findings=[Finding(
            kind="account", source="streaks_intel",
            title=f"Streaks: {og}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "streaks", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()

async def bereal_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """BeReal photo sharing profile detection."""
        h = _h(seed)
        url = f"https://bere.al/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _strip(_og(r.text), " | BeReal", " - BeReal")
        if not og:
            return ModuleResult()
        snippet = f"BeReal: {og}"
        return ModuleResult(findings=[Finding(
            kind="account", source="bereal_intel",
            title=f"BeReal: {og}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "bereal", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()

async def notion_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Notion public profile / workspace pages."""
        h = _h(seed)
        url = f"https://www.notion.so/@{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _strip(_og(r.text), " – Notion", " | Notion", " - Notion")
        if not og:
            return ModuleResult()
        snippet = f"Notion: {og}"
        return ModuleResult(findings=[Finding(
            kind="account", source="notion_intel",
            title=f"Notion: {og}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "notion", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()

async def obsidian_publish_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Obsidian Publish knowledge base public detection."""
        h = _h(seed)
        url = f"https://publish.obsidian.md/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _strip(_og(r.text), " - Obsidian Publish", " | Obsidian Publish")
        if not og:
            return ModuleResult()
        snippet = f"Obsidian Publish: {og}"
        return ModuleResult(findings=[Finding(
            kind="account", source="obsidian_publish_intel",
            title=f"Obsidian Publish: {og}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "obsidian_publish", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()

async def roam_research_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Roam Research public graph detection."""
        h = _h(seed)
        url = f"https://roamresearch.com/#/app/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _strip(_og(r.text), " | Roam Research", " - Roam Research")
        if not og:
            return ModuleResult()
        snippet = f"Roam Research: {og}"
        return ModuleResult(findings=[Finding(
            kind="account", source="roam_research_intel",
            title=f"Roam Research: {og}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "roam_research", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()

async def logseq_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Logseq public graph detection."""
        h = _h(seed)
        url = f"https://logseq.com/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _strip(_og(r.text), " - Logseq", " | Logseq")
        if not og:
            return ModuleResult()
        snippet = f"Logseq: {og}"
        return ModuleResult(findings=[Finding(
            kind="account", source="logseq_intel",
            title=f"Logseq: {og}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "logseq", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()

async def goodreads_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Goodreads reader profile."""
        h = _h(seed)
        url = f"https://www.goodreads.com/user/show/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _strip(_og(r.text), " (Goodreads)", " | Goodreads")
        if not og:
            return ModuleResult()
        # Extract books read count
        books_m = re.search(r'(\d+)\s+(?:books?|read)', r.text, re.I)
        snippet = f"Goodreads: {og}"
        if books_m:
            snippet += f" — {books_m.group(1)} books"
        return ModuleResult(findings=[Finding(
            kind="account", source="goodreads_intel",
            title=f"Goodreads: {og}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "goodreads", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()

async def librarything_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """LibraryThing book catalog profile."""
        h = _h(seed)
        url = f"https://www.librarything.com/profile/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _strip(_og(r.text), " | LibraryThing", " - LibraryThing")
        if not og:
            return ModuleResult()
        snippet = f"LibraryThing: {og}"
        return ModuleResult(findings=[Finding(
            kind="account", source="librarything_intel",
            title=f"LibraryThing: {og}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "librarything", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()

async def bookshop_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Bookshop.org independent bookstore profile."""
        h = _h(seed)
        url = f"https://bookshop.org/contributors/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _strip(_og(r.text), " | Bookshop.org", " - Bookshop.org")
        if not og:
            return ModuleResult()
        snippet = f"Bookshop.org: {og}"
        return ModuleResult(findings=[Finding(
            kind="account", source="bookshop_intel",
            title=f"Bookshop.org: {og}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "bookshop", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()

async def storygraph_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """StoryGraph reading tracker profile."""
        h = _h(seed)
        url = f"https://app.thestorygraph.com/profile/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _strip(_og(r.text), " | The StoryGraph", " - StoryGraph")
        if not og:
            return ModuleResult()
        snippet = f"StoryGraph: {og}"
        return ModuleResult(findings=[Finding(
            kind="account", source="storygraph_intel",
            title=f"StoryGraph: {og}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "storygraph", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()

