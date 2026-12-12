"""Internet forum and community platform arms.

Covers Reddit deep, Quora, Wikipedia editors, Stack Exchange family, Discourse forums.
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


async def reddit_deep_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Reddit user profile deep lookup (JSON API)."""
        h = _h(seed)
        r = await client.get(
            f"https://www.reddit.com/user/{h}/about.json",
            headers={**_UA, "Accept": "application/json"}
        )
        if r.status_code != 200:
            return ModuleResult()
        d = r.json() or {}
        data = d.get("data") or {}
        if data.get("is_suspended") or data.get("is_blocked"):
            return ModuleResult()
        name = data.get("name") or h
        karma = data.get("total_karma") or (
            (data.get("link_karma") or 0) + (data.get("comment_karma") or 0)
        )
        cake_day = data.get("created_utc", 0)
        url = f"https://www.reddit.com/user/{name}/"
        snippet = f"Reddit user: u/{name}"
        if karma:
            snippet += f" ({karma:,} karma)"
        return ModuleResult(findings=[Finding(
            kind="account", source="reddit_deep_intel",
            title=f"Reddit: u/{name}",
            url=url,
            snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "reddit", "value": name,
                  "url": url, "display_name": name},
        )])
    except Exception:
        return ModuleResult()

async def quora_deep_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Quora Q&A platform profile."""
        h = _h(seed)
        url = f"https://www.quora.com/profile/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " - Quora", " | Quora")
        if not title or title.lower() in ("quora", ""):
            return ModuleResult()
        # Try to get answer count
        answers_m = re.search(r'(\d[\d,]+)\s+answers?', r.text, re.I)
        snippet = f"Quora contributor: {title}"
        if answers_m:
            snippet += f" — {answers_m.group(1)} answers"
        return ModuleResult(findings=[Finding(
            kind="account", source="quora_deep_intel",
            title=f"Quora: {h}",
            url=url,
            snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "quora", "value": h,
                  "url": url, "display_name": title,
                  "real_name": title if " " in title else ""},
        )])
    except Exception:
        return ModuleResult()

async def stackexchange_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Stack Exchange network user profile (StackApps API)."""
        h = _h(seed)
        r = await client.get(
            f"https://api.stackexchange.com/2.3/users?inname={h}&site=stackoverflow&pagesize=5&filter=default",
            headers={"Accept": "application/json"}
        )
        if r.status_code != 200:
            return ModuleResult()
        d = r.json() or {}
        items = d.get("items", [])
        if not items:
            return ModuleResult()
        # Find best match
        best = None
        for item in items[:5]:
            if str(item.get("display_name", "")).lower().replace(" ", "") == h.lower().replace("-", "").replace("_", ""):
                best = item
                break
        if not best:
            best = items[0]  # take top result
        name = best.get("display_name") or h
        user_id = best.get("user_id")
        link = best.get("link") or f"https://stackoverflow.com/users/{user_id}"
        rep = best.get("reputation", 0)
        snippet = f"Stack Overflow: {name}"
        if rep:
            snippet += f" (rep: {rep:,})"
        return ModuleResult(findings=[Finding(
            kind="account", source="stackexchange_intel",
            title=f"Stack Overflow: {name}",
            url=link,
            snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "stackoverflow", "value": str(user_id or h),
                  "url": link, "display_name": name},
        )])
    except Exception:
        return ModuleResult()

