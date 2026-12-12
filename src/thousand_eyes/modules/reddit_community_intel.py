"""Reddit and community forum deep intelligence.

Covers Reddit JSON API (karma, cake day), subreddit moderator check, Lemmy, kBin,
Beehaw, SaidIt, Tildes, Lobste.rs JSON, HackerNews Firebase JSON, DEV.to JSON API,
Voat archive, Ruqqus archive, Aether P2P, Barnacl.es.  Real data extraction via
JSON APIs where available; HTML og:title elsewhere.
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult

_UA = {"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36"}
_JSON_UA = {
    "Accept": "application/json",
    "User-Agent": "Mozilla/5.0 (compatible; OSINT/1.0)",
}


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


# ---------------------------------------------------------------------------
# 1. reddit_user_deep
# ---------------------------------------------------------------------------
async def reddit_user_deep(client: Client, seed: str) -> ModuleResult:
    """Reddit user about.json — karma, cake day, moderator status."""
    h = _h(seed)
    if not h:
        return ModuleResult()
    try:
        r = await client.get(
            f"https://www.reddit.com/user/{h}/about.json",
            headers={"Accept": "application/json", "User-Agent": "Mozilla/5.0"},
        )
        if r.status_code != 200:
            return ModuleResult()
        d = r.json() or {}
        data = d.get("data") or {}
        if not data.get("name"):
            return ModuleResult()
        name = data.get("name") or h
        comment_karma = data.get("comment_karma", 0)
        link_karma = data.get("link_karma", 0)
        total_karma = comment_karma + link_karma
        created = data.get("created_utc")
        is_mod = data.get("is_mod") or False
        subreddit = data.get("subreddit") or {}
        bio = ""
        if isinstance(subreddit, dict):
            bio = (subreddit.get("public_description") or "").strip()
        created_str = ""
        if created:
            import datetime
            dt = datetime.datetime.fromtimestamp(float(created), tz=datetime.timezone.utc)
            created_str = dt.strftime("%Y-%m-%d")
        url = f"https://www.reddit.com/user/{name}"
        snippet = f"Reddit: u/{name} — {total_karma:,} karma"
        if created_str:
            snippet += f", joined {created_str}"
        if is_mod:
            snippet += " [moderator]"
        return ModuleResult(findings=[Finding(
            kind="account", source="reddit_user_deep",
            title=f"Reddit: u/{name}",
            url=url,
            snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "reddit", "value": name,
                  "url": url, "display_name": name, "karma": str(total_karma),
                  "created": created_str, "bio": bio[:200]},
        )])
    except Exception:
        return ModuleResult()


# ---------------------------------------------------------------------------
# 2. reddit_subreddit_intel
# ---------------------------------------------------------------------------
async def reddit_subreddit_intel(client: Client, seed: str) -> ModuleResult:
    """Reddit subreddit moderator check: https://www.reddit.com/r/{handle}/about.json"""
    h = _h(seed)
    if not h:
        return ModuleResult()
    try:
        r = await client.get(
            f"https://www.reddit.com/r/{h}/about.json",
            headers={"Accept": "application/json", "User-Agent": "Mozilla/5.0"},
        )
        if r.status_code != 200:
            return ModuleResult()
        d = r.json() or {}
        data = d.get("data") or {}
        if not data.get("display_name"):
            return ModuleResult()
        sub_name = data.get("display_name") or h
        subscribers = data.get("subscribers") or 0
        title = data.get("title") or ""
        created = data.get("created_utc")
        created_str = ""
        if created:
            import datetime
            dt = datetime.datetime.fromtimestamp(float(created), tz=datetime.timezone.utc)
            created_str = dt.strftime("%Y-%m-%d")
        url = f"https://www.reddit.com/r/{sub_name}"
        snippet = f"r/{sub_name} — {subscribers:,} subscribers"
        if title:
            snippet += f" | {title[:60]}"
        if created_str:
            snippet += f" (created {created_str})"
        return ModuleResult(findings=[Finding(
            kind="account", source="reddit_subreddit_intel",
            title=f"Reddit subreddit: r/{sub_name}",
            url=url,
            snippet=snippet,
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "reddit", "value": sub_name,
                  "url": url, "display_name": sub_name,
                  "subscribers": str(subscribers), "created": created_str},
        )])
    except Exception:
        return ModuleResult()


