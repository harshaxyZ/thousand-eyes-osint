"""Profile fields: the structured facts an account publishes about its owner.

An account line says "this person has an account". A profile says who they are: name,
employer, job title, city, country, homepage, bio, when the account was made. Those are
exactly the sections a bare account list leaves empty (3, 4, 5, 6, 10), so this worker
reads the profile endpoints of the platforms that publish them.

Attribution: when the account itself is tied to the email (a commit authored by the
address, a registration keyed on it), the profile the owner published inherits that
attribution - it is the person speaking about themselves, which is why one such profile
is enough. A profile reached only through a shared handle stays a lead.
"""

from __future__ import annotations

import time

from ..identity.claim import Proof
from ..models import Finding

UA_JSON = {"Accept": "application/json"}

# "Bengaluru, KA, India" / "Italy" / "Berlin, Germany" -> (city, country)
def split_location(loc: str):
    loc = " ".join(str(loc or "").split())
    if not loc or len(loc) > 80:
        return "", ""
    parts = [p.strip() for p in loc.split(",") if p.strip()]
    if not parts:
        return "", ""
    if len(parts) == 1:
        return "", parts[0]
    return parts[0], parts[-1]


def _claim(ctx, field, value, url, source, evidence, note=""):
    value = " ".join(str(value or "").split()).strip()
    if not value:
        return
    ctx.ledger.add(field, value, Proof(source=source, url=url, snippet=note or value[:120],
                                       evidence=evidence))


async def _github(ctx, h, url_ok):
    url = "https://api.github.com/users/" + h
    r = await ctx.client.get(url, headers=UA_JSON)
    if r.status_code != 200:
        return 0
    d = r.json() or {}
    if str(d.get("login", "")).lower() != h.lower():
        return 0
    ev = "email_keyed" if url_ok else "body_named"
    n = 0
    for field, key in (("full_name", "name"), ("employer", "company"),
                       ("occupation", "bio"), ("social", "twitter_username")):
        v = d.get(key)
        if v:
            _claim(ctx, field, v, d.get("html_url") or url, "github", ev, key + "=" + str(v))
            n += 1
    loc = d.get("location")
    if loc:
        city, country = split_location(loc)
        _claim(ctx, "city", city, d.get("html_url") or url, "github", ev, "location=" + loc)
        _claim(ctx, "country", country, d.get("html_url") or url, "github", ev, "location=" + loc)
        n += 1
    if d.get("blog"):
        _claim(ctx, "history", "homepage " + str(d["blog"]), d.get("html_url") or url,
               "github", ev)
    if d.get("created_at"):
        _claim(ctx, "history", "github account created " + str(d["created_at"])[:10],
               d.get("html_url") or url, "github", ev)
    return n


async def _gitlab(ctx, h, url_ok):
    url = "https://gitlab.com/api/v4/users"
    r = await ctx.client.get(url, params={"username": h}, headers=UA_JSON)
    if r.status_code != 200:
        return 0
    rows = r.json() or []
    row = next((x for x in rows if str(x.get("username", "")).lower() == h.lower()), None)
    if not row:
        return 0
    purl = "https://gitlab.com/" + str(row.get("username"))
    ev = "email_keyed" if url_ok else "body_named"
    n = 0
    for field, key in (("full_name", "name"), ("employer", "organization"),
                       ("occupation", "job_title")):
        v = row.get(key)
        if v:
            _claim(ctx, field, v, purl, "gitlab", ev, key + "=" + str(v))
            n += 1
    if row.get("bio"):
        _claim(ctx, "history", "gitlab bio: " + str(row["bio"])[:120], purl, "gitlab", ev)
    if row.get("created_at"):
        _claim(ctx, "history", "gitlab account created " + str(row["created_at"])[:10],
               purl, "gitlab", ev)
    return n


