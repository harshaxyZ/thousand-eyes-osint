"""Community and forum platform intelligence — 15 arms.

Covers Discourse, Flarum, Lemmy, Lobsters, Tildes and other public forums
where real usernames persist across years.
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
        html,
        re.I,
    )
    return (m.group(1) or m.group(2) or "").strip() if m else ""


def _strip(title: str, *suffixes: str) -> str:
    for suf in suffixes:
        title = re.sub(re.escape(suf) + r"$", "", title, flags=re.I).strip()
    return title


# ---------------------------------------------------------------------------
# 1. discourse_intel  — JSON API (meta.discourse.org)
# ---------------------------------------------------------------------------
async def discourse_intel(client: Client, seed: str) -> ModuleResult:
    try:
        h = _h(seed)
        r = await client.get(
            f"https://meta.discourse.org/u/{h}.json",
            headers={"Accept": "application/json"},
        )
        if r.status_code != 200:
            return ModuleResult()
        d = r.json() or {}
        user = d.get("user") or {}
        username = user.get("username") or h
        name = user.get("name") or ""
        trust_level = user.get("trust_level") or 0
        post_count = user.get("post_count") or 0
        bio = user.get("bio_excerpt") or ""
        url = f"https://meta.discourse.org/u/{username}"
        snippet = f"Discourse (meta): {username}"
        if name:
            snippet += f" ({name})"
        if post_count:
            snippet += f" — {post_count} posts"
        if bio:
            snippet += f" / {bio[:60]}"
        return ModuleResult(findings=[Finding(
            kind="account", source="discourse_intel",
            title=f"Discourse: {username}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "discourse", "value": h,
                  "url": url, "display_name": username, "real_name": name,
                  "post_count": post_count, "trust_level": trust_level},
        )])


    # ---------------------------------------------------------------------------
    # 2. flarum_intel
    # ---------------------------------------------------------------------------
    except Exception:
        return ModuleResult()

async def flarum_intel(client: Client, seed: str) -> ModuleResult:
    try:
        h = _h(seed)
        url = f"https://discuss.flarum.org/u/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200:
            return ModuleResult()
        title = _strip(_og(r.text), " | Flarum Community", " - Flarum")
        if not title:
            return ModuleResult()
        snippet = f"Flarum: {title} (@{h})"
        return ModuleResult(findings=[Finding(
            kind="account", source="flarum_intel",
            title=f"Flarum: {title}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "flarum", "value": h, "url": url},
        )])


    # ---------------------------------------------------------------------------
    # 3. vanilla_forums_intel
    # ---------------------------------------------------------------------------
    except Exception:
        return ModuleResult()

async def vanilla_forums_intel(client: Client, seed: str) -> ModuleResult:
    try:
        h = _h(seed)
        url = f"https://vanillaforums.com/profile/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200:
            return ModuleResult()
        title = _strip(_og(r.text), " | Vanilla Forums", " - Vanilla Forums")
        if not title:
            return ModuleResult()
        snippet = f"Vanilla Forums: {title}"
        return ModuleResult(findings=[Finding(
            kind="account", source="vanilla_forums_intel",
            title=f"Vanilla Forums: {title}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "vanilla_forums", "value": h, "url": url},
        )])


    # ---------------------------------------------------------------------------
    # 4. phpbb_intel
    # ---------------------------------------------------------------------------
    except Exception:
        return ModuleResult()

async def phpbb_intel(client: Client, seed: str) -> ModuleResult:
    try:
        h = _h(seed)
        url = f"https://www.phpbb.com/community/memberlist.php?mode=viewprofile&un={h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200:
            return ModuleResult()
        title = _strip(_og(r.text), " • phpBB", " - phpBB")
        if not title:
            return ModuleResult()
        snippet = f"phpBB: {title}"
        return ModuleResult(findings=[Finding(
            kind="account", source="phpbb_intel",
            title=f"phpBB: {title}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "phpbb", "value": h, "url": url},
        )])


    # ---------------------------------------------------------------------------
    # 5. xenforo_intel
    # ---------------------------------------------------------------------------
    except Exception:
        return ModuleResult()

async def xenforo_intel(client: Client, seed: str) -> ModuleResult:
    try:
        h = _h(seed)
        url = f"https://xenforo.com/community/members/{h}/"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200:
            return ModuleResult()
        title = _strip(_og(r.text), " | XenForo", " - XenForo")
        if not title:
            return ModuleResult()
        snippet = f"XenForo: {title}"
        return ModuleResult(findings=[Finding(
            kind="account", source="xenforo_intel",
            title=f"XenForo: {title}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "xenforo", "value": h, "url": url},
        )])


    # ---------------------------------------------------------------------------
    # 6. invision_intel
    # ---------------------------------------------------------------------------
    except Exception:
        return ModuleResult()

async def invision_intel(client: Client, seed: str) -> ModuleResult:
    try:
        h = _h(seed)
        url = f"https://invisioncommunity.com/profile/{h}/"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200:
            return ModuleResult()
        title = _strip(_og(r.text), " - Invision Community", " | Invision Community")
        if not title:
            return ModuleResult()
        snippet = f"Invision Community: {title}"
        return ModuleResult(findings=[Finding(
            kind="account", source="invision_intel",
            title=f"Invision Community: {title}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "invision", "value": h, "url": url},
        )])


    # ---------------------------------------------------------------------------
    # 7. lemmy_deep_intel  — JSON API
    # ---------------------------------------------------------------------------
    except Exception:
        return ModuleResult()

async def lemmy_deep_intel(client: Client, seed: str) -> ModuleResult:
    try:
        h = _h(seed)
        r = await client.get(
            f"https://lemmy.ml/api/v3/user?username={h}",
            headers={"Accept": "application/json"},
        )
        if r.status_code != 200:
            return ModuleResult()
        d = r.json() or {}
        person = (d.get("person_view") or {}).get("person") or {}
        counts = (d.get("person_view") or {}).get("counts") or {}
        username = person.get("name") or h
        display_name = person.get("display_name") or ""
        bio = person.get("bio") or ""
        post_count = counts.get("post_count") or 0
        comment_count = counts.get("comment_count") or 0
        url = f"https://lemmy.ml/u/{username}"
        snippet = f"Lemmy: {display_name or username} (@{username})"
        if post_count or comment_count:
            snippet += f" — {post_count} posts, {comment_count} comments"
        if bio:
            snippet += f" / {bio[:60]}"
        return ModuleResult(findings=[Finding(
            kind="account", source="lemmy_deep_intel",
            title=f"Lemmy: {display_name or username}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "lemmy", "value": h,
                  "url": url, "display_name": username, "real_name": display_name,
                  "post_count": post_count, "comment_count": comment_count},
        )])


    # ---------------------------------------------------------------------------
    # 8. beehaw_deep_intel
    # ---------------------------------------------------------------------------
    except Exception:
        return ModuleResult()

async def beehaw_deep_intel(client: Client, seed: str) -> ModuleResult:
    try:
        h = _h(seed)
        r = await client.get(
            f"https://beehaw.org/api/v3/user?username={h}",
            headers={"Accept": "application/json"},
        )
        if r.status_code != 200:
            return ModuleResult()
        d = r.json() or {}
        person = (d.get("person_view") or {}).get("person") or {}
        counts = (d.get("person_view") or {}).get("counts") or {}
        username = person.get("name") or h
        post_count = counts.get("post_count") or 0
        comment_count = counts.get("comment_count") or 0
        url = f"https://beehaw.org/u/{username}"
        snippet = f"Beehaw: {username} — {post_count} posts, {comment_count} comments"
        return ModuleResult(findings=[Finding(
            kind="account", source="beehaw_deep_intel",
            title=f"Beehaw: {username}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "beehaw", "value": h,
                  "url": url, "display_name": username,
                  "post_count": post_count, "comment_count": comment_count},
        )])


    # ---------------------------------------------------------------------------
    # 9. kbin_deep_intel
    # ---------------------------------------------------------------------------
    except Exception:
        return ModuleResult()

async def kbin_deep_intel(client: Client, seed: str) -> ModuleResult:
    try:
        h = _h(seed)
        url = f"https://kbin.social/u/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200:
            return ModuleResult()
        title = _strip(_og(r.text), " — kbin.social", " - kbin")
        if not title:
            return ModuleResult()
        snippet = f"Kbin.social: {title} (@{h})"
        return ModuleResult(findings=[Finding(
            kind="account", source="kbin_deep_intel",
            title=f"Kbin: {title}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "kbin", "value": h, "url": url},
        )])


    # ---------------------------------------------------------------------------
    # 10. lobsters_deep_intel  — JSON API
    # ---------------------------------------------------------------------------
    except Exception:
        return ModuleResult()

async def lobsters_deep_intel(client: Client, seed: str) -> ModuleResult:
    try:
        h = _h(seed)
        r = await client.get(
            f"https://lobste.rs/u/{h}.json",
            headers={"Accept": "application/json"},
        )
        if r.status_code != 200:
            return ModuleResult()
        d = r.json() or {}
        username = d.get("username") or h
        karma = d.get("karma") or 0
        created = d.get("created_at") or ""
        about = d.get("about") or ""
        url = f"https://lobste.rs/u/{username}"
        snippet = f"Lobsters: {username} — karma {karma}"
        if created:
            snippet += f", joined {created[:10]}"
        if about:
            snippet += f" / {about[:60]}"
        return ModuleResult(findings=[Finding(
            kind="account", source="lobsters_deep_intel",
            title=f"Lobsters: {username}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "lobsters", "value": h,
                  "url": url, "display_name": username, "karma": karma},
        )])


    # ---------------------------------------------------------------------------
    # 11. tildes_deep_intel
    # ---------------------------------------------------------------------------
    except Exception:
        return ModuleResult()

async def tildes_deep_intel(client: Client, seed: str) -> ModuleResult:
    try:
        h = _h(seed)
        url = f"https://tildes.net/user/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200:
            return ModuleResult()
        title = _strip(_og(r.text), " — Tildes", " - Tildes")
        if not title:
            return ModuleResult()
        snippet = f"Tildes.net: {title} (~{h})"
        return ModuleResult(findings=[Finding(
            kind="account", source="tildes_deep_intel",
            title=f"Tildes: {title}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "tildes", "value": h, "url": url},
        )])


    # ---------------------------------------------------------------------------
    # 12. saidit_deep_intel  — JSON API
    # ---------------------------------------------------------------------------
    except Exception:
        return ModuleResult()

async def saidit_deep_intel(client: Client, seed: str) -> ModuleResult:
    try:
        h = _h(seed)
        r = await client.get(
            f"https://saidit.net/user/{h}/about.json",
            headers=_UA,
        )
        if r.status_code != 200:
            return ModuleResult()
        d = r.json() or {}
        data = d.get("data") or {}
        name = data.get("name") or h
        comment_karma = data.get("comment_karma") or 0
        link_karma = data.get("link_karma") or 0
        url = f"https://saidit.net/user/{name}"
        snippet = f"SaidIt: {name} — {link_karma} link karma, {comment_karma} comment karma"
        return ModuleResult(findings=[Finding(
            kind="account", source="saidit_deep_intel",
            title=f"SaidIt: {name}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "saidit", "value": h, "url": url,
                  "display_name": name, "link_karma": link_karma, "comment_karma": comment_karma},
        )])


    # ---------------------------------------------------------------------------
    # 13. voat_deep_intel  — archive check
    # ---------------------------------------------------------------------------
    except Exception:
        return ModuleResult()

async def voat_deep_intel(client: Client, seed: str) -> ModuleResult:
    try:
        h = _h(seed)
        url = f"https://voat.co/user/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200:
            return ModuleResult()
        title = _strip(_og(r.text), " - Voat", " | Voat")
        if not title:
            return ModuleResult()
        snippet = f"Voat (archive): {title}"
        return ModuleResult(findings=[Finding(
            kind="account", source="voat_deep_intel",
            title=f"Voat: {title}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=3,
            data={"class": "account", "platform": "voat", "value": h, "url": url},
        )])


    # ---------------------------------------------------------------------------
    # 14. mefi_intel  — MetaFilter
    # ---------------------------------------------------------------------------
    except Exception:
        return ModuleResult()

async def mefi_intel(client: Client, seed: str) -> ModuleResult:
    try:
        h = _h(seed)
        url = f"https://www.metafilter.com/user/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200:
            return ModuleResult()
        title = _strip(_og(r.text), " | MetaFilter", " - MetaFilter")
        if not title:
            return ModuleResult()
        snippet = f"MetaFilter: {title}"
        return ModuleResult(findings=[Finding(
            kind="account", source="mefi_intel",
            title=f"MetaFilter: {title}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "metafilter", "value": h, "url": url},
        )])


    # ---------------------------------------------------------------------------
    # 15. slashdot_intel
    # ---------------------------------------------------------------------------
    except Exception:
        return ModuleResult()

async def slashdot_intel(client: Client, seed: str) -> ModuleResult:
    try:
        h = _h(seed)
        url = f"https://slashdot.org/~{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200:
            return ModuleResult()
        title = _strip(_og(r.text), " - Slashdot", " | Slashdot")
        if not title:
            return ModuleResult()
        snippet = f"Slashdot: {title} (~{h})"
        return ModuleResult(findings=[Finding(
            kind="account", source="slashdot_intel",
            title=f"Slashdot: {title}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "slashdot", "value": h, "url": url},
        )])
    except Exception:
        return ModuleResult()