# ---------------------------------------------------------------------------
# 3. reddit_post_history
# ---------------------------------------------------------------------------
async def reddit_post_history(client: Client, seed: str) -> ModuleResult:
    """Reddit top posts summary: top 5 subreddits from user submitted posts."""
    h = _h(seed)
    if not h:
        return ModuleResult()
    try:
        r = await client.get(
            f"https://www.reddit.com/user/{h}/submitted.json?limit=25&sort=top",
            headers={"Accept": "application/json", "User-Agent": "Mozilla/5.0"},
        )
        if r.status_code != 200:
            return ModuleResult()
        d = r.json() or {}
        children = (d.get("data") or {}).get("children") or []
        if not children:
            return ModuleResult()
        subreddits: dict[str, int] = {}
        for child in children:
            cd = (child.get("data") or {})
            sr = cd.get("subreddit") or ""
            if sr:
                subreddits[sr] = subreddits.get(sr, 0) + 1
        top_srs = sorted(subreddits.items(), key=lambda x: x[1], reverse=True)[:5]
        sr_list = ", ".join(f"r/{sr}({cnt})" for sr, cnt in top_srs)
        url = f"https://www.reddit.com/user/{h}"
        return ModuleResult(findings=[Finding(
            kind="account", source="reddit_post_history",
            title=f"Reddit post history: u/{h}",
            url=url,
            snippet=f"u/{h} top subreddits: {sr_list}",
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "reddit", "value": h,
                  "url": url, "top_subreddits": sr_list},
        )])
    except Exception:
        return ModuleResult()


# ---------------------------------------------------------------------------
# 4. lemmy_instance_intel
# ---------------------------------------------------------------------------
async def lemmy_instance_intel(client: Client, seed: str) -> ModuleResult:
    """Lemmy federated: https://lemmy.ml/u/{handle}"""
    h = _h(seed)
    if not h:
        return ModuleResult()
    url = f"https://lemmy.ml/u/{h}"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200:
            return ModuleResult()
        og = _og(r.text)
        name = _strip(og, " - Lemmy", " | Lemmy")
        if not name or name.lower() == h:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="lemmy_instance_intel",
            title=f"Lemmy.ml: {h} — {name}",
            url=url,
            snippet=f"Lemmy federated forum account; display name: {name}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "lemmy", "value": h,
                  "url": url, "display_name": name},
        )])
    except Exception:
        return ModuleResult()


# ---------------------------------------------------------------------------
# 5. kbin_intel
# ---------------------------------------------------------------------------
async def kbin_intel(client: Client, seed: str) -> ModuleResult:
    """kBin federated: https://kbin.social/u/{handle}"""
    h = _h(seed)
    if not h:
        return ModuleResult()
    url = f"https://kbin.social/u/{h}"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200:
            return ModuleResult()
        og = _og(r.text)
        name = _strip(og, " - kbin.social", " | kBin")
        if not name or name.lower() == h:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="kbin_intel",
            title=f"kBin: {h} — {name}",
            url=url,
            snippet=f"kBin federated magazine/account; display name: {name}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "kbin", "value": h,
                  "url": url, "display_name": name},
        )])
    except Exception:
        return ModuleResult()


# ---------------------------------------------------------------------------
# 6. beehaw_intel
# ---------------------------------------------------------------------------
async def beehaw_intel(client: Client, seed: str) -> ModuleResult:
    """Beehaw Lemmy: https://beehaw.org/u/{handle}"""
    h = _h(seed)
    if not h:
        return ModuleResult()
    url = f"https://beehaw.org/u/{h}"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200:
            return ModuleResult()
        og = _og(r.text)
        name = _strip(og, " - Beehaw", " | Beehaw")
        if not name or name.lower() == h:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="beehaw_intel",
            title=f"Beehaw: {h} — {name}",
            url=url,
            snippet=f"Beehaw Lemmy community account; display name: {name}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "lemmy", "value": h,
                  "url": url, "display_name": name},
        )])
    except Exception:
        return ModuleResult()


# ---------------------------------------------------------------------------
# 7. voat_intel
# ---------------------------------------------------------------------------
async def voat_intel(client: Client, seed: str) -> ModuleResult:
    """Voat archive via web.archive.org."""
    h = _h(seed)
    if not h:
        return ModuleResult()
    archive_url = f"https://web.archive.org/web/*/voat.co/user/{h}"
    try:
        r = await client.get(
            f"https://web.archive.org/web/2020*/https://voat.co/user/{h}",
            headers=_UA,
        )
        if r.status_code != 200:
            return ModuleResult()
        if f"/user/{h}" not in r.text.lower():
            return ModuleResult()
        voat_url = f"https://voat.co/user/{h}"
        return ModuleResult(findings=[Finding(
            kind="account", source="voat_intel",
            title=f"Voat (archived): u/{h}",
            url=archive_url,
            snippet=f"Voat user profile archived on Wayback Machine for u/{h}",
            evidence="profile_page", tier=3,
            data={"class": "account", "platform": "voat", "value": h,
                  "url": voat_url},
        )])
    except Exception:
        return ModuleResult()