async def _keybase(ctx, h, url_ok):
    url = "https://keybase.io/_/api/1.0/user/lookup.json"
    r = await ctx.client.get(url, params={"username": h, "fields": "profile,basics"},
                             headers=UA_JSON)
    if r.status_code != 200:
        return 0
    d = r.json() or {}
    them = d.get("them")
    row = them[0] if isinstance(them, list) and them else (them or {})
    if not row or row.get("status") == 1:
        return 0
    prof = row.get("profile") or {}
    purl = "https://keybase.io/" + h
    ev = "email_keyed" if url_ok else "body_named"
    n = 0
    for field, key in (("full_name", "full_name"), ("occupation", "bio")):
        v = prof.get(key)
        if v:
            _claim(ctx, field, v, purl, "keybase", ev, key + "=" + str(v))
            n += 1
    loc = prof.get("location")
    if loc:
        city, country = split_location(loc)
        _claim(ctx, "city", city, purl, "keybase", ev, "location=" + loc)
        _claim(ctx, "country", country, purl, "keybase", ev, "location=" + loc)
        n += 1
    return n


async def _dockerhub(ctx, h, url_ok):
    url = "https://hub.docker.com/v2/users/" + h + "/"
    r = await ctx.client.get(url, headers=UA_JSON)
    if r.status_code != 200:
        return 0
    d = r.json() or {}
    if str(d.get("username", "")).lower() != h.lower():
        return 0
    purl = "https://hub.docker.com/u/" + h
    ev = "email_keyed" if url_ok else "body_named"
    n = 0
    for field, key in (("full_name", "full_name"), ("employer", "company")):
        v = d.get(key)
        if v:
            _claim(ctx, field, v, purl, "dockerhub", ev, key + "=" + str(v))
            n += 1
    loc = d.get("location")
    if loc:
        city, country = split_location(loc)
        _claim(ctx, "city", city, purl, "dockerhub", ev, "location=" + loc)
        _claim(ctx, "country", country, purl, "dockerhub", ev, "location=" + loc)
        n += 1
    if d.get("date_joined"):
        _claim(ctx, "history", "docker hub account created " + str(d["date_joined"])[:10],
               purl, "dockerhub", ev)
    return n


async def _lichess(ctx, h, url_ok):
    url = "https://lichess.org/api/user/" + h
    r = await ctx.client.get(url, headers=UA_JSON)
    if r.status_code != 200:
        return 0
    d = r.json() or {}
    if str(d.get("username", "")).lower() != h.lower():
        return 0
    prof = d.get("profile") or {}
    purl = "https://lichess.org/@/" + h
    ev = "email_keyed" if url_ok else "body_named"
    n = 0
    for field, key in (("full_name", "realName"), ("occupation", "bio")):
        v = prof.get(key)
        if v:
            _claim(ctx, field, v, purl, "lichess", ev, key + "=" + str(v))
            n += 1
    loc = prof.get("location")
    if loc:
        city, country = split_location(loc)
        _claim(ctx, "city", city, purl, "lichess", ev, "location=" + loc)
        _claim(ctx, "country", country, purl, "lichess", ev, "location=" + loc)
        n += 1
    if d.get("createdAt"):
        _claim(ctx, "history", "lichess account created " + str(d["createdAt"])[:10],
               purl, "lichess", ev)
    return n


PLATFORMS = (("github", _github), ("gitlab", _gitlab), ("keybase", _keybase),
             ("dockerhub", _dockerhub), ("lichess", _lichess))


async def enrich(ctx, handle: str, email_keyed: bool = False) -> int:
    """Read every profile that publishes fields for this handle. Returns claims added."""
    if not handle or len(handle) < 2:
        return 0
    added = 0
    for name, fn in PLATFORMS:
        if ctx.remaining() <= 4.0:
            ctx.say("profiles", "budget spent before " + name)
            break
        try:
            added += await fn(ctx, handle, email_keyed) or 0
        except Exception as exc:
            ctx.say("profiles", name + ": " + type(exc).__name__)
    return added
