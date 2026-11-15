"""Handle arm - one keyless request per platform."""

from __future__ import annotations

import re

from ..http import Client, describe
from ..models import Finding, ModuleResult


def _h(seed: str) -> str:
    return seed.split("@")[0] if "@" in seed else seed


async def github_user(client: Client, seed: str) -> ModuleResult:
    handle = _h(seed)
    url = "https://api.github.com/users/" + handle
    try:
        resp = await client.get(url, headers={"Accept": "application/vnd.github+json"})
    except Exception as exc:
        return ModuleResult(error="github: " + describe(exc))
    if resp.status_code == 404:
        return ModuleResult()
    if resp.status_code == 403:
        # API quota is 60/hr unauthenticated. The public profile page carries the
        # same identity facts, so fall back to it rather than reporting a gap.
        try:
            page = await client.get_text("https://github.com/" + handle, timeout=15.0)
        except Exception as exc:
            return ModuleResult(error="github: rate limited, html fallback failed (" + describe(exc) + ")")
        import re as _re
        m = _re.search(r'<span class="p-name[^"]*"[^>]*>([^<]+)</span>', page) or \
            _re.search(r'<meta property="og:title" content="([^"]+)"', page)
        if not m:
            # Distinguish "this handle has no GitHub account" from a rate limit.
            # github.com/<handle> returns 404 for a non-existent user, and calling
            # that a gap would hide a true negative behind a failure.
            try:
                probe = await client.get("https://github.com/" + handle, timeout=12.0)
                if probe.status_code == 404:
                    return ModuleResult()      # no such user: a real negative
            except Exception:
                pass
            return ModuleResult(error="github: rate limited, and no identity fields in the html fallback")
        name = m.group(1).strip()
        out = [Finding(kind="identity", source="github", title="GitHub real name (html fallback)",
                       url="https://github.com/" + handle, snippet="og:title/p-name=" + name[:120],
                       tier=1, data={"value": name, "class": "name"})]
        return ModuleResult(findings=out)
    if resp.status_code != 200:
        return ModuleResult(error="github: status " + str(resp.status_code))
    d = resp.json()
    out = [Finding(kind="account", source="github", title="github.com/" + str(d.get("login")),
                   url=d.get("html_url") or url,
                   snippet="login=" + str(d.get("login")) + " name=" + str(d.get("name")) + " repos=" + str(d.get("public_repos")),
                   evidence="body_named", tier=2, data={"platform": "github", "constellation": ["github"]})]
    for field, label, cls in (("name", "GitHub real name", "name"), ("location", "GitHub location", "geo"),
                              ("company", "GitHub company", "employer"), ("blog", "GitHub linked site", "url"),
                              ("bio", "GitHub bio", "bio")):
        v = d.get(field)
        if v:
            out.append(Finding(kind="identity", source="github", title=label,
                               url=d.get("html_url") or url, snippet=field + "=" + str(v)[:160],
                               tier=1 if cls in ("name", "geo") else 2, data={"value": str(v), "class": cls}))
    return ModuleResult(findings=out)


async def keybase(client: Client, seed: str) -> ModuleResult:
    handle = _h(seed)
    url = "https://keybase.io/_/api/1.0/user/lookup.json"
    try:
        data = await client.get_json(url, params={"username": handle})
    except Exception as exc:
        return ModuleResult(error="keybase: " + describe(exc))
    if not data or (data.get("status") or {}).get("code") != 0:
        return ModuleResult()
    them = data.get("them")
    if isinstance(them, list):
        u = them[0] if them else None
    elif isinstance(them, dict):
        u = next(iter(them.values()), None)
    else:
        u = None
    if not isinstance(u, dict):
        return ModuleResult()
    out = [Finding(kind="account", source="keybase", title="keybase.io/" + handle,
                   url="https://keybase.io/" + handle, snippet="status.code=0", tier=2,
                   data={"platform": "keybase", "constellation": ["keybase"]})]
    prof = u.get("profile") or {}
    for k, cls in (("full_name", "name"), ("location", "geo"), ("bio", "bio")):
        if prof.get(k):
            out.append(Finding(kind="identity", source="keybase", title="Keybase " + k.replace("_", " "),
                               url="https://keybase.io/" + handle, snippet=k + "=" + str(prof[k])[:160],
                               tier=1, data={"value": str(prof[k]), "class": cls}))
    for proof in ((u.get("proofs_summary") or {}).get("all") or [])[:8]:
        u2 = proof.get("service_url") or ""
        if u2:
            out.append(Finding(kind="account", source="keybase", title="Keybase proof: " + str(proof.get("proof_type")),
                               url=u2, snippet="proofs_summary[]=" + str(proof.get("nametag"))[:80],
                               evidence="pgp_uid", tier=2,
                               data={"platform": proof.get("proof_type"), "constellation": ["keybase"]}))
    return ModuleResult(findings=out)