# ---------------------------------------------------------------------------
# 8. saidit_intel
# ---------------------------------------------------------------------------
async def saidit_intel(client: Client, seed: str) -> ModuleResult:
    """SaidIt.net: https://saidit.net/user/{handle}"""
    h = _h(seed)
    if not h:
        return ModuleResult()
    url = f"https://saidit.net/user/{h}"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200:
            return ModuleResult()
        og = _og(r.text)
        name = _strip(og, " - SaidIt", " | SaidIt")
        if not name or name.lower() == h:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="saidit_intel",
            title=f"SaidIt: u/{h} — {name}",
            url=url,
            snippet=f"SaidIt.net account; display name: {name}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "saidit", "value": h,
                  "url": url, "display_name": name},
        )])
    except Exception:
        return ModuleResult()


# ---------------------------------------------------------------------------
# 9. ruqqus_intel
# ---------------------------------------------------------------------------
async def ruqqus_intel(client: Client, seed: str) -> ModuleResult:
    """Ruqqus archive check via web.archive.org."""
    h = _h(seed)
    if not h:
        return ModuleResult()
    archive_url = f"https://web.archive.org/web/2021*/https://ruqqus.com/+{h}"
    try:
        r = await client.get(archive_url, headers=_UA)
        if r.status_code != 200:
            return ModuleResult()
        if "ruqqus" not in r.text.lower():
            return ModuleResult()
        ruqqus_url = f"https://ruqqus.com/+{h}"
        return ModuleResult(findings=[Finding(
            kind="account", source="ruqqus_intel",
            title=f"Ruqqus (archived): +{h}",
            url=archive_url,
            snippet=f"Ruqqus community +{h} archived on Wayback Machine",
            evidence="profile_page", tier=3,
            data={"class": "account", "platform": "ruqqus", "value": h,
                  "url": ruqqus_url},
        )])
    except Exception:
        return ModuleResult()


# ---------------------------------------------------------------------------
# 10. aether_intel
# ---------------------------------------------------------------------------
async def aether_intel(client: Client, seed: str) -> ModuleResult:
    """Aether P2P community check via public board listing."""
    h = _h(seed)
    if not h:
        return ModuleResult()
    url = f"https://getaether.net/boards/{h}"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200:
            return ModuleResult()
        og = _og(r.text)
        if not og or h.lower() not in og.lower():
            return ModuleResult()
        name = _strip(og, " - Aether", " | Aether")
        return ModuleResult(findings=[Finding(
            kind="account", source="aether_intel",
            title=f"Aether P2P: {h}" + (f" — {name}" if name and name.lower() != h else ""),
            url=url,
            snippet=f"Aether P2P community board for {h}",
            evidence="profile_page", tier=3,
            data={"class": "account", "platform": "aether", "value": h,
                  "url": url, "display_name": name},
        )])
    except Exception:
        return ModuleResult()


# ---------------------------------------------------------------------------
# 11. tildes_deep_intel
# ---------------------------------------------------------------------------
async def tildes_deep_intel(client: Client, seed: str) -> ModuleResult:
    """Tildes.net: https://tildes.net/user/{handle}"""
    h = _h(seed)
    if not h:
        return ModuleResult()
    url = f"https://tildes.net/user/{h}"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200:
            return ModuleResult()
        og = _og(r.text)
        name = _strip(og, " - Tildes", " | Tildes")
        if not name or name.lower() == h:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="tildes_deep_intel",
            title=f"Tildes.net: {h} — {name}",
            url=url,
            snippet=f"Tildes.net community account; display name: {name}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "tildes", "value": h,
                  "url": url, "display_name": name},
        )])
    except Exception:
        return ModuleResult()


# ---------------------------------------------------------------------------
# 12. lobsters_deep_intel
# ---------------------------------------------------------------------------
async def lobsters_deep_intel(client: Client, seed: str) -> ModuleResult:
    """Lobste.rs: JSON API with karma/stories/links."""
    h = _h(seed)
    if not h:
        return ModuleResult()
    try:
        r = await client.get(
            f"https://lobste.rs/~{h}.json",
            headers={"Accept": "application/json", "User-Agent": "Mozilla/5.0"},
        )
        if r.status_code != 200:
            return ModuleResult()
        d = r.json() or {}
        username = d.get("username") or h
        karma = d.get("karma") or 0
        about = d.get("about") or ""
        created_at = d.get("created_at") or ""
        invited_by = d.get("invited_by_user") or ""
        url = f"https://lobste.rs/~{username}"
        snippet = f"Lobste.rs: {username} — {karma} karma"
        if created_at:
            snippet += f", joined {created_at[:10]}"
        if invited_by:
            snippet += f", invited by {invited_by}"
        return ModuleResult(findings=[Finding(
            kind="account", source="lobsters_deep_intel",
            title=f"Lobste.rs: {username}",
            url=url,
            snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "lobsters", "value": username,
                  "url": url, "display_name": username,
                  "karma": str(karma), "about": about[:200],
                  "created": created_at[:10] if created_at else ""},
        )])
    except Exception:
        return ModuleResult()