async def stackexchange_meta_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Stack Exchange cross-network profile (all sites)."""
        h = _h(seed)
        r = await client.get(
            f"https://api.stackexchange.com/2.3/users?inname={h}&site=stackexchange&pagesize=3&filter=default",
            headers={"Accept": "application/json"}
        )
        if r.status_code != 200:
            return ModuleResult()
        d = r.json() or {}
        items = d.get("items", [])
        if not items:
            return ModuleResult()
        best = items[0]
        name = best.get("display_name") or h
        user_id = best.get("user_id")
        link = best.get("link") or f"https://stackexchange.com/users/{user_id}"
        rep = best.get("reputation", 0)
        return ModuleResult(findings=[Finding(
            kind="account", source="stackexchange_meta_intel",
            title=f"StackExchange: {name}",
            url=link,
            snippet=f"Stack Exchange network: {name} (rep: {rep:,})",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "stackexchange", "value": str(user_id or h),
                  "url": link, "display_name": name},
        )])
    except Exception:
        return ModuleResult()

async def wikipedia_editor_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Wikipedia editor contributions (MediaWiki API)."""
        h = _h(seed)
        r = await client.get(
            f"https://en.wikipedia.org/w/api.php?action=query&list=users&ususers={h}&usprop=editcount|registration|groups&format=json",
            headers={"Accept": "application/json"}
        )
        if r.status_code != 200:
            return ModuleResult()
        d = r.json() or {}
        users = d.get("query", {}).get("users", [])
        if not users or users[0].get("missing") is not None:
            return ModuleResult()
        user = users[0]
        name = user.get("name") or h
        edit_count = user.get("editcount", 0)
        registration = user.get("registration", "")[:10]
        url = f"https://en.wikipedia.org/wiki/User:{name}"
        snippet = f"Wikipedia editor: {name}"
        if edit_count:
            snippet += f" — {edit_count:,} edits"
        if registration:
            snippet += f" (since {registration})"
        return ModuleResult(findings=[Finding(
            kind="account", source="wikipedia_editor_intel",
            title=f"Wikipedia editor: {name}",
            url=url,
            snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "wikipedia", "value": name,
                  "url": url, "display_name": name},
        )])
    except Exception:
        return ModuleResult()

async def discourse_meta_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Discourse Meta (official Discourse forum) user profile."""
        h = _h(seed)
        r = await client.get(
            f"https://meta.discourse.org/u/{h}.json",
            headers={"Accept": "application/json"}
        )
        if r.status_code != 200:
            return ModuleResult()
        d = r.json() or {}
        user = d.get("user") or {}
        if not user:
            return ModuleResult()
        name = user.get("name") or user.get("username") or h
        username = user.get("username") or h
        trust = user.get("trust_level", 0)
        url = f"https://meta.discourse.org/u/{username}"
        snippet = f"Discourse Meta forum: {name}"
        if trust:
            snippet += f" (trust level {trust})"
        return ModuleResult(findings=[Finding(
            kind="account", source="discourse_meta_intel",
            title=f"Discourse Meta: {username}",
            url=url,
            snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "discourse_meta", "value": username,
                  "url": url, "display_name": name},
        )])
    except Exception:
        return ModuleResult()

async def lemmy_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Lemmy federated Reddit alternative (lemmy.world) profile."""
        h = _h(seed)
        r = await client.get(
            f"https://lemmy.world/api/v3/user?username={h}",
            headers={"Accept": "application/json"}
        )
        if r.status_code != 200:
            return ModuleResult()
        d = r.json() or {}
        person = (d.get("person_view") or {}).get("person") or {}
        if not person:
            return ModuleResult()
        name = person.get("display_name") or person.get("name") or h
        url = person.get("actor_id") or f"https://lemmy.world/u/{h}"
        post_count = (d.get("person_view") or {}).get("counts", {}).get("post_count", 0)
        snippet = f"Lemmy federated forum: {name}"
        if post_count:
            snippet += f" — {post_count} posts"
        return ModuleResult(findings=[Finding(
            kind="account", source="lemmy_intel",
            title=f"Lemmy: {h}",
            url=url,
            snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "lemmy", "value": h,
                  "url": url, "display_name": name},
        )])
    except Exception:
        return ModuleResult()

async def hackernews_deep_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Hacker News user profile (Algolia API)."""
        h = _h(seed)
        r = await client.get(
            f"https://hacker-news.firebaseio.com/v0/user/{h}.json",
            headers={"Accept": "application/json"}
        )
        if r.status_code != 200:
            return ModuleResult()
        d = r.json()
        if not d or not d.get("id"):
            return ModuleResult()
        name = d.get("id") or h
        karma = d.get("karma", 0)
        created = d.get("created", 0)
        url = f"https://news.ycombinator.com/user?id={name}"
        snippet = f"Hacker News: {name}"
        if karma:
            snippet += f" ({karma:,} karma)"
        return ModuleResult(findings=[Finding(
            kind="account", source="hackernews_deep_intel",
            title=f"HackerNews: {name}",
            url=url,
            snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "hackernews", "value": name,
                  "url": url, "display_name": name},
        )])
    except Exception:
        return ModuleResult()