BSKY = "https://public.api.bsky.app/xrpc/app.bsky.actor.getProfile"


async def bluesky(client: Client, seed: str) -> ModuleResult:
    handle = _h(seed)
    try:
        resp = await client.get(BSKY, params={"actor": handle + ".bsky.social"})
    except Exception as exc:
        return ModuleResult(error="bluesky: " + describe(exc))
    if resp.status_code == 429 or resp.status_code >= 500:
        return ModuleResult(error="bluesky: status " + str(resp.status_code))
    if resp.status_code != 200:
        return ModuleResult()
    d = resp.json()
    cite = BSKY + "?actor=" + str(d.get("handle"))
    out = [Finding(kind="account", source="bluesky", title="bluesky: " + str(d.get("handle")),
                   url=cite,
                   snippet="handle=" + str(d.get("handle")) + " followers=" + str(d.get("followersCount")),
                   tier=2, data={"platform": "bluesky", "constellation": ["bluesky"]})]
    if d.get("displayName"):
        out.append(Finding(kind="identity", source="bluesky", title="Bluesky display name",
                           url=cite, snippet="displayName=" + str(d["displayName"])[:120], tier=1,
                           data={"value": d["displayName"], "class": "name"}))
    return ModuleResult(findings=out)


async def mastodon(client: Client, seed: str) -> ModuleResult:
    handle = _h(seed)
    url = "https://mastodon.social/api/v1/accounts/lookup"
    try:
        resp = await client.get(url, params={"acct": handle})
    except Exception as exc:
        return ModuleResult(error="mastodon: " + describe(exc))
    if resp.status_code == 429 or resp.status_code >= 500:
        return ModuleResult(error="mastodon: status " + str(resp.status_code))
    if resp.status_code != 200:
        return ModuleResult()
    d = resp.json()
    out = [Finding(kind="account", source="mastodon", title="mastodon.social/@" + str(d.get("username")),
                   url=d.get("url") or url, snippet="acct=" + str(d.get("acct")) + " statuses=" + str(d.get("statuses_count")),
                   tier=2, data={"platform": "mastodon", "constellation": ["mastodon"]})]
    if d.get("display_name"):
        out.append(Finding(kind="identity", source="mastodon", title="Mastodon display name",
                           url=d.get("url") or url, snippet="display_name=" + str(d["display_name"])[:120],
                           tier=1, data={"value": d["display_name"], "class": "name"}))
    return ModuleResult(findings=out)


_CREATED = re.compile(r"created:</td>\s*<td[^>]*>\s*<a[^>]*>([^<]+)</a>", re.S)
_KARMA = re.compile(r'id="karma">([^<]+)<')