# ---------------------------------------------------------------------------
# 13. hackernews_user_intel
# ---------------------------------------------------------------------------
async def hackernews_user_intel(client: Client, seed: str) -> ModuleResult:
    """HackerNews user: Firebase JSON API with karma, about, created."""
    h = _h(seed)
    if not h:
        return ModuleResult()
    try:
        r = await client.get(
            f"https://hacker-news.firebaseio.com/v0/user/{h}.json",
            headers={"Accept": "application/json"},
        )
        if r.status_code != 200:
            return ModuleResult()
        d = r.json()
        if not d or not isinstance(d, dict):
            return ModuleResult()
        hn_id = d.get("id") or h
        karma = d.get("karma") or 0
        created = d.get("created") or 0
        about = d.get("about") or ""
        # Strip HTML tags from about
        about_clean = re.sub(r"<[^>]+>", " ", about).strip()[:200]
        created_str = ""
        if created:
            import datetime
            dt = datetime.datetime.fromtimestamp(int(created), tz=datetime.timezone.utc)
            created_str = dt.strftime("%Y-%m-%d")
        url = f"https://news.ycombinator.com/user?id={hn_id}"
        snippet = f"HackerNews: {hn_id} — {karma:,} karma"
        if created_str:
            snippet += f", joined {created_str}"
        if about_clean:
            snippet += f" | about: {about_clean[:80]}"
        return ModuleResult(findings=[Finding(
            kind="account", source="hackernews_user_intel",
            title=f"HackerNews: {hn_id}",
            url=url,
            snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "hackernews", "value": hn_id,
                  "url": url, "display_name": hn_id,
                  "karma": str(karma), "created": created_str, "bio": about_clean},
        )])
    except Exception:
        return ModuleResult()


# ---------------------------------------------------------------------------
# 14. barnacl_es_intel
# ---------------------------------------------------------------------------
async def barnacl_es_intel(client: Client, seed: str) -> ModuleResult:
    """Barnacles aggregator check."""
    h = _h(seed)
    if not h:
        return ModuleResult()
    url = f"https://barnacl.es/u/{h}"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200:
            return ModuleResult()
        og = _og(r.text)
        name = _strip(og, " - barnacl.es", " | barnacl.es")
        if not name or name.lower() == h:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="barnacl_es_intel",
            title=f"Barnacl.es: {h} — {name}",
            url=url,
            snippet=f"Barnacles aggregator account; display name: {name}",
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "barnacles", "value": h,
                  "url": url, "display_name": name},
        )])
    except Exception:
        return ModuleResult()


# ---------------------------------------------------------------------------
# 15. dev_to_deep
# ---------------------------------------------------------------------------
async def dev_to_deep(client: Client, seed: str) -> ModuleResult:
    """DEV.to: JSON API with article count, name, location, GitHub/Twitter."""
    h = _h(seed)
    if not h:
        return ModuleResult()
    try:
        r = await client.get(
            f"https://dev.to/api/users/by_username?url={h}",
            headers={"Accept": "application/json"},
        )
        if r.status_code != 200:
            return ModuleResult()
        d = r.json() or {}
        if not d.get("username"):
            return ModuleResult()
        username = d.get("username") or h
        name = d.get("name") or username
        summary = d.get("summary") or ""
        location = d.get("location") or ""
        twitter = d.get("twitter_username") or ""
        github = d.get("github_username") or ""
        article_count = d.get("articles_count") or 0  # may not be present
        url = f"https://dev.to/{username}"
        snippet = f"DEV.to: {name}"
        extras = []
        if location:
            extras.append(f"location: {location}")
        if twitter:
            extras.append(f"Twitter: @{twitter}")
        if github:
            extras.append(f"GitHub: {github}")
        if article_count:
            extras.append(f"{article_count} articles")
        if extras:
            snippet += " — " + ", ".join(extras)
        return ModuleResult(findings=[Finding(
            kind="account", source="dev_to_deep",
            title=f"DEV.to: {username} ({name})",
            url=url,
            snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "devto", "value": username,
                  "url": url, "display_name": name, "location": location,
                  "twitter": twitter, "github": github,
                  "articles": str(article_count), "bio": summary[:200]},
        )])
    except Exception:
        return ModuleResult()
