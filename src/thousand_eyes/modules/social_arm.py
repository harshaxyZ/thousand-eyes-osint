"""Social / hobby platforms - the places a normal person actually has an account.

Every module is a single keyless GET and reports only what the body states.
"""

from __future__ import annotations

import re

from ..http import Client, describe
from ..models import Finding, ModuleResult


def _h(seed: str) -> str:
    return seed.split("@")[0] if "@" in seed else seed


def _acct(platform: str, title: str, url: str, snippet: str) -> Finding:
    return Finding(kind="account", source=platform, title=title, url=url, snippet=snippet[:200],
                   evidence="body_named", tier=2,
                   data={"platform": platform, "constellation": [platform]})


async def chess_com(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    url = "https://api.chess.com/pub/player/" + h
    try:
        resp = await client.get(url)
    except Exception as exc:
        return ModuleResult(error="chess.com: " + describe(exc))
    if resp.status_code == 404:
        return ModuleResult()
    if resp.status_code != 200:
        return ModuleResult(error="chess.com: status " + str(resp.status_code))
    d = resp.json()
    out = [_acct("chess.com", "chess.com/" + str(d.get("username")), d.get("url") or url,
                 "name=" + str(d.get("name")) + " country=" + str(d.get("country")) +
                 " joined=" + str(d.get("joined")))]
    if d.get("name"):
        out.append(Finding(kind="identity", source="chess.com", title="Chess.com real name",
                           url=d.get("url") or url, snippet="name=" + str(d["name"]), tier=1,
                           data={"value": d["name"], "class": "name"}))
    if d.get("location"):
        out.append(Finding(kind="identity", source="chess.com", title="Chess.com location",
                           url=d.get("url") or url, snippet="location=" + str(d["location"]), tier=1,
                           data={"value": d["location"], "class": "geo"}))
    return ModuleResult(findings=out)


async def lichess(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    url = "https://lichess.org/api/user/" + h
    try:
        resp = await client.get(url)
    except Exception as exc:
        return ModuleResult(error="lichess: " + describe(exc))
    if resp.status_code == 404:
        return ModuleResult()
    if resp.status_code != 200:
        return ModuleResult(error="lichess: status " + str(resp.status_code))
    d = resp.json()
    out = [_acct("lichess", "lichess.org/@" + str(d.get("username")), d.get("url") or url,
                 "title=" + str(d.get("title")) + " created=" + str(d.get("createdAt")))]
    prof = d.get("profile") or {}
    for k, cls in (("realName", "name"), ("location", "geo"), ("bio", "bio")):
        if prof.get(k):
            out.append(Finding(kind="identity", source="lichess", title="Lichess " + k,
                               url=d.get("url") or url, snippet=k + "=" + str(prof[k])[:160], tier=1,
                               data={"value": str(prof[k]), "class": cls}))
    return ModuleResult(findings=out)


async def codeberg(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    url = "https://codeberg.org/api/v1/users/" + h
    try:
        resp = await client.get(url)
    except Exception as exc:
        return ModuleResult(error="codeberg: " + describe(exc))
    if resp.status_code == 404:
        return ModuleResult()
    if resp.status_code != 200:
        return ModuleResult(error="codeberg: status " + str(resp.status_code))
    d = resp.json()
    out = [_acct("codeberg", "codeberg.org/" + str(d.get("login")), d.get("html_url") or url,
                 "full_name=" + str(d.get("full_name")) + " created=" + str(d.get("created")))]
    if d.get("full_name"):
        out.append(Finding(kind="identity", source="codeberg", title="Codeberg real name",
                           url=d.get("html_url") or url, snippet="full_name=" + str(d["full_name"]),
                           tier=1, data={"value": d["full_name"], "class": "name"}))
    return ModuleResult(findings=out)


async def devto(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    url = "https://dev.to/api/users/by_username"
    try:
        resp = await client.get(url, params={"url": h})
    except Exception as exc:
        return ModuleResult(error="devto: " + describe(exc))
    if resp.status_code == 404:
        return ModuleResult()
    if resp.status_code != 200:
        return ModuleResult(error="devto: status " + str(resp.status_code))
    d = resp.json()
    out = [_acct("devto", "dev.to/" + str(d.get("username")), url,
                 "name=" + str(d.get("name")) + " joined=" + str(d.get("joined_at")))]
    if d.get("name"):
        out.append(Finding(kind="identity", source="devto", title="dev.to name", url=url,
                           snippet="name=" + str(d["name"]), tier=1,
                           data={"value": d["name"], "class": "name"}))
    if d.get("location"):
        out.append(Finding(kind="identity", source="devto", title="dev.to location", url=url,
                           snippet="location=" + str(d["location"]), tier=1,
                           data={"value": d["location"], "class": "geo"}))
    return ModuleResult(findings=out)


_STEAM = re.compile(r"<steamID><!\[CDATA\[(.*?)\]\]></steamID>", re.S)


async def steam(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    url = "https://steamcommunity.com/id/" + h
    try:
        body = await client.get_text(url, params={"xml": "1"})
    except Exception as exc:
        return ModuleResult(error="steam: " + describe(exc))
    m = _STEAM.search(body)
    if not m:
        return ModuleResult()
    return ModuleResult(findings=[_acct("steam", "steamcommunity.com/id/" + h, url,
                                        "steamID=" + m.group(1).strip()[:60])])


async def namemc(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    url = "https://namemc.com/profile/" + h
    try:
        resp = await client.get(url)
    except Exception as exc:
        return ModuleResult(error="namemc: " + describe(exc))
    if resp.status_code == 404:
        return ModuleResult()
    if resp.status_code != 200:
        return ModuleResult(error="namemc: status " + str(resp.status_code))
    return ModuleResult(findings=[_acct("namemc", "namemc.com/profile/" + h, url,
                                        "profile page returned " + str(resp.status_code))])