async def hackernews(client: Client, seed: str) -> ModuleResult:
    handle = _h(seed)
    url = "https://news.ycombinator.com/user"
    try:
        body = await client.get_text(url, params={"id": handle})
    except Exception as exc:
        return ModuleResult(error="hackernews: " + describe(exc))
    if "No such user" in body or len(body) < 200:
        return ModuleResult()
    out = [Finding(kind="account", source="hackernews", title="Hacker News: " + handle,
                   url=url + "?id=" + handle, snippet="profile rendered", tier=2,
                   data={"platform": "hackernews", "constellation": ["hackernews"]})]
    m = _CREATED.search(body)
    if m:
        out.append(Finding(kind="identity", source="hackernews", title="HN account created",
                           url=url + "?id=" + handle, snippet="created: " + m.group(1).strip(), tier=3,
                           data={"class": "date", "value": m.group(1).strip()}))
    m2 = _KARMA.search(body)
    if m2:
        out.append(Finding(kind="signal", source="hackernews", title="HN karma",
                           url=url + "?id=" + handle, snippet="karma=" + m2.group(1).strip(), tier=3,
                           data={"class": "activity"}))
    return ModuleResult(findings=out)


async def stackexchange(client: Client, seed: str) -> ModuleResult:
    handle = _h(seed)
    url = "https://api.stackexchange.com/2.3/users"
    try:
        data = await client.get_json(url, params={"inname": handle, "site": "stackoverflow",
                                                  "order": "desc", "sort": "reputation"})
    except Exception as exc:
        return ModuleResult(error="stackexchange: " + describe(exc))
    items = (data or {}).get("items") or []
    if not items:
        return ModuleResult()
    u = items[0]
    return ModuleResult(findings=[Finding(
        kind="account", source="stackexchange", title="Stack Overflow: " + str(u.get("display_name")),
        url=u.get("link") or url,
        snippet="display_name=" + str(u.get("display_name")) + " reputation=" + str(u.get("reputation")),
        tier=2, data={"platform": "stackoverflow", "constellation": ["stackexchange"]})])


async def telegram(client: Client, seed: str) -> ModuleResult:
    handle = _h(seed).strip("+")
    url = "https://t.me/" + handle
    try:
        body = await client.get_text(url)
    except Exception as exc:
        return ModuleResult(error="telegram: " + describe(exc))
    m = re.search(r'tgme_page_title[^>]*>\s*<span[^>]*>([^<]+)</span>', body)
    if not m:
        return ModuleResult()
    return ModuleResult(findings=[Finding(kind="account", source="telegram", title="Telegram: @" + handle,
                                          url=url, snippet="tgme_page_title=" + m.group(1).strip()[:80],
                                          tier=2, data={"platform": "telegram", "constellation": ["telegram"]})])


async def reddit_arctic(client: Client, seed: str) -> ModuleResult:
    handle = _h(seed)
    url = "https://arctic-shift.photon-reddit.com/api/comments/search"
    try:
        data = await client.get_json(url, params={"author": handle, "limit": 1})
    except Exception as exc:
        return ModuleResult(error="reddit: " + describe(exc))
    rows = (data or {}).get("data") or []
    if not rows:
        return ModuleResult()
    row = rows[0]
    return ModuleResult(findings=[Finding(
        kind="account", source="reddit", title="reddit user: " + handle,
        url="https://www.reddit.com/user/" + handle,
        snippet="comment in r/" + str(row.get("subreddit")) + " at " + str(row.get("created_utc")),
        tier=2, data={"platform": "reddit", "constellation": ["reddit"],
                      "last_active": row.get("created_utc")})])


async def npm_user(client: Client, seed: str) -> ModuleResult:
    handle = _h(seed)
    url = "https://registry.npmjs.org/-/v1/search"
    try:
        data = await client.get_json(url, params={"text": "maintainer:" + handle, "size": 3})
    except Exception as exc:
        return ModuleResult(error="npm: " + describe(exc))
    objs = (data or {}).get("objects") or []
    if not objs:
        return ModuleResult()
    names = ", ".join(str(o.get("package", {}).get("name")) for o in objs[:3])
    return ModuleResult(findings=[Finding(
        kind="account", source="npm", title="npm packages by " + handle,
        url="https://registry.npmjs.org/-/v1/search?text=maintainer:" + handle,
        snippet="maintainer:" + handle + " -> " + names, tier=2,
        data={"platform": "npm", "constellation": ["npm"]})])
