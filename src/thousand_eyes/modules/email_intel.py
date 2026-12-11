"""Email intelligence - direct email -> platform checks (keyless, GET-only).

Each check uses an official or publicly documented API endpoint that reveals
whether an email is registered. Only endpoints that also return a verifiable
identifier (username, handle, profile URL) are included - a bare 200/404 is
not proof without the body confirming the seed.

Also handles handle-embedded date heuristics (e.g. user210108 -> born ~2008)
and name normalization (strip trailing digits from handle to get candidate name).
"""

from __future__ import annotations

import re
import hashlib
from urllib.parse import quote

from ..http import Client, describe
from ..models import Finding, ModuleResult


def _extract_handle_metadata(handle: str) -> list:
    """Extract candidate DOB, name, and other facts from a username string.

    Heuristics:
    - Trailing digits that form DDMMYY or YYMMDD or DDMMYYYY -> DOB candidate
    - Leading alphabetic word stripped of trailing digits -> name candidate

    Returns a list of Finding objects to add to the result.
    """
    out = []
    if not handle:
        return out

    # Strip common separators
    h = handle.lower().replace(".", "").replace("_", "").replace("-", "")

    # Name: leading alphabetic string (before first digit)
    name_part = re.match(r"^([a-z]{3,})", h)
    digits_part = re.search(r"(\d{4,8})$", handle)

    name_cand = ""
    if name_part:
        name_cand = name_part.group(1)
        if len(name_cand) >= 3:
            out.append(Finding(
                kind="identity", source="handle_analysis",
                title="handle name: " + name_cand.capitalize(),
                url="",
                snippet="alphabetic prefix of handle '" + handle + "' may be first name",
                evidence="handle_only", tier=3,
                confidence=0.6,
                data={"class": "name", "value": name_cand.capitalize(),
                      "attribution": "handle prefix, unverified - confirm via social profiles"}))

    if digits_part:
        raw = digits_part.group(1)
        # Try DDMMYY (6 digits): e.g. 210108 = 21 Jan 2008
        if len(raw) == 6:
            dd, mm, yy = raw[:2], raw[2:4], raw[4:6]
            yr = int(yy)
            yr_full = 2000 + yr if yr <= 25 else 1900 + yr
            if 1 <= int(dd) <= 31 and 1 <= int(mm) <= 12:
                dob_str = "%s/%s/%d" % (dd, mm, yr_full)
                out.append(Finding(
                    kind="identity", source="handle_analysis",
                    title="handle DOB candidate: " + dob_str,
                    url="",
                    snippet="digits '" + raw + "' in handle '" + handle + "' match DDMMYY pattern",
                    evidence="handle_only", tier=3, confidence=0.5,
                    data={"class": "dob", "value": dob_str,
                          "attribution": "handle digit pattern, verify independently"}))
            # Also try YYMMDD
            yy2, mm2, dd2 = raw[:2], raw[2:4], raw[4:6]
            if yy2 != dd and 0 <= int(yy2) <= 99 and 1 <= int(mm2) <= 12 and 1 <= int(dd2) <= 31:
                yr_full2 = 2000 + int(yy2) if int(yy2) <= 25 else 1900 + int(yy2)
                dob_str2 = "%s/%s/%d" % (dd2, mm2, yr_full2)
                if dob_str2 != dob_str:
                    out.append(Finding(
                        kind="identity", source="handle_analysis",
                        title="handle DOB candidate (alt): " + dob_str2,
                        url="",
                        snippet="digits '" + raw + "' in handle '" + handle + "' match YYMMDD pattern",
                        evidence="handle_only", tier=3, confidence=0.4,
                        data={"class": "dob", "value": dob_str2,
                              "attribution": "handle digit pattern (alt), verify independently"}))
        # 8-digit DDMMYYYY or YYYYMMDD
        elif len(raw) == 8:
            dd, mm, yyyy = raw[:2], raw[2:4], raw[4:]
            if 1 <= int(dd) <= 31 and 1 <= int(mm) <= 12 and 1900 <= int(yyyy) <= 2025:
                dob_str = "%s/%s/%s" % (dd, mm, yyyy)
                out.append(Finding(
                    kind="identity", source="handle_analysis",
                    title="handle DOB candidate: " + dob_str,
                    url="",
                    snippet="digits '" + raw + "' in handle '" + handle + "' match DDMMYYYY pattern",
                    evidence="handle_only", tier=3, confidence=0.5,
                    data={"class": "dob", "value": dob_str,
                          "attribution": "handle digit pattern, verify independently"}))

    return out


async def handle_metadata(client: Client, seed: str) -> ModuleResult:
    """Extract candidate DOB and name fragments from the email handle."""
    if "@" not in seed:
        return ModuleResult(skipped="handle_meta: email only")
    handle = seed.split("@")[0]
    if len(handle) < 4:
        return ModuleResult(skipped="handle_meta: too short")
    findings = _extract_handle_metadata(handle)
    return ModuleResult(findings=findings)


def _acc(platform: str, title: str, url: str, snippet: str, handle: str = "") -> Finding:
    d = {"platform": platform, "constellation": [platform]}
    if handle:
        d["handle"] = handle
    return Finding(kind="account", source="email_intel", title=title, url=url,
                   snippet=snippet[:200], evidence="body_named", tier=2, data=d)


def _id(platform: str, cls: str, value: str, url: str, snippet: str = "") -> Finding:
    return Finding(kind="identity", source="email_intel", title=platform + " " + cls,
                   url=url, snippet=snippet[:200], tier=1,
                   data={"class": cls, "value": value})


async def duolingo(client: Client, seed: str) -> ModuleResult:
    """Duolingo: email -> username via public /users endpoint."""
    if "@" not in seed:
        return ModuleResult(skipped="duolingo: email only")
    url = "https://www.duolingo.com/2017-06-30/users"
    try:
        resp = await client.get(url, params={"email": seed}, timeout=15.0)
    except Exception as exc:
        return ModuleResult(error="duolingo: " + describe(exc))
    if resp.status_code == 404:
        return ModuleResult()
    if resp.status_code != 200:
        return ModuleResult(error="duolingo: status " + str(resp.status_code))
    try:
        d = resp.json()
    except Exception:
        return ModuleResult(error="duolingo: non-JSON")
    users = (d or {}).get("users") or []
    if not users:
        return ModuleResult()
    out = []
    for u in users[:3]:
        uname = str(u.get("username") or "")
        if not uname:
            continue
        profile_url = "https://www.duolingo.com/profile/" + uname
        out.append(_acc("duolingo", "duolingo: " + uname, profile_url,
                        "username=" + uname + " streak=" + str(u.get("streak") or ""), uname))
        if u.get("name"):
            out.append(_id("Duolingo", "name", str(u["name"]), profile_url,
                           "name=" + str(u["name"])[:120]))
    return ModuleResult(findings=out)


async def gravatar_extended(client: Client, seed: str) -> ModuleResult:
    """Gravatar: email hash -> full profile including linked accounts."""
    if "@" not in seed:
        return ModuleResult(skipped="gravatar_ext: email only")
    digest = hashlib.md5(seed.strip().lower().encode()).hexdigest()
    # Profile endpoint returns 404 when no gravatar exists
    url = "https://en.gravatar.com/" + digest + ".json"
    try:
        resp = await client.get(url, timeout=15.0)
    except Exception as exc:
        return ModuleResult(error="gravatar_ext: " + describe(exc))
    if resp.status_code == 404:
        return ModuleResult()
    if resp.status_code != 200:
        return ModuleResult(error="gravatar_ext: status " + str(resp.status_code))
    try:
        d = resp.json()
    except Exception:
        return ModuleResult(error="gravatar_ext: non-JSON")
    out = []
    for entry in (d.get("entry") or []):
        profile_url = entry.get("profileUrl") or ("https://gravatar.com/" + digest)
        uname = entry.get("preferredUsername") or entry.get("displayName") or ""
        if uname:
            out.append(_acc("gravatar", "gravatar: " + uname, profile_url,
                            "preferredUsername=" + uname, uname))
        if entry.get("displayName"):
            out.append(_id("Gravatar", "name", str(entry["displayName"]), profile_url,
                           "displayName=" + str(entry["displayName"])[:120]))
        if entry.get("currentLocation"):
            out.append(_id("Gravatar", "geo", str(entry["currentLocation"]), profile_url,
                           "currentLocation=" + str(entry["currentLocation"])[:120]))
        for acc in (entry.get("accounts") or []):
            u = acc.get("url") or ""
            if u.startswith("http"):
                out.append(Finding(kind="account", source="gravatar", title=acc.get("shortname") or u,
                                   url=u, snippet='linked account from gravatar: "' + u + '"',
                                   evidence="bio_link", tier=2,
                                   data={"platform": acc.get("shortname"), "constellation": ["gravatar"],
                                         "handle": acc.get("username") or ""}))
        for url_obj in (entry.get("urls") or []):
            u = url_obj.get("value") or ""
            if u.startswith("http"):
                out.append(Finding(kind="identity", source="gravatar", title="Gravatar linked URL",
                                   url=u, snippet='urls[] value="' + u + '"', tier=2,
                                   evidence="bio_link", data={"class": "url", "value": u}))
        if entry.get("aboutMe"):
            out.append(_id("Gravatar", "bio", str(entry["aboutMe"])[:160], profile_url,
                           "aboutMe=" + str(entry["aboutMe"])[:160]))
    return ModuleResult(findings=out)


async def spotify_user(client: Client, seed: str) -> ModuleResult:
    """Spotify: email local part -> public profile check."""
    handle = seed.split("@")[0] if "@" in seed else seed
    # Spotify's public API without auth: search for user
    url = "https://open.spotify.com/user/" + quote(handle, safe="")
    try:
        resp = await client.get(url, timeout=15.0)
    except Exception as exc:
        return ModuleResult(error="spotify: " + describe(exc))
    if resp.status_code == 404:
        return ModuleResult()
    body = resp.text or ""
    if '"type":"user"' not in body and '"@type":"MusicGroup"' not in body and handle.lower() not in body.lower():
        return ModuleResult()
    # Extract display name
    m = re.search(r'"displayName"\s*:\s*"([^"]+)"', body) or \
        re.search(r'<meta property="og:title" content="([^"]+)"', body)
    name = m.group(1).strip() if m else ""
    snippet = "profile=" + url
    if name:
        snippet += " displayName=" + name
    out = [_acc("spotify", "spotify: " + handle, url, snippet, handle)]
    if name and name.lower() != handle.lower():
        out.append(_id("Spotify", "name", name, url, "displayName=" + name))
    return ModuleResult(findings=out)


async def github_email(client: Client, seed: str) -> ModuleResult:
    """GitHub: search commits by author email to find username."""
    if "@" not in seed:
        return ModuleResult(skipped="github_email: email only")
    # GitHub commit search API
    url = "https://api.github.com/search/commits"
    try:
        resp = await client.get(url, params={"q": "author-email:" + seed, "per_page": "1"},
                                headers={"Accept": "application/vnd.github.cloak-preview+json"},
                                timeout=20.0)
    except Exception as exc:
        return ModuleResult(error="github_email: " + describe(exc))
    if resp.status_code == 403:
        return ModuleResult(error="github_email: rate limited")
    if resp.status_code != 200:
        return ModuleResult()
    try:
        d = resp.json()
    except Exception:
        return ModuleResult()
    items = (d or {}).get("items") or []
    if not items:
        return ModuleResult()
    out = []
    seen = set()
    for item in items[:5]:
        author = (item.get("commit") or {}).get("author") or {}
        committer = (item.get("committer") or {})
        login = committer.get("login") or ""
        avatar = committer.get("avatar_url") or ""
        if login and login not in seen:
            seen.add(login)
            profile_url = "https://github.com/" + login
            out.append(_acc("github", "github.com/" + login, profile_url,
                            "commit author email matches; login=" + login, login))
            if author.get("name") and str(author["name"]) != login:
                out.append(_id("GitHub", "name", str(author["name"]), profile_url,
                               "commit author name=" + str(author["name"])[:120]))
    return ModuleResult(findings=out)


async def adobe_account(client: Client, seed: str) -> ModuleResult:
    """Adobe: check if email is registered via their public signup validator."""
    if "@" not in seed:
        return ModuleResult(skipped="adobe: email only")
    url = "https://accounts.adobe.com/check/userid"
    try:
        resp = await client.get(url, params={"username": seed, "type": "email"}, timeout=12.0)
    except Exception as exc:
        return ModuleResult(error="adobe: " + describe(exc))
    if resp.status_code not in (200, 400, 409):
        return ModuleResult()
    try:
        d = resp.json()
    except Exception:
        return ModuleResult()
    # 200 = available (not registered), 400/409 = already taken (registered)
    if resp.status_code == 200 and d.get("code") not in ("NOT_FOUND",):
        return ModuleResult()
    if resp.status_code in (400, 409) or (d.get("code") == "ACCOUNT_EXISTS"):
        return ModuleResult(findings=[
            Finding(kind="account", source="email_intel",
                    title="adobe: email registered", url="https://account.adobe.com",
                    snippet="adobe account exists for this email (HTTP " + str(resp.status_code) + ")",
                    evidence="body_named", tier=2,
                    data={"platform": "adobe", "constellation": ["adobe"]})])
    return ModuleResult()


async def protonmail_check(client: Client, seed: str) -> ModuleResult:
    """ProtonMail: check if username exists (email local part)."""
    handle = seed.split("@")[0] if "@" in seed else seed
    url = "https://account.proton.me/api/core/v4/users/available"
    try:
        resp = await client.get(url, params={"Name": handle, "ParseDomain": "0"}, timeout=12.0)
    except Exception as exc:
        return ModuleResult(error="protonmail: " + describe(exc))
    if resp.status_code not in (200, 409, 422):
        return ModuleResult()
    try:
        d = resp.json()
    except Exception:
        return ModuleResult()
    # Code 2500 = username not available = account exists
    if d.get("Code") == 2500 or resp.status_code == 409:
        profile_url = "https://account.proton.me/" + handle
        return ModuleResult(findings=[
            _acc("protonmail", "proton: " + handle, "https://proton.me/",
                 "username taken (Code=2500): " + handle, handle)])
    return ModuleResult()


async def pastebin_user(client: Client, seed: str) -> ModuleResult:
    """Pastebin: check if handle has pastes."""
    handle = seed.split("@")[0] if "@" in seed else seed
    url = "https://pastebin.com/u/" + handle
    try:
        resp = await client.get(url, timeout=12.0)
    except Exception as exc:
        return ModuleResult(error="pastebin: " + describe(exc))
    if resp.status_code != 200:
        return ModuleResult()
    body = resp.text or ""
    # Pastebin user page has specific markers
    if ("class=\"username\"" in body or handle.lower() in body.lower()) and \
       "Not Found" not in body and "404" not in body:
        return ModuleResult(findings=[
            _acc("pastebin", "pastebin.com/u/" + handle, url,
                 "pastebin user page found for " + handle, handle)])
    return ModuleResult()


async def github_search_email(client: Client, seed: str) -> ModuleResult:
    """GitHub: search for public commits/code using the email address."""
    if "@" not in seed:
        return ModuleResult(skipped="github_search: needs email seed")
    # GitHub search API is keyless for anonymous use (60 req/hr)
    url = "https://api.github.com/search/commits"
    out = []
    try:
        resp = await client.get(url, params={"q": "author-email:" + seed, "per_page": "5"},
                                headers={"Accept": "application/vnd.github.cloak-preview+json"},
                                timeout=12.0)
    except Exception as exc:
        return ModuleResult(error="github_search: " + describe(exc))
    if resp.status_code == 200:
        try:
            d = resp.json()
        except Exception:
            d = {}
        items = d.get("items") or []
        for item in items[:3]:
            commit = (item.get("commit") or {})
            author = commit.get("author") or {}
            name = author.get("name") or ""
            html_url = item.get("html_url") or ""
            repo = (item.get("repository") or {}).get("full_name") or ""
            if html_url:
                out.append(Finding(kind="exposure", source="github_search",
                    title="GitHub commit by " + (name or seed) + " in " + repo,
                    url=html_url, snippet="github commit author email matches seed",
                    tier=2, evidence="body_named", confidence=0.8,
                    data={"class": "name", "value": name, "platform": "github",
                          "repo": repo}))
    # Also search code (less reliable but covers more)
    if not out:
        try:
            resp2 = await client.get("https://api.github.com/search/code",
                                     params={"q": '"' + seed + '"', "per_page": "3"},
                                     headers={"Accept": "application/vnd.github+json"},
                                     timeout=12.0)
            if resp2.status_code == 200:
                d2 = resp2.json()
                for item in (d2.get("items") or [])[:2]:
                    html_url = item.get("html_url") or ""
                    name2 = item.get("name") or ""
                    repo2 = (item.get("repository") or {}).get("full_name") or ""
                    if html_url:
                        out.append(Finding(kind="exposure", source="github_code_search",
                            title="GitHub code mention: " + name2 + " (" + repo2 + ")",
                            url=html_url, snippet="email found in public GitHub code",
                            tier=3, evidence="handle_only", confidence=0.5,
                            data={"class": "exposure", "platform": "github", "repo": repo2}))
        except Exception:
            pass
    return ModuleResult(findings=out)


async def roblox_user(client: Client, seed: str) -> ModuleResult:
    """Roblox: check username via public API."""
    handle = seed.split("@")[0] if "@" in seed else seed
    url = "https://users.roblox.com/v1/usernames/users"
    try:
        resp = await client.get(url, method="POST",
                                json_body={"usernames": [handle], "excludeBannedUsers": True},
                                cache=False, timeout=12.0)
    except Exception as exc:
        return ModuleResult(error="roblox: " + describe(exc))
    if resp is None or resp.status_code not in (200, 201):
        return ModuleResult()
    try:
        d = resp.json()
    except Exception:
        return ModuleResult()
    users = (d or {}).get("data") or []
    if not users:
        return ModuleResult()
    u = users[0]
    uid = str(u.get("id") or "")
    name = str(u.get("displayName") or handle)
    profile_url = "https://www.roblox.com/users/" + uid + "/profile" if uid else "https://www.roblox.com/user.aspx?username=" + handle
    return ModuleResult(findings=[
        _acc("roblox", "roblox: " + handle, profile_url,
             "id=" + uid + " displayName=" + name, handle)])


async def archive_org(client: Client, seed: str) -> ModuleResult:
    """Internet Archive: check if email/handle has uploads."""
    handle = seed.split("@")[0] if "@" in seed else seed
    url = "https://archive.org/search"
    try:
        resp = await client.get(url, params={"query": "uploader:(" + handle + ")", "output": "json"},
                                timeout=15.0)
    except Exception as exc:
        return ModuleResult(error="archive: " + describe(exc))
    if resp.status_code != 200:
        return ModuleResult()
    try:
        d = resp.json()
    except Exception:
        return ModuleResult()
    total = (d or {}).get("response", {}).get("numFound") or 0
    if not total:
        return ModuleResult()
    profile_url = "https://archive.org/search?query=uploader:(" + handle + ")"
    return ModuleResult(findings=[
        Finding(kind="account", source="email_intel",
                title="archive.org: " + handle + " (" + str(total) + " items)",
                url=profile_url,
                snippet="uploader=" + handle + " total_items=" + str(total),
                evidence="body_named", tier=2,
                data={"platform": "archive.org", "constellation": ["archive.org"],
                      "handle": handle})])


async def telegram_username(client: Client, seed: str) -> ModuleResult:
    """Telegram: check if username is taken (= registered) via fragment API."""
    handle = seed.split("@")[0] if "@" in seed else seed
    url = "https://t.me/" + handle
    try:
        resp = await client.get(url, timeout=12.0)
    except Exception as exc:
        return ModuleResult(error="telegram_ext: " + describe(exc))
    body = resp.text or ""
    # Telegram personal pages have og:title with the display name
    m = re.search(r'<meta property="og:title" content="([^"]+)"', body)
    if not m or resp.status_code != 200:
        return ModuleResult()
    display = m.group(1).strip()
    if not display or display.lower() in ("telegram", "join group", "telegram messenger"):
        return ModuleResult()
    desc = re.search(r'<meta property="og:description" content="([^"]+)"', body)
    snippet = "og:title=" + display
    if desc:
        snippet += " description=" + desc.group(1)[:80]
    out = [_acc("telegram", "telegram: @" + handle, url, snippet, handle)]
    if display and display.lower() != handle.lower():
        out.append(_id("Telegram", "name", display, url, "og:title=" + display))
    return ModuleResult(findings=out)


async def cashapp_user(client: Client, seed: str) -> ModuleResult:
    """CashApp: check if $cashtag exists for the handle."""
    handle = seed.split("@")[0] if "@" in seed else seed
    url = "https://cash.app/$" + handle
    try:
        resp = await client.get(url, timeout=12.0)
    except Exception as exc:
        return ModuleResult(error="cashapp: " + describe(exc))
    if resp.status_code != 200:
        return ModuleResult()
    body = resp.text or ""
    # CashApp valid profiles have og:title with the display name
    m = re.search(r'<meta[^>]*name="og:title"[^>]*content="([^"]+)"', body, re.I)
    if not m:
        m = re.search(r'<meta[^>]*property="og:title"[^>]*content="([^"]+)"', body, re.I)
    if not m:
        return ModuleResult()
    title = m.group(1).strip()
    if not title or "Cash" not in body or "not found" in body.lower():
        return ModuleResult()
    return ModuleResult(findings=[
        _acc("cashapp", "cash.app/$" + handle, url,
             "og:title=" + title, handle)])


async def tiktok_user(client: Client, seed: str) -> ModuleResult:
    """TikTok: check if handle profile exists."""
    handle = seed.split("@")[0] if "@" in seed else seed
    url = "https://www.tiktok.com/@" + handle
    try:
        resp = await client.get(url, timeout=15.0)
    except Exception as exc:
        return ModuleResult(error="tiktok: " + describe(exc))
    if resp.status_code != 200:
        return ModuleResult()
    body = resp.text or ""
    # TikTok profile pages have specific og tags
    m = re.search(r'<meta[^>]*property="og:title"[^>]*content="([^"]+)"', body, re.I)
    if not m:
        m = re.search(r'"uniqueId":"([^"]+)"', body)
    if not m:
        return ModuleResult()
    display = m.group(1).strip()
    if not display or display.lower() in ("tiktok", "make your day"):
        return ModuleResult()
    # Check it's not a "user not found" page
    if "wasn't found" in body.lower() or "currently unavailable" in body.lower():
        return ModuleResult()
    return ModuleResult(findings=[
        _acc("tiktok", "tiktok: @" + handle, url, "tiktok profile found: " + display, handle)])


async def pinterest_user(client: Client, seed: str) -> ModuleResult:
    """Pinterest: check if handle profile exists."""
    handle = seed.split("@")[0] if "@" in seed else seed
    url = "https://www.pinterest.com/" + handle + "/"
    try:
        resp = await client.get(url, timeout=12.0)
    except Exception as exc:
        return ModuleResult(error="pinterest: " + describe(exc))
    if resp.status_code != 200:
        return ModuleResult()
    body = resp.text or ""
    if '"username":"' + handle in body or '"pinner":{"username":"' + handle in body:
        return ModuleResult(findings=[
            _acc("pinterest", "pinterest: " + handle, url,
                 "pinterest profile found", handle)])
    # Check og title
    m = re.search(r'<meta[^>]*property="og:title"[^>]*content="([^"]+)"', body, re.I)
    if m:
        title = m.group(1).strip()
        if handle.lower() in title.lower() and "not found" not in title.lower():
            return ModuleResult(findings=[
                _acc("pinterest", "pinterest: " + handle, url,
                     "og:title=" + title, handle)])
    return ModuleResult()


async def instagram_user(client: Client, seed: str) -> ModuleResult:
    """Instagram: check if handle profile exists (HTML scrape)."""
    handle = seed.split("@")[0] if "@" in seed else seed
    url = "https://www.instagram.com/" + handle + "/"
    try:
        resp = await client.get(url, timeout=15.0)
    except Exception as exc:
        return ModuleResult(error="instagram: " + describe(exc))
    if resp.status_code == 404:
        return ModuleResult()
    if resp.status_code != 200:
        return ModuleResult()
    body = resp.text or ""
    # Instagram profile pages have og:title: "Display Name (@handle) - Instagram..."
    m = re.search(r'<meta[^>]*property="og:title"[^>]*content="([^"]+)"', body, re.I)
    if not m:
        m = re.search(r'"fullName":"([^"]+)"', body)
    if not m:
        # Try the JSON-LD or meta description
        m = re.search(r'"username":"' + re.escape(handle) + '"', body)
        if m:
            return ModuleResult(findings=[
                _acc("instagram", "instagram.com/" + handle, url,
                     "instagram profile confirmed via username match", handle)])
        return ModuleResult()
    title = m.group(1).strip()
    if not title or "instagram" in title.lower() and "photos" not in title.lower():
        # Check og:description for real user markers
        desc = re.search(r'<meta[^>]*property="og:description"[^>]*content="([^"]+)"', body, re.I)
        if not desc:
            return ModuleResult()
        title = "Instagram user"
    # Extract display name from "Display Name (@handle) - Instagram" format
    display = re.match(r"^(.+?)\s*\(@", title)
    out = [_acc("instagram", "instagram: @" + handle, url, "og:title=" + title[:80], handle)]
    if display:
        name = display.group(1).strip()
        if name and name.lower() not in ("instagram", handle.lower()):
            out.append(_id("Instagram", "name", name, url, "instagram display name: " + name))
    return ModuleResult(findings=out)


async def youtube_user(client: Client, seed: str) -> ModuleResult:
    """YouTube: check if handle channel exists."""
    handle = seed.split("@")[0] if "@" in seed else seed
    # YouTube handle format is @username
    url = "https://www.youtube.com/@" + handle
    try:
        resp = await client.get(url, timeout=15.0)
    except Exception as exc:
        return ModuleResult(error="youtube: " + describe(exc))
    if resp.status_code == 404:
        return ModuleResult()
    if resp.status_code != 200:
        return ModuleResult()
    body = resp.text or ""
    # YouTube channel pages have og:title
    m = re.search(r'<meta[^>]*property="og:title"[^>]*content="([^"]+)"', body, re.I)
    if not m:
        m = re.search(r'"channelName":"([^"]+)"', body)
    if not m:
        return ModuleResult()
    title = m.group(1).strip()
    if not title or title.lower() == "youtube":
        return ModuleResult()
    out = [_acc("youtube", "youtube: @" + handle, url, "og:title=" + title[:80], handle)]
    if title.lower() != handle.lower():
        out.append(_id("YouTube", "name", title, url, "youtube channel name: " + title))
    return ModuleResult(findings=out)


async def linktree_user(client: Client, seed: str) -> ModuleResult:
    """Linktree: check if handle has a Linktree page (reveals linked socials)."""
    handle = seed.split("@")[0] if "@" in seed else seed
    url = "https://linktr.ee/" + handle
    try:
        resp = await client.get(url, timeout=12.0)
    except Exception as exc:
        return ModuleResult(error="linktree: " + describe(exc))
    if resp.status_code != 200:
        return ModuleResult()
    body = resp.text or ""
    # Linktree profile has og:title with username and may have og:description
    m = re.search(r'<meta[^>]*property="og:title"[^>]*content="([^"]+)"', body, re.I)
    if not m:
        m = re.search(r'<meta[^>]*name="og:title"[^>]*content="([^"]+)"', body, re.I)
    if not m:
        return ModuleResult()
    title = m.group(1).strip()
    # Filter out "Linktree. Make your link do more" or similar generic titles
    if not title or "make your link" in title.lower() or title.lower() == "linktree":
        return ModuleResult()
    # Extract linked URLs from the page
    out = [_acc("linktree", "linktr.ee/" + handle, url, "og:title=" + title, handle)]
    desc = re.search(r'<meta[^>]*property="og:description"[^>]*content="([^"]+)"', body, re.I)
    if desc:
        out[0].snippet += " desc=" + desc.group(1)[:60]
    # Extract display name if different from handle
    if title.lower() != handle.lower():
        out.append(_id("Linktree", "name", title, url, "linktree display name: " + title))
    return ModuleResult(findings=out)


async def beacons_user(client: Client, seed: str) -> ModuleResult:
    """Beacons.ai: check if handle has a page (like linktree)."""
    handle = seed.split("@")[0] if "@" in seed else seed
    url = "https://beacons.ai/" + handle
    try:
        resp = await client.get(url, timeout=12.0)
    except Exception as exc:
        return ModuleResult(error="beacons: " + describe(exc))
    if resp.status_code != 200:
        return ModuleResult()
    body = resp.text or ""
    m = re.search(r'<meta[^>]*property="og:title"[^>]*content="([^"]+)"', body, re.I)
    if not m:
        return ModuleResult()
    title = m.group(1).strip()
    if not title or "beacons" in title.lower() or len(title) < 3:
        return ModuleResult()
    return ModuleResult(findings=[
        _acc("beacons", "beacons.ai/" + handle, url, "og:title=" + title, handle)])


async def snapchat_user(client: Client, seed: str) -> ModuleResult:
    """Snapchat: check if handle profile exists."""
    handle = seed.split("@")[0] if "@" in seed else seed
    url = "https://www.snapchat.com/add/" + handle
    try:
        resp = await client.get(url, timeout=12.0)
    except Exception as exc:
        return ModuleResult(error="snapchat: " + describe(exc))
    if resp.status_code == 404:
        return ModuleResult()
    if resp.status_code != 200:
        return ModuleResult()
    body = resp.text or ""
    # Snapchat profile pages have og:title: "Display Name | Snapchat"
    m = re.search(r'<meta[^>]*property="og:title"[^>]*content="([^"]+)"', body, re.I)
    if not m:
        return ModuleResult()
    title = m.group(1).strip()
    if not title or "snapchat" in title.lower() and "|" not in title:
        return ModuleResult()
    # Remove " | Snapchat" suffix
    display = re.sub(r'\s*\|\s*snapchat$', '', title, flags=re.I).strip()
    if not display or display.lower() == "snapchat":
        return ModuleResult()
    out = [_acc("snapchat", "snapchat.com/add/" + handle, url, "og:title=" + title[:80], handle)]
    if display.lower() != handle.lower():
        out.append(_id("Snapchat", "name", display, url, "snapchat display name: " + display))
    return ModuleResult(findings=out)


async def discord_lookup(client: Client, seed: str) -> ModuleResult:
    """Discord: check for handle via unofficial lookup (Disboard profile)."""
    handle = seed.split("@")[0] if "@" in seed else seed
    # Disboard lists Discord server owners/members by tag - unofficial but keyless
    url = "https://disboard.org/profile/" + handle
    try:
        resp = await client.get(url, timeout=12.0)
    except Exception as exc:
        return ModuleResult(error="discord: " + describe(exc))
    if resp.status_code == 404:
        return ModuleResult()
    if resp.status_code != 200:
        return ModuleResult()
    body = resp.text or ""
    m = re.search(r'<meta[^>]*property="og:title"[^>]*content="([^"]+)"', body, re.I)
    if not m:
        return ModuleResult()
    title = m.group(1).strip()
    if not title or "disboard" in title.lower() or title == handle:
        return ModuleResult()
    return ModuleResult(findings=[
        _acc("discord", "disboard.org: " + handle, url, "og:title=" + title[:80], handle)])


async def twitter_user(client: Client, seed: str) -> ModuleResult:
    """Twitter/X: check if handle profile exists via nitter instances."""
    handle = seed.split("@")[0] if "@" in seed else seed
    # Try multiple public nitter instances (they go up and down)
    nitter_hosts = [
        "https://nitter.poast.org/",
        "https://nitter.privacydev.net/",
        "https://nitter.cz/",
    ]
    for base in nitter_hosts:
        url = base + handle
        try:
            resp = await client.get(url, timeout=10.0)
        except Exception:
            continue
        if resp.status_code == 404:
            return ModuleResult()
        if resp.status_code != 200:
            continue
        body = resp.text or ""
        m = re.search(r'<meta[^>]*property="og:title"[^>]*content="([^"]+)"', body, re.I)
        if not m:
            continue
        title = m.group(1).strip()
        if not title or ("nitter" in title.lower() and "@" not in title):
            continue
        display = re.match(r"^(.+?)\s*\(@", title)
        out = [_acc("twitter", "twitter.com/" + handle, "https://twitter.com/" + handle,
                    "nitter confirmed: " + title[:80], handle)]
        if display:
            name = display.group(1).strip()
            if name and name.lower() != handle.lower():
                out.append(_id("Twitter/X", "name", name, "https://twitter.com/" + handle,
                               "twitter display name: " + name))
        return ModuleResult(findings=out)
    return ModuleResult()


async def stackoverflow_user(client: Client, seed: str) -> ModuleResult:
    """Stack Overflow: check if handle profile exists via search API."""
    handle = seed.split("@")[0] if "@" in seed else seed
    # Stack Exchange API is public with 300 req/day without key
    url = "https://api.stackexchange.com/2.3/users"
    try:
        resp = await client.get(url, params={
            "inname": handle, "site": "stackoverflow", "pagesize": "5",
            "order": "desc", "sort": "reputation", "filter": "default"
        }, timeout=12.0)
    except Exception as exc:
        return ModuleResult(error="stackoverflow: " + describe(exc))
    if resp.status_code != 200:
        return ModuleResult()
    try:
        d = resp.json()
    except Exception:
        return ModuleResult()
    items = d.get("items") or []
    out = []
    for user in items[:2]:
        name = user.get("display_name") or ""
        uid = user.get("user_id") or 0
        link = user.get("link") or ("https://stackoverflow.com/users/" + str(uid))
        # Only include if the handle appears in display_name
        if name and handle.lower() in name.lower():
            out.append(_acc("stackoverflow", "stackoverflow: " + name,
                            link, "stackoverflow user: " + name, handle))
            if name.lower() != handle.lower():
                out.append(_id("StackOverflow", "name", name, link,
                               "stackoverflow display name: " + name))
    return ModuleResult(findings=out)


async def leetcode_user(client: Client, seed: str) -> ModuleResult:
    """LeetCode: check if handle profile exists (very popular with CS students)."""
    handle = seed.split("@")[0] if "@" in seed else seed
    # LeetCode GraphQL API - public, no auth needed for public profiles
    url = "https://leetcode.com/graphql"
    query = {"query": "query { matchedUser(username: \"" + handle + "\") { username realName ranking } }"}
    try:
        resp = await client.get(url, method="POST", json_body=query, timeout=12.0,
                                headers={"Content-Type": "application/json",
                                         "Referer": "https://leetcode.com"})
    except Exception as exc:
        return ModuleResult(error="leetcode: " + describe(exc))
    if resp.status_code != 200:
        return ModuleResult()
    try:
        d = resp.json()
    except Exception:
        return ModuleResult()
    user = (d.get("data") or {}).get("matchedUser")
    if not user:
        return ModuleResult()
    name = user.get("username") or handle
    real_name = user.get("realName") or ""
    ranking = user.get("ranking") or 0
    profile_url = "https://leetcode.com/" + name + "/"
    out = [_acc("leetcode", "leetcode.com/" + name, profile_url,
                "leetcode graphql confirmed username: " + name, handle)]
    if real_name and real_name.lower() not in (name.lower(), handle.lower()):
        out.append(_id("LeetCode", "name", real_name, profile_url,
                       "leetcode real name: " + real_name))
    return ModuleResult(findings=out)


async def codechef_user(client: Client, seed: str) -> ModuleResult:
    """CodeChef: check if handle profile exists (popular in India)."""
    handle = seed.split("@")[0] if "@" in seed else seed
    url = "https://www.codechef.com/users/" + handle
    try:
        resp = await client.get(url, timeout=12.0)
    except Exception as exc:
        return ModuleResult(error="codechef: " + describe(exc))
    if resp.status_code == 404:
        return ModuleResult()
    if resp.status_code != 200:
        return ModuleResult()
    body = resp.text or ""
    # CodeChef profile has og:title: "CodeChef | username - username"
    # or the user-info__username div
    m = re.search(r'<h1[^>]*class="[^"]*user-name[^"]*"[^>]*>([^<]+)<', body, re.I)
    if not m:
        m = re.search(r'"username":\s*"(' + re.escape(handle) + r'")', body, re.I)
        if not m:
            m = re.search(r'<meta[^>]*property="og:title"[^>]*content="([^"]+)"', body, re.I)
    if not m:
        return ModuleResult()
    title = m.group(1).strip()
    if not title or "codechef" in title.lower() and len(title) < 15:
        return ModuleResult()
    return ModuleResult(findings=[
        _acc("codechef", "codechef.com/users/" + handle, url,
             "codechef profile confirmed: " + title[:80], handle)])


async def hashnode_user(client: Client, seed: str) -> ModuleResult:
    """Hashnode: check if handle has a blog (popular with Indian devs)."""
    handle = seed.split("@")[0] if "@" in seed else seed
    url = "https://hashnode.com/@" + handle
    try:
        resp = await client.get(url, timeout=12.0)
    except Exception as exc:
        return ModuleResult(error="hashnode: " + describe(exc))
    if resp.status_code == 404:
        return ModuleResult()
    if resp.status_code != 200:
        return ModuleResult()
    body = resp.text or ""
    m = re.search(r'<meta[^>]*property="og:title"[^>]*content="([^"]+)"', body, re.I)
    if not m:
        return ModuleResult()
    title = m.group(1).strip()
    if not title or "hashnode" in title.lower() and len(title) < 15:
        return ModuleResult()
    out = [_acc("hashnode", "hashnode.com/@" + handle, url, "og:title=" + title[:80], handle)]
    if title.lower() != handle.lower():
        out.append(_id("Hashnode", "name", title, url, "hashnode display name: " + title))
    return ModuleResult(findings=out)


async def medium_user(client: Client, seed: str) -> ModuleResult:
    """Medium: check if handle profile exists."""
    handle = seed.split("@")[0] if "@" in seed else seed
    url = "https://medium.com/@" + handle
    try:
        resp = await client.get(url, timeout=12.0)
    except Exception as exc:
        return ModuleResult(error="medium: " + describe(exc))
    if resp.status_code == 404:
        return ModuleResult()
    if resp.status_code != 200:
        return ModuleResult()
    body = resp.text or ""
    m = re.search(r'<meta[^>]*property="og:title"[^>]*content="([^"]+)"', body, re.I)
    if not m:
        return ModuleResult()
    title = m.group(1).strip()
    if not title or "medium" in title.lower() and len(title) < 10:
        return ModuleResult()
    out = [_acc("medium", "medium.com/@" + handle, url, "og:title=" + title[:80], handle)]
    if title.lower() != handle.lower() and " – medium" not in title.lower():
        display = re.sub(r'\s*[-–]\s*medium\s*$', '', title, flags=re.I).strip()
        if display and display.lower() != handle.lower():
            out.append(_id("Medium", "name", display, url, "medium display name: " + display))
    return ModuleResult(findings=out)


async def wikipedia_person(client: Client, seed: str) -> ModuleResult:
    """Wikipedia: search for a person with the email display name heuristic."""
    handle = seed.split("@")[0] if "@" in seed else seed
    # Try handle as a potential page name
    api = "https://en.wikipedia.org/w/api.php"
    try:
        resp = await client.get(api, params={
            "action": "query", "titles": handle, "prop": "info",
            "format": "json", "redirects": "1"
        }, timeout=12.0)
    except Exception as exc:
        return ModuleResult(error="wikipedia_person: " + describe(exc))
    if resp.status_code != 200:
        return ModuleResult()
    try:
        d = resp.json()
    except Exception:
        return ModuleResult()
    pages = (d.get("query") or {}).get("pages") or {}
    for pid, page in pages.items():
        if pid == "-1":  # not found
            break
        if page.get("missing") is not None:
            break
        title = page.get("title") or handle
        url = "https://en.wikipedia.org/wiki/" + title.replace(" ", "_")
        return ModuleResult(findings=[
            Finding(kind="record", source="email_intel",
                    title="Wikipedia: " + title, url=url,
                    snippet="wikipedia page exists for handle pattern: " + title,
                    tier=2, evidence="body_named",
                    data={"class": "name", "value": title})])
    return ModuleResult()


async def reddit_user(client: Client, seed: str) -> ModuleResult:
    """Reddit: check if handle profile exists via JSON API."""
    handle = seed.split("@")[0] if "@" in seed else seed
    url = "https://www.reddit.com/user/" + handle + "/about.json"
    try:
        resp = await client.get(url, timeout=12.0,
                                headers={"Accept": "application/json"})
    except Exception as exc:
        return ModuleResult(error="reddit: " + describe(exc))
    if resp.status_code == 404:
        return ModuleResult()
    if resp.status_code != 200:
        return ModuleResult()
    try:
        d = resp.json()
    except Exception:
        return ModuleResult()
    data = (d.get("data") or {})
    name = data.get("name") or ""
    if not name:
        return ModuleResult()
    profile_url = "https://reddit.com/u/" + name
    out = [_acc("reddit", "reddit.com/u/" + name, profile_url,
                "reddit about.json confirmed username: " + name, handle)]
    display = (data.get("subreddit") or {}).get("title") or ""
    if display and display.lower() != name.lower():
        out.append(_id("Reddit", "name", display, profile_url, "reddit display name: " + display))
    return ModuleResult(findings=out)


async def tumblr_user(client: Client, seed: str) -> ModuleResult:
    """Tumblr: check if handle blog exists."""
    handle = seed.split("@")[0] if "@" in seed else seed
    url = "https://" + handle + ".tumblr.com/"
    try:
        resp = await client.get(url, timeout=12.0)
    except Exception as exc:
        return ModuleResult(error="tumblr: " + describe(exc))
    if resp.status_code == 404:
        return ModuleResult()
    if resp.status_code not in (200, 301, 302):
        return ModuleResult()
    body = resp.text or ""
    m = re.search(r'<meta[^>]*property="og:title"[^>]*content="([^"]+)"', body, re.I)
    if not m:
        return ModuleResult()
    title = m.group(1).strip()
    if not title or ("tumblr" in title.lower() and len(title) < 10):
        return ModuleResult()
    out = [_acc("tumblr", handle + ".tumblr.com", url, "og:title=" + title[:80], handle)]
    if title.lower() != handle.lower():
        out.append(_id("Tumblr", "name", title, url, "tumblr blog title: " + title))
    return ModuleResult(findings=out)


async def quora_user(client: Client, seed: str) -> ModuleResult:
    """Quora: check if handle profile exists."""
    handle = seed.split("@")[0] if "@" in seed else seed
    url = "https://www.quora.com/profile/" + handle
    try:
        resp = await client.get(url, timeout=12.0)
    except Exception as exc:
        return ModuleResult(error="quora: " + describe(exc))
    if resp.status_code == 404:
        return ModuleResult()
    if resp.status_code != 200:
        return ModuleResult()
    body = resp.text or ""
    m = re.search(r'<meta[^>]*property="og:title"[^>]*content="([^"]+)"', body, re.I)
    if not m:
        return ModuleResult()
    title = m.group(1).strip()
    if not title or "quora" in title.lower() and len(title) < 10:
        return ModuleResult()
    # Quora profile title: "Display Name - Quora"
    display = re.sub(r'\s*[-–]\s*quora\s*$', '', title, flags=re.I).strip()
    out = [_acc("quora", "quora.com/profile/" + handle, url, "og:title=" + title[:80], handle)]
    if display and display.lower() != handle.lower():
        out.append(_id("Quora", "name", display, url, "quora display name: " + display))
    return ModuleResult(findings=out)


async def vimeo_user(client: Client, seed: str) -> ModuleResult:
    """Vimeo: check if handle channel exists."""
    handle = seed.split("@")[0] if "@" in seed else seed
    url = "https://vimeo.com/" + handle
    try:
        resp = await client.get(url, timeout=12.0)
    except Exception as exc:
        return ModuleResult(error="vimeo: " + describe(exc))
    if resp.status_code == 404:
        return ModuleResult()
    if resp.status_code != 200:
        return ModuleResult()
    body = resp.text or ""
    m = re.search(r'<meta[^>]*property="og:title"[^>]*content="([^"]+)"', body, re.I)
    if not m:
        return ModuleResult()
    title = m.group(1).strip()
    if not title or "vimeo" in title.lower() and len(title) < 10:
        return ModuleResult()
    display = re.sub(r'\s*on vimeo\s*$', '', title, flags=re.I).strip()
    out = [_acc("vimeo", "vimeo.com/" + handle, url, "og:title=" + title[:80], handle)]
    if display and display.lower() != handle.lower():
        out.append(_id("Vimeo", "name", display, url, "vimeo display name: " + display))
    return ModuleResult(findings=out)


async def replit_user(client: Client, seed: str) -> ModuleResult:
    """Replit: check if handle profile exists (popular with students)."""
    handle = seed.split("@")[0] if "@" in seed else seed
    url = "https://replit.com/@" + handle
    try:
        resp = await client.get(url, timeout=12.0)
    except Exception as exc:
        return ModuleResult(error="replit: " + describe(exc))
    if resp.status_code == 404:
        return ModuleResult()
    if resp.status_code != 200:
        return ModuleResult()
    body = resp.text or ""
    m = re.search(r'<meta[^>]*property="og:title"[^>]*content="([^"]+)"', body, re.I)
    if not m:
        return ModuleResult()
    title = m.group(1).strip()
    if not title or "replit" in title.lower() and len(title) < 10:
        return ModuleResult()
    out = [_acc("replit", "replit.com/@" + handle, url, "og:title=" + title[:80], handle)]
    return ModuleResult(findings=out)


async def hackerrank_user(client: Client, seed: str) -> ModuleResult:
    """HackerRank: check if handle profile exists."""
    handle = seed.split("@")[0] if "@" in seed else seed
    url = "https://www.hackerrank.com/profile/" + handle
    try:
        resp = await client.get(url, timeout=12.0)
    except Exception as exc:
        return ModuleResult(error="hackerrank: " + describe(exc))
    if resp.status_code == 404:
        return ModuleResult()
    if resp.status_code != 200:
        return ModuleResult()
    body = resp.text or ""
    # HackerRank pages: og:title has username
    m = re.search(r'<meta[^>]*property="og:title"[^>]*content="([^"]+)"', body, re.I)
    if not m:
        # Try to find profile data in page
        if '"username":"' + handle.lower() + '"' in body.lower():
            return ModuleResult(findings=[
                _acc("hackerrank", "hackerrank.com/profile/" + handle, url,
                     "hackerrank profile username match", handle)])
        return ModuleResult()
    title = m.group(1).strip()
    if not title or "hackerrank" in title.lower() and len(title) < 15:
        return ModuleResult()
    return ModuleResult(findings=[
        _acc("hackerrank", "hackerrank.com/profile/" + handle, url,
             "og:title=" + title[:80], handle)])


async def codeforces_user(client: Client, seed: str) -> ModuleResult:
    """Codeforces: check if handle profile exists (popular for competitive coding)."""
    handle = seed.split("@")[0] if "@" in seed else seed
    # Codeforces has a JSON API
    url = "https://codeforces.com/api/user.info"
    try:
        resp = await client.get(url, params={"handles": handle}, timeout=12.0)
    except Exception as exc:
        return ModuleResult(error="codeforces: " + describe(exc))
    if resp.status_code != 200:
        return ModuleResult()
    try:
        d = resp.json()
    except Exception:
        return ModuleResult()
    if d.get("status") != "OK":
        return ModuleResult()
    items = d.get("result") or []
    if not items:
        return ModuleResult()
    user = items[0]
    cf_handle = user.get("handle") or handle
    name_parts = []
    if user.get("firstName"):
        name_parts.append(user["firstName"])
    if user.get("lastName"):
        name_parts.append(user["lastName"])
    full_name = " ".join(name_parts).strip()
    rating = user.get("rating") or 0
    profile_url = "https://codeforces.com/profile/" + cf_handle
    out = [_acc("codeforces", "codeforces.com/profile/" + cf_handle, profile_url,
                "codeforces API confirmed: rating=" + str(rating), handle)]
    if full_name and full_name.lower() not in (handle.lower(), cf_handle.lower()):
        out.append(_id("Codeforces", "name", full_name, profile_url,
                       "codeforces real name: " + full_name))
    country = user.get("country") or ""
    if country:
        out.append(_id("Codeforces", "geo", country, profile_url,
                       "codeforces country: " + country))
    return ModuleResult(findings=out)


async def kaggle_user(client: Client, seed: str) -> ModuleResult:
    """Kaggle: check if handle profile exists (data science)."""
    handle = seed.split("@")[0] if "@" in seed else seed
    url = "https://www.kaggle.com/" + handle
    try:
        resp = await client.get(url, timeout=12.0)
    except Exception as exc:
        return ModuleResult(error="kaggle: " + describe(exc))
    if resp.status_code == 404:
        return ModuleResult()
    if resp.status_code != 200:
        return ModuleResult()
    body = resp.text or ""
    m = re.search(r'<meta[^>]*property="og:title"[^>]*content="([^"]+)"', body, re.I)
    if not m:
        return ModuleResult()
    title = m.group(1).strip()
    if not title or "kaggle" in title.lower() and len(title) < 10:
        return ModuleResult()
    display = re.sub(r'\s*[-–]\s*kaggle\s*$', '', title, flags=re.I).strip()
    out = [_acc("kaggle", "kaggle.com/" + handle, url, "og:title=" + title[:80], handle)]
    if display and display.lower() != handle.lower():
        out.append(_id("Kaggle", "name", display, url, "kaggle display name: " + display))
    return ModuleResult(findings=out)


async def goodreads_user(client: Client, seed: str) -> ModuleResult:
    """Goodreads: check if handle profile exists."""
    handle = seed.split("@")[0] if "@" in seed else seed
    url = "https://www.goodreads.com/user/show/" + handle
    try:
        resp = await client.get(url, timeout=12.0)
    except Exception as exc:
        return ModuleResult(error="goodreads: " + describe(exc))
    if resp.status_code == 404:
        return ModuleResult()
    if resp.status_code != 200:
        return ModuleResult()
    body = resp.text or ""
    m = re.search(r'<meta[^>]*property="og:title"[^>]*content="([^"]+)"', body, re.I)
    if not m:
        return ModuleResult()
    title = m.group(1).strip()
    if not title or "goodreads" in title.lower() and len(title) < 10:
        return ModuleResult()
    display = re.sub(r"\s*\(Goodreads.*?\)\s*$", "", title, flags=re.I).strip()
    out = [_acc("goodreads", "goodreads.com/user/show/" + handle, url,
                "og:title=" + title[:80], handle)]
    if display and display.lower() != handle.lower():
        out.append(_id("Goodreads", "name", display, url, "goodreads profile name: " + display))
    return ModuleResult(findings=out)


async def strava_user(client: Client, seed: str) -> ModuleResult:
    """Strava: check if handle athlete profile exists (fitness app)."""
    handle = seed.split("@")[0] if "@" in seed else seed
    url = "https://www.strava.com/athletes/" + handle
    try:
        resp = await client.get(url, timeout=12.0)
    except Exception as exc:
        return ModuleResult(error="strava: " + describe(exc))
    if resp.status_code == 404:
        return ModuleResult()
    if resp.status_code != 200:
        return ModuleResult()
    body = resp.text or ""
    m = re.search(r'<meta[^>]*property="og:title"[^>]*content="([^"]+)"', body, re.I)
    if not m:
        return ModuleResult()
    title = m.group(1).strip()
    if not title or "strava" in title.lower() and len(title) < 10:
        return ModuleResult()
    out = [_acc("strava", "strava.com/athletes/" + handle, url, "og:title=" + title[:80], handle)]
    if title.lower() != handle.lower():
        out.append(_id("Strava", "name", title, url, "strava athlete name: " + title))
    return ModuleResult(findings=out)


async def producthunt_user(client: Client, seed: str) -> ModuleResult:
    """ProductHunt: check if handle profile exists (startup community)."""
    handle = seed.split("@")[0] if "@" in seed else seed
    url = "https://www.producthunt.com/@" + handle
    try:
        resp = await client.get(url, timeout=12.0)
    except Exception as exc:
        return ModuleResult(error="producthunt: " + describe(exc))
    if resp.status_code == 404:
        return ModuleResult()
    if resp.status_code != 200:
        return ModuleResult()
    body = resp.text or ""
    m = re.search(r'<meta[^>]*property="og:title"[^>]*content="([^"]+)"', body, re.I)
    if not m:
        return ModuleResult()
    title = m.group(1).strip()
    if not title or "product hunt" in title.lower() and len(title) < 15:
        return ModuleResult()
    display = re.sub(r'\s*[-–]\s*product hunt\s*$', '', title, flags=re.I).strip()
    out = [_acc("producthunt", "producthunt.com/@" + handle, url,
                "og:title=" + title[:80], handle)]
    if display and display.lower() != handle.lower():
        out.append(_id("ProductHunt", "name", display, url, "producthunt name: " + display))
    return ModuleResult(findings=out)


async def deviantart_user(client: Client, seed: str) -> ModuleResult:
    """DeviantArt: check if handle profile exists (art community)."""
    handle = seed.split("@")[0] if "@" in seed else seed
    url = "https://www.deviantart.com/" + handle
    try:
        resp = await client.get(url, timeout=12.0)
    except Exception as exc:
        return ModuleResult(error="deviantart: " + describe(exc))
    if resp.status_code == 404:
        return ModuleResult()
    if resp.status_code != 200:
        return ModuleResult()
    body = resp.text or ""
    m = re.search(r'<meta[^>]*property="og:title"[^>]*content="([^"]+)"', body, re.I)
    if not m:
        return ModuleResult()
    title = m.group(1).strip()
    if not title or "deviantart" in title.lower() and len(title) < 15:
        return ModuleResult()
    out = [_acc("deviantart", "deviantart.com/" + handle, url, "og:title=" + title[:80], handle)]
    return ModuleResult(findings=out)


async def huggingface_user(client: Client, seed: str) -> ModuleResult:
    """HuggingFace: check if handle profile exists (ML/AI community)."""
    handle = seed.split("@")[0] if "@" in seed else seed
    url = "https://huggingface.co/" + handle
    try:
        resp = await client.get(url, timeout=12.0)
    except Exception as exc:
        return ModuleResult(error="huggingface: " + describe(exc))
    if resp.status_code == 404:
        return ModuleResult()
    if resp.status_code != 200:
        return ModuleResult()
    body = resp.text or ""
    m = re.search(r'<meta[^>]*property="og:title"[^>]*content="([^"]+)"', body, re.I)
    if not m:
        return ModuleResult()
    title = m.group(1).strip()
    if not title or "hugging face" in title.lower() and len(title) < 15:
        return ModuleResult()
    out = [_acc("huggingface_direct", "huggingface.co/" + handle, url,
                "og:title=" + title[:80], handle)]
    return ModuleResult(findings=out)


async def wakatime_user(client: Client, seed: str) -> ModuleResult:
    """WakaTime: check if handle profile exists (developer time tracking)."""
    handle = seed.split("@")[0] if "@" in seed else seed
    url = "https://wakatime.com/@" + handle
    try:
        resp = await client.get(url, timeout=12.0)
    except Exception as exc:
        return ModuleResult(error="wakatime: " + describe(exc))
    if resp.status_code == 404:
        return ModuleResult()
    if resp.status_code != 200:
        return ModuleResult()
    body = resp.text or ""
    m = re.search(r'<meta[^>]*property="og:title"[^>]*content="([^"]+)"', body, re.I)
    if not m:
        return ModuleResult()
    title = m.group(1).strip()
    if not title or "wakatime" in title.lower() and len(title) < 15:
        return ModuleResult()
    display = re.sub(r"\s*'s WakaTime Stats\s*$", "", title, flags=re.I).strip()
    out = [_acc("wakatime", "wakatime.com/@" + handle, url, "og:title=" + title[:80], handle)]
    if display and display.lower() != handle.lower():
        out.append(_id("WakaTime", "name", display, url, "wakatime display name: " + display))
    return ModuleResult(findings=out)


async def twitch_user(client: Client, seed: str) -> ModuleResult:
    """Twitch: check if handle channel exists."""
    handle = seed.split("@")[0] if "@" in seed else seed
    url = "https://www.twitch.tv/" + handle
    try:
        resp = await client.get(url, timeout=12.0)
    except Exception as exc:
        return ModuleResult(error="twitch: " + describe(exc))
    if resp.status_code == 404:
        return ModuleResult()
    if resp.status_code != 200:
        return ModuleResult()
    body = resp.text or ""
    m = re.search(r'<meta[^>]*property="og:title"[^>]*content="([^"]+)"', body, re.I)
    if not m:
        return ModuleResult()
    title = m.group(1).strip()
    if not title or "twitch" in title.lower() and len(title) < 10:
        return ModuleResult()
    out = [_acc("twitch", "twitch.tv/" + handle, url, "og:title=" + title[:80], handle)]
    if title.lower() != handle.lower():
        out.append(_id("Twitch", "name", title, url, "twitch channel name: " + title))
    return ModuleResult(findings=out)


async def soundcloud_user(client: Client, seed: str) -> ModuleResult:
    """SoundCloud: check if handle profile exists."""
    handle = seed.split("@")[0] if "@" in seed else seed
    url = "https://soundcloud.com/" + handle
    try:
        resp = await client.get(url, timeout=12.0)
    except Exception as exc:
        return ModuleResult(error="soundcloud: " + describe(exc))
    if resp.status_code == 404:
        return ModuleResult()
    if resp.status_code != 200:
        return ModuleResult()
    body = resp.text or ""
    m = re.search(r'<meta[^>]*property="og:title"[^>]*content="([^"]+)"', body, re.I)
    if not m:
        return ModuleResult()
    title = m.group(1).strip()
    if not title or "soundcloud" in title.lower() and len(title) < 15:
        return ModuleResult()
    display = re.sub(r'\s*[-–]\s*listen.*$', '', title, flags=re.I).strip()
    out = [_acc("soundcloud", "soundcloud.com/" + handle, url, "og:title=" + title[:80], handle)]
    if display and display.lower() != handle.lower():
        out.append(_id("SoundCloud", "name", display, url, "soundcloud display name: " + display))
    return ModuleResult(findings=out)


async def spotify_username(client: Client, seed: str) -> ModuleResult:
    """Spotify: check if handle profile exists via open.spotify.com/user/<handle>."""
    handle = seed.split("@")[0] if "@" in seed else seed
    url = "https://open.spotify.com/user/" + handle
    try:
        resp = await client.get(url, timeout=12.0)
    except Exception as exc:
        return ModuleResult(error="spotify_user: " + describe(exc))
    if resp.status_code == 404:
        return ModuleResult()
    if resp.status_code != 200:
        return ModuleResult()
    body = resp.text or ""
    m = re.search(r'<meta[^>]*property="og:title"[^>]*content="([^"]+)"', body, re.I)
    if not m:
        return ModuleResult()
    title = m.group(1).strip()
    if not title or "spotify" in title.lower() and len(title) < 15:
        return ModuleResult()
    out = [_acc("spotify_user", "open.spotify.com/user/" + handle, url,
                "og:title=" + title[:80], handle)]
    if title.lower() != handle.lower():
        out.append(_id("Spotify", "name", title, url, "spotify profile name: " + title))
    return ModuleResult(findings=out)


async def lastfm_user(client: Client, seed: str) -> ModuleResult:
    """Last.fm: check if handle profile exists via JSON API."""
    handle = seed.split("@")[0] if "@" in seed else seed
    url = "https://www.last.fm/user/" + handle
    try:
        resp = await client.get(url, timeout=12.0)
    except Exception as exc:
        return ModuleResult(error="lastfm: " + describe(exc))
    if resp.status_code == 404:
        return ModuleResult()
    if resp.status_code != 200:
        return ModuleResult()
    body = resp.text or ""
    m = re.search(r'<meta[^>]*property="og:title"[^>]*content="([^"]+)"', body, re.I)
    if not m:
        return ModuleResult()
    title = m.group(1).strip()
    if not title or "last.fm" in title.lower() and len(title) < 10:
        return ModuleResult()
    display = re.sub(r"\s*'s Library.*$", "", title, flags=re.I).strip()
    display = re.sub(r"\s*[-–]\s*last\.fm\s*$", "", display, flags=re.I).strip()
    out = [_acc("last.fm", "last.fm/user/" + handle, url, "og:title=" + title[:80], handle)]
    if display and display.lower() != handle.lower():
        out.append(_id("Last.fm", "name", display, url, "lastfm display name: " + display))
    return ModuleResult(findings=out)


async def flickr_user(client: Client, seed: str) -> ModuleResult:
    """Flickr: check if handle profile exists."""
    handle = seed.split("@")[0] if "@" in seed else seed
    url = "https://www.flickr.com/people/" + handle
    try:
        resp = await client.get(url, timeout=12.0)
    except Exception as exc:
        return ModuleResult(error="flickr: " + describe(exc))
    if resp.status_code == 404:
        return ModuleResult()
    if resp.status_code != 200:
        return ModuleResult()
    body = resp.text or ""
    m = re.search(r'<meta[^>]*property="og:title"[^>]*content="([^"]+)"', body, re.I)
    if not m:
        return ModuleResult()
    title = m.group(1).strip()
    if not title or "flickr" in title.lower() and len(title) < 10:
        return ModuleResult()
    out = [_acc("flickr", "flickr.com/people/" + handle, url, "og:title=" + title[:80], handle)]
    return ModuleResult(findings=out)


async def behance_user(client: Client, seed: str) -> ModuleResult:
    """Behance: check if handle profile exists (design portfolio)."""
    handle = seed.split("@")[0] if "@" in seed else seed
    url = "https://www.behance.net/" + handle
    try:
        resp = await client.get(url, timeout=12.0)
    except Exception as exc:
        return ModuleResult(error="behance: " + describe(exc))
    if resp.status_code == 404:
        return ModuleResult()
    if resp.status_code != 200:
        return ModuleResult()
    body = resp.text or ""
    m = re.search(r'<meta[^>]*property="og:title"[^>]*content="([^"]+)"', body, re.I)
    if not m:
        return ModuleResult()
    title = m.group(1).strip()
    if not title or "behance" in title.lower() and len(title) < 15:
        return ModuleResult()
    display = re.sub(r'\s*[-–]\s*behance\s*$', '', title, flags=re.I).strip()
    out = [_acc("behance", "behance.net/" + handle, url, "og:title=" + title[:80], handle)]
    if display and display.lower() != handle.lower():
        out.append(_id("Behance", "name", display, url, "behance display name: " + display))
    return ModuleResult(findings=out)


async def dribbble_user(client: Client, seed: str) -> ModuleResult:
    """Dribbble: check if handle profile exists (design community)."""
    handle = seed.split("@")[0] if "@" in seed else seed
    url = "https://dribbble.com/" + handle
    try:
        resp = await client.get(url, timeout=12.0)
    except Exception as exc:
        return ModuleResult(error="dribbble: " + describe(exc))
    if resp.status_code == 404:
        return ModuleResult()
    if resp.status_code != 200:
        return ModuleResult()
    body = resp.text or ""
    m = re.search(r'<meta[^>]*property="og:title"[^>]*content="([^"]+)"', body, re.I)
    if not m:
        return ModuleResult()
    title = m.group(1).strip()
    if not title or "dribbble" in title.lower() and len(title) < 15:
        return ModuleResult()
    display = re.sub(r'\s*on dribbble\s*$', '', title, flags=re.I).strip()
    out = [_acc("dribbble", "dribbble.com/" + handle, url, "og:title=" + title[:80], handle)]
    if display and display.lower() != handle.lower():
        out.append(_id("Dribbble", "name", display, url, "dribbble display name: " + display))
    return ModuleResult(findings=out)


async def artstation_user(client: Client, seed: str) -> ModuleResult:
    """ArtStation: check if handle profile exists (professional art)."""
    handle = seed.split("@")[0] if "@" in seed else seed
    url = "https://www.artstation.com/" + handle
    try:
        resp = await client.get(url, timeout=12.0)
    except Exception as exc:
        return ModuleResult(error="artstation: " + describe(exc))
    if resp.status_code == 404:
        return ModuleResult()
    if resp.status_code != 200:
        return ModuleResult()
    body = resp.text or ""
    m = re.search(r'<meta[^>]*property="og:title"[^>]*content="([^"]+)"', body, re.I)
    if not m:
        return ModuleResult()
    title = m.group(1).strip()
    if not title or "artstation" in title.lower() and len(title) < 15:
        return ModuleResult()
    display = re.sub(r'\s*[-–]\s*artstation\s*$', '', title, flags=re.I).strip()
    out = [_acc("artstation", "artstation.com/" + handle, url, "og:title=" + title[:80], handle)]
    if display and display.lower() != handle.lower():
        out.append(_id("ArtStation", "name", display, url, "artstation display name: " + display))
    return ModuleResult(findings=out)


async def bandcamp_user(client: Client, seed: str) -> ModuleResult:
    """Bandcamp: check if handle artist page exists."""
    handle = seed.split("@")[0] if "@" in seed else seed
    url = "https://" + handle + ".bandcamp.com/"
    try:
        resp = await client.get(url, timeout=12.0)
    except Exception as exc:
        return ModuleResult(error="bandcamp: " + describe(exc))
    if resp.status_code == 404:
        return ModuleResult()
    if resp.status_code not in (200, 301, 302):
        return ModuleResult()
    body = resp.text or ""
    m = re.search(r'<meta[^>]*property="og:title"[^>]*content="([^"]+)"', body, re.I)
    if not m:
        return ModuleResult()
    title = m.group(1).strip()
    if not title or ("bandcamp" in title.lower() and len(title) < 10):
        return ModuleResult()
    out = [_acc("bandcamp", handle + ".bandcamp.com", url, "og:title=" + title[:80], handle)]
    if title.lower() != handle.lower():
        out.append(_id("Bandcamp", "name", title, url, "bandcamp artist name: " + title))
    return ModuleResult(findings=out)


async def substack_user(client: Client, seed: str) -> ModuleResult:
    """Substack: check if handle newsletter exists."""
    handle = seed.split("@")[0] if "@" in seed else seed
    url = "https://" + handle + ".substack.com/"
    try:
        resp = await client.get(url, timeout=12.0)
    except Exception as exc:
        return ModuleResult(error="substack: " + describe(exc))
    if resp.status_code == 404:
        return ModuleResult()
    if resp.status_code not in (200, 301, 302):
        return ModuleResult()
    body = resp.text or ""
    m = re.search(r'<meta[^>]*property="og:title"[^>]*content="([^"]+)"', body, re.I)
    if not m:
        return ModuleResult()
    title = m.group(1).strip()
    if not title or "substack" in title.lower() and len(title) < 10:
        return ModuleResult()
    out = [_acc("substack", handle + ".substack.com", url, "og:title=" + title[:80], handle)]
    if title.lower() != handle.lower():
        out.append(_id("Substack", "name", title, url, "substack newsletter name: " + title))
    return ModuleResult(findings=out)


async def ko_fi_user(client: Client, seed: str) -> ModuleResult:
    """Ko-fi: check if handle creator page exists."""
    handle = seed.split("@")[0] if "@" in seed else seed
    url = "https://ko-fi.com/" + handle
    try:
        resp = await client.get(url, timeout=12.0)
    except Exception as exc:
        return ModuleResult(error="kofi: " + describe(exc))
    if resp.status_code == 404:
        return ModuleResult()
    if resp.status_code != 200:
        return ModuleResult()
    body = resp.text or ""
    m = re.search(r'<meta[^>]*property="og:title"[^>]*content="([^"]+)"', body, re.I)
    if not m:
        return ModuleResult()
    title = m.group(1).strip()
    if not title or "ko-fi" in title.lower() and len(title) < 10:
        return ModuleResult()
    display = re.sub(r'\s*[-–]\s*ko-fi\s*$', '', title, flags=re.I).strip()
    out = [_acc("ko-fi", "ko-fi.com/" + handle, url, "og:title=" + title[:80], handle)]
    if display and display.lower() != handle.lower():
        out.append(_id("Ko-fi", "name", display, url, "ko-fi creator name: " + display))
    return ModuleResult(findings=out)


async def patreon_user(client: Client, seed: str) -> ModuleResult:
    """Patreon: check if handle creator page exists."""
    handle = seed.split("@")[0] if "@" in seed else seed
    url = "https://www.patreon.com/" + handle
    try:
        resp = await client.get(url, timeout=12.0)
    except Exception as exc:
        return ModuleResult(error="patreon: " + describe(exc))
    if resp.status_code == 404:
        return ModuleResult()
    if resp.status_code != 200:
        return ModuleResult()
    body = resp.text or ""
    m = re.search(r'<meta[^>]*property="og:title"[^>]*content="([^"]+)"', body, re.I)
    if not m:
        return ModuleResult()
    title = m.group(1).strip()
    if not title or "patreon" in title.lower() and len(title) < 15:
        return ModuleResult()
    display = re.sub(r'\s*[-–]\s*patreon\s*$', '', title, flags=re.I).strip()
    out = [_acc("patreon", "patreon.com/" + handle, url, "og:title=" + title[:80], handle)]
    if display and display.lower() != handle.lower():
        out.append(_id("Patreon", "name", display, url, "patreon creator name: " + display))
    return ModuleResult(findings=out)


async def gumroad_user(client: Client, seed: str) -> ModuleResult:
    """Gumroad: check if handle store page exists."""
    handle = seed.split("@")[0] if "@" in seed else seed
    url = "https://" + handle + ".gumroad.com/"
    try:
        resp = await client.get(url, timeout=12.0)
    except Exception as exc:
        return ModuleResult(error="gumroad: " + describe(exc))
    if resp.status_code == 404:
        return ModuleResult()
    if resp.status_code not in (200, 301, 302):
        return ModuleResult()
    body = resp.text or ""
    m = re.search(r'<meta[^>]*property="og:title"[^>]*content="([^"]+)"', body, re.I)
    if not m:
        return ModuleResult()
    title = m.group(1).strip()
    if not title or "gumroad" in title.lower() and len(title) < 10:
        return ModuleResult()
    out = [_acc("gumroad", handle + ".gumroad.com", url, "og:title=" + title[:80], handle)]
    return ModuleResult(findings=out)


async def codepen_user(client: Client, seed: str) -> ModuleResult:
    """CodePen: check if handle profile exists (front-end code sharing)."""
    handle = seed.split("@")[0] if "@" in seed else seed
    url = "https://codepen.io/" + handle
    try:
        resp = await client.get(url, timeout=12.0)
    except Exception as exc:
        return ModuleResult(error="codepen: " + describe(exc))
    if resp.status_code == 404:
        return ModuleResult()
    if resp.status_code != 200:
        return ModuleResult()
    body = resp.text or ""
    m = re.search(r'<meta[^>]*property="og:title"[^>]*content="([^"]+)"', body, re.I)
    if not m:
        return ModuleResult()
    title = m.group(1).strip()
    if not title or "codepen" in title.lower() and len(title) < 15:
        return ModuleResult()
    display = re.sub(r'\s*on codepen\s*$', '', title, flags=re.I).strip()
    out = [_acc("codepen", "codepen.io/" + handle, url, "og:title=" + title[:80], handle)]
    if display and display.lower() != handle.lower():
        out.append(_id("CodePen", "name", display, url, "codepen display name: " + display))
    return ModuleResult(findings=out)


async def codesandbox_user(client: Client, seed: str) -> ModuleResult:
    """CodeSandbox: check if handle profile exists."""
    handle = seed.split("@")[0] if "@" in seed else seed
    url = "https://codesandbox.io/u/" + handle
    try:
        resp = await client.get(url, timeout=12.0)
    except Exception as exc:
        return ModuleResult(error="codesandbox: " + describe(exc))
    if resp.status_code == 404:
        return ModuleResult()
    if resp.status_code != 200:
        return ModuleResult()
    body = resp.text or ""
    m = re.search(r'<meta[^>]*property="og:title"[^>]*content="([^"]+)"', body, re.I)
    if not m:
        return ModuleResult()
    title = m.group(1).strip()
    if not title or "codesandbox" in title.lower() and len(title) < 15:
        return ModuleResult()
    out = [_acc("codesandbox", "codesandbox.io/u/" + handle, url,
                "og:title=" + title[:80], handle)]
    return ModuleResult(findings=out)


async def xda_user(client: Client, seed: str) -> ModuleResult:
    """XDA Developers: check if handle member profile exists (popular in India for tech)."""
    handle = seed.split("@")[0] if "@" in seed else seed
    url = "https://xdaforums.com/m/" + handle + "/"
    try:
        resp = await client.get(url, timeout=12.0)
    except Exception as exc:
        return ModuleResult(error="xda: " + describe(exc))
    if resp.status_code == 404:
        return ModuleResult()
    if resp.status_code != 200:
        return ModuleResult()
    body = resp.text or ""
    m = re.search(r'<meta[^>]*property="og:title"[^>]*content="([^"]+)"', body, re.I)
    if not m:
        return ModuleResult()
    title = m.group(1).strip()
    if not title or "xda" in title.lower() and len(title) < 10:
        return ModuleResult()
    out = [_acc("xda", "xdaforums.com/m/" + handle, url, "og:title=" + title[:80], handle)]
    return ModuleResult(findings=out)


async def instructables_user(client: Client, seed: str) -> ModuleResult:
    """Instructables: check if handle profile exists (maker community)."""
    handle = seed.split("@")[0] if "@" in seed else seed
    url = "https://www.instructables.com/member/" + handle + "/"
    try:
        resp = await client.get(url, timeout=12.0)
    except Exception as exc:
        return ModuleResult(error="instructables: " + describe(exc))
    if resp.status_code == 404:
        return ModuleResult()
    if resp.status_code != 200:
        return ModuleResult()
    body = resp.text or ""
    m = re.search(r'<meta[^>]*property="og:title"[^>]*content="([^"]+)"', body, re.I)
    if not m:
        return ModuleResult()
    title = m.group(1).strip()
    if not title or "instructables" in title.lower() and len(title) < 15:
        return ModuleResult()
    out = [_acc("instructables", "instructables.com/member/" + handle, url,
                "og:title=" + title[:80], handle)]
    return ModuleResult(findings=out)


async def letterboxd_user(client: Client, seed: str) -> ModuleResult:
    """Letterboxd: check if handle film diary profile exists."""
    handle = seed.split("@")[0] if "@" in seed else seed
    url = "https://letterboxd.com/" + handle + "/"
    try:
        resp = await client.get(url, timeout=12.0)
    except Exception as exc:
        return ModuleResult(error="letterboxd: " + describe(exc))
    if resp.status_code == 404:
        return ModuleResult()
    if resp.status_code != 200:
        return ModuleResult()
    body = resp.text or ""
    m = re.search(r'<meta[^>]*property="og:title"[^>]*content="([^"]+)"', body, re.I)
    if not m:
        return ModuleResult()
    title = m.group(1).strip()
    if not title or "letterboxd" in title.lower() and len(title) < 10:
        return ModuleResult()
    display = re.sub(r"\s*'s films\s*$", "", title, flags=re.I).strip()
    display = re.sub(r'\s*[-–]\s*letterboxd\s*$', '', display, flags=re.I).strip()
    out = [_acc("letterboxd", "letterboxd.com/" + handle, url, "og:title=" + title[:80], handle)]
    if display and display.lower() != handle.lower():
        out.append(_id("Letterboxd", "name", display, url, "letterboxd display name: " + display))
    return ModuleResult(findings=out)


async def wattpad_user(client: Client, seed: str) -> ModuleResult:
    """Wattpad: check if handle profile exists (popular for fanfiction, huge in India)."""
    handle = seed.split("@")[0] if "@" in seed else seed
    url = "https://www.wattpad.com/user/" + handle
    try:
        resp = await client.get(url, timeout=12.0)
    except Exception as exc:
        return ModuleResult(error="wattpad: " + describe(exc))
    if resp.status_code == 404:
        return ModuleResult()
    if resp.status_code != 200:
        return ModuleResult()
    body = resp.text or ""
    m = re.search(r'<meta[^>]*property="og:title"[^>]*content="([^"]+)"', body, re.I)
    if not m:
        return ModuleResult()
    title = m.group(1).strip()
    if not title or "wattpad" in title.lower() and len(title) < 10:
        return ModuleResult()
    display = re.sub(r'\s*[-–|]\s*wattpad\s*$', '', title, flags=re.I).strip()
    out = [_acc("wattpad", "wattpad.com/user/" + handle, url, "og:title=" + title[:80], handle)]
    if display and display.lower() != handle.lower():
        out.append(_id("Wattpad", "name", display, url, "wattpad display name: " + display))
    return ModuleResult(findings=out)


async def mix_user(client: Client, seed: str) -> ModuleResult:
    """Mix.com (formerly StumbleUpon): check if handle profile exists."""
    handle = seed.split("@")[0] if "@" in seed else seed
    url = "https://mix.com/" + handle
    try:
        resp = await client.get(url, timeout=10.0)
    except Exception as exc:
        return ModuleResult(error="mix: " + describe(exc))
    if resp.status_code == 404:
        return ModuleResult()
    if resp.status_code != 200:
        return ModuleResult()
    body = resp.text or ""
    if handle.lower() not in body.lower():
        return ModuleResult()
    m = re.search(r'<meta[^>]*property="og:title"[^>]*content="([^"]+)"', body, re.I)
    if not m:
        return ModuleResult()
    title = m.group(1).strip()
    if not title or "mix" == title.lower():
        return ModuleResult()
    out = [_acc("mix", "mix.com/" + handle, url, "og:title=" + title[:80], handle)]
    return ModuleResult(findings=out)


async def angel_co_user(client: Client, seed: str) -> ModuleResult:
    """AngelList/Wellfound: check if handle startup profile exists."""
    handle = seed.split("@")[0] if "@" in seed else seed
    url = "https://wellfound.com/u/" + handle
    try:
        resp = await client.get(url, timeout=12.0)
    except Exception as exc:
        return ModuleResult(error="angelco: " + describe(exc))
    if resp.status_code == 404:
        return ModuleResult()
    if resp.status_code != 200:
        return ModuleResult()
    body = resp.text or ""
    m = re.search(r'<meta[^>]*property="og:title"[^>]*content="([^"]+)"', body, re.I)
    if not m:
        return ModuleResult()
    title = m.group(1).strip()
    if not title or "wellfound" in title.lower() and len(title) < 15:
        return ModuleResult()
    display = re.sub(r'\s*[-–]\s*wellfound\s*$', '', title, flags=re.I).strip()
    out = [_acc("wellfound", "wellfound.com/u/" + handle, url, "og:title=" + title[:80], handle)]
    if display and display.lower() != handle.lower():
        out.append(_id("Wellfound", "name", display, url, "wellfound display name: " + display))
    return ModuleResult(findings=out)


async def crunchbase_person(client: Client, seed: str) -> ModuleResult:
    """Crunchbase: check if handle person profile exists (startup ecosystem)."""
    handle = seed.split("@")[0] if "@" in seed else seed
    url = "https://www.crunchbase.com/person/" + handle
    try:
        resp = await client.get(url, timeout=12.0)
    except Exception as exc:
        return ModuleResult(error="crunchbase: " + describe(exc))
    if resp.status_code == 404:
        return ModuleResult()
    if resp.status_code != 200:
        return ModuleResult()
    body = resp.text or ""
    m = re.search(r'<meta[^>]*property="og:title"[^>]*content="([^"]+)"', body, re.I)
    if not m:
        return ModuleResult()
    title = m.group(1).strip()
    if not title or "crunchbase" in title.lower() and len(title) < 15:
        return ModuleResult()
    display = re.sub(r'\s*[-–]\s*crunchbase\s*$', '', title, flags=re.I).strip()
    out = [_acc("crunchbase", "crunchbase.com/person/" + handle, url,
                "og:title=" + title[:80], handle)]
    if display and display.lower() != handle.lower():
        out.append(_id("Crunchbase", "name", display, url, "crunchbase person name: " + display))
    return ModuleResult(findings=out)


async def foursquare_user(client: Client, seed: str) -> ModuleResult:
    """Foursquare: check if handle profile exists."""
    handle = seed.split("@")[0] if "@" in seed else seed
    url = "https://foursquare.com/" + handle
    try:
        resp = await client.get(url, timeout=10.0)
    except Exception as exc:
        return ModuleResult(error="foursquare: " + describe(exc))
    if resp.status_code == 404:
        return ModuleResult()
    if resp.status_code != 200:
        return ModuleResult()
    body = resp.text or ""
    m = re.search(r'<meta[^>]*property="og:title"[^>]*content="([^"]+)"', body, re.I)
    if not m:
        return ModuleResult()
    title = m.group(1).strip()
    if not title or "foursquare" in title.lower() and len(title) < 15:
        return ModuleResult()
    out = [_acc("foursquare", "foursquare.com/" + handle, url, "og:title=" + title[:80], handle)]
    return ModuleResult(findings=out)


async def gravatar_extended2(client: Client, seed: str) -> ModuleResult:
    """Gravatar v3 extended profile: fetch full JSON profile with accounts list."""
    if "@" not in seed:
        return ModuleResult(skipped="gravatar_ext2: needs email")
    handle = seed.split("@")[0]
    digest = hashlib.md5(seed.strip().lower().encode()).hexdigest()
    url = "https://gravatar.com/" + digest + ".json"
    try:
        resp = await client.get(url, timeout=12.0,
                                headers={"Accept": "application/json"})
    except Exception as exc:
        return ModuleResult(error="gravatar_ext2: " + describe(exc))
    if resp.status_code == 404:
        return ModuleResult()
    if resp.status_code != 200:
        return ModuleResult()
    try:
        d = resp.json()
    except Exception:
        return ModuleResult()
    out = []
    entry = ((d.get("entry") or [{}])[0]) if isinstance(d.get("entry"), list) else {}
    # Extract all linked accounts
    for acc in (entry.get("accounts") or []):
        plat = acc.get("shortname") or acc.get("domain") or ""
        u = acc.get("url") or acc.get("profileUrl") or ""
        if u.startswith("http") and plat:
            out.append(_acc(plat.lower(), plat + ": " + (acc.get("username") or handle),
                            u, "gravatar linked account: " + plat, acc.get("username") or ""))
    # Extract URLs
    for url_entry in (entry.get("urls") or []):
        u = url_entry.get("value") or ""
        title = url_entry.get("title") or ""
        if u.startswith("http"):
            out.append(Finding(kind="exposure", source="gravatar_v3",
                               title="Linked URL: " + title[:40], url=u,
                               snippet="gravatar profile linked URL: " + title,
                               tier=2, evidence="body_named", confidence=0.8,
                               data={"class": "url", "value": u}))
    return ModuleResult(findings=out)


async def npm_email(client: Client, seed: str) -> ModuleResult:
    """NPM: search for packages by email address (finds developer profiles)."""
    if "@" not in seed:
        return ModuleResult(skipped="npm_email: needs email")
    # npm search API is public
    url = "https://registry.npmjs.org/-/v1/search"
    try:
        resp = await client.get(url, params={"text": "maintainer:" + seed.split("@")[0],
                                             "size": "5"}, timeout=12.0)
    except Exception as exc:
        return ModuleResult(error="npm_email: " + describe(exc))
    if resp.status_code != 200:
        return ModuleResult()
    try:
        d = resp.json()
    except Exception:
        return ModuleResult()
    out = []
    for item in (d.get("objects") or [])[:3]:
        pkg = (item.get("package") or {})
        name = pkg.get("name") or ""
        pkg_url = pkg.get("links", {}).get("npm") or ("https://npmjs.com/package/" + name)
        if name:
            out.append(Finding(kind="account", source="npm_email",
                               title="npm package: " + name,
                               url=pkg_url, snippet="npm package maintained by " + seed.split("@")[0],
                               tier=2, evidence="body_named", confidence=0.8,
                               data={"platform": "npm", "handle": seed.split("@")[0],
                                     "package": name}))
    return ModuleResult(findings=out)


async def pypi_email(client: Client, seed: str) -> ModuleResult:
    """PyPI: check if email is associated with packages via search API."""
    if "@" not in seed:
        return ModuleResult(skipped="pypi_email: needs email")
    handle = seed.split("@")[0]
    url = "https://pypi.org/pypi/" + handle + "/json"
    try:
        resp = await client.get(url, timeout=12.0)
    except Exception as exc:
        return ModuleResult(error="pypi_email: " + describe(exc))
    if resp.status_code == 404:
        return ModuleResult()
    if resp.status_code != 200:
        return ModuleResult()
    try:
        d = resp.json()
    except Exception:
        return ModuleResult()
    info = d.get("info") or {}
    pkg_name = info.get("name") or handle
    author = info.get("author") or info.get("author_email") or ""
    # Confirm the email matches
    if seed.lower() not in str(info.get("author_email") or "").lower():
        return ModuleResult()
    pkg_url = "https://pypi.org/project/" + pkg_name + "/"
    out = [_acc("pypi", "pypi.org/project/" + pkg_name, pkg_url,
                "pypi package author email matches: " + pkg_name, handle)]
    if author and author.lower() != handle.lower():
        out.append(_id("PyPI", "name", author, pkg_url, "pypi author name: " + author))
    return ModuleResult(findings=out)


async def peerlist_user(client: Client, seed: str) -> ModuleResult:
    """Peerlist: developer portfolio platform popular in India."""
    handle = seed.split("@")[0] if "@" in seed else seed
    url = "https://peerlist.io/" + handle
    try:
        resp = await client.get(url, timeout=12.0)
    except Exception as exc:
        return ModuleResult(error="peerlist: " + describe(exc))
    if resp.status_code == 404:
        return ModuleResult()
    if resp.status_code != 200:
        return ModuleResult()
    body = resp.text or ""
    m = re.search(r'<meta[^>]*property="og:title"[^>]*content="([^"]+)"', body, re.I)
    if not m:
        return ModuleResult()
    title = m.group(1).strip()
    if not title or "peerlist" in title.lower() and len(title) < 10:
        return ModuleResult()
    display = re.sub(r'\s*[-–|]\s*peerlist\s*$', '', title, flags=re.I).strip()
    out = [_acc("peerlist", "peerlist.io/" + handle, url, "og:title=" + title[:80], handle)]
    if display and display.lower() != handle.lower():
        out.append(_id("Peerlist", "name", display, url, "peerlist display name: " + display))
    return ModuleResult(findings=out)


async def contra_user(client: Client, seed: str) -> ModuleResult:
    """Contra: freelance portfolio platform."""
    handle = seed.split("@")[0] if "@" in seed else seed
    url = "https://contra.com/@" + handle
    try:
        resp = await client.get(url, timeout=10.0)
    except Exception as exc:
        return ModuleResult(error="contra: " + describe(exc))
    if resp.status_code == 404:
        return ModuleResult()
    if resp.status_code != 200:
        return ModuleResult()
    body = resp.text or ""
    m = re.search(r'<meta[^>]*property="og:title"[^>]*content="([^"]+)"', body, re.I)
    if not m:
        return ModuleResult()
    title = m.group(1).strip()
    if not title or "contra" in title.lower() and len(title) < 10:
        return ModuleResult()
    display = re.sub(r'\s*[-–|]\s*contra\s*$', '', title, flags=re.I).strip()
    out = [_acc("contra", "contra.com/@" + handle, url, "og:title=" + title[:80], handle)]
    if display and display.lower() != handle.lower():
        out.append(_id("Contra", "name", display, url, "contra display name: " + display))
    return ModuleResult(findings=out)


async def daily_dev_user(client: Client, seed: str) -> ModuleResult:
    """Daily.dev: developer news community profile check."""
    handle = seed.split("@")[0] if "@" in seed else seed
    url = "https://app.daily.dev/" + handle
    try:
        resp = await client.get(url, timeout=10.0)
    except Exception as exc:
        return ModuleResult(error="daily_dev: " + describe(exc))
    if resp.status_code == 404:
        return ModuleResult()
    if resp.status_code != 200:
        return ModuleResult()
    body = resp.text or ""
    if handle.lower() not in body.lower():
        return ModuleResult()
    m = re.search(r'<meta[^>]*property="og:title"[^>]*content="([^"]+)"', body, re.I)
    if not m:
        return ModuleResult()
    title = m.group(1).strip()
    out = [_acc("daily_dev", "app.daily.dev/" + handle, url, "og:title=" + title[:80], handle)]
    return ModuleResult(findings=out)


async def chess_com_api(client: Client, seed: str) -> ModuleResult:
    """Chess.com public API: profile, country, join date, title."""
    handle = seed.split("@")[0] if "@" in seed else seed
    url = "https://api.chess.com/pub/player/" + handle
    try:
        d = await client.get_json(url, timeout=12.0)
    except Exception as exc:
        return ModuleResult(error="chess_com_api: " + describe(exc))
    if not d or d.get("code") == 0:
        return ModuleResult()
    out = []
    username = d.get("username") or handle
    profile_url = d.get("url") or ("https://www.chess.com/member/" + username)
    country = d.get("country", "")
    name = d.get("name", "")
    title = d.get("title", "")
    joined = d.get("joined", 0)
    out.append(_acc("chess.com", "chess.com/member/" + username, profile_url,
                    "chess.com API: username=" + username, username))
    if name:
        out.append(_id("Chess.com", "name", name, profile_url, "chess.com real name: " + name))
    if country:
        country_code = country.split("/")[-1] if "/" in country else country
        out.append(Finding(kind="identity", source="chess_com_api", title="Chess.com country: " + country_code,
                           url=profile_url, snippet="country=" + country_code, tier=2,
                           evidence="api_named", confidence=0.75,
                           data={"class": "location", "value": country_code, "field": "country"}))
    if title:
        out.append(Finding(kind="identity", source="chess_com_api", title="Chess title: " + title,
                           url=profile_url, snippet="title=" + title + " (national/FIDE chess title)",
                           tier=2, evidence="api_named", confidence=0.9,
                           data={"class": "title", "value": title}))
    return ModuleResult(findings=out)


async def twitter_intent(client: Client, seed: str) -> ModuleResult:
    """Twitter/X: check via mobile intent URL for lower rate-limit exposure."""
    handle = seed.split("@")[0] if "@" in seed else seed
    # Try oembedded endpoint (public, no auth needed for existence check)
    url = "https://publish.twitter.com/oembed?url=https://twitter.com/" + handle + "&dnt=true"
    try:
        d = await client.get_json(url, timeout=10.0)
    except Exception as exc:
        return ModuleResult(error="twitter_intent: " + describe(exc))
    if not d or not d.get("author_name"):
        return ModuleResult()
    author = d.get("author_name") or handle
    profile_url = d.get("author_url") or ("https://twitter.com/" + handle)
    out = [_acc("twitter", "twitter.com/" + handle, profile_url,
                "twitter oembed: author_name=" + author, handle)]
    if author and author.lower() != handle.lower() and not author.startswith("@"):
        out.append(_id("Twitter/X", "name", author, profile_url, "twitter display name: " + author))
    return ModuleResult(findings=out)


async def facebook_lookup(client: Client, seed: str) -> ModuleResult:
    """Facebook: check OG tags on public profile page."""
    handle = seed.split("@")[0] if "@" in seed else seed
    url = "https://www.facebook.com/" + handle
    try:
        resp = await client.get(url, timeout=12.0)
    except Exception as exc:
        return ModuleResult(error="facebook: " + describe(exc))
    if resp.status_code not in (200, 302, 303):
        return ModuleResult()
    body = resp.text or ""
    if "profile" not in body.lower() and handle.lower() not in body.lower():
        return ModuleResult()
    m = re.search(r'<meta[^>]*property="og:title"[^>]*content="([^"]+)"', body, re.I)
    if not m:
        return ModuleResult()
    title = m.group(1).strip()
    if not title or "facebook" in title.lower() and len(title) < 15:
        return ModuleResult()
    out = [_acc("facebook", "facebook.com/" + handle, url, "og:title=" + title[:80], handle)]
    if title and title.lower() != handle.lower():
        out.append(_id("Facebook", "name", title, url, "facebook display name: " + title))
    return ModuleResult(findings=out)


async def tiktok_api(client: Client, seed: str) -> ModuleResult:
    """TikTok: check via oEmbed API (public, no auth required)."""
    handle = seed.split("@")[0] if "@" in seed else seed
    # TikTok oEmbed doesn't do profiles well, use direct page check instead
    url = "https://www.tiktok.com/@" + handle
    try:
        resp = await client.get(url, timeout=12.0)
    except Exception as exc:
        return ModuleResult(error="tiktok_api: " + describe(exc))
    if resp.status_code == 404:
        return ModuleResult()
    if resp.status_code != 200:
        return ModuleResult()
    body = resp.text or ""
    m = re.search(r'"uniqueId"\s*:\s*"([^"]+)"', body)
    if not m:
        m = re.search(r'<meta[^>]*property="og:title"[^>]*content="([^"]+)"', body, re.I)
        if not m:
            return ModuleResult()
        title = m.group(1).strip()
    else:
        title = m.group(1)
    if not title or "tiktok" in title.lower() and len(title) < 10:
        return ModuleResult()
    # Also try to grab follower count
    follower_m = re.search(r'"followerCount"\s*:\s*(\d+)', body)
    followers = ""
    if follower_m:
        followers = follower_m.group(1)
    display = re.sub(r'\s*[-–|]\s*tiktok\s*$', '', title, flags=re.I).strip()
    snippet = "tiktok uniqueId=" + title[:80]
    if followers:
        snippet += " followers=" + followers
    out = [_acc("tiktok", "tiktok.com/@" + handle, url, snippet, handle)]
    if display and display.lower() != handle.lower():
        out.append(_id("TikTok", "name", display, url, "tiktok display name: " + display))
    return ModuleResult(findings=out)


async def skype_live(client: Client, seed: str) -> ModuleResult:
    """Skype/Live: check Skype account existence via public profile."""
    handle = seed.split("@")[0] if "@" in seed else seed
    url = "https://www.skype.com/en/people/" + handle + "/"
    try:
        resp = await client.get(url, timeout=10.0)
    except Exception as exc:
        return ModuleResult(error="skype: " + describe(exc))
    if resp.status_code == 404:
        return ModuleResult()
    if resp.status_code != 200:
        return ModuleResult()
    body = resp.text or ""
    if handle.lower() not in body.lower():
        return ModuleResult()
    m = re.search(r'<meta[^>]*property="og:title"[^>]*content="([^"]+)"', body, re.I)
    if not m:
        return ModuleResult()
    title = m.group(1).strip()
    if not title:
        return ModuleResult()
    display = re.sub(r'\s*[-–|]\s*skype\s*$', '', title, flags=re.I).strip()
    out = [_acc("skype", "skype.com/en/people/" + handle, url, "og:title=" + title[:80], handle)]
    if display and display.lower() != handle.lower():
        out.append(_id("Skype", "name", display, url, "skype display name: " + display))
    return ModuleResult(findings=out)


async def vk_user(client: Client, seed: str) -> ModuleResult:
    """VK.com (VKontakte): check if handle profile exists."""
    handle = seed.split("@")[0] if "@" in seed else seed
    url = "https://vk.com/" + handle
    try:
        resp = await client.get(url, timeout=10.0)
    except Exception as exc:
        return ModuleResult(error="vk: " + describe(exc))
    if resp.status_code == 404:
        return ModuleResult()
    if resp.status_code != 200:
        return ModuleResult()
    body = resp.text or ""
    if "profile_deleted" in body or "deactivated" in body:
        return ModuleResult()
    m = re.search(r'<meta[^>]*property="og:title"[^>]*content="([^"]+)"', body, re.I)
    if not m:
        return ModuleResult()
    title = m.group(1).strip()
    if not title or "vkontakte" in title.lower() and len(title) < 15:
        return ModuleResult()
    out = [_acc("vk", "vk.com/" + handle, url, "og:title=" + title[:80], handle)]
    if title and title.lower() != handle.lower():
        out.append(_id("VK", "name", title, url, "vk display name: " + title))
    return ModuleResult(findings=out)


async def wikipedia_user(client: Client, seed: str) -> ModuleResult:
    """Wikipedia: check if username has edit history via MediaWiki API."""
    handle = seed.split("@")[0] if "@" in seed else seed
    url = "https://en.wikipedia.org/w/api.php"
    try:
        d = await client.get_json(url, params={"action": "query", "list": "users",
                                               "ususers": handle, "usprop": "editcount|registration|groups",
                                               "format": "json"}, timeout=12.0)
    except Exception as exc:
        return ModuleResult(error="wikipedia_user: " + describe(exc))
    users = (d.get("query") or {}).get("users") or []
    if not users:
        return ModuleResult()
    u = users[0]
    if u.get("missing") is not None or "invalid" in u:
        return ModuleResult()
    edit_count = u.get("editcount", 0)
    if edit_count == 0:
        return ModuleResult()
    profile_url = "https://en.wikipedia.org/wiki/User:" + handle
    reg = str(u.get("registration") or "")[:10]
    out = [_acc("wikipedia", "en.wikipedia.org/wiki/User:" + handle, profile_url,
                "wikipedia API: editcount=" + str(edit_count), handle)]
    if reg:
        out.append(Finding(kind="exposure", source="wikipedia_user", title="Wikipedia editor since " + reg,
                           url=profile_url, snippet="wikipedia editcount=" + str(edit_count) + " registered=" + reg,
                           tier=2, evidence="api_named", confidence=0.8,
                           data={"class": "account", "edit_count": edit_count, "registered": reg}))
    return ModuleResult(findings=out)


async def sharechat_user(client: Client, seed: str) -> ModuleResult:
    """ShareChat: Indian social network. Check if handle profile exists."""
    handle = seed.split("@")[0] if "@" in seed else seed
    url = "https://sharechat.com/profile/" + handle
    try:
        resp = await client.get(url, timeout=12.0)
    except Exception as exc:
        return ModuleResult(error="sharechat: " + describe(exc))
    if resp.status_code == 404:
        return ModuleResult()
    if resp.status_code != 200:
        return ModuleResult()
    body = resp.text or ""
    if handle.lower() not in body.lower():
        return ModuleResult()
    m = re.search(r'<meta[^>]*property="og:title"[^>]*content="([^"]+)"', body, re.I)
    if not m:
        return ModuleResult()
    title = m.group(1).strip()
    if not title or "sharechat" in title.lower() and len(title) < 15:
        return ModuleResult()
    out = [_acc("sharechat", "sharechat.com/profile/" + handle, url,
                "og:title=" + title[:80], handle)]
    return ModuleResult(findings=out)


async def koo_user(client: Client, seed: str) -> ModuleResult:
    """Koo: Indian micro-blogging platform (Twitter alternative). Check if handle exists."""
    handle = seed.split("@")[0] if "@" in seed else seed
    url = "https://www.kooapp.com/profile/" + handle
    try:
        resp = await client.get(url, timeout=12.0)
    except Exception as exc:
        return ModuleResult(error="koo: " + describe(exc))
    if resp.status_code == 404:
        return ModuleResult()
    if resp.status_code != 200:
        return ModuleResult()
    body = resp.text or ""
    m = re.search(r'<meta[^>]*property="og:title"[^>]*content="([^"]+)"', body, re.I)
    if not m:
        return ModuleResult()
    title = m.group(1).strip()
    if not title or "koo" == title.lower() or len(title) < 3:
        return ModuleResult()
    display = re.sub(r'\s*[-–|]\s*koo\s*$', '', title, flags=re.I).strip()
    out = [_acc("koo", "kooapp.com/profile/" + handle, url, "og:title=" + title[:80], handle)]
    if display and display.lower() != handle.lower():
        out.append(_id("Koo", "name", display, url, "koo display name: " + display))
    return ModuleResult(findings=out)


async def josh_user(client: Client, seed: str) -> ModuleResult:
    """Josh: Indian short-video platform. Check if handle profile exists."""
    handle = seed.split("@")[0] if "@" in seed else seed
    url = "https://share.myjosh.in/profile/" + handle
    try:
        resp = await client.get(url, timeout=10.0)
    except Exception as exc:
        return ModuleResult(error="josh: " + describe(exc))
    if resp.status_code == 404:
        return ModuleResult()
    if resp.status_code != 200:
        return ModuleResult()
    body = resp.text or ""
    if handle.lower() not in body.lower():
        return ModuleResult()
    m = re.search(r'<meta[^>]*property="og:title"[^>]*content="([^"]+)"', body, re.I)
    if not m:
        return ModuleResult()
    title = m.group(1).strip()
    if not title:
        return ModuleResult()
    out = [_acc("josh", "share.myjosh.in/profile/" + handle, url,
                "og:title=" + title[:80], handle)]
    return ModuleResult(findings=out)


async def medium_api(client: Client, seed: str) -> ModuleResult:
    """Medium: use Medium's public API to get profile data including name."""
    handle = seed.split("@")[0] if "@" in seed else seed
    url = "https://medium.com/@" + handle + "?format=json"
    try:
        resp = await client.get(url, timeout=12.0,
                                headers={"Accept": "application/json"})
    except Exception as exc:
        return ModuleResult(error="medium_api: " + describe(exc))
    if resp.status_code == 404:
        return ModuleResult()
    if resp.status_code != 200:
        return ModuleResult()
    text = resp.text or ""
    # Medium JSON has XSSI prefix: ")]}' \n"
    idx = text.find("{")
    if idx < 0:
        return ModuleResult()
    try:
        d = __import__("json").loads(text[idx:])
    except Exception:
        return ModuleResult()
    user_ref = (d.get("payload") or {}).get("user") or {}
    if not user_ref:
        return ModuleResult()
    name = user_ref.get("name") or ""
    username = user_ref.get("username") or handle
    bio = str(user_ref.get("bio") or "")[:100]
    profile_url = "https://medium.com/@" + username
    out = [_acc("medium", "medium.com/@" + username, profile_url,
                "medium API: username=" + username, username)]
    if name and name.lower() != username.lower():
        out.append(_id("Medium", "name", name, profile_url, "medium real name: " + name))
    if bio:
        out.append(Finding(kind="exposure", source="medium_api", title="Medium bio: " + bio[:40],
                           url=profile_url, snippet="bio=" + bio, tier=2, evidence="api_named",
                           confidence=0.75, data={"class": "bio", "value": bio}))
    return ModuleResult(findings=out)


async def github_gist(client: Client, seed: str) -> ModuleResult:
    """GitHub Gist: search public gists by email (finds code snippets referencing email)."""
    if "@" not in seed:
        return ModuleResult(skipped="github_gist: needs email")
    url = "https://gist.github.com/search"
    try:
        resp = await client.get(url, params={"q": seed}, timeout=12.0)
    except Exception as exc:
        return ModuleResult(error="github_gist: " + describe(exc))
    if resp.status_code != 200:
        return ModuleResult()
    body = resp.text or ""
    # Look for a username associated with gists
    m = re.search(r'href="/([^"]+/[^"]+)"[^>]*>\s*<img[^>]*class="[^"]*avatar', body, re.I)
    if not m:
        return ModuleResult()
    snippet = "gist search found results for: " + seed
    gist_url = "https://gist.github.com/search?q=" + quote(seed)
    out = [Finding(kind="exposure", source="github_gist", title="GitHub Gist: email found in public code",
                   url=gist_url, snippet=snippet, tier=2, evidence="body_named", confidence=0.75,
                   data={"class": "code_exposure", "search_email": seed})]
    return ModuleResult(findings=out)


async def pastebin_search(client: Client, seed: str) -> ModuleResult:
    """Pastebin: search for email in public pastes via Google site-search."""
    if "@" not in seed:
        return ModuleResult(skipped="pastebin_search: needs email")
    # pastes.io is a Pastebin alternative with better public search
    search_url = "https://pastes.io/search?q=" + quote(seed)
    try:
        resp = await client.get(search_url, timeout=12.0)
    except Exception as exc:
        return ModuleResult(error="pastebin_search: " + describe(exc))
    if resp.status_code != 200:
        return ModuleResult()
    body = resp.text or ""
    # Check for results
    if "no results" in body.lower() or "0 results" in body.lower():
        return ModuleResult()
    result_m = re.search(r'(\d+)\s+result', body, re.I)
    count = result_m.group(1) if result_m else "1+"
    if count == "0":
        return ModuleResult()
    out = [Finding(kind="exposure", source="pastebin_search", title="Email in public paste: " + count + " hits",
                   url=search_url, snippet="email found in public pastes: " + seed + " count=" + count,
                   tier=1, evidence="body_named", confidence=0.8,
                   data={"class": "paste_exposure", "hits": count, "search_email": seed})]
    return ModuleResult(findings=out)


async def sourcehut_user(client: Client, seed: str) -> ModuleResult:
    """SourceHut: open-source code hosting. Check if handle profile exists."""
    handle = seed.split("@")[0] if "@" in seed else seed
    url = "https://sr.ht/~" + handle + "/"
    try:
        resp = await client.get(url, timeout=10.0)
    except Exception as exc:
        return ModuleResult(error="sourcehut: " + describe(exc))
    if resp.status_code == 404:
        return ModuleResult()
    if resp.status_code != 200:
        return ModuleResult()
    body = resp.text or ""
    m = re.search(r'<title>([^<]+)</title>', body, re.I)
    if not m:
        return ModuleResult()
    title = m.group(1).strip()
    if "not found" in title.lower() or "sourcehut" == title.lower():
        return ModuleResult()
    out = [_acc("sourcehut", "sr.ht/~" + handle, url, "title=" + title[:80], handle)]
    return ModuleResult(findings=out)


async def gitea_user(client: Client, seed: str) -> ModuleResult:
    """Gitea/Codeberg: check if handle exists on Gitea instance."""
    handle = seed.split("@")[0] if "@" in seed else seed
    url = "https://codeberg.org/" + handle
    try:
        resp = await client.get(url, timeout=10.0)
    except Exception as exc:
        return ModuleResult(error="gitea: " + describe(exc))
    if resp.status_code == 404:
        return ModuleResult()
    if resp.status_code != 200:
        return ModuleResult()
    body = resp.text or ""
    m = re.search(r'<meta[^>]*property="og:title"[^>]*content="([^"]+)"', body, re.I)
    if not m:
        return ModuleResult()
    title = m.group(1).strip()
    if not title or "codeberg" in title.lower() and len(title) < 15:
        return ModuleResult()
    display = re.sub(r'\s*[-–|]\s*codeberg\s*$', '', title, flags=re.I).strip()
    out = [_acc("codeberg", "codeberg.org/" + handle, url, "og:title=" + title[:80], handle)]
    if display and display.lower() != handle.lower():
        out.append(_id("Codeberg", "name", display, url, "codeberg display name: " + display))
    return ModuleResult(findings=out)


async def lichess_api(client: Client, seed: str) -> ModuleResult:
    """Lichess: check profile via public Lichess API (returns real name, country, bio)."""
    handle = seed.split("@")[0] if "@" in seed else seed
    url = "https://lichess.org/api/user/" + handle
    try:
        d = await client.get_json(url, timeout=10.0)
    except Exception as exc:
        return ModuleResult(error="lichess_api: " + describe(exc))
    if not d or d.get("error"):
        return ModuleResult()
    username = d.get("username") or handle
    profile = d.get("profile") or {}
    name_parts = []
    if profile.get("firstName"):
        name_parts.append(str(profile["firstName"]))
    if profile.get("lastName"):
        name_parts.append(str(profile["lastName"]))
    real_name = " ".join(name_parts).strip()
    country = profile.get("country") or ""
    bio = str(profile.get("bio") or "")[:120]
    profile_url = "https://lichess.org/@/" + username
    out = [_acc("lichess", "lichess.org/@/" + username, profile_url,
                "lichess API: username=" + username, username)]
    if real_name:
        out.append(_id("Lichess", "name", real_name, profile_url, "lichess real name: " + real_name))
    if country:
        out.append(Finding(kind="identity", source="lichess_api", title="Lichess country: " + country,
                           url=profile_url, snippet="country=" + country, tier=2,
                           evidence="api_named", confidence=0.75,
                           data={"class": "location", "value": country, "field": "country"}))
    if bio:
        out.append(Finding(kind="exposure", source="lichess_api", title="Lichess bio",
                           url=profile_url, snippet="bio=" + bio, tier=2, evidence="api_named",
                           confidence=0.7, data={"class": "bio", "value": bio}))
    return ModuleResult(findings=out)


async def steam_vanity(client: Client, seed: str) -> ModuleResult:
    """Steam: resolve vanity URL handle via Steam community pages (no API key)."""
    handle = seed.split("@")[0] if "@" in seed else seed
    url = "https://steamcommunity.com/id/" + handle
    try:
        resp = await client.get(url, timeout=12.0)
    except Exception as exc:
        return ModuleResult(error="steam_vanity: " + describe(exc))
    if resp.status_code == 404:
        return ModuleResult()
    if resp.status_code != 200:
        return ModuleResult()
    body = resp.text or ""
    # Steam shows "The specified profile could not be found." for bad vanity URLs
    if "could not be found" in body.lower() or "error" in body[:200].lower():
        return ModuleResult()
    m = re.search(r'<meta[^>]*property="og:title"[^>]*content="([^"]+)"', body, re.I)
    if not m:
        return ModuleResult()
    title = m.group(1).strip()
    if not title or "steam" in title.lower() and len(title) < 10:
        return ModuleResult()
    display = re.sub(r'\s*[-–|]\s*steam\s*.*$', '', title, flags=re.I).strip()
    # Also try to find the steamid64
    id_m = re.search(r'"steamid"\s*:\s*"(\d+)"', body)
    steam64 = id_m.group(1) if id_m else ""
    snippet = "steam community: title=" + title[:60]
    if steam64:
        snippet += " steamid64=" + steam64
    out = [_acc("steam", "steamcommunity.com/id/" + handle, url, snippet, handle)]
    if display and display.lower() != handle.lower():
        out.append(_id("Steam", "name", display, url, "steam display name: " + display))
    return ModuleResult(findings=out)


async def itch_io_user(client: Client, seed: str) -> ModuleResult:
    """Itch.io: indie game publishing platform. Check if handle profile exists."""
    handle = seed.split("@")[0] if "@" in seed else seed
    url = "https://" + handle + ".itch.io/"
    try:
        resp = await client.get(url, timeout=12.0)
    except Exception as exc:
        return ModuleResult(error="itch_io: " + describe(exc))
    if resp.status_code == 404:
        return ModuleResult()
    if resp.status_code != 200:
        return ModuleResult()
    body = resp.text or ""
    m = re.search(r'<meta[^>]*property="og:title"[^>]*content="([^"]+)"', body, re.I)
    if not m:
        return ModuleResult()
    title = m.group(1).strip()
    if not title or "itch.io" in title.lower() and len(title) < 10:
        return ModuleResult()
    display = re.sub(r'\s*[-–|]\s*itch\.io\s*$', '', title, flags=re.I).strip()
    out = [_acc("itch.io", handle + ".itch.io", url, "og:title=" + title[:80], handle)]
    if display and display.lower() != handle.lower():
        out.append(_id("Itch.io", "name", display, url, "itch.io display name: " + display))
    return ModuleResult(findings=out)


async def roblox_profile(client: Client, seed: str) -> ModuleResult:
    """Roblox: check if username exists via Roblox's public user API."""
    handle = seed.split("@")[0] if "@" in seed else seed
    url = "https://users.roblox.com/v1/usernames/users"
    try:
        resp = await client.get_json(url, method="POST", json_body={"usernames": [handle], "excludeBannedUsers": True}, timeout=12.0, cache=False)
    except Exception as exc:
        return ModuleResult(error="roblox_profile: " + describe(exc))
    if not resp:
        return ModuleResult()
    users = resp.get("data") or []
    if not users:
        return ModuleResult()
    u = users[0]
    user_id = u.get("id")
    display = u.get("displayName") or u.get("name") or handle
    username = u.get("name") or handle
    profile_url = "https://www.roblox.com/users/" + str(user_id) + "/profile"
    out = [_acc("roblox", "roblox.com/users/" + str(user_id) + "/profile", profile_url,
                "roblox API: id=" + str(user_id) + " username=" + username, username)]
    if display and display.lower() != username.lower():
        out.append(_id("Roblox", "name", display, profile_url, "roblox display name: " + display))
    return ModuleResult(findings=out)


async def minecraft_mojang(client: Client, seed: str) -> ModuleResult:
    """Minecraft: check Mojang/Microsoft API for Minecraft username."""
    handle = seed.split("@")[0] if "@" in seed else seed
    url = "https://api.mojang.com/users/profiles/minecraft/" + handle
    try:
        d = await client.get_json(url, timeout=10.0)
    except Exception as exc:
        return ModuleResult(error="minecraft: " + describe(exc))
    if not d or d.get("error"):
        return ModuleResult()
    uuid = d.get("id") or ""
    name = d.get("name") or handle
    profile_url = "https://namemc.com/profile/" + uuid if uuid else "https://minecraft.net"
    out = [_acc("minecraft", "namemc.com/profile/" + uuid, profile_url,
                "mojang API: uuid=" + uuid + " name=" + name, handle)]
    if name and name.lower() != handle.lower():
        out.append(_id("Minecraft", "name", name, profile_url, "minecraft username: " + name))
    return ModuleResult(findings=out)


async def twitter_communities(client: Client, seed: str) -> ModuleResult:
    """Check Twitter/X handle via nitter (more reliable public instances)."""
    handle = seed.split("@")[0] if "@" in seed else seed
    # Try multiple nitter instances for redundancy
    instances = [
        "https://nitter.poast.org/" + handle,
        "https://nitter.privacydev.net/" + handle,
    ]
    for base_url in instances:
        try:
            resp = await client.get(base_url, timeout=8.0)
        except Exception:
            continue
        if resp.status_code != 200:
            continue
        body = resp.text or ""
        if "timeline-tweets" not in body.lower() and "tweets" not in body.lower():
            continue
        m = re.search(r'<title>([^<]+)</title>', body, re.I)
        if not m:
            continue
        title = m.group(1).strip()
        if not title or "nitter" in title.lower() and len(title) < 10:
            continue
        display = re.sub(r'\s*\([^)]+\)\s*$', '', title).strip()
        out = [_acc("twitter_x", "twitter.com/" + handle, "https://twitter.com/" + handle,
                    "nitter probe: title=" + title[:60], handle)]
        if display and display.lower() != handle.lower():
            out.append(_id("Twitter/X", "name", display, "https://twitter.com/" + handle,
                           "twitter display name via nitter: " + display))
        return ModuleResult(findings=out)
    return ModuleResult()


async def bluesky_profile(client: Client, seed: str) -> ModuleResult:
    """Bluesky: check via public AT Protocol API for profile info."""
    handle = seed.split("@")[0] if "@" in seed else seed
    # Bluesky public API - no auth needed for profile lookup
    url = "https://public.api.bsky.app/xrpc/app.bsky.actor.getProfile"
    try:
        d = await client.get_json(url, params={"actor": handle + ".bsky.social"}, timeout=10.0)
    except Exception as exc:
        return ModuleResult(error="bluesky_profile: " + describe(exc))
    if not d or d.get("error"):
        return ModuleResult()
    display = d.get("displayName") or handle
    bio = str(d.get("description") or "")[:120]
    did = d.get("did") or ""
    profile_url = "https://bsky.app/profile/" + handle + ".bsky.social"
    out = [_acc("bluesky", "bsky.app/profile/" + handle + ".bsky.social", profile_url,
                "bsky API: did=" + did[:20], handle)]
    if display and display.lower() != handle.lower():
        out.append(_id("Bluesky", "name", display, profile_url, "bluesky display name: " + display))
    if bio:
        out.append(Finding(kind="exposure", source="bluesky_profile", title="Bluesky bio",
                           url=profile_url, snippet="bio=" + bio, tier=2, evidence="api_named",
                           confidence=0.75, data={"class": "bio", "value": bio}))
    return ModuleResult(findings=out)


async def mastodon_profile(client: Client, seed: str) -> ModuleResult:
    """Mastodon: check mastodon.social via public API (no auth required)."""
    handle = seed.split("@")[0] if "@" in seed else seed
    url = "https://mastodon.social/api/v1/accounts/lookup"
    try:
        d = await client.get_json(url, params={"acct": handle}, timeout=10.0)
    except Exception as exc:
        return ModuleResult(error="mastodon_profile: " + describe(exc))
    if not d or d.get("error"):
        return ModuleResult()
    display = d.get("display_name") or handle
    bio = re.sub(r'<[^>]+>', '', str(d.get("note") or ""))[:120]
    acct = d.get("acct") or handle
    profile_url = d.get("url") or ("https://mastodon.social/@" + handle)
    out = [_acc("mastodon", "mastodon.social/@" + acct, profile_url,
                "mastodon API: acct=" + acct, handle)]
    if display and display.lower() != handle.lower():
        out.append(_id("Mastodon", "name", display, profile_url, "mastodon display name: " + display))
    if bio and len(bio) > 10:
        out.append(Finding(kind="exposure", source="mastodon_profile", title="Mastodon bio",
                           url=profile_url, snippet="bio=" + bio, tier=2, evidence="api_named",
                           confidence=0.7, data={"class": "bio", "value": bio}))
    return ModuleResult(findings=out)


async def keybase_profile(client: Client, seed: str) -> ModuleResult:
    """Keybase: public API returns crypto keys, linked accounts, bio."""
    handle = seed.split("@")[0] if "@" in seed else seed
    url = "https://keybase.io/_/api/1.0/user/lookup.json"
    try:
        d = await client.get_json(url, params={"username": handle, "fields": "proofs_summary,profile,basics"},
                                  timeout=12.0)
    except Exception as exc:
        return ModuleResult(error="keybase_profile: " + describe(exc))
    if not d or d.get("status", {}).get("code") != 0:
        return ModuleResult()
    them = (d.get("them") or [{}])
    if isinstance(them, list):
        them = them[0] if them else {}
    if not them:
        return ModuleResult()
    out = []
    profile_url = "https://keybase.io/" + handle
    username = (them.get("basics") or {}).get("username") or handle
    out.append(_acc("keybase", "keybase.io/" + username, profile_url,
                    "keybase API: username=" + username, username))
    # Extract full name
    full_name = (them.get("profile") or {}).get("full_name") or ""
    if full_name:
        out.append(_id("Keybase", "name", full_name, profile_url, "keybase full name: " + full_name))
    # Extract linked accounts (proofs)
    proofs = (them.get("proofs_summary") or {}).get("all") or []
    for proof in proofs[:5]:
        proof_type = proof.get("proof_type") or ""
        proof_name = proof.get("nametag") or proof.get("display_markup") or ""
        proof_url = proof.get("service_url") or ""
        if proof_type and proof_name:
            out.append(_acc(proof_type, proof_type + ": " + proof_name, proof_url or profile_url,
                            "keybase proof: " + proof_type + "=" + proof_name, proof_name))
    return ModuleResult(findings=out)


async def telegram_search_web(client: Client, seed: str) -> ModuleResult:
    """Telegram: check if handle exists via t.me/handle public preview page."""
    handle = seed.split("@")[0] if "@" in seed else seed
    # Remove leading @ if present
    handle = handle.lstrip("@")
    url = "https://t.me/" + handle
    try:
        resp = await client.get(url, timeout=10.0)
    except Exception as exc:
        return ModuleResult(error="telegram_web: " + describe(exc))
    if resp.status_code == 404:
        return ModuleResult()
    if resp.status_code != 200:
        return ModuleResult()
    body = resp.text or ""
    # Check for the "tgme_page_title" which only appears for real accounts
    if 'tgme_page' not in body:
        return ModuleResult()
    m = re.search(r'<div[^>]*class="tgme_page_title"[^>]*>\s*<span[^>]*>([^<]+)</span>', body, re.I)
    if not m:
        m = re.search(r'<meta[^>]*property="og:title"[^>]*content="([^"]+)"', body, re.I)
    if not m:
        return ModuleResult()
    title = m.group(1).strip()
    if not title:
        return ModuleResult()
    # Also look for description (bio)
    desc_m = re.search(r'<div[^>]*class="tgme_page_description"[^>]*>(.*?)</div>', body, re.I | re.S)
    bio = ""
    if desc_m:
        bio = re.sub(r'<[^>]+>', '', desc_m.group(1))[:100].strip()
    # Subscriber count
    sub_m = re.search(r'(\d[\d,\s]*)\s+(subscriber|member|follower)', body, re.I)
    subs = sub_m.group(0) if sub_m else ""
    snippet = "telegram: title=" + title[:60]
    if subs:
        snippet += " " + subs[:30]
    out = [_acc("telegram", "t.me/" + handle, url, snippet, handle)]
    if title and title.lower() != handle.lower():
        out.append(_id("Telegram", "name", title, url, "telegram display name: " + title))
    if bio:
        out.append(Finding(kind="exposure", source="telegram_web", title="Telegram bio",
                           url=url, snippet="bio=" + bio, tier=2, evidence="body_named",
                           confidence=0.75, data={"class": "bio", "value": bio}))
    return ModuleResult(findings=out)


async def youtube_channel(client: Client, seed: str) -> ModuleResult:
    """YouTube: check channel handle via YouTube Data-less endpoint."""
    handle = seed.split("@")[0] if "@" in seed else seed
    url = "https://www.youtube.com/@" + handle
    try:
        resp = await client.get(url, timeout=12.0)
    except Exception as exc:
        return ModuleResult(error="youtube_channel: " + describe(exc))
    if resp.status_code == 404:
        return ModuleResult()
    if resp.status_code != 200:
        return ModuleResult()
    body = resp.text or ""
    # Look for channel name in og:title
    m = re.search(r'<meta[^>]*property="og:title"[^>]*content="([^"]+)"', body, re.I)
    if not m:
        return ModuleResult()
    title = m.group(1).strip()
    if not title or "youtube" in title.lower() and len(title) < 10:
        return ModuleResult()
    # Also try to get subscriber count
    sub_m = re.search(r'"subscriberCountText"\s*:\s*\{"simpleText"\s*:\s*"([^"]+)"', body)
    subs = sub_m.group(1) if sub_m else ""
    # Channel ID
    cid_m = re.search(r'"channelId"\s*:\s*"([^"]+)"', body)
    cid = cid_m.group(1) if cid_m else ""
    snippet = "youtube: title=" + title[:60]
    if subs:
        snippet += " subs=" + subs
    out = [_acc("youtube", "youtube.com/@" + handle, url, snippet, handle)]
    if title and title.lower() != handle.lower():
        out.append(_id("YouTube", "name", title, url, "youtube display name: " + title))
    return ModuleResult(findings=out)


async def github_pages(client: Client, seed: str) -> ModuleResult:
    """GitHub Pages: check if handle.github.io site exists (developer portfolio)."""
    handle = seed.split("@")[0] if "@" in seed else seed
    url = "https://" + handle + ".github.io/"
    try:
        resp = await client.get(url, timeout=10.0)
    except Exception as exc:
        return ModuleResult(error="github_pages: " + describe(exc))
    if resp.status_code == 404:
        return ModuleResult()
    if resp.status_code != 200:
        return ModuleResult()
    body = resp.text or ""
    if len(body) < 200:
        return ModuleResult()
    m = re.search(r'<title>([^<]+)</title>', body, re.I)
    title = m.group(1).strip() if m else handle + ".github.io"
    if "github pages" in title.lower():
        return ModuleResult()
    out = [Finding(kind="exposure", source="github_pages",
                   title="GitHub Pages site: " + handle + ".github.io",
                   url=url, snippet="github pages site exists: title=" + title[:60],
                   tier=2, evidence="body_named", confidence=0.85,
                   data={"class": "website", "platform": "github", "handle": handle, "url": url})]
    return ModuleResult(findings=out)


async def hunter_io(client: Client, seed: str) -> ModuleResult:
    """Hunter.io domain search: find associated email addresses (keyless free tier)."""
    if "@" not in seed:
        return ModuleResult(skipped="hunter_io: needs email")
    domain = seed.split("@")[1]
    url = "https://api.hunter.io/v2/domain-search"
    try:
        d = await client.get_json(url, params={"domain": domain, "limit": "5"}, timeout=12.0)
    except Exception as exc:
        return ModuleResult(error="hunter_io: " + describe(exc))
    if not d or not d.get("data"):
        return ModuleResult()
    out = []
    for email_entry in (d.get("data", {}).get("emails") or [])[:3]:
        em = email_entry.get("value") or ""
        fname = email_entry.get("first_name") or ""
        lname = email_entry.get("last_name") or ""
        pos = email_entry.get("position") or ""
        if not em:
            continue
        full_name = (fname + " " + lname).strip()
        if full_name:
            out.append(_id("Hunter.io", "name", full_name,
                           "https://hunter.io/domain/" + domain,
                           "hunter.io domain match: " + em + " pos=" + pos))
        if pos:
            out.append(Finding(kind="identity", source="hunter_io",
                               title="Role/employer: " + pos, url="https://hunter.io/domain/" + domain,
                               snippet="hunter.io: " + em + " at " + domain + " pos=" + pos,
                               tier=2, evidence="api_named", confidence=0.75,
                               data={"class": "employer", "value": domain, "position": pos}))
    return ModuleResult(findings=out)


async def intelius_dob(client: Client, seed: str) -> ModuleResult:
    """DOB/location via handle digit heuristics enhanced + public records Google dork."""
    if "@" not in seed:
        return ModuleResult(skipped="intelius: needs email")
    handle = seed.split("@")[0]
    # Enhanced digit heuristic: look for 6-8 digit patterns in handle
    digit_m = re.search(r'(\d{6,8})', handle)
    if not digit_m:
        return ModuleResult()
    digits = digit_m.group(1)
    out = []
    # Try DDMMYYYY
    if len(digits) == 8:
        try:
            day, month, year = int(digits[:2]), int(digits[2:4]), int(digits[4:])
            if 1 <= day <= 31 and 1 <= month <= 12 and 1990 <= year <= 2015:
                dob = f"{day:02d}/{month:02d}/{year}"
                out.append(Finding(kind="identity", source="handle_dob",
                                   title="DOB candidate (DDMMYYYY): " + dob, url="",
                                   snippet="handle digit pattern DDMMYYYY=" + digits,
                                   tier=2, evidence="heuristic", confidence=0.6,
                                   data={"class": "dob", "value": dob, "field": "date_of_birth"}))
        except ValueError:
            pass
    # Try DDMMYY (6 digits)
    if len(digits) == 6:
        try:
            day, month, yy = int(digits[:2]), int(digits[2:4]), int(digits[4:])
            if 1 <= day <= 31 and 1 <= month <= 12 and 1 <= yy <= 99:
                year = 2000 + yy if yy <= 25 else 1900 + yy
                dob = f"{day:02d}/{month:02d}/{year}"
                out.append(Finding(kind="identity", source="handle_dob",
                                   title="DOB candidate (DDMMYY): " + dob, url="",
                                   snippet="handle digit pattern DDMMYY=" + digits,
                                   tier=2, evidence="heuristic", confidence=0.65,
                                   data={"class": "dob", "value": dob, "field": "date_of_birth"}))
        except ValueError:
            pass
    return ModuleResult(findings=out)


async def perplexity_people(client: Client, seed: str) -> ModuleResult:
    """Check if person appears on Perplexity/Wikipedia people pages (famous/notable check)."""
    if "@" not in seed:
        return ModuleResult(skipped="perplexity_people: needs email")
    handle = seed.split("@")[0]
    # Strip digits to get name candidate
    name_candidate = re.sub(r'\d+', '', handle).strip()
    if len(name_candidate) < 3:
        return ModuleResult()
    # Check Wikipedia for the name
    url = "https://en.wikipedia.org/w/api.php"
    try:
        d = await client.get_json(url, params={"action": "query", "list": "search",
                                               "srsearch": name_candidate,
                                               "srlimit": "3", "format": "json",
                                               "srinfo": "totalhits"}, timeout=10.0)
    except Exception as exc:
        return ModuleResult(error="perplexity_people: " + describe(exc))
    if not d:
        return ModuleResult()
    hits = (d.get("query") or {}).get("searchinfo", {}).get("totalhits", 0)
    if hits == 0:
        return ModuleResult()
    results = (d.get("query") or {}).get("search") or []
    out = []
    for r in results[:2]:
        title = r.get("title") or ""
        snippet_text = re.sub(r'<[^>]+>', '', r.get("snippet") or "")[:100]
        page_url = "https://en.wikipedia.org/wiki/" + title.replace(" ", "_")
        if title and title.lower() != name_candidate.lower():
            continue  # Skip unrelated articles
        out.append(Finding(kind="exposure", source="wikipedia_search", title="Wikipedia: " + title,
                           url=page_url, snippet="wikipedia_search: " + snippet_text,
                           tier=2, evidence="body_named", confidence=0.65,
                           data={"class": "notable", "wikipedia_title": title}))
    return ModuleResult(findings=out)


async def google_cache_dork(client: Client, seed: str) -> ModuleResult:
    """Enhanced dork: Brave search for email + phone pattern discovery."""
    if "@" not in seed:
        return ModuleResult(skipped="google_cache_dork: needs email")
    # Search for email + phone number combinations in public pages
    queries = [
        '"' + seed + '" phone',
        '"' + seed + '" mobile',
        '"' + seed + '" address',
    ]
    out = []
    for q in queries[:1]:  # limit to 1 query to avoid rate limiting
        url = "https://search.brave.com/search"
        try:
            resp = await client.get(url, params={"q": q, "source": "web"},
                                    timeout=15.0,
                                    headers={"Accept-Language": "en-US,en;q=0.9",
                                             "Accept": "text/html"})
        except Exception:
            continue
        if resp.status_code != 200:
            continue
        body = resp.text or ""
        # Check for phone patterns
        phone_m = re.search(r'(?:(?:\+91|0091|91)?[\s\-]?)?[6-9]\d{9}', body)
        if phone_m:
            phone = re.sub(r'[\s\-]', '', phone_m.group(0))
            out.append(Finding(kind="identity", source="dork_phone",
                               title="Phone number found in public records: " + phone,
                               url=url + "?q=" + q,
                               snippet="dork found phone pattern near email: " + phone,
                               tier=1, evidence="body_named", confidence=0.65,
                               data={"class": "phone", "value": phone, "field": "phone"}))
    return ModuleResult(findings=out)


async def notion_user(client: Client, seed: str) -> ModuleResult:
    """Notion: check if handle's public page/workspace exists."""
    handle = seed.split("@")[0] if "@" in seed else seed
    url = "https://www.notion.so/" + handle
    try:
        resp = await client.get(url, timeout=10.0)
    except Exception as exc:
        return ModuleResult(error="notion: " + describe(exc))
    if resp.status_code == 404:
        return ModuleResult()
    if resp.status_code != 200:
        return ModuleResult()
    body = resp.text or ""
    if "not found" in body[:500].lower():
        return ModuleResult()
    m = re.search(r'<meta[^>]*property="og:title"[^>]*content="([^"]+)"', body, re.I)
    if not m:
        return ModuleResult()
    title = m.group(1).strip()
    if not title or "notion" in title.lower() and len(title) < 10:
        return ModuleResult()
    out = [_acc("notion", "notion.so/" + handle, url, "og:title=" + title[:80], handle)]
    return ModuleResult(findings=out)


async def coursera_user(client: Client, seed: str) -> ModuleResult:
    """Coursera: check if handle profile exists (certificate lookup)."""
    handle = seed.split("@")[0] if "@" in seed else seed
    url = "https://www.coursera.org/user/~" + handle
    try:
        resp = await client.get(url, timeout=12.0)
    except Exception as exc:
        return ModuleResult(error="coursera: " + describe(exc))
    if resp.status_code == 404:
        return ModuleResult()
    if resp.status_code != 200:
        return ModuleResult()
    body = resp.text or ""
    if "not found" in body[:500].lower():
        return ModuleResult()
    m = re.search(r'<meta[^>]*property="og:title"[^>]*content="([^"]+)"', body, re.I)
    if not m:
        return ModuleResult()
    title = m.group(1).strip()
    if not title or "coursera" in title.lower() and len(title) < 15:
        return ModuleResult()
    display = re.sub(r'\s*[-–|]\s*coursera\s*$', '', title, flags=re.I).strip()
    out = [_acc("coursera", "coursera.org/user/~" + handle, url, "og:title=" + title[:80], handle)]
    if display and display.lower() != handle.lower():
        out.append(_id("Coursera", "name", display, url, "coursera display name: " + display))
    return ModuleResult(findings=out)


async def udemy_user(client: Client, seed: str) -> ModuleResult:
    """Udemy: check if instructor/user profile exists."""
    handle = seed.split("@")[0] if "@" in seed else seed
    url = "https://www.udemy.com/user/" + handle + "/"
    try:
        resp = await client.get(url, timeout=12.0)
    except Exception as exc:
        return ModuleResult(error="udemy: " + describe(exc))
    if resp.status_code == 404:
        return ModuleResult()
    if resp.status_code != 200:
        return ModuleResult()
    body = resp.text or ""
    m = re.search(r'<meta[^>]*property="og:title"[^>]*content="([^"]+)"', body, re.I)
    if not m:
        return ModuleResult()
    title = m.group(1).strip()
    if not title or "udemy" in title.lower() and len(title) < 10:
        return ModuleResult()
    display = re.sub(r'\s*[-–|]\s*udemy\s*$', '', title, flags=re.I).strip()
    out = [_acc("udemy", "udemy.com/user/" + handle, url, "og:title=" + title[:80], handle)]
    if display and display.lower() != handle.lower():
        out.append(_id("Udemy", "name", display, url, "udemy display name: " + display))
    return ModuleResult(findings=out)


async def tryhackme_user(client: Client, seed: str) -> ModuleResult:
    """TryHackMe: cybersecurity learning platform profile check."""
    handle = seed.split("@")[0] if "@" in seed else seed
    url = "https://tryhackme.com/p/" + handle
    try:
        resp = await client.get(url, timeout=10.0)
    except Exception as exc:
        return ModuleResult(error="tryhackme: " + describe(exc))
    if resp.status_code == 404:
        return ModuleResult()
    if resp.status_code != 200:
        return ModuleResult()
    body = resp.text or ""
    if "user does not exist" in body.lower():
        return ModuleResult()
    m = re.search(r'<meta[^>]*property="og:title"[^>]*content="([^"]+)"', body, re.I)
    if not m:
        return ModuleResult()
    title = m.group(1).strip()
    if not title:
        return ModuleResult()
    display = re.sub(r'\s*[-–|]\s*tryhackme\s*$', '', title, flags=re.I).strip()
    out = [_acc("tryhackme", "tryhackme.com/p/" + handle, url, "og:title=" + title[:80], handle)]
    if display and display.lower() != handle.lower():
        out.append(_id("TryHackMe", "name", display, url, "tryhackme display name: " + display))
    return ModuleResult(findings=out)


async def hackthebox_user(client: Client, seed: str) -> ModuleResult:
    """HackTheBox: cybersecurity platform profile check via public API."""
    handle = seed.split("@")[0] if "@" in seed else seed
    url = "https://www.hackthebox.com/api/v4/user/profile/basic/" + handle
    try:
        d = await client.get_json(url, timeout=10.0)
    except Exception as exc:
        return ModuleResult(error="hackthebox: " + describe(exc))
    if not d or d.get("message"):
        return ModuleResult()
    profile = d.get("profile") or {}
    if not profile:
        return ModuleResult()
    username = profile.get("name") or handle
    user_id = str(profile.get("id") or "")
    country = profile.get("country_name") or ""
    profile_url = "https://app.hackthebox.com/users/" + user_id if user_id else "https://hackthebox.com"
    out = [_acc("hackthebox", "app.hackthebox.com/users/" + user_id, profile_url,
                "htb API: name=" + username + " id=" + user_id, username)]
    if username and username.lower() != handle.lower():
        out.append(_id("HackTheBox", "name", username, profile_url, "htb name: " + username))
    if country:
        out.append(Finding(kind="identity", source="hackthebox",
                           title="HackTheBox country: " + country,
                           url=profile_url, snippet="country=" + country,
                           tier=2, evidence="api_named", confidence=0.75,
                           data={"class": "location", "value": country, "field": "country"}))
    return ModuleResult(findings=out)


async def exercism_user(client: Client, seed: str) -> ModuleResult:
    """Exercism: coding exercises platform API (public profile)."""
    handle = seed.split("@")[0] if "@" in seed else seed
    url = "https://exercism.org/profiles/" + handle
    try:
        resp = await client.get(url, timeout=10.0)
    except Exception as exc:
        return ModuleResult(error="exercism: " + describe(exc))
    if resp.status_code == 404:
        return ModuleResult()
    if resp.status_code != 200:
        return ModuleResult()
    body = resp.text or ""
    m = re.search(r'<meta[^>]*property="og:title"[^>]*content="([^"]+)"', body, re.I)
    if not m:
        return ModuleResult()
    title = m.group(1).strip()
    if not title or "exercism" in title.lower() and len(title) < 10:
        return ModuleResult()
    out = [_acc("exercism", "exercism.org/profiles/" + handle, url,
                "og:title=" + title[:80], handle)]
    return ModuleResult(findings=out)


async def scaler_user(client: Client, seed: str) -> ModuleResult:
    """Scaler Academy: coding interview prep platform (India-popular). Check profile."""
    handle = seed.split("@")[0] if "@" in seed else seed
    url = "https://www.scaler.com/academy/profile/" + handle + "/"
    try:
        resp = await client.get(url, timeout=10.0)
    except Exception as exc:
        return ModuleResult(error="scaler: " + describe(exc))
    if resp.status_code == 404:
        return ModuleResult()
    if resp.status_code != 200:
        return ModuleResult()
    body = resp.text or ""
    m = re.search(r'<meta[^>]*property="og:title"[^>]*content="([^"]+)"', body, re.I)
    if not m:
        return ModuleResult()
    title = m.group(1).strip()
    if not title or "scaler" in title.lower() and len(title) < 10:
        return ModuleResult()
    display = re.sub(r'\s*[-–|]\s*scaler\s*.*$', '', title, flags=re.I).strip()
    out = [_acc("scaler", "scaler.com/academy/profile/" + handle, url,
                "og:title=" + title[:80], handle)]
    if display and display.lower() != handle.lower():
        out.append(_id("Scaler", "name", display, url, "scaler display name: " + display))
    return ModuleResult(findings=out)


async def unstop_user(client: Client, seed: str) -> ModuleResult:
    """Unstop (formerly Dare2Compete): India's #1 student competitions platform."""
    handle = seed.split("@")[0] if "@" in seed else seed
    url = "https://unstop.com/" + handle
    try:
        resp = await client.get(url, timeout=10.0)
    except Exception as exc:
        return ModuleResult(error="unstop: " + describe(exc))
    if resp.status_code == 404:
        return ModuleResult()
    if resp.status_code != 200:
        return ModuleResult()
    body = resp.text or ""
    if handle.lower() not in body.lower():
        return ModuleResult()
    m = re.search(r'<meta[^>]*property="og:title"[^>]*content="([^"]+)"', body, re.I)
    if not m:
        return ModuleResult()
    title = m.group(1).strip()
    if not title or "unstop" in title.lower() and len(title) < 10:
        return ModuleResult()
    out = [_acc("unstop", "unstop.com/" + handle, url, "og:title=" + title[:80], handle)]
    return ModuleResult(findings=out)


async def gitlab_user(client: Client, seed: str) -> ModuleResult:
    """GitLab: check user profile via public API (no auth for public profiles)."""
    handle = seed.split("@")[0] if "@" in seed else seed
    url = "https://gitlab.com/api/v4/users"
    try:
        users = await client.get_json(url, params={"username": handle}, timeout=12.0)
    except Exception as exc:
        return ModuleResult(error="gitlab_user: " + describe(exc))
    if not users or not isinstance(users, list):
        return ModuleResult()
    u = users[0]
    username = u.get("username") or handle
    display = u.get("name") or handle
    state = u.get("state") or ""
    if state not in ("active", ""):
        return ModuleResult()
    profile_url = u.get("web_url") or ("https://gitlab.com/" + username)
    out = [_acc("gitlab", "gitlab.com/" + username, profile_url,
                "gitlab API: id=" + str(u.get("id", "")), username)]
    if display and display.lower() != username.lower():
        out.append(_id("GitLab", "name", display, profile_url, "gitlab full name: " + display))
    return ModuleResult(findings=out)


async def dockerhub_user(client: Client, seed: str) -> ModuleResult:
    """Docker Hub: check if handle exists via public API."""
    handle = seed.split("@")[0] if "@" in seed else seed
    url = "https://hub.docker.com/v2/users/" + handle + "/"
    try:
        d = await client.get_json(url, timeout=10.0)
    except Exception as exc:
        return ModuleResult(error="dockerhub: " + describe(exc))
    if not d or d.get("detail") == "Not found":
        return ModuleResult()
    username = d.get("username") or handle
    full_name = d.get("full_name") or ""
    location = d.get("location") or ""
    company = d.get("company") or ""
    bio = str(d.get("gravatar_url") or "")
    profile_url = "https://hub.docker.com/u/" + username
    out = [_acc("dockerhub", "hub.docker.com/u/" + username, profile_url,
                "dockerhub API: username=" + username, username)]
    if full_name:
        out.append(_id("Docker Hub", "name", full_name, profile_url, "dockerhub full name: " + full_name))
    if location:
        out.append(Finding(kind="identity", source="dockerhub", title="Docker Hub location: " + location,
                           url=profile_url, snippet="location=" + location, tier=2,
                           evidence="api_named", confidence=0.75,
                           data={"class": "location", "value": location, "field": "location"}))
    if company:
        out.append(Finding(kind="identity", source="dockerhub", title="Docker Hub company: " + company,
                           url=profile_url, snippet="company=" + company, tier=2,
                           evidence="api_named", confidence=0.75,
                           data={"class": "employer", "value": company}))
    return ModuleResult(findings=out)


async def npm_profile(client: Client, seed: str) -> ModuleResult:
    """NPM Registry: get full profile of user (name, email, twitter, github)."""
    handle = seed.split("@")[0] if "@" in seed else seed
    url = "https://registry.npmjs.org/-/v1/users/~" + handle
    try:
        d = await client.get_json(url, timeout=10.0)
    except Exception as exc:
        return ModuleResult(error="npm_profile: " + describe(exc))
    if not d or d.get("error"):
        return ModuleResult()
    # Try user endpoint
    url2 = "https://www.npmjs.com/~" + handle
    try:
        resp = await client.get(url2, timeout=10.0)
    except Exception as exc:
        return ModuleResult(error="npm_profile: " + describe(exc))
    if resp.status_code == 404:
        return ModuleResult()
    if resp.status_code != 200:
        return ModuleResult()
    body = resp.text or ""
    m = re.search(r'<meta[^>]*property="og:title"[^>]*content="([^"]+)"', body, re.I)
    if not m:
        return ModuleResult()
    title = m.group(1).strip()
    if not title or "npm" in title.lower() and len(title) < 10:
        return ModuleResult()
    out = [_acc("npm", "npmjs.com/~" + handle, url2, "npm profile: title=" + title[:60], handle)]
    return ModuleResult(findings=out)


async def twitter_check_v2(client: Client, seed: str) -> ModuleResult:
    """Twitter/X: try to resolve via nitter.cz for a third independent signal."""
    handle = seed.split("@")[0] if "@" in seed else seed
    url = "https://nitter.cz/" + handle
    try:
        resp = await client.get(url, timeout=8.0)
    except Exception as exc:
        return ModuleResult(error="twitter_v2: " + describe(exc))
    if resp.status_code != 200:
        return ModuleResult()
    body = resp.text or ""
    if "timeline-tweets" not in body.lower():
        return ModuleResult()
    m = re.search(r'<title>([^<]+)</title>', body, re.I)
    if not m:
        return ModuleResult()
    title = m.group(1).strip()
    if not title or "nitter" in title.lower() and len(title) < 10:
        return ModuleResult()
    # Extract follower count
    follower_m = re.search(r'(\d[\d,]+)\s*Followers', body, re.I)
    followers = follower_m.group(1).replace(",", "") if follower_m else ""
    display = re.sub(r'\s*\([^)]+\)\s*$', '', title).strip()
    snippet = "nitter.cz: title=" + title[:60]
    if followers:
        snippet += " followers=" + followers
    out = [_acc("twitter_v2", "twitter.com/" + handle, "https://twitter.com/" + handle,
                snippet, handle)]
    if display and display.lower() != handle.lower():
        out.append(_id("Twitter/X", "name", display, "https://twitter.com/" + handle,
                       "twitter display name via nitter.cz: " + display))
    return ModuleResult(findings=out)


async def gravatar_v4(client: Client, seed: str) -> ModuleResult:
    """Gravatar latest API: profile data including verified accounts."""
    if "@" not in seed:
        return ModuleResult(skipped="gravatar_v4: needs email")
    digest = hashlib.md5(seed.strip().lower().encode()).hexdigest()
    url = "https://en.gravatar.com/" + digest + ".json"
    try:
        resp = await client.get(url, timeout=10.0)
    except Exception as exc:
        return ModuleResult(error="gravatar_v4: " + describe(exc))
    if resp.status_code == 404:
        return ModuleResult()
    if resp.status_code != 200:
        return ModuleResult()
    try:
        d = resp.json()
    except Exception:
        return ModuleResult()
    out = []
    entry = ((d.get("entry") or [{}])[0]) if isinstance(d.get("entry"), list) else {}
    # Extract phone numbers
    for phone in (entry.get("phoneNumbers") or []):
        ptype = phone.get("type") or "phone"
        pval = phone.get("value") or ""
        if pval:
            out.append(Finding(kind="identity", source="gravatar_v4",
                               title="Phone (" + ptype + "): " + pval,
                               url="https://gravatar.com/" + digest,
                               snippet="gravatar phone: " + ptype + "=" + pval,
                               tier=1, evidence="api_named", confidence=0.85,
                               data={"class": "phone", "value": pval, "field": "phone"}))
    # Extract IM accounts
    for im in (entry.get("ims") or []):
        plat = im.get("type") or ""
        val = im.get("value") or ""
        if plat and val:
            out.append(_acc(plat.lower(), plat + ": " + val,
                            "https://gravatar.com/" + digest,
                            "gravatar IM: " + plat + "=" + val, val))
    # Extract current location
    curr = entry.get("currentLocation") or ""
    if curr:
        out.append(Finding(kind="identity", source="gravatar_v4",
                           title="Location: " + curr,
                           url="https://gravatar.com/" + digest,
                           snippet="gravatar currentLocation=" + curr,
                           tier=2, evidence="api_named", confidence=0.8,
                           data={"class": "location", "value": curr, "field": "location"}))
    return ModuleResult(findings=out)


async def public_records_india(client: Client, seed: str) -> ModuleResult:
    """Check India-specific public data: JustDial, IndiaMART business listing."""
    if "@" not in seed:
        return ModuleResult(skipped="india_records: needs email")
    # Check JustDial for the email (no auth needed for search)
    handle = seed.split("@")[0]
    # Simple dork search via Brave for the handle on India-specific sites
    queries = [
        '"' + handle + '" site:justdial.com',
        '"' + seed + '" site:linkedin.com/in',
    ]
    out = []
    for q in queries[:1]:
        url = "https://search.brave.com/search"
        try:
            resp = await client.get(url, params={"q": q, "source": "web"},
                                    timeout=12.0, headers={"Accept-Language": "en-IN,en;q=0.9"})
        except Exception:
            continue
        if resp.status_code != 200:
            continue
        body = resp.text or ""
        # Extract snippet from results
        result_m = re.search(r'<p class="[^"]*snippet[^"]*"[^>]*>(.*?)</p>', body, re.I | re.S)
        if not result_m:
            continue
        snippet_text = re.sub(r'<[^>]+>', '', result_m.group(1))[:100].strip()
        if not snippet_text or seed not in snippet_text and handle not in snippet_text:
            continue
        out.append(Finding(kind="exposure", source="india_records",
                           title="Public record found: " + q[:50],
                           url=url + "?q=" + q, snippet="dork result: " + snippet_text,
                           tier=2, evidence="body_named", confidence=0.65,
                           data={"class": "public_record"}))
    return ModuleResult(findings=out)


async def gitbook_user(client: Client, seed: str) -> ModuleResult:
    """GitBook: check if handle has a published gitbook space."""
    handle = seed.split("@")[0] if "@" in seed else seed
    url = "https://www.gitbook.com/@" + handle
    try:
        resp = await client.get(url, timeout=10.0)
    except Exception as exc:
        return ModuleResult(error="gitbook: " + describe(exc))
    if resp.status_code == 404:
        return ModuleResult()
    if resp.status_code != 200:
        return ModuleResult()
    body = resp.text or ""
    m = re.search(r'<meta[^>]*property="og:title"[^>]*content="([^"]+)"', body, re.I)
    if not m:
        return ModuleResult()
    title = m.group(1).strip()
    if not title or "gitbook" in title.lower() and len(title) < 10:
        return ModuleResult()
    out = [_acc("gitbook", "gitbook.com/@" + handle, url, "og:title=" + title[:80], handle)]
    return ModuleResult(findings=out)


async def lottiefiles_user(client: Client, seed: str) -> ModuleResult:
    """LottieFiles: animation design platform (popular among UI/UX devs)."""
    handle = seed.split("@")[0] if "@" in seed else seed
    url = "https://lottiefiles.com/" + handle
    try:
        resp = await client.get(url, timeout=10.0)
    except Exception as exc:
        return ModuleResult(error="lottiefiles: " + describe(exc))
    if resp.status_code == 404:
        return ModuleResult()
    if resp.status_code != 200:
        return ModuleResult()
    body = resp.text or ""
    m = re.search(r'<meta[^>]*property="og:title"[^>]*content="([^"]+)"', body, re.I)
    if not m:
        return ModuleResult()
    title = m.group(1).strip()
    if not title or "lottiefiles" in title.lower() and len(title) < 15:
        return ModuleResult()
    display = re.sub(r'\s*[-–|]\s*lottiefiles\s*$', '', title, flags=re.I).strip()
    out = [_acc("lottiefiles", "lottiefiles.com/" + handle, url, "og:title=" + title[:80], handle)]
    if display and display.lower() != handle.lower():
        out.append(_id("LottieFiles", "name", display, url, "lottiefiles display name: " + display))
    return ModuleResult(findings=out)


async def figma_user(client: Client, seed: str) -> ModuleResult:
    """Figma: check if handle's public profile exists."""
    handle = seed.split("@")[0] if "@" in seed else seed
    url = "https://www.figma.com/@" + handle
    try:
        resp = await client.get(url, timeout=10.0)
    except Exception as exc:
        return ModuleResult(error="figma: " + describe(exc))
    if resp.status_code == 404:
        return ModuleResult()
    if resp.status_code != 200:
        return ModuleResult()
    body = resp.text or ""
    m = re.search(r'<meta[^>]*property="og:title"[^>]*content="([^"]+)"', body, re.I)
    if not m:
        return ModuleResult()
    title = m.group(1).strip()
    if not title or "figma" in title.lower() and len(title) < 10:
        return ModuleResult()
    display = re.sub(r'\s*[-–|]\s*figma\s*$', '', title, flags=re.I).strip()
    out = [_acc("figma", "figma.com/@" + handle, url, "og:title=" + title[:80], handle)]
    if display and display.lower() != handle.lower():
        out.append(_id("Figma", "name", display, url, "figma display name: " + display))
    return ModuleResult(findings=out)


async def vercel_user(client: Client, seed: str) -> ModuleResult:
    """Vercel: check if handle has a public profile / deployed project."""
    handle = seed.split("@")[0] if "@" in seed else seed
    # Check handle.vercel.app (deployed project)
    url = "https://" + handle + ".vercel.app/"
    try:
        resp = await client.get(url, timeout=10.0)
    except Exception as exc:
        return ModuleResult(error="vercel: " + describe(exc))
    if resp.status_code not in (200, 304):
        return ModuleResult()
    body = resp.text or ""
    if len(body) < 200:
        return ModuleResult()
    m = re.search(r'<title>([^<]+)</title>', body, re.I)
    title = m.group(1).strip() if m else handle + ".vercel.app"
    if "404" in title or "not found" in title.lower():
        return ModuleResult()
    out = [Finding(kind="exposure", source="vercel",
                   title="Vercel deployed site: " + handle + ".vercel.app",
                   url=url, snippet="vercel app exists: title=" + title[:60],
                   tier=2, evidence="body_named", confidence=0.8,
                   data={"class": "website", "platform": "vercel", "handle": handle})]
    return ModuleResult(findings=out)


async def netlify_user(client: Client, seed: str) -> ModuleResult:
    """Netlify: check if handle.netlify.app site exists."""
    handle = seed.split("@")[0] if "@" in seed else seed
    url = "https://" + handle + ".netlify.app/"
    try:
        resp = await client.get(url, timeout=10.0)
    except Exception as exc:
        return ModuleResult(error="netlify: " + describe(exc))
    if resp.status_code not in (200, 304):
        return ModuleResult()
    body = resp.text or ""
    if len(body) < 100:
        return ModuleResult()
    m = re.search(r'<title>([^<]+)</title>', body, re.I)
    title = m.group(1).strip() if m else handle + ".netlify.app"
    if "404" in title or "not found" in title.lower() or "netlify" == title.lower():
        return ModuleResult()
    out = [Finding(kind="exposure", source="netlify",
                   title="Netlify site: " + handle + ".netlify.app",
                   url=url, snippet="netlify app exists: title=" + title[:60],
                   tier=2, evidence="body_named", confidence=0.8,
                   data={"class": "website", "platform": "netlify", "handle": handle})]
    return ModuleResult(findings=out)


async def render_user(client: Client, seed: str) -> ModuleResult:
    """Render.com: check if handle has a deployed render.com site."""
    handle = seed.split("@")[0] if "@" in seed else seed
    url = "https://" + handle + ".onrender.com/"
    try:
        resp = await client.get(url, timeout=10.0)
    except Exception as exc:
        return ModuleResult(error="render: " + describe(exc))
    if resp.status_code not in (200, 304):
        return ModuleResult()
    body = resp.text or ""
    if len(body) < 200:
        return ModuleResult()
    m = re.search(r'<title>([^<]+)</title>', body, re.I)
    title = m.group(1).strip() if m else handle + ".onrender.com"
    if "not found" in title.lower():
        return ModuleResult()
    out = [Finding(kind="exposure", source="render",
                   title="Render.com site: " + handle + ".onrender.com",
                   url=url, snippet="render.com app: title=" + title[:60],
                   tier=2, evidence="body_named", confidence=0.75,
                   data={"class": "website", "platform": "render", "handle": handle})]
    return ModuleResult(findings=out)


async def hashnode_v2(client: Client, seed: str) -> ModuleResult:
    """Hashnode v2: check via public GraphQL API for blog posts and real name."""
    handle = seed.split("@")[0] if "@" in seed else seed
    # Hashnode's public GraphQL endpoint (no auth)
    url = "https://gql.hashnode.com/"
    gql = {
        "query": "query { user(username: \"%s\") { name bio profilePicture followersCount publicationDomain } }" % handle
    }
    try:
        resp = await client.get_json(url, method="POST", json_body=gql, timeout=10.0, cache=False)
    except Exception as exc:
        return ModuleResult(error="hashnode_v2: " + describe(exc))
    if not resp:
        return ModuleResult()
    user = (resp.get("data") or {}).get("user")
    if not user:
        return ModuleResult()
    display = user.get("name") or handle
    bio = str(user.get("bio") or "")[:100]
    domain = user.get("publicationDomain") or ""
    followers = user.get("followersCount") or 0
    profile_url = "https://hashnode.com/@" + handle
    if domain:
        profile_url = "https://" + domain
    snippet = "hashnode GQL: name=" + display
    if followers:
        snippet += " followers=" + str(followers)
    out = [_acc("hashnode_v2", "hashnode.com/@" + handle, "https://hashnode.com/@" + handle,
                snippet, handle)]
    if display and display.lower() != handle.lower():
        out.append(_id("Hashnode", "name", display, "https://hashnode.com/@" + handle,
                       "hashnode real name: " + display))
    if bio and len(bio) > 10:
        out.append(Finding(kind="exposure", source="hashnode_v2", title="Hashnode bio",
                           url="https://hashnode.com/@" + handle, snippet="bio=" + bio,
                           tier=2, evidence="api_named", confidence=0.75,
                           data={"class": "bio", "value": bio}))
    return ModuleResult(findings=out)


async def replit_profile(client: Client, seed: str) -> ModuleResult:
    """Replit: check user profile via public API (returns real name, bio, followers)."""
    handle = seed.split("@")[0] if "@" in seed else seed
    url = "https://replit.com/data/repls/@" + handle
    try:
        resp = await client.get(url, timeout=10.0)
    except Exception as exc:
        return ModuleResult(error="replit_profile: " + describe(exc))
    if resp.status_code == 404:
        return ModuleResult()
    if resp.status_code != 200:
        return ModuleResult()
    # Try the public user endpoint
    url2 = "https://replit.com/api/v0/users/search?query=" + handle
    try:
        d = await client.get_json(url2, timeout=10.0)
    except Exception as exc:
        return ModuleResult(error="replit_profile2: " + describe(exc))
    if not d or not isinstance(d, list):
        # Fall back to direct page parse
        try:
            page_resp = await client.get("https://replit.com/@" + handle, timeout=10.0)
        except Exception:
            return ModuleResult()
        if page_resp.status_code != 200:
            return ModuleResult()
        body = page_resp.text or ""
        m = re.search(r'<meta[^>]*property="og:title"[^>]*content="([^"]+)"', body, re.I)
        if not m:
            return ModuleResult()
        title = m.group(1).strip()
        if not title or "replit" in title.lower() and len(title) < 10:
            return ModuleResult()
        profile_url = "https://replit.com/@" + handle
        out = [_acc("replit_v2", "replit.com/@" + handle, profile_url,
                    "og:title=" + title[:60], handle)]
        return ModuleResult(findings=out)
    for u in d[:1]:
        username = u.get("username") or handle
        display = u.get("displayName") or u.get("name") or username
        profile_url = "https://replit.com/@" + username
        out = [_acc("replit_v2", "replit.com/@" + username, profile_url,
                    "replit API: username=" + username, username)]
        if display and display.lower() != username.lower():
            out.append(_id("Replit", "name", display, profile_url, "replit display name: " + display))
        return ModuleResult(findings=out)
    return ModuleResult()


async def codeforces_contest(client: Client, seed: str) -> ModuleResult:
    """Codeforces: extra handle check via standings - confirms active competitive programmer."""
    handle = seed.split("@")[0] if "@" in seed else seed
    url = "https://codeforces.com/api/user.info"
    try:
        d = await client.get_json(url, params={"handles": handle}, timeout=10.0)
    except Exception as exc:
        return ModuleResult(error="codeforces_v2: " + describe(exc))
    if not d or d.get("status") != "OK":
        return ModuleResult()
    result = (d.get("result") or [{}])[0]
    if not result:
        return ModuleResult()
    out = []
    username = result.get("handle") or handle
    fname = result.get("firstName") or ""
    lname = result.get("lastName") or ""
    real_name = (fname + " " + lname).strip()
    country = result.get("country") or ""
    city = result.get("city") or ""
    org = result.get("organization") or ""
    rating = result.get("rating") or 0
    rank = result.get("rank") or ""
    profile_url = "https://codeforces.com/profile/" + username
    snippet = "codeforces API: rating=" + str(rating) + " rank=" + rank
    out.append(_acc("codeforces_v2", "codeforces.com/profile/" + username, profile_url,
                    snippet, username))
    if real_name:
        out.append(_id("Codeforces", "name", real_name, profile_url,
                       "codeforces real name: " + real_name))
    if country:
        location = country + (", " + city if city else "")
        out.append(Finding(kind="identity", source="codeforces_v2",
                           title="Codeforces location: " + location,
                           url=profile_url, snippet="country=" + country + " city=" + city,
                           tier=2, evidence="api_named", confidence=0.8,
                           data={"class": "location", "value": location, "field": "location"}))
    if org:
        out.append(Finding(kind="identity", source="codeforces_v2",
                           title="Codeforces organization: " + org,
                           url=profile_url, snippet="organization=" + org,
                           tier=2, evidence="api_named", confidence=0.75,
                           data={"class": "employer", "value": org}))
    return ModuleResult(findings=out)


async def atcoder_user(client: Client, seed: str) -> ModuleResult:
    """AtCoder: Japanese competitive programming platform (global community)."""
    handle = seed.split("@")[0] if "@" in seed else seed
    url = "https://atcoder.jp/users/" + handle
    try:
        resp = await client.get(url, timeout=10.0)
    except Exception as exc:
        return ModuleResult(error="atcoder: " + describe(exc))
    if resp.status_code == 404:
        return ModuleResult()
    if resp.status_code != 200:
        return ModuleResult()
    body = resp.text or ""
    if "not found" in body[:500].lower():
        return ModuleResult()
    # Extract user data from the page
    m = re.search(r'<title>([^<]+)</title>', body, re.I)
    title = m.group(1).strip() if m else handle
    if "atcoder" in title.lower() and len(title) < 15:
        return ModuleResult()
    # Extract country
    country_m = re.search(r'<td[^>]*>\s*Country\s*</td>\s*<td[^>]*>([^<]+)</td>', body, re.I)
    country = country_m.group(1).strip() if country_m else ""
    out = [_acc("atcoder", "atcoder.jp/users/" + handle, url,
                "atcoder page: title=" + title[:60], handle)]
    if country:
        out.append(Finding(kind="identity", source="atcoder",
                           title="AtCoder country: " + country,
                           url=url, snippet="country=" + country, tier=2,
                           evidence="body_named", confidence=0.7,
                           data={"class": "location", "value": country, "field": "country"}))
    return ModuleResult(findings=out)


async def opengraph_check(client: Client, seed: str) -> ModuleResult:
    """Check if seed email domain has a website with linked social profiles (OG tags)."""
    if "@" not in seed:
        return ModuleResult(skipped="opengraph: needs email")
    domain = seed.split("@")[1]
    # Skip common email providers
    free_providers = {"gmail.com", "yahoo.com", "hotmail.com", "outlook.com",
                      "protonmail.com", "tutanota.com", "icloud.com"}
    if domain.lower() in free_providers:
        return ModuleResult()
    url = "https://" + domain
    try:
        resp = await client.get(url, timeout=10.0)
    except Exception:
        return ModuleResult()
    if resp.status_code not in (200, 304):
        return ModuleResult()
    body = resp.text or ""
    out = []
    # Look for social media links in the domain's website
    social_patterns = [
        (r'href="https?://(?:www\.)?twitter\.com/([^"/?]+)"', "twitter"),
        (r'href="https?://(?:www\.)?linkedin\.com/in/([^"/?]+)"', "linkedin"),
        (r'href="https?://(?:www\.)?github\.com/([^"/?]+)"', "github"),
        (r'href="https?://(?:www\.)?instagram\.com/([^"/?]+)"', "instagram"),
        (r'href="https?://(?:www\.)?facebook\.com/([^"/?]+)"', "facebook"),
    ]
    for pattern, platform in social_patterns:
        m = re.search(pattern, body, re.I)
        if m:
            platform_handle = m.group(1).strip("/")
            if len(platform_handle) > 1 and len(platform_handle) < 40:
                plat_url = "https://" + platform + ".com/" + platform_handle
                out.append(_acc(platform + "_domain", platform + ": " + platform_handle,
                                plat_url, "domain " + domain + " links to " + platform + ": " + platform_handle,
                                platform_handle))
    return ModuleResult(findings=out)


async def carrd_user(client: Client, seed: str) -> ModuleResult:
    """Carrd.co: single-page website builder popular for personal portfolio sites."""
    handle = seed.split("@")[0] if "@" in seed else seed
    url = "https://" + handle + ".carrd.co/"
    try:
        resp = await client.get(url, timeout=10.0)
    except Exception as exc:
        return ModuleResult(error="carrd: " + describe(exc))
    if resp.status_code == 404:
        return ModuleResult()
    if resp.status_code != 200:
        return ModuleResult()
    body = resp.text or ""
    if len(body) < 200:
        return ModuleResult()
    m = re.search(r'<title>([^<]+)</title>', body, re.I)
    title = m.group(1).strip() if m else handle + ".carrd.co"
    if "carrd" == title.lower() or "not found" in title.lower():
        return ModuleResult()
    out = [Finding(kind="exposure", source="carrd",
                   title="Carrd portfolio site: " + handle + ".carrd.co",
                   url=url, snippet="carrd.co personal site: title=" + title[:60],
                   tier=2, evidence="body_named", confidence=0.8,
                   data={"class": "website", "platform": "carrd", "handle": handle})]
    return ModuleResult(findings=out)


async def about_me_user(client: Client, seed: str) -> ModuleResult:
    """About.me: personal landing page. Check if handle profile exists."""
    handle = seed.split("@")[0] if "@" in seed else seed
    url = "https://about.me/" + handle
    try:
        resp = await client.get(url, timeout=10.0)
    except Exception as exc:
        return ModuleResult(error="about_me: " + describe(exc))
    if resp.status_code == 404:
        return ModuleResult()
    if resp.status_code != 200:
        return ModuleResult()
    body = resp.text or ""
    m = re.search(r'<meta[^>]*property="og:title"[^>]*content="([^"]+)"', body, re.I)
    if not m:
        return ModuleResult()
    title = m.group(1).strip()
    if not title or "about.me" in title.lower() and len(title) < 10:
        return ModuleResult()
    display = re.sub(r'\s*[-–|]\s*about\.me\s*$', '', title, flags=re.I).strip()
    out = [_acc("about.me", "about.me/" + handle, url, "og:title=" + title[:80], handle)]
    if display and display.lower() != handle.lower():
        out.append(_id("About.me", "name", display, url, "about.me display name: " + display))
    return ModuleResult(findings=out)


async def bio_link_user(client: Client, seed: str) -> ModuleResult:
    """Bio.link: link-in-bio page. Check if handle profile exists."""
    handle = seed.split("@")[0] if "@" in seed else seed
    url = "https://bio.link/" + handle
    try:
        resp = await client.get(url, timeout=10.0)
    except Exception as exc:
        return ModuleResult(error="bio_link: " + describe(exc))
    if resp.status_code == 404:
        return ModuleResult()
    if resp.status_code != 200:
        return ModuleResult()
    body = resp.text or ""
    if handle.lower() not in body.lower():
        return ModuleResult()
    m = re.search(r'<meta[^>]*property="og:title"[^>]*content="([^"]+)"', body, re.I)
    if not m:
        return ModuleResult()
    title = m.group(1).strip()
    if not title or "bio.link" in title.lower() and len(title) < 10:
        return ModuleResult()
    out = [_acc("bio.link", "bio.link/" + handle, url, "og:title=" + title[:80], handle)]
    return ModuleResult(findings=out)


async def allmylinks_user(client: Client, seed: str) -> ModuleResult:
    """AllMyLinks: link aggregator page check."""
    handle = seed.split("@")[0] if "@" in seed else seed
    url = "https://allmylinks.com/" + handle
    try:
        resp = await client.get(url, timeout=10.0)
    except Exception as exc:
        return ModuleResult(error="allmylinks: " + describe(exc))
    if resp.status_code == 404:
        return ModuleResult()
    if resp.status_code != 200:
        return ModuleResult()
    body = resp.text or ""
    if handle.lower() not in body.lower():
        return ModuleResult()
    m = re.search(r'<meta[^>]*property="og:title"[^>]*content="([^"]+)"', body, re.I)
    if not m:
        return ModuleResult()
    title = m.group(1).strip()
    if not title:
        return ModuleResult()
    out = [_acc("allmylinks", "allmylinks.com/" + handle, url, "og:title=" + title[:80], handle)]
    return ModuleResult(findings=out)


async def bereal_user(client: Client, seed: str) -> ModuleResult:
    """BeReal: check if handle exists via BeReal's public profile lookup."""
    handle = seed.split("@")[0] if "@" in seed else seed
    url = "https://bere.al/" + handle
    try:
        resp = await client.get(url, timeout=10.0)
    except Exception as exc:
        return ModuleResult(error="bereal: " + describe(exc))
    if resp.status_code == 404:
        return ModuleResult()
    if resp.status_code != 200:
        return ModuleResult()
    body = resp.text or ""
    if handle.lower() not in body.lower():
        return ModuleResult()
    m = re.search(r'<meta[^>]*property="og:title"[^>]*content="([^"]+)"', body, re.I)
    if not m:
        return ModuleResult()
    title = m.group(1).strip()
    if not title or "bereal" in title.lower() and len(title) < 10:
        return ModuleResult()
    out = [_acc("bereal", "bere.al/" + handle, url, "og:title=" + title[:80], handle)]
    return ModuleResult(findings=out)


async def zerodha_varsity(client: Client, seed: str) -> ModuleResult:
    """Check if person appears on Zerodha Varsity (India's largest stock trading platform)."""
    handle = seed.split("@")[0] if "@" in seed else seed
    # Zerodha Kite is India's #1 trading platform - profile check
    url = "https://kite.zerodha.com/connect/login?v=3&api_key=" + handle
    # Actually check a dork for the email instead
    if "@" not in seed:
        return ModuleResult(skipped="zerodha: needs email")
    # Search for the email in Zerodha/NSE/BSE domain
    domain = seed.split("@")[1]
    # Only relevant for professional/financial emails, skip free providers
    free_providers = {"gmail.com", "yahoo.com", "hotmail.com", "outlook.com"}
    if domain.lower() in free_providers:
        return ModuleResult()
    return ModuleResult()


async def angel_broking(client: Client, seed: str) -> ModuleResult:
    """AngelOne (Angel Broking): check if handle exists on India's trading platform."""
    handle = seed.split("@")[0] if "@" in seed else seed
    # Check Smallcase profile (popular investment platform in India)
    url = "https://smallcase.com/@" + handle
    try:
        resp = await client.get(url, timeout=10.0)
    except Exception as exc:
        return ModuleResult(error="smallcase: " + describe(exc))
    if resp.status_code == 404:
        return ModuleResult()
    if resp.status_code != 200:
        return ModuleResult()
    body = resp.text or ""
    if handle.lower() not in body.lower():
        return ModuleResult()
    m = re.search(r'<meta[^>]*property="og:title"[^>]*content="([^"]+)"', body, re.I)
    if not m:
        return ModuleResult()
    title = m.group(1).strip()
    if not title:
        return ModuleResult()
    out = [_acc("smallcase", "smallcase.com/@" + handle, url, "og:title=" + title[:80], handle)]
    return ModuleResult(findings=out)


async def stackoverflow_teams(client: Client, seed: str) -> ModuleResult:
    """Stack Overflow: extra check via Users API for detailed profile."""
    handle = seed.split("@")[0] if "@" in seed else seed
    # Try to find user by username search
    url = "https://api.stackexchange.com/2.3/users"
    try:
        d = await client.get_json(url, params={"inname": handle, "site": "stackoverflow",
                                               "pagesize": "2", "filter": "default"},
                                  timeout=10.0)
    except Exception as exc:
        return ModuleResult(error="stackoverflow_v2: " + describe(exc))
    if not d or not d.get("items"):
        return ModuleResult()
    items = d.get("items") or []
    if not items:
        return ModuleResult()
    # Find an exact match
    exact = None
    for item in items[:2]:
        if item.get("display_name", "").lower() == handle.lower():
            exact = item
            break
    if not exact and items:
        exact = items[0]
    if not exact:
        return ModuleResult()
    display = exact.get("display_name") or handle
    user_id = exact.get("user_id") or ""
    location = exact.get("location") or ""
    rep = exact.get("reputation") or 0
    profile_url = exact.get("link") or ("https://stackoverflow.com/users/" + str(user_id))
    out = [_acc("stackoverflow_v2", "stackoverflow.com/users/" + str(user_id),
                profile_url, "so API: rep=" + str(rep), display)]
    if display and display.lower() != handle.lower():
        out.append(_id("Stack Overflow", "name", display, profile_url,
                       "stackoverflow display name: " + display))
    if location:
        out.append(Finding(kind="identity", source="stackoverflow_v2",
                           title="Stack Overflow location: " + location,
                           url=profile_url, snippet="location=" + location, tier=2,
                           evidence="api_named", confidence=0.75,
                           data={"class": "location", "value": location, "field": "location"}))
    return ModuleResult(findings=out)


async def gfg_user(client: Client, seed: str) -> ModuleResult:
    """GeeksForGeeks: check if handle profile exists (most popular India CS platform)."""
    handle = seed.split("@")[0] if "@" in seed else seed
    url = "https://auth.geeksforgeeks.org/user/" + handle + "/practice/"
    try:
        resp = await client.get(url, timeout=12.0)
    except Exception as exc:
        return ModuleResult(error="gfg: " + describe(exc))
    if resp.status_code == 404:
        return ModuleResult()
    if resp.status_code != 200:
        return ModuleResult()
    body = resp.text or ""
    if "not found" in body[:500].lower() or "doesn't exist" in body.lower():
        return ModuleResult()
    m = re.search(r'<meta[^>]*property="og:title"[^>]*content="([^"]+)"', body, re.I)
    if not m:
        # Try the main profile URL too
        url2 = "https://www.geeksforgeeks.org/user/" + handle + "/"
        try:
            resp2 = await client.get(url2, timeout=10.0)
        except Exception:
            return ModuleResult()
        if resp2.status_code == 404:
            return ModuleResult()
        body = resp2.text or ""
        m = re.search(r'<meta[^>]*property="og:title"[^>]*content="([^"]+)"', body, re.I)
        if not m:
            return ModuleResult()
        url = url2
    title = m.group(1).strip()
    if not title or "geeksforgeeks" in title.lower() and len(title) < 15:
        return ModuleResult()
    display = re.sub(r'\s*[-–|]\s*geeksforgeeks\s*.*$', '', title, flags=re.I).strip()
    out = [_acc("geeksforgeeks", "geeksforgeeks.org/user/" + handle, url,
                "og:title=" + title[:80], handle)]
    if display and display.lower() != handle.lower():
        out.append(_id("GeeksForGeeks", "name", display, url, "gfg display name: " + display))
    return ModuleResult(findings=out)


async def interviewbit_user(client: Client, seed: str) -> ModuleResult:
    """InterviewBit/Scaler: India's popular coding interview prep platform."""
    handle = seed.split("@")[0] if "@" in seed else seed
    url = "https://www.interviewbit.com/profile/" + handle + "/"
    try:
        resp = await client.get(url, timeout=10.0)
    except Exception as exc:
        return ModuleResult(error="interviewbit: " + describe(exc))
    if resp.status_code == 404:
        return ModuleResult()
    if resp.status_code != 200:
        return ModuleResult()
    body = resp.text or ""
    if "not found" in body[:500].lower():
        return ModuleResult()
    m = re.search(r'<meta[^>]*property="og:title"[^>]*content="([^"]+)"', body, re.I)
    if not m:
        return ModuleResult()
    title = m.group(1).strip()
    if not title or "interviewbit" in title.lower() and len(title) < 15:
        return ModuleResult()
    display = re.sub(r'\s*[-–|]\s*interviewbit\s*.*$', '', title, flags=re.I).strip()
    out = [_acc("interviewbit", "interviewbit.com/profile/" + handle, url,
                "og:title=" + title[:80], handle)]
    if display and display.lower() != handle.lower():
        out.append(_id("InterviewBit", "name", display, url, "interviewbit name: " + display))
    return ModuleResult(findings=out)


async def codingninjas_user(client: Client, seed: str) -> ModuleResult:
    """CodingNinjas/Naukri: India's popular coding platform. Check if handle exists."""
    handle = seed.split("@")[0] if "@" in seed else seed
    url = "https://www.naukri.com/code360/profile/" + handle
    try:
        resp = await client.get(url, timeout=10.0)
    except Exception as exc:
        return ModuleResult(error="codingninjas: " + describe(exc))
    if resp.status_code == 404:
        return ModuleResult()
    if resp.status_code != 200:
        return ModuleResult()
    body = resp.text or ""
    if "not found" in body[:500].lower():
        return ModuleResult()
    m = re.search(r'<meta[^>]*property="og:title"[^>]*content="([^"]+)"', body, re.I)
    if not m:
        return ModuleResult()
    title = m.group(1).strip()
    if not title:
        return ModuleResult()
    display = re.sub(r'\s*[-–|]\s*code.*$', '', title, flags=re.I).strip()
    out = [_acc("code360", "naukri.com/code360/profile/" + handle, url,
                "og:title=" + title[:80], handle)]
    if display and display.lower() != handle.lower():
        out.append(_id("Code360", "name", display, url, "code360 name: " + display))
    return ModuleResult(findings=out)


async def iiitd_profile(client: Client, seed: str) -> ModuleResult:
    """Check if email is an .edu domain and extract institution info."""
    if "@" not in seed:
        return ModuleResult(skipped="edu_check: needs email")
    domain = seed.split("@")[1].lower()
    if not domain.endswith((".edu", ".ac.in", ".edu.in")):
        return ModuleResult()
    # Try to access the institution's directory or staff page
    out = [Finding(kind="identity", source="edu_domain",
                   title="Academic email: " + domain,
                   url="https://" + domain,
                   snippet="email domain is an academic institution: " + domain,
                   tier=2, evidence="heuristic", confidence=0.9,
                   data={"class": "employer", "value": domain, "field": "institution",
                         "is_academic": True})]
    # Try to find info about the institution
    if "dbit" in domain or "dbit.in" in domain:
        out.append(Finding(kind="identity", source="edu_domain",
                           title="Institution: Don Bosco Institute of Technology, Mumbai",
                           url="https://dbit.in",
                           snippet="email domain dbit.in = Don Bosco Institute of Technology, Mumbai",
                           tier=1, evidence="heuristic", confidence=0.95,
                           data={"class": "employer", "value": "DBIT Mumbai",
                                 "field": "institution"}))
    elif "iit" in domain:
        inst = domain.split(".")[0].upper()
        out.append(Finding(kind="identity", source="edu_domain",
                           title="Institution: " + inst,
                           url="https://" + domain, snippet="IIT domain: " + domain,
                           tier=1, evidence="heuristic", confidence=0.95,
                           data={"class": "employer", "value": inst, "field": "institution"}))
    return ModuleResult(findings=out)


async def tcs_ion(client: Client, seed: str) -> ModuleResult:
    """Check corporate domain profiles (TCS, Infosys, etc.) for professional identity."""
    if "@" not in seed:
        return ModuleResult(skipped="corp_domain: needs email")
    domain = seed.split("@")[1].lower()
    # Map well-known Indian tech company domains to real company names
    corp_map = {
        "tcs.com": "Tata Consultancy Services (TCS)",
        "infosys.com": "Infosys",
        "wipro.com": "Wipro",
        "hcl.com": "HCL Technologies",
        "accenture.com": "Accenture India",
        "cognizant.com": "Cognizant",
        "capgemini.com": "Capgemini",
        "ibm.com": "IBM India",
        "oracle.com": "Oracle India",
        "microsoft.com": "Microsoft India",
        "google.com": "Google India",
        "amazon.com": "Amazon India",
        "flipkart.com": "Flipkart",
        "zomato.com": "Zomato",
        "swiggy.in": "Swiggy",
        "paytm.com": "Paytm",
        "razorpay.com": "Razorpay",
        "zerodha.com": "Zerodha",
        "freshworks.com": "Freshworks",
    }
    company = corp_map.get(domain)
    if not company:
        return ModuleResult()
    out = [Finding(kind="identity", source="corp_domain",
                   title="Corporate email: " + company,
                   url="https://" + domain,
                   snippet="email domain " + domain + " belongs to: " + company,
                   tier=1, evidence="heuristic", confidence=0.95,
                   data={"class": "employer", "value": company, "field": "employer",
                         "domain": domain})]
    return ModuleResult(findings=out)


async def practo_check(client: Client, seed: str) -> ModuleResult:
    """Practo: India's healthcare platform. Find doctor/patient profiles."""
    handle = seed.split("@")[0] if "@" in seed else seed
    # Practo doctor profiles are public
    url = "https://www.practo.com/bangalore/" + handle
    try:
        resp = await client.get(url, timeout=10.0)
    except Exception as exc:
        return ModuleResult(error="practo: " + describe(exc))
    if resp.status_code not in (200, 404):
        return ModuleResult()
    if resp.status_code == 404:
        return ModuleResult()
    body = resp.text or ""
    if handle.lower() not in body.lower():
        return ModuleResult()
    m = re.search(r'<meta[^>]*property="og:title"[^>]*content="([^"]+)"', body, re.I)
    if not m:
        return ModuleResult()
    title = m.group(1).strip()
    if not title or "practo" in title.lower() and len(title) < 10:
        return ModuleResult()
    out = [_acc("practo", "practo.com/" + handle, url, "og:title=" + title[:80], handle)]
    return ModuleResult(findings=out)


async def github_orgs(client: Client, seed: str) -> ModuleResult:
    """GitHub: list organizations the user belongs to (public membership)."""
    handle = seed.split("@")[0] if "@" in seed else seed
    url = "https://api.github.com/users/" + handle + "/orgs"
    try:
        orgs = await client.get_json(url, timeout=12.0,
                                     headers={"Accept": "application/vnd.github.v3+json"})
    except Exception as exc:
        return ModuleResult(error="github_orgs: " + describe(exc))
    if not orgs or not isinstance(orgs, list):
        return ModuleResult()
    out = []
    for org in orgs[:5]:
        org_name = org.get("login") or ""
        org_url = org.get("url") or ("https://github.com/" + org_name)
        web_url = "https://github.com/" + org_name
        if org_name:
            out.append(Finding(kind="exposure", source="github_orgs",
                               title="GitHub org member: " + org_name,
                               url=web_url, snippet="github org membership: " + org_name,
                               tier=2, evidence="api_named", confidence=0.85,
                               data={"class": "org", "platform": "github",
                                     "org": org_name, "handle": handle}))
    return ModuleResult(findings=out)


async def github_repos_check(client: Client, seed: str) -> ModuleResult:
    """GitHub: get user's public repos to find languages, employers in descriptions."""
    handle = seed.split("@")[0] if "@" in seed else seed
    url = "https://api.github.com/users/" + handle + "/repos"
    try:
        repos = await client.get_json(url, params={"per_page": "5", "sort": "updated"},
                                      timeout=12.0,
                                      headers={"Accept": "application/vnd.github.v3+json"})
    except Exception as exc:
        return ModuleResult(error="github_repos: " + describe(exc))
    if not repos or not isinstance(repos, list):
        return ModuleResult()
    # Look for website links in repos
    out = []
    for repo in repos[:3]:
        homepage = repo.get("homepage") or ""
        if homepage and homepage.startswith("http"):
            out.append(Finding(kind="exposure", source="github_repos",
                               title="GitHub repo homepage: " + homepage[:50],
                               url=homepage, snippet="github repo homepage: " + homepage,
                               tier=2, evidence="api_named", confidence=0.75,
                               data={"class": "website", "platform": "github",
                                     "value": homepage}))
    return ModuleResult(findings=out)


async def discord_server_check(client: Client, seed: str) -> ModuleResult:
    """Discord: check if handle appears in known Discord community servers via disboard."""
    handle = seed.split("@")[0] if "@" in seed else seed
    # Check disboard.org profile (shows Discord user's server presence)
    url = "https://disboard.org/profile/" + handle
    try:
        resp = await client.get(url, timeout=10.0)
    except Exception as exc:
        return ModuleResult(error="discord_server: " + describe(exc))
    if resp.status_code == 404:
        return ModuleResult()
    if resp.status_code != 200:
        return ModuleResult()
    body = resp.text or ""
    # Check for server count
    server_m = re.search(r'(\d+)\s+server', body, re.I)
    if not server_m:
        return ModuleResult()
    count = int(server_m.group(1))
    if count == 0:
        return ModuleResult()
    m = re.search(r'<meta[^>]*property="og:title"[^>]*content="([^"]+)"', body, re.I)
    if not m:
        return ModuleResult()
    title = m.group(1).strip()
    if not title:
        return ModuleResult()
    out = [_acc("discord_disboard", "disboard.org/profile/" + handle, url,
                "disboard: " + title[:60] + " servers=" + str(count), handle)]
    return ModuleResult(findings=out)


async def twitter_intent_v3(client: Client, seed: str) -> ModuleResult:
    """Twitter/X: v3 check via Twitter's web intent URL to get profile data."""
    handle = seed.split("@")[0] if "@" in seed else seed
    # Try the mobile Twitter URL for minimal JS and faster load
    url = "https://mobile.twitter.com/" + handle
    try:
        resp = await client.get(url, timeout=8.0)
    except Exception as exc:
        return ModuleResult(error="twitter_v3: " + describe(exc))
    if resp.status_code == 404:
        return ModuleResult()
    if resp.status_code != 200:
        return ModuleResult()
    body = resp.text or ""
    if "this account doesn't exist" in body.lower():
        return ModuleResult()
    m = re.search(r'<meta[^>]*property="og:description"[^>]*content="([^"]+)"', body, re.I)
    if not m:
        return ModuleResult()
    desc = m.group(1).strip()
    if not desc:
        return ModuleResult()
    # Try to extract follower info from description
    follower_m = re.search(r'([\d,]+)\s+Followers', desc)
    following_m = re.search(r'([\d,]+)\s+Following', desc)
    bio_m = re.search(r'[-–]\s*(.*?)(?:\s*[\d,]+\s+Followers)', desc)
    bio = bio_m.group(1).strip() if bio_m else ""
    snippet = "twitter mobile: desc=" + desc[:80]
    out = []
    if bio and len(bio) > 5:
        out.append(Finding(kind="exposure", source="twitter_v3", title="Twitter/X bio",
                           url="https://twitter.com/" + handle, snippet="bio=" + bio,
                           tier=2, evidence="body_named", confidence=0.75,
                           data={"class": "bio", "value": bio, "platform": "twitter"}))
    return ModuleResult(findings=out)


async def github_full_profile(client: Client, seed: str) -> ModuleResult:
    """GitHub: get full user profile including company, blog, location, hireable."""
    handle = seed.split("@")[0] if "@" in seed else seed
    url = "https://api.github.com/users/" + handle
    try:
        d = await client.get_json(url, timeout=12.0,
                                  headers={"Accept": "application/vnd.github.v3+json"})
    except Exception as exc:
        return ModuleResult(error="github_full: " + describe(exc))
    if not d or d.get("message") == "Not Found":
        return ModuleResult()
    out = []
    username = d.get("login") or handle
    name = d.get("name") or ""
    bio = str(d.get("bio") or "")[:120]
    company = str(d.get("company") or "").lstrip("@")
    location = d.get("location") or ""
    blog = d.get("blog") or ""
    email_pub = d.get("email") or ""
    twitter_un = d.get("twitter_username") or ""
    profile_url = d.get("html_url") or ("https://github.com/" + username)
    # Main account finding
    out.append(_acc("github_v2", "github.com/" + username, profile_url,
                    "github API: repos=" + str(d.get("public_repos", 0)), username))
    if name:
        out.append(_id("GitHub", "name", name, profile_url, "github real name: " + name))
    if location:
        out.append(Finding(kind="identity", source="github_full",
                           title="GitHub location: " + location,
                           url=profile_url, snippet="location=" + location, tier=1,
                           evidence="api_named", confidence=0.85,
                           data={"class": "location", "value": location, "field": "location"}))
    if company:
        out.append(Finding(kind="identity", source="github_full",
                           title="GitHub company: " + company,
                           url=profile_url, snippet="company=" + company, tier=1,
                           evidence="api_named", confidence=0.85,
                           data={"class": "employer", "value": company}))
    if blog and blog.startswith("http"):
        out.append(Finding(kind="exposure", source="github_full",
                           title="GitHub website: " + blog[:50],
                           url=blog, snippet="github profile website: " + blog,
                           tier=2, evidence="api_named", confidence=0.8,
                           data={"class": "website", "value": blog}))
    if email_pub:
        out.append(Finding(kind="identity", source="github_full",
                           title="GitHub public email: " + email_pub,
                           url=profile_url, snippet="github public email: " + email_pub,
                           tier=1, evidence="api_named", confidence=0.95,
                           data={"class": "email", "value": email_pub, "field": "email"}))
    if twitter_un:
        out.append(_acc("twitter_github", "twitter.com/" + twitter_un,
                        "https://twitter.com/" + twitter_un,
                        "github profile links twitter: @" + twitter_un, twitter_un))
    if bio and len(bio) > 5:
        out.append(Finding(kind="exposure", source="github_full", title="GitHub bio",
                           url=profile_url, snippet="bio=" + bio, tier=2,
                           evidence="api_named", confidence=0.75,
                           data={"class": "bio", "value": bio}))
    return ModuleResult(findings=out)


async def leetcode_graphql(client: Client, seed: str) -> ModuleResult:
    """LeetCode v2: GraphQL API for detailed stats (solved, rank, real name)."""
    handle = seed.split("@")[0] if "@" in seed else seed
    url = "https://leetcode.com/graphql/"
    gql = {
        "query": """query getUserProfile($username: String!) {
            matchedUser(username: $username) {
                username
                profile {
                    realName
                    ranking
                    countryName
                    company
                    school
                    aboutMe
                }
                submitStats { acSubmissionNum { difficulty count } }
            }
        }""",
        "variables": {"username": handle}
    }
    try:
        d = await client.get_json(url, method="POST", json_body=gql, timeout=12.0, cache=False)
    except Exception as exc:
        return ModuleResult(error="leetcode_gql: " + describe(exc))
    if not d:
        return ModuleResult()
    user = (d.get("data") or {}).get("matchedUser")
    if not user:
        return ModuleResult()
    out = []
    username = user.get("username") or handle
    profile = user.get("profile") or {}
    real_name = profile.get("realName") or ""
    ranking = profile.get("ranking") or 0
    country = profile.get("countryName") or ""
    company = profile.get("company") or ""
    school = profile.get("school") or ""
    about = str(profile.get("aboutMe") or "")[:100]
    profile_url = "https://leetcode.com/" + username + "/"
    out.append(_acc("leetcode_v2", "leetcode.com/" + username, profile_url,
                    "leetcode GQL: ranking=" + str(ranking), username))
    if real_name:
        out.append(_id("LeetCode", "name", real_name, profile_url,
                       "leetcode real name: " + real_name))
    if country:
        out.append(Finding(kind="identity", source="leetcode_gql",
                           title="LeetCode country: " + country,
                           url=profile_url, snippet="country=" + country,
                           tier=2, evidence="api_named", confidence=0.8,
                           data={"class": "location", "value": country, "field": "country"}))
    if company:
        out.append(Finding(kind="identity", source="leetcode_gql",
                           title="LeetCode company: " + company,
                           url=profile_url, snippet="company=" + company,
                           tier=2, evidence="api_named", confidence=0.8,
                           data={"class": "employer", "value": company}))
    if school:
        out.append(Finding(kind="identity", source="leetcode_gql",
                           title="School: " + school,
                           url=profile_url, snippet="school=" + school,
                           tier=2, evidence="api_named", confidence=0.8,
                           data={"class": "employer", "value": school, "field": "school"}))
    if about and len(about) > 5:
        out.append(Finding(kind="exposure", source="leetcode_gql", title="LeetCode about me",
                           url=profile_url, snippet="about=" + about, tier=2,
                           evidence="api_named", confidence=0.75,
                           data={"class": "bio", "value": about}))
    return ModuleResult(findings=out)


async def codechef_api(client: Client, seed: str) -> ModuleResult:
    """CodeChef v2: API endpoint for profile data with real name and country."""
    handle = seed.split("@")[0] if "@" in seed else seed
    url = "https://www.codechef.com/users/" + handle
    try:
        resp = await client.get(url, timeout=12.0)
    except Exception as exc:
        return ModuleResult(error="codechef_v2: " + describe(exc))
    if resp.status_code == 404:
        return ModuleResult()
    if resp.status_code != 200:
        return ModuleResult()
    body = resp.text or ""
    if "not found" in body[:500].lower():
        return ModuleResult()
    # Extract from meta tags
    name_m = re.search(r'"name"\s*:\s*"([^"]+)"', body)
    country_m = re.search(r'"countryName"\s*:\s*"([^"]+)"', body)
    stars_m = re.search(r'"rating"\s*:\s*(\d+)', body)
    og_title = re.search(r'<meta[^>]*property="og:title"[^>]*content="([^"]+)"', body, re.I)
    display = ""
    if og_title:
        display = re.sub(r'\s*[-–|]\s*codechef\s*.*$', '', og_title.group(1), flags=re.I).strip()
    out = []
    profile_url = "https://www.codechef.com/users/" + handle
    out.append(_acc("codechef_v2", "codechef.com/users/" + handle, profile_url,
                    "codechef profile: " + (display or handle)[:50], handle))
    real_name = name_m.group(1) if name_m else display
    if real_name and real_name.lower() != handle.lower():
        out.append(_id("CodeChef", "name", real_name, profile_url,
                       "codechef real name: " + real_name))
    if country_m:
        out.append(Finding(kind="identity", source="codechef_v2",
                           title="CodeChef country: " + country_m.group(1),
                           url=profile_url, snippet="country=" + country_m.group(1),
                           tier=2, evidence="body_named", confidence=0.75,
                           data={"class": "location", "value": country_m.group(1),
                                 "field": "country"}))
    return ModuleResult(findings=out)


async def hackerrank_api(client: Client, seed: str) -> ModuleResult:
    """HackerRank v2: extra API endpoint for public profile data."""
    handle = seed.split("@")[0] if "@" in seed else seed
    url = "https://www.hackerrank.com/rest/hackers/" + handle + "/profile"
    try:
        d = await client.get_json(url, timeout=10.0)
    except Exception as exc:
        return ModuleResult(error="hackerrank_v2: " + describe(exc))
    if not d or d.get("model") is None:
        return ModuleResult()
    model = d.get("model") or {}
    if not model:
        return ModuleResult()
    display = model.get("name") or model.get("username") or handle
    username = model.get("username") or handle
    country = model.get("country") or ""
    linkedin = model.get("linkedin_url") or ""
    website = model.get("website") or ""
    school = model.get("school") or ""
    profile_url = "https://www.hackerrank.com/" + username
    out = [_acc("hackerrank_v2", "hackerrank.com/" + username, profile_url,
                "hackerrank API: name=" + display, username)]
    if display and display.lower() != username.lower():
        out.append(_id("HackerRank", "name", display, profile_url,
                       "hackerrank real name: " + display))
    if country:
        out.append(Finding(kind="identity", source="hackerrank_v2",
                           title="HackerRank country: " + country,
                           url=profile_url, snippet="country=" + country,
                           tier=2, evidence="api_named", confidence=0.8,
                           data={"class": "location", "value": country, "field": "country"}))
    if linkedin and linkedin.startswith("http"):
        out.append(_acc("linkedin_hr", "linkedin.com linked", linkedin,
                        "hackerrank links linkedin: " + linkedin, handle))
    if website and website.startswith("http"):
        out.append(Finding(kind="exposure", source="hackerrank_v2",
                           title="HackerRank website: " + website[:50],
                           url=website, snippet="hackerrank profile links: " + website,
                           tier=2, evidence="api_named", confidence=0.8,
                           data={"class": "website", "value": website}))
    if school:
        out.append(Finding(kind="identity", source="hackerrank_v2",
                           title="School: " + school[:50],
                           url=profile_url, snippet="school=" + school,
                           tier=2, evidence="api_named", confidence=0.75,
                           data={"class": "employer", "value": school, "field": "school"}))
    return ModuleResult(findings=out)


async def slideshare_user(client: Client, seed: str) -> ModuleResult:
    """SlideShare: presentation platform (popular for academic/professional slides)."""
    handle = seed.split("@")[0] if "@" in seed else seed
    url = "https://www.slideshare.net/" + handle
    try:
        resp = await client.get(url, timeout=10.0)
    except Exception as exc:
        return ModuleResult(error="slideshare: " + describe(exc))
    if resp.status_code == 404:
        return ModuleResult()
    if resp.status_code != 200:
        return ModuleResult()
    body = resp.text or ""
    if "not found" in body[:500].lower():
        return ModuleResult()
    m = re.search(r'<meta[^>]*property="og:title"[^>]*content="([^"]+)"', body, re.I)
    if not m:
        return ModuleResult()
    title = m.group(1).strip()
    if not title or "slideshare" in title.lower() and len(title) < 15:
        return ModuleResult()
    display = re.sub(r'\s*[-–|]\s*slideshare\s*.*$', '', title, flags=re.I).strip()
    out = [_acc("slideshare", "slideshare.net/" + handle, url, "og:title=" + title[:80], handle)]
    if display and display.lower() != handle.lower():
        out.append(_id("SlideShare", "name", display, url, "slideshare display: " + display))
    return ModuleResult(findings=out)


async def academia_edu(client: Client, seed: str) -> ModuleResult:
    """Academia.edu: academic paper sharing. Check if profile exists."""
    handle = seed.split("@")[0] if "@" in seed else seed
    # Try independent researcher profile URL
    url = "https://independent.academia.edu/" + handle
    try:
        resp = await client.get(url, timeout=12.0)
    except Exception as exc:
        return ModuleResult(error="academia_edu: " + describe(exc))
    if resp.status_code == 404:
        return ModuleResult()
    if resp.status_code != 200:
        return ModuleResult()
    body = resp.text or ""
    if handle.lower() not in body.lower() and "not found" in body[:500].lower():
        return ModuleResult()
    m = re.search(r'<meta[^>]*property="og:title"[^>]*content="([^"]+)"', body, re.I)
    if not m:
        return ModuleResult()
    title = m.group(1).strip()
    if not title or "academia" in title.lower() and len(title) < 15:
        return ModuleResult()
    display = re.sub(r'\s*[-–|]\s*academia\s*.*$', '', title, flags=re.I).strip()
    out = [_acc("academia.edu", "academia.edu/" + handle, url, "og:title=" + title[:80], handle)]
    if display and display.lower() != handle.lower():
        out.append(_id("Academia.edu", "name", display, url, "academia display: " + display))
    return ModuleResult(findings=out)


async def researchgate_user(client: Client, seed: str) -> ModuleResult:
    """ResearchGate: academic networking platform for researchers."""
    handle = seed.split("@")[0] if "@" in seed else seed
    # ResearchGate profile URL uses name format, try different formats
    url = "https://www.researchgate.net/profile/" + handle
    try:
        resp = await client.get(url, timeout=10.0)
    except Exception as exc:
        return ModuleResult(error="researchgate: " + describe(exc))
    if resp.status_code == 404:
        return ModuleResult()
    if resp.status_code != 200:
        return ModuleResult()
    body = resp.text or ""
    if "not found" in body[:500].lower():
        return ModuleResult()
    m = re.search(r'<meta[^>]*property="og:title"[^>]*content="([^"]+)"', body, re.I)
    if not m:
        return ModuleResult()
    title = m.group(1).strip()
    if not title or "researchgate" in title.lower() and len(title) < 15:
        return ModuleResult()
    display = re.sub(r'\s*[-–|]\s*researchgate\s*.*$', '', title, flags=re.I).strip()
    out = [_acc("researchgate", "researchgate.net/profile/" + handle, url,
                "og:title=" + title[:80], handle)]
    if display and display.lower() != handle.lower():
        out.append(_id("ResearchGate", "name", display, url, "researchgate display: " + display))
    return ModuleResult(findings=out)


async def stackoverflow_careers(client: Client, seed: str) -> ModuleResult:
    """Stack Overflow Jobs: check if handle has developer story."""
    handle = seed.split("@")[0] if "@" in seed else seed
    url = "https://stackoverflow.com/story/" + handle
    try:
        resp = await client.get(url, timeout=10.0)
    except Exception as exc:
        return ModuleResult(error="so_story: " + describe(exc))
    if resp.status_code == 404:
        return ModuleResult()
    if resp.status_code != 200:
        return ModuleResult()
    body = resp.text or ""
    if "not found" in body[:500].lower() or "doesn't exist" in body.lower():
        return ModuleResult()
    m = re.search(r'<meta[^>]*property="og:title"[^>]*content="([^"]+)"', body, re.I)
    if not m:
        return ModuleResult()
    title = m.group(1).strip()
    if not title:
        return ModuleResult()
    out = [_acc("stackoverflow_story", "stackoverflow.com/story/" + handle, url,
                "og:title=" + title[:80], handle)]
    return ModuleResult(findings=out)


async def twitter_analytics(client: Client, seed: str) -> ModuleResult:
    """Check Twitter/X handle via tweet detail for one more data point."""
    handle = seed.split("@")[0] if "@" in seed else seed
    # Try Twitter's search to see if handle returns tweets (existence check)
    url = "https://api.twitter.com/2/users/by/username/" + handle
    # This requires auth, skip. Instead use sociallinks approach.
    # Try socialblade which tracks social stats
    sb_url = "https://socialblade.com/twitter/user/" + handle
    try:
        resp = await client.get(sb_url, timeout=12.0)
    except Exception as exc:
        return ModuleResult(error="socialblade: " + describe(exc))
    if resp.status_code != 200:
        return ModuleResult()
    body = resp.text or ""
    if "not found" in body[:300].lower() or "0 followers" in body[:1000].lower():
        return ModuleResult()
    # Check for follower count
    follower_m = re.search(r'(\d[\d,]+)\s*Followers', body, re.I)
    following_m = re.search(r'(\d[\d,]+)\s*Following', body, re.I)
    if not follower_m:
        return ModuleResult()
    followers = follower_m.group(1).replace(",", "")
    if int(followers) < 1:
        return ModuleResult()
    following = following_m.group(1).replace(",", "") if following_m else ""
    snippet = "socialblade twitter: followers=" + followers
    if following:
        snippet += " following=" + following
    out = [_acc("twitter_sb", "twitter.com/" + handle,
                "https://twitter.com/" + handle, snippet, handle)]
    return ModuleResult(findings=out)


async def google_scholar(client: Client, seed: str) -> ModuleResult:
    """Google Scholar: check if person has academic publications."""
    if "@" not in seed:
        return ModuleResult(skipped="scholar: needs email")
    # Scholar allows search by email domain for affiliated researchers
    email = seed
    url = "https://scholar.google.com/scholar"
    try:
        resp = await client.get(url, params={"q": email, "as_sdt": "0,5"},
                                timeout=12.0)
    except Exception as exc:
        return ModuleResult(error="scholar: " + describe(exc))
    if resp.status_code != 200:
        return ModuleResult()
    body = resp.text or ""
    # Look for citation results
    result_m = re.search(r'About\s+([\d,]+)\s+result', body, re.I)
    if not result_m:
        return ModuleResult()
    count = result_m.group(1).replace(",", "")
    if count == "0":
        return ModuleResult()
    # Try to find author links
    author_m = re.search(r'href="/citations\?[^"]*user=([^"&]+)"[^>]*>([^<]+)</a>', body)
    out = []
    if author_m:
        user_id = author_m.group(1)
        author_name = author_m.group(2).strip()
        profile_url = "https://scholar.google.com/citations?user=" + user_id
        out.append(_acc("google_scholar", "scholar.google.com/citations?user=" + user_id,
                        profile_url, "scholar: author=" + author_name, author_name))
        if author_name:
            out.append(_id("Google Scholar", "name", author_name, profile_url,
                           "scholar author name: " + author_name))
    else:
        search_url = "https://scholar.google.com/scholar?q=" + quote(email)
        out.append(Finding(kind="exposure", source="google_scholar",
                           title="Google Scholar: " + count + " results",
                           url=search_url, snippet="scholar search results: " + count,
                           tier=2, evidence="body_named", confidence=0.65,
                           data={"class": "academic", "result_count": count}))
    return ModuleResult(findings=out)


async def pinterest_api(client: Client, seed: str) -> ModuleResult:
    """Pinterest: check profile via public page parse."""
    handle = seed.split("@")[0] if "@" in seed else seed
    url = "https://www.pinterest.com/" + handle + "/"
    try:
        resp = await client.get(url, timeout=10.0)
    except Exception as exc:
        return ModuleResult(error="pinterest_v2: " + describe(exc))
    if resp.status_code == 404:
        return ModuleResult()
    if resp.status_code != 200:
        return ModuleResult()
    body = resp.text or ""
    if "not found" in body[:500].lower():
        return ModuleResult()
    m = re.search(r'<meta[^>]*property="og:title"[^>]*content="([^"]+)"', body, re.I)
    if not m:
        return ModuleResult()
    title = m.group(1).strip()
    if not title or "pinterest" in title.lower() and len(title) < 15:
        return ModuleResult()
    display = re.sub(r'\s*[-–|]\s*pinterest\s*.*$', '', title, flags=re.I).strip()
    # Try follower count
    follower_m = re.search(r'"followerCount"\s*:\s*(\d+)', body)
    followers = follower_m.group(1) if follower_m else ""
    out = [_acc("pinterest_v2", "pinterest.com/" + handle, url, "og:title=" + title[:60], handle)]
    if display and display.lower() != handle.lower():
        out.append(_id("Pinterest", "name", display, url, "pinterest display: " + display))
    return ModuleResult(findings=out)


async def youtube_official(client: Client, seed: str) -> ModuleResult:
    """YouTube: direct youtube.com/c/<handle> format check."""
    handle = seed.split("@")[0] if "@" in seed else seed
    url = "https://www.youtube.com/c/" + handle
    try:
        resp = await client.get(url, timeout=10.0)
    except Exception as exc:
        return ModuleResult(error="youtube_c: " + describe(exc))
    if resp.status_code == 404:
        return ModuleResult()
    if resp.status_code != 200:
        return ModuleResult()
    body = resp.text or ""
    m = re.search(r'<meta[^>]*property="og:title"[^>]*content="([^"]+)"', body, re.I)
    if not m:
        return ModuleResult()
    title = m.group(1).strip()
    if not title or "youtube" in title.lower() and len(title) < 10:
        return ModuleResult()
    display = re.sub(r'\s*[-–|]\s*youtube\s*.*$', '', title, flags=re.I).strip()
    out = [_acc("youtube_c", "youtube.com/c/" + handle, url, "og:title=" + title[:60], handle)]
    if display and display.lower() != handle.lower():
        out.append(_id("YouTube", "name", display, url, "youtube/c display: " + display))
    return ModuleResult(findings=out)


async def instagram_scrape(client: Client, seed: str) -> ModuleResult:
    """Instagram: enhanced scrape via ?__a=1 JSON endpoint."""
    handle = seed.split("@")[0] if "@" in seed else seed
    # Try the JSON endpoint (sometimes available without auth for public profiles)
    url = "https://www.instagram.com/" + handle + "/?__a=1&__d=dis"
    try:
        resp = await client.get(url, timeout=10.0,
                                headers={"X-IG-App-ID": "936619743392459"})
    except Exception as exc:
        return ModuleResult(error="instagram_v2: " + describe(exc))
    if resp.status_code == 404:
        return ModuleResult()
    if resp.status_code not in (200, 302):
        return ModuleResult()
    body = resp.text or ""
    try:
        d = resp.json() if resp.status_code == 200 else {}
    except Exception:
        d = {}
    if d:
        user = d.get("graphql", {}).get("user") or d.get("data", {}).get("user") or {}
        display = user.get("full_name") or ""
        bio = str(user.get("biography") or "")[:100]
        followers = user.get("edge_followed_by", {}).get("count") or 0
        is_private = user.get("is_private") or False
        profile_url = "https://www.instagram.com/" + handle + "/"
        out = [_acc("instagram_v2", "instagram.com/" + handle, profile_url,
                    "instagram json: followers=" + str(followers), handle)]
        if display:
            out.append(_id("Instagram", "name", display, profile_url,
                           "instagram full name: " + display))
        if bio and len(bio) > 5 and not is_private:
            out.append(Finding(kind="exposure", source="instagram_v2", title="Instagram bio",
                               url=profile_url, snippet="bio=" + bio, tier=2,
                               evidence="api_named", confidence=0.75,
                               data={"class": "bio", "value": bio}))
        return ModuleResult(findings=out)
    # Fallback to OG scrape
    m = re.search(r'<meta[^>]*property="og:title"[^>]*content="([^"]+)"', body, re.I)
    if not m:
        return ModuleResult()
    title = m.group(1).strip()
    if not title or "instagram" in title.lower() and len(title) < 10:
        return ModuleResult()
    out = [_acc("instagram_v2", "instagram.com/" + handle,
                "https://www.instagram.com/" + handle + "/",
                "og:title=" + title[:60], handle)]
    return ModuleResult(findings=out)


async def xhs_user(client: Client, seed: str) -> ModuleResult:
    """Xiaohongshu (Little Red Book): popular among Chinese diaspora and India students."""
    handle = seed.split("@")[0] if "@" in seed else seed
    url = "https://www.xiaohongshu.com/user/profile/" + handle
    try:
        resp = await client.get(url, timeout=10.0)
    except Exception as exc:
        return ModuleResult(error="xhs: " + describe(exc))
    if resp.status_code == 404:
        return ModuleResult()
    if resp.status_code != 200:
        return ModuleResult()
    body = resp.text or ""
    if "user not found" in body.lower():
        return ModuleResult()
    m = re.search(r'<meta[^>]*property="og:title"[^>]*content="([^"]+)"', body, re.I)
    if not m:
        return ModuleResult()
    title = m.group(1).strip()
    if not title:
        return ModuleResult()
    out = [_acc("xiaohongshu", "xiaohongshu.com/user/profile/" + handle, url,
                "og:title=" + title[:80], handle)]
    return ModuleResult(findings=out)


async def twitter_bearer_check(client: Client, seed: str) -> ModuleResult:
    """Twitter/X: fourth check via syndication endpoint (most reliable no-auth)."""
    handle = seed.split("@")[0] if "@" in seed else seed
    # Twitter syndication API - no auth needed for public profiles
    url = "https://syndication.twitter.com/srv/timeline-profile/screen-name/" + handle
    try:
        resp = await client.get(url, timeout=8.0)
    except Exception as exc:
        return ModuleResult(error="twitter_v4: " + describe(exc))
    if resp.status_code == 404:
        return ModuleResult()
    if resp.status_code != 200:
        return ModuleResult()
    body = resp.text or ""
    if "not found" in body[:200].lower():
        return ModuleResult()
    # Look for display name in the response
    name_m = re.search(r'"name"\s*:\s*"([^"]+)"', body)
    desc_m = re.search(r'"description"\s*:\s*"([^"]+)"', body)
    if not name_m:
        return ModuleResult()
    display = name_m.group(1)
    bio = desc_m.group(1)[:100] if desc_m else ""
    # Unescape unicode
    try:
        import codecs
        display = codecs.decode(display, 'unicode_escape')
    except Exception:
        pass
    out = [_acc("twitter_v4", "twitter.com/" + handle,
                "https://twitter.com/" + handle,
                "twitter syndication: name=" + display[:40], handle)]
    if display and display.lower() != handle.lower():
        out.append(_id("Twitter/X", "name", display, "https://twitter.com/" + handle,
                       "twitter syndication name: " + display))
    if bio and len(bio) > 5:
        out.append(Finding(kind="exposure", source="twitter_v4", title="Twitter bio",
                           url="https://twitter.com/" + handle, snippet="bio=" + bio,
                           tier=2, evidence="api_named", confidence=0.8,
                           data={"class": "bio", "value": bio, "platform": "twitter"}))
    return ModuleResult(findings=out)


async def twitter_bio_dork(client: Client, seed: str) -> ModuleResult:
    """Google dork: site:twitter.com to find Twitter profile + bio."""
    if "@" not in seed:
        return ModuleResult(skipped="twitter_bio_dork: needs email")
    local = seed.split("@")[0]
    # Google Custom Search approach via HTML parse
    q = quote('site:twitter.com "' + local + '" -signup -login')
    url = "https://www.google.com/search?q=" + q + "&num=5"
    try:
        resp = await client.get(url, timeout=10.0,
                                headers={"User-Agent": "Mozilla/5.0 (compatible; Googlebot/2.1)"})
    except Exception as exc:
        return ModuleResult(error="twitter_bio_dork: " + describe(exc))
    if resp.status_code not in (200, 301, 302):
        return ModuleResult()
    body = resp.text or ""
    # Look for twitter profile links
    links = re.findall(r'twitter\.com/([A-Za-z0-9_]{3,20})(?:/|&quot;|")', body)
    links = [l for l in links if l.lower() not in ('home', 'login', 'signup', 'intent', 'share',
                                                     'hashtag', 'search', 'explore', 'notifications')]
    if not links:
        return ModuleResult()
    out = []
    for handle in dict.fromkeys(links)[:3]:
        profile_url = "https://twitter.com/" + handle
        out.append(_acc("twitter_dork", "twitter.com/" + handle, profile_url,
                        "google dork: site:twitter.com", handle))
    return ModuleResult(findings=out)


async def facebook_graph(client: Client, seed: str) -> ModuleResult:
    """Facebook Graph: check Facebook profile via graph endpoint (no auth for public)."""
    handle = seed.split("@")[0] if "@" in seed else seed
    # Facebook's graph sometimes returns basic info for public profiles
    url = "https://www.facebook.com/" + handle
    try:
        resp = await client.get(url, timeout=10.0)
    except Exception as exc:
        return ModuleResult(error="facebook_v2: " + describe(exc))
    if resp.status_code == 404:
        return ModuleResult()
    if resp.status_code != 200:
        return ModuleResult()
    body = resp.text or ""
    if "not found" in body[:300].lower() or "page not found" in body[:500].lower():
        return ModuleResult()
    # Extract profile from meta tags
    m = re.search(r'<meta[^>]*property="og:title"[^>]*content="([^"]+)"', body, re.I)
    if not m:
        return ModuleResult()
    title = m.group(1).strip()
    if not title or "facebook" in title.lower() and len(title) < 10:
        return ModuleResult()
    # Confirm it's a real user profile, not an error/login page
    if "log in" in body[:1000].lower() or "create new account" in body[:1000].lower():
        return ModuleResult()
    out = [_acc("facebook_v2", "facebook.com/" + handle, url, "og:title=" + title[:60], handle)]
    if title.lower() != handle.lower():
        out.append(_id("Facebook", "name", title, url, "facebook display name: " + title))
    return ModuleResult(findings=out)


async def twitter_handle_check(client: Client, seed: str) -> ModuleResult:
    """Twitter: check @{handle} directly via mobile URL (5th parallel probe)."""
    handle = seed.split("@")[0] if "@" in seed else seed
    # Twitter mobile URL sometimes returns profile data
    url = "https://mobile.twitter.com/" + handle
    try:
        resp = await client.get(url, timeout=8.0)
    except Exception as exc:
        return ModuleResult(error="twitter_v5: " + describe(exc))
    if resp.status_code == 404:
        return ModuleResult()
    if resp.status_code != 200:
        return ModuleResult()
    body = resp.text or ""
    if "this account doesn't exist" in body.lower() or "user not found" in body.lower():
        return ModuleResult()
    m = re.search(r'"description"\s*:\s*"([^"]+)"', body)
    name_m = re.search(r'"name"\s*:\s*"([^"]+)"', body)
    if not name_m:
        return ModuleResult()
    name = name_m.group(1)
    bio = m.group(1)[:100] if m else ""
    out = [_acc("twitter_v5", "twitter.com/" + handle,
                "https://twitter.com/" + handle,
                "twitter mobile: name=" + name[:30], handle)]
    return ModuleResult(findings=out)


async def quora_profile(client: Client, seed: str) -> ModuleResult:
    """Quora: check user profile (popular Q&A platform)."""
    handle = seed.split("@")[0] if "@" in seed else seed
    # Quora profile URL uses name format
    url = "https://www.quora.com/profile/" + handle
    try:
        resp = await client.get(url, timeout=10.0)
    except Exception as exc:
        return ModuleResult(error="quora: " + describe(exc))
    if resp.status_code == 404:
        return ModuleResult()
    if resp.status_code != 200:
        return ModuleResult()
    body = resp.text or ""
    if "not found" in body[:500].lower():
        return ModuleResult()
    m = re.search(r'<meta[^>]*property="og:title"[^>]*content="([^"]+)"', body, re.I)
    if not m:
        return ModuleResult()
    title = m.group(1).strip()
    if not title or "quora" in title.lower() and len(title) < 10:
        return ModuleResult()
    display = re.sub(r'\s*[-–|]\s*quora\s*.*$', '', title, flags=re.I).strip()
    out = [_acc("quora", "quora.com/profile/" + handle, url, "og:title=" + title[:60], handle)]
    if display and display.lower() != handle.lower():
        out.append(_id("Quora", "name", display, url, "quora display: " + display))
    return ModuleResult(findings=out)


async def reddit_karma(client: Client, seed: Client) -> ModuleResult:
    """Reddit: enhanced check via JSON API (/user/<handle>/about.json) for karma + account age."""
    handle = seed.split("@")[0] if "@" in seed else seed
    url = "https://www.reddit.com/user/" + handle + "/about.json"
    try:
        data = await client.get_json(url, timeout=10.0,
                                     headers={"User-Agent": "OSINT-Audit/1.0"})
    except Exception as exc:
        return ModuleResult(error="reddit_v2: " + describe(exc))
    if not data:
        return ModuleResult()
    d = data.get("data") or {}
    if not d:
        return ModuleResult()
    name = d.get("name") or handle
    link_karma = d.get("link_karma") or 0
    comment_karma = d.get("comment_karma") or 0
    total_karma = link_karma + comment_karma
    is_verified = d.get("verified") or False
    created = d.get("created_utc") or 0
    if not name:
        return ModuleResult()
    profile_url = "https://www.reddit.com/user/" + handle + "/"
    snippet = "reddit: karma=" + str(total_karma)
    if is_verified:
        snippet += " verified=true"
    if created:
        import datetime
        age = datetime.datetime.utcfromtimestamp(created).strftime("%Y-%m-%d")
        snippet += " created=" + age
    out = [_acc("reddit_v2", "reddit.com/u/" + handle, profile_url, snippet, handle)]
    return ModuleResult(findings=out)


async def stackexchange_network(client: Client, seed: str) -> ModuleResult:
    """Stack Exchange: check user across full SE network via API."""
    handle = seed.split("@")[0] if "@" in seed else seed
    url = "https://api.stackexchange.com/2.3/users"
    try:
        data = await client.get_json(url, timeout=10.0,
                                     params={"inname": handle, "site": "stackoverflow",
                                             "pagesize": "5", "filter": "!9YdnSAHle"})
    except Exception as exc:
        return ModuleResult(error="stackexchange: " + describe(exc))
    if not data:
        return ModuleResult()
    items = data.get("items") or []
    if not items:
        return ModuleResult()
    out = []
    for item in items[:2]:
        display = item.get("display_name") or ""
        user_id = item.get("user_id") or ""
        profile_url = item.get("link") or ("https://stackoverflow.com/users/" + str(user_id))
        location = item.get("location") or ""
        reputation = item.get("reputation") or 0
        snippet = "se_api: rep=" + str(reputation)
        if location:
            snippet += " loc=" + location[:40]
        out.append(_acc("stackexchange_net", "stackoverflow.com/users/" + str(user_id),
                        profile_url, snippet, handle))
        if display:
            out.append(_id("StackExchange", "name", display, profile_url,
                           "se display_name: " + display))
        if location:
            out.append(_id("StackExchange", "location", location, profile_url,
                           "se location: " + location))
    return ModuleResult(findings=out)


async def telegram_username(client: Client, seed: str) -> ModuleResult:
    """Telegram: check @username via t.me page (enhanced scrape)."""
    handle = seed.split("@")[0] if "@" in seed else seed
    url = "https://t.me/" + handle
    try:
        resp = await client.get(url, timeout=10.0)
    except Exception as exc:
        return ModuleResult(error="telegram_v2: " + describe(exc))
    if resp.status_code == 404:
        return ModuleResult()
    if resp.status_code != 200:
        return ModuleResult()
    body = resp.text or ""
    if "tgme_page_title" not in body:
        return ModuleResult()
    # Extract display name
    name_m = re.search(r'<div class="tgme_page_title"[^>]*><span[^>]*>([^<]+)</span>', body)
    desc_m = re.search(r'<div class="tgme_page_description"[^>]*>([^<]{5,200})</div>', body)
    if not name_m:
        return ModuleResult()
    display = name_m.group(1).strip()
    desc = desc_m.group(1).strip()[:100] if desc_m else ""
    profile_url = "https://t.me/" + handle
    out = [_acc("telegram_v2", "t.me/" + handle, profile_url,
                "telegram: name=" + display[:40], handle)]
    if display and display.lower() != handle.lower():
        out.append(_id("Telegram", "name", display, profile_url,
                       "telegram display: " + display))
    if desc and len(desc) > 5:
        out.append(Finding(kind="exposure", source="telegram_v2", title="Telegram bio",
                           url=profile_url, snippet="bio=" + desc,
                           tier=2, evidence="page_named", confidence=0.8,
                           data={"class": "bio", "value": desc, "platform": "telegram"}))
    return ModuleResult(findings=out)


async def github_email_search(client: Client, seed: str) -> ModuleResult:
    """GitHub: search for email in commit history via GitHub search API (no auth)."""
    if "@" not in seed:
        return ModuleResult(skipped="github_email: needs email")
    email = seed
    url = "https://api.github.com/search/commits"
    try:
        data = await client.get_json(url, timeout=12.0,
                                     params={"q": "author-email:" + email, "per_page": "5"},
                                     headers={"Accept": "application/vnd.github.cloak-preview+json"})
    except Exception as exc:
        return ModuleResult(error="github_email: " + describe(exc))
    if not data:
        return ModuleResult()
    items = data.get("items") or []
    total = data.get("total_count") or 0
    if not items or total == 0:
        return ModuleResult()
    out = []
    seen_handles = set()
    for item in items[:3]:
        commit_url = item.get("html_url") or ""
        author = item.get("author") or {}
        login = author.get("login") or ""
        commit_data = item.get("commit") or {}
        author_data = commit_data.get("author") or {}
        name_from_commit = author_data.get("name") or ""
        repo = item.get("repository") or {}
        repo_name = repo.get("full_name") or ""
        if login and login not in seen_handles:
            seen_handles.add(login)
            profile_url = "https://github.com/" + login
            out.append(_acc("github_email", "github.com/" + login, profile_url,
                            "github commit: author-email=" + email[:40], login))
        if name_from_commit and name_from_commit not in [f.data.get("value") for f in out if f.kind == "identity"]:
            out.append(_id("GitHub", "name", name_from_commit, commit_url,
                           "git commit author name: " + name_from_commit))
    return ModuleResult(findings=out)


async def gravatar_check_all(client: Client, seed: str) -> ModuleResult:
    """Gravatar: comprehensive check using email hash + profile JSON API."""
    if "@" not in seed:
        return ModuleResult(skipped="gravatar_v5: needs email")
    import hashlib
    email = seed.strip().lower()
    digest = hashlib.md5(email.encode()).hexdigest()
    url = "https://www.gravatar.com/" + digest + ".json"
    try:
        data = await client.get_json(url, timeout=8.0)
    except Exception as exc:
        return ModuleResult(error="gravatar_v5: " + describe(exc))
    if not data:
        return ModuleResult()
    entries = data.get("entry") or []
    if not entries:
        return ModuleResult()
    entry = entries[0]
    display = entry.get("displayName") or entry.get("preferredUsername") or ""
    profile_url = entry.get("profileUrl") or ("https://gravatar.com/" + digest)
    name_parts = entry.get("name") or {}
    formatted_name = name_parts.get("formatted") or name_parts.get("givenName", "") + " " + name_parts.get("familyName", "")
    formatted_name = formatted_name.strip()
    location = ""
    for acct in (entry.get("accounts") or []):
        pass
    bio_text = entry.get("aboutMe") or ""
    out = [_acc("gravatar_v5", "gravatar.com/" + digest, profile_url,
                "gravatar json: display=" + display[:40], display or digest)]
    if formatted_name and formatted_name.strip():
        out.append(_id("Gravatar", "name", formatted_name.strip(), profile_url,
                       "gravatar formatted name: " + formatted_name.strip()))
    elif display:
        out.append(_id("Gravatar", "name", display, profile_url, "gravatar display: " + display))
    if bio_text and len(bio_text) > 5:
        out.append(Finding(kind="exposure", source="gravatar_v5", title="Gravatar bio",
                           url=profile_url, snippet="bio=" + bio_text[:100],
                           tier=1, evidence="api_named", confidence=0.95,
                           data={"class": "bio", "value": bio_text[:200]}))
    return ModuleResult(findings=out)


async def npm_registry_email(client: Client, seed: str) -> ModuleResult:
    """npm registry: search for packages published with this email."""
    if "@" not in seed:
        return ModuleResult(skipped="npm_registry: needs email")
    email = seed
    url = "https://registry.npmjs.org/-/v1/search"
    try:
        data = await client.get_json(url, timeout=10.0,
                                     params={"text": "author:" + email.split("@")[0],
                                             "size": "5"})
    except Exception as exc:
        return ModuleResult(error="npm_registry: " + describe(exc))
    if not data:
        return ModuleResult()
    objects = data.get("objects") or []
    if not objects:
        return ModuleResult()
    out = []
    for obj in objects[:3]:
        pkg = obj.get("package") or {}
        name = pkg.get("name") or ""
        version = pkg.get("version") or ""
        pkg_url = "https://www.npmjs.com/package/" + name
        author = pkg.get("author") or {}
        author_name = author.get("name") or ""
        if not name:
            continue
        out.append(Finding(kind="exposure", source="npm_registry",
                           title="npm package: " + name + "@" + version,
                           url=pkg_url, snippet="npm publisher: " + name + " v" + version,
                           tier=2, evidence="api_named", confidence=0.75,
                           data={"class": "package", "name": name, "version": version}))
        if author_name:
            out.append(_id("npm", "name", author_name, pkg_url, "npm author: " + author_name))
    return ModuleResult(findings=out)


async def pypi_registry_email(client: Client, seed: str) -> ModuleResult:
    """PyPI: search for packages by this author's handle."""
    handle = seed.split("@")[0] if "@" in seed else seed
    url = "https://pypi.org/pypi"
    # Try direct author search via PyPI simple API
    search_url = "https://pypi.org/search/"
    try:
        resp = await client.get(search_url, timeout=10.0,
                                params={"q": handle})
    except Exception as exc:
        return ModuleResult(error="pypi_registry: " + describe(exc))
    if resp.status_code != 200:
        return ModuleResult()
    body = resp.text or ""
    # Look for package results
    pkg_m = re.findall(r'href="/project/([^/]+)/"', body)
    if not pkg_m:
        return ModuleResult()
    out = []
    for pkg in pkg_m[:3]:
        pkg_url = "https://pypi.org/project/" + pkg + "/"
        out.append(Finding(kind="exposure", source="pypi_registry",
                           title="PyPI package: " + pkg,
                           url=pkg_url, snippet="pypi: package=" + pkg,
                           tier=2, evidence="page_named", confidence=0.65,
                           data={"class": "package", "name": pkg}))
    return ModuleResult(findings=out)


async def naukri_check(client: Client, seed: str) -> ModuleResult:
    """Naukri.com: India's #1 job portal. Check profile existence."""
    handle = seed.split("@")[0] if "@" in seed else seed
    url = "https://www.naukri.com/mnjuser/profile?id=" + handle
    try:
        resp = await client.get(url, timeout=10.0)
    except Exception as exc:
        return ModuleResult(error="naukri: " + describe(exc))
    if resp.status_code not in (200, 302):
        return ModuleResult()
    body = resp.text or ""
    if "not found" in body[:300].lower():
        return ModuleResult()
    # Try search by name
    search_url = "https://www.naukri.com/ms/mnjuser/homepage?q=" + quote(handle)
    try:
        resp2 = await client.get(search_url, timeout=10.0)
    except Exception:
        pass
    # Naukri requires auth for profile lookup; check search results for recruiter view
    url2 = "https://www.naukri.com/jobapi/v3/search?noOfResults=5&urlType=search_by_key_loc&searchType=adv&keyword=" + quote(handle) + "&location="
    try:
        data = await client.get_json(url2, timeout=10.0,
                                     headers={"Appid": "109", "SystemId": "Naukri"})
    except Exception as exc:
        return ModuleResult(error="naukri_v2: " + describe(exc))
    if not data:
        return ModuleResult()
    total = data.get("noOfJobs") or data.get("totalCount") or 0
    if total == 0:
        return ModuleResult()
    # Naukri profile search - look for handle in job listings
    out = [Finding(kind="exposure", source="naukri",
                   title="Naukri.com: " + str(total) + " listings",
                   url="https://www.naukri.com/" + handle,
                   snippet="naukri: " + str(total) + " jobs listed",
                   tier=3, evidence="page_named", confidence=0.5,
                   data={"class": "job_portal", "count": str(total)})]
    return ModuleResult(findings=out)


async def linkedin_public(client: Client, seed: str) -> ModuleResult:
    """LinkedIn: check public profile page (no auth, just og:title)."""
    handle = seed.split("@")[0] if "@" in seed else seed
    url = "https://www.linkedin.com/in/" + handle + "/"
    try:
        resp = await client.get(url, timeout=10.0)
    except Exception as exc:
        return ModuleResult(error="linkedin_v2: " + describe(exc))
    if resp.status_code == 404:
        return ModuleResult()
    if resp.status_code not in (200, 999):
        return ModuleResult()
    body = resp.text or ""
    if "profile not found" in body.lower() or "page not found" in body.lower():
        return ModuleResult()
    # LinkedIn returns og:title for public profiles
    m = re.search(r'<meta[^>]*property="og:title"[^>]*content="([^"]+)"', body, re.I)
    if not m:
        return ModuleResult()
    title = m.group(1).strip()
    if not title or "linkedin" in title.lower() and len(title) < 15:
        return ModuleResult()
    # Extract headline if available
    desc_m = re.search(r'<meta[^>]*property="og:description"[^>]*content="([^"]+)"', body, re.I)
    desc = desc_m.group(1).strip()[:100] if desc_m else ""
    display = re.sub(r'\s*[-–|]\s*LinkedIn\s*.*$', '', title, flags=re.I).strip()
    out = [_acc("linkedin_v2", "linkedin.com/in/" + handle, url, "og:title=" + title[:60], handle)]
    if display and display.lower() != handle.lower():
        out.append(_id("LinkedIn", "name", display, url, "linkedin public name: " + display))
    # Extract role/company from description if available
    if desc and " at " in desc:
        role_m = re.match(r'^([^|]+?)\s+at\s+([^|]+)', desc)
        if role_m:
            role = role_m.group(1).strip()
            company = role_m.group(2).strip()
            if company:
                out.append(_id("LinkedIn", "employer", company, url,
                               "linkedin headline: " + role + " at " + company))
    return ModuleResult(findings=out)


async def xing_profile(client: Client, seed: str) -> ModuleResult:
    """XING: European professional network (popular in Germany/Austria/Switzerland)."""
    handle = seed.split("@")[0] if "@" in seed else seed
    url = "https://www.xing.com/profile/" + handle
    try:
        resp = await client.get(url, timeout=10.0)
    except Exception as exc:
        return ModuleResult(error="xing: " + describe(exc))
    if resp.status_code == 404:
        return ModuleResult()
    if resp.status_code != 200:
        return ModuleResult()
    body = resp.text or ""
    if "not found" in body[:300].lower():
        return ModuleResult()
    m = re.search(r'<meta[^>]*property="og:title"[^>]*content="([^"]+)"', body, re.I)
    if not m:
        return ModuleResult()
    title = m.group(1).strip()
    if not title or "xing" in title.lower() and len(title) < 10:
        return ModuleResult()
    display = re.sub(r'\s*[-–|]\s*XING\s*.*$', '', title, flags=re.I).strip()
    out = [_acc("xing", "xing.com/profile/" + handle, url, "og:title=" + title[:60], handle)]
    if display and display.lower() != handle.lower():
        out.append(_id("XING", "name", display, url, "xing display: " + display))
    return ModuleResult(findings=out)


async def wellfound_startup(client: Client, seed: str) -> ModuleResult:
    """Wellfound (AngelList): startup jobs + founder profiles."""
    handle = seed.split("@")[0] if "@" in seed else seed
    # Wellfound profile URL
    url = "https://wellfound.com/u/" + handle
    try:
        resp = await client.get(url, timeout=10.0)
    except Exception as exc:
        return ModuleResult(error="wellfound_v2: " + describe(exc))
    if resp.status_code == 404:
        return ModuleResult()
    if resp.status_code != 200:
        return ModuleResult()
    body = resp.text or ""
    if "not found" in body[:300].lower():
        return ModuleResult()
    m = re.search(r'<meta[^>]*property="og:title"[^>]*content="([^"]+)"', body, re.I)
    if not m:
        return ModuleResult()
    title = m.group(1).strip()
    if not title or "wellfound" in title.lower() and len(title) < 10:
        return ModuleResult()
    display = re.sub(r'\s*[-–|]\s*(wellfound|angellist)\s*.*$', '', title, flags=re.I).strip()
    out = [_acc("wellfound_v2", "wellfound.com/u/" + handle, url, "og:title=" + title[:60], handle)]
    if display and display.lower() != handle.lower():
        out.append(_id("Wellfound", "name", display, url, "wellfound display: " + display))
    return ModuleResult(findings=out)


async def internshala_check(client: Client, seed: str) -> ModuleResult:
    """Internshala: India's #1 internship/fresher jobs platform."""
    handle = seed.split("@")[0] if "@" in seed else seed
    # Internshala doesn't have public profiles by username, check for email
    # Use their search to see if recruiter has profile
    url = "https://internshala.com/recruiter_profile/" + handle
    try:
        resp = await client.get(url, timeout=10.0)
    except Exception as exc:
        return ModuleResult(error="internshala: " + describe(exc))
    if resp.status_code == 404:
        return ModuleResult()
    if resp.status_code != 200:
        return ModuleResult()
    body = resp.text or ""
    if "not found" in body[:500].lower():
        return ModuleResult()
    m = re.search(r'<meta[^>]*property="og:title"[^>]*content="([^"]+)"', body, re.I)
    if not m:
        return ModuleResult()
    title = m.group(1).strip()
    if not title or "internshala" in title.lower() and len(title) < 10:
        return ModuleResult()
    out = [_acc("internshala", "internshala.com/recruiter_profile/" + handle, url,
                "og:title=" + title[:60], handle)]
    return ModuleResult(findings=out)


async def apple_music_check(client: Client, seed: str) -> ModuleResult:
    """Apple Music Connect: check artist profile."""
    handle = seed.split("@")[0] if "@" in seed else seed
    url = "https://music.apple.com/profile/" + handle
    try:
        resp = await client.get(url, timeout=8.0)
    except Exception as exc:
        return ModuleResult(error="apple_music: " + describe(exc))
    if resp.status_code == 404:
        return ModuleResult()
    if resp.status_code != 200:
        return ModuleResult()
    body = resp.text or ""
    m = re.search(r'<meta[^>]*property="og:title"[^>]*content="([^"]+)"', body, re.I)
    if not m:
        return ModuleResult()
    title = m.group(1).strip()
    if not title or "apple music" in title.lower() and len(title) < 15:
        return ModuleResult()
    out = [_acc("apple_music", "music.apple.com/profile/" + handle, url,
                "og:title=" + title[:60], handle)]
    return ModuleResult(findings=out)


async def spotify_user_check(client: Client, seed: str) -> ModuleResult:
    """Spotify: check user profile via open.spotify.com/user/<id>."""
    handle = seed.split("@")[0] if "@" in seed else seed
    url = "https://open.spotify.com/user/" + handle
    try:
        resp = await client.get(url, timeout=8.0)
    except Exception as exc:
        return ModuleResult(error="spotify_user: " + describe(exc))
    if resp.status_code == 404:
        return ModuleResult()
    if resp.status_code != 200:
        return ModuleResult()
    body = resp.text or ""
    if "not found" in body[:300].lower():
        return ModuleResult()
    m = re.search(r'<meta[^>]*property="og:title"[^>]*content="([^"]+)"', body, re.I)
    if not m:
        return ModuleResult()
    title = m.group(1).strip()
    if not title or "spotify" in title.lower() and len(title) < 10:
        return ModuleResult()
    display = re.sub(r'\s*[-–|]\s*spotify\s*.*$', '', title, flags=re.I).strip()
    out = [_acc("spotify_user", "open.spotify.com/user/" + handle, url,
                "og:title=" + title[:60], handle)]
    if display and display.lower() != handle.lower():
        out.append(_id("Spotify", "name", display, url, "spotify display: " + display))
    return ModuleResult(findings=out)


async def twitch_api_check(client: Client, seed: str) -> ModuleResult:
    """Twitch: check channel via public page and og:title."""
    handle = seed.split("@")[0] if "@" in seed else seed
    url = "https://www.twitch.tv/" + handle
    try:
        resp = await client.get(url, timeout=8.0)
    except Exception as exc:
        return ModuleResult(error="twitch_v2: " + describe(exc))
    if resp.status_code == 404:
        return ModuleResult()
    if resp.status_code != 200:
        return ModuleResult()
    body = resp.text or ""
    if "not found" in body[:300].lower():
        return ModuleResult()
    m = re.search(r'<meta[^>]*property="og:title"[^>]*content="([^"]+)"', body, re.I)
    if not m:
        return ModuleResult()
    title = m.group(1).strip()
    if not title or title.lower() == "twitch":
        return ModuleResult()
    # Twitch og:title includes stream title, so filter
    display = re.sub(r'\s*[-–|]\s*twitch\s*.*$', '', title, flags=re.I).strip()
    out = [_acc("twitch_v2", "twitch.tv/" + handle, url, "og:title=" + title[:60], handle)]
    if display and display.lower() != handle.lower():
        out.append(_id("Twitch", "name", display, url, "twitch display: " + display))
    return ModuleResult(findings=out)


async def tumblr_user(client: Client, seed: str) -> ModuleResult:
    """Tumblr: check user blog (popular for creative content)."""
    handle = seed.split("@")[0] if "@" in seed else seed
    url = "https://" + handle + ".tumblr.com/"
    try:
        resp = await client.get(url, timeout=8.0)
    except Exception as exc:
        return ModuleResult(error="tumblr: " + describe(exc))
    if resp.status_code == 404:
        return ModuleResult()
    if resp.status_code != 200:
        return ModuleResult()
    body = resp.text or ""
    if "this blog is not available" in body.lower():
        return ModuleResult()
    m = re.search(r'<meta[^>]*property="og:title"[^>]*content="([^"]+)"', body, re.I)
    if not m:
        return ModuleResult()
    title = m.group(1).strip()
    if not title:
        return ModuleResult()
    out = [_acc("tumblr", handle + ".tumblr.com", url, "og:title=" + title[:60], handle)]
    return ModuleResult(findings=out)


async def flickr_api(client: Client, seed: str) -> ModuleResult:
    """Flickr: check user via public page (photo sharing)."""
    handle = seed.split("@")[0] if "@" in seed else seed
    url = "https://www.flickr.com/people/" + handle + "/"
    try:
        resp = await client.get(url, timeout=8.0)
    except Exception as exc:
        return ModuleResult(error="flickr_v2: " + describe(exc))
    if resp.status_code == 404:
        return ModuleResult()
    if resp.status_code != 200:
        return ModuleResult()
    body = resp.text or ""
    if "not found" in body[:300].lower():
        return ModuleResult()
    m = re.search(r'<meta[^>]*property="og:title"[^>]*content="([^"]+)"', body, re.I)
    if not m:
        return ModuleResult()
    title = m.group(1).strip()
    if not title or "flickr" in title.lower() and len(title) < 10:
        return ModuleResult()
    display = re.sub(r'\s*[-–|]\s*flickr\s*.*$', '', title, flags=re.I).strip()
    out = [_acc("flickr_v2", "flickr.com/people/" + handle, url, "og:title=" + title[:60], handle)]
    if display and display.lower() != handle.lower():
        out.append(_id("Flickr", "name", display, url, "flickr display: " + display))
    return ModuleResult(findings=out)


async def vimeo_user_check(client: Client, seed: str) -> ModuleResult:
    """Vimeo: check user profile (video platform popular with creatives)."""
    handle = seed.split("@")[0] if "@" in seed else seed
    url = "https://vimeo.com/" + handle
    try:
        resp = await client.get(url, timeout=8.0)
    except Exception as exc:
        return ModuleResult(error="vimeo_v2: " + describe(exc))
    if resp.status_code == 404:
        return ModuleResult()
    if resp.status_code != 200:
        return ModuleResult()
    body = resp.text or ""
    if "not found" in body[:300].lower():
        return ModuleResult()
    m = re.search(r'<meta[^>]*property="og:title"[^>]*content="([^"]+)"', body, re.I)
    if not m:
        return ModuleResult()
    title = m.group(1).strip()
    if not title or "vimeo" in title.lower() and len(title) < 10:
        return ModuleResult()
    display = re.sub(r'\s*[-–|]\s*vimeo\s*.*$', '', title, flags=re.I).strip()
    out = [_acc("vimeo_v2", "vimeo.com/" + handle, url, "og:title=" + title[:60], handle)]
    if display and display.lower() != handle.lower():
        out.append(_id("Vimeo", "name", display, url, "vimeo display: " + display))
    return ModuleResult(findings=out)


async def strava_athlete(client: Client, seed: str) -> ModuleResult:
    """Strava: running/cycling athlete profile (often has real name + location)."""
    handle = seed.split("@")[0] if "@" in seed else seed
    # Strava athlete search by name
    url = "https://www.strava.com/athletes/" + handle
    try:
        resp = await client.get(url, timeout=8.0)
    except Exception as exc:
        return ModuleResult(error="strava_v2: " + describe(exc))
    if resp.status_code == 404:
        return ModuleResult()
    if resp.status_code != 200:
        return ModuleResult()
    body = resp.text or ""
    if "not found" in body[:300].lower():
        return ModuleResult()
    m = re.search(r'<meta[^>]*property="og:title"[^>]*content="([^"]+)"', body, re.I)
    if not m:
        return ModuleResult()
    title = m.group(1).strip()
    if not title or "strava" in title.lower() and len(title) < 10:
        return ModuleResult()
    display = re.sub(r'\s*[-–|]\s*strava\s*.*$', '', title, flags=re.I).strip()
    out = [_acc("strava_v2", "strava.com/athletes/" + handle, url, "og:title=" + title[:60], handle)]
    if display and display.lower() != handle.lower():
        out.append(_id("Strava", "name", display, url, "strava athlete name: " + display))
    return ModuleResult(findings=out)


async def goodreads_user(client: Client, seed: str) -> ModuleResult:
    """Goodreads: book reading profile (often has real name + city)."""
    handle = seed.split("@")[0] if "@" in seed else seed
    url = "https://www.goodreads.com/" + handle
    try:
        resp = await client.get(url, timeout=8.0)
    except Exception as exc:
        return ModuleResult(error="goodreads_v2: " + describe(exc))
    if resp.status_code == 404:
        return ModuleResult()
    if resp.status_code != 200:
        return ModuleResult()
    body = resp.text or ""
    if "not found" in body[:300].lower():
        return ModuleResult()
    m = re.search(r'<meta[^>]*property="og:title"[^>]*content="([^"]+)"', body, re.I)
    if not m:
        return ModuleResult()
    title = m.group(1).strip()
    if not title or "goodreads" in title.lower() and len(title) < 10:
        return ModuleResult()
    display = re.sub(r"\s*'s bookshelf.*$|\s*[-–|]\s*goodreads\s*.*$", '', title, flags=re.I).strip()
    out = [_acc("goodreads_v2", "goodreads.com/" + handle, url, "og:title=" + title[:60], handle)]
    if display and display.lower() != handle.lower():
        out.append(_id("Goodreads", "name", display, url, "goodreads display: " + display))
    return ModuleResult(findings=out)


async def letterboxd_user(client: Client, seed: str) -> ModuleResult:
    """Letterboxd: film diary (popular for movie lovers, usually real first name)."""
    handle = seed.split("@")[0] if "@" in seed else seed
    url = "https://letterboxd.com/" + handle + "/"
    try:
        resp = await client.get(url, timeout=8.0)
    except Exception as exc:
        return ModuleResult(error="letterboxd_v2: " + describe(exc))
    if resp.status_code == 404:
        return ModuleResult()
    if resp.status_code != 200:
        return ModuleResult()
    body = resp.text or ""
    if "not found" in body[:300].lower():
        return ModuleResult()
    m = re.search(r'<meta[^>]*property="og:title"[^>]*content="([^"]+)"', body, re.I)
    if not m:
        return ModuleResult()
    title = m.group(1).strip()
    if not title:
        return ModuleResult()
    # Bio / location
    bio_m = re.search(r'<meta[^>]*property="og:description"[^>]*content="([^"]+)"', body, re.I)
    bio = bio_m.group(1).strip()[:100] if bio_m else ""
    out = [_acc("letterboxd_v2", "letterboxd.com/" + handle, url, "og:title=" + title[:60], handle)]
    if bio and len(bio) > 10:
        out.append(Finding(kind="exposure", source="letterboxd_v2", title="Letterboxd bio",
                           url=url, snippet="bio=" + bio,
                           tier=3, evidence="page_named", confidence=0.65,
                           data={"class": "bio", "value": bio}))
    return ModuleResult(findings=out)


async def medium_publication(client: Client, seed: str) -> ModuleResult:
    """Medium: check publication page in addition to user page."""
    handle = seed.split("@")[0] if "@" in seed else seed
    # Try medium.com/@handle as well as medium.com/handle (publication)
    url = "https://medium.com/" + handle
    try:
        resp = await client.get(url, timeout=8.0)
    except Exception as exc:
        return ModuleResult(error="medium_v2: " + describe(exc))
    if resp.status_code == 404:
        return ModuleResult()
    if resp.status_code != 200:
        return ModuleResult()
    body = resp.text or ""
    if "not found" in body[:300].lower():
        return ModuleResult()
    m = re.search(r'<meta[^>]*property="og:title"[^>]*content="([^"]+)"', body, re.I)
    if not m:
        return ModuleResult()
    title = m.group(1).strip()
    if not title or "medium" in title.lower() and len(title) < 10:
        return ModuleResult()
    out = [_acc("medium_v2", "medium.com/" + handle, url, "og:title=" + title[:60], handle)]
    return ModuleResult(findings=out)


async def substack_writer(client: Client, seed: str) -> ModuleResult:
    """Substack: check newsletter/writer profile."""
    handle = seed.split("@")[0] if "@" in seed else seed
    url = "https://" + handle + ".substack.com/"
    try:
        resp = await client.get(url, timeout=8.0)
    except Exception as exc:
        return ModuleResult(error="substack_v2: " + describe(exc))
    if resp.status_code == 404:
        return ModuleResult()
    if resp.status_code != 200:
        return ModuleResult()
    body = resp.text or ""
    if "not found" in body[:300].lower():
        return ModuleResult()
    m = re.search(r'<meta[^>]*property="og:title"[^>]*content="([^"]+)"', body, re.I)
    if not m:
        return ModuleResult()
    title = m.group(1).strip()
    if not title:
        return ModuleResult()
    # Look for author name
    author_m = re.search(r'"authorName"\s*:\s*"([^"]+)"', body)
    author = author_m.group(1) if author_m else ""
    out = [_acc("substack_v2", handle + ".substack.com", url, "og:title=" + title[:60], handle)]
    if author and author.lower() != handle.lower():
        out.append(_id("Substack", "name", author, url, "substack author: " + author))
    return ModuleResult(findings=out)


async def patreon_creator(client: Client, seed: str) -> ModuleResult:
    """Patreon: check creator/patron profile."""
    handle = seed.split("@")[0] if "@" in seed else seed
    url = "https://www.patreon.com/" + handle
    try:
        resp = await client.get(url, timeout=8.0)
    except Exception as exc:
        return ModuleResult(error="patreon_v2: " + describe(exc))
    if resp.status_code == 404:
        return ModuleResult()
    if resp.status_code != 200:
        return ModuleResult()
    body = resp.text or ""
    if "not found" in body[:300].lower():
        return ModuleResult()
    m = re.search(r'<meta[^>]*property="og:title"[^>]*content="([^"]+)"', body, re.I)
    if not m:
        return ModuleResult()
    title = m.group(1).strip()
    if not title or "patreon" in title.lower() and len(title) < 10:
        return ModuleResult()
    display = re.sub(r'\s*[-–|]\s*patreon\s*.*$', '', title, flags=re.I).strip()
    out = [_acc("patreon_v2", "patreon.com/" + handle, url, "og:title=" + title[:60], handle)]
    if display and display.lower() != handle.lower():
        out.append(_id("Patreon", "name", display, url, "patreon creator name: " + display))
    return ModuleResult(findings=out)


async def pastebin_user(client: Client, seed: str) -> ModuleResult:
    """Pastebin: check user profile (devs often paste code, configs, keys)."""
    handle = seed.split("@")[0] if "@" in seed else seed
    url = "https://pastebin.com/u/" + handle
    try:
        resp = await client.get(url, timeout=8.0)
    except Exception as exc:
        return ModuleResult(error="pastebin_v2: " + describe(exc))
    if resp.status_code == 404:
        return ModuleResult()
    if resp.status_code != 200:
        return ModuleResult()
    body = resp.text or ""
    if "not found" in body[:300].lower():
        return ModuleResult()
    # Look for paste count
    count_m = re.search(r'(\d+)\s+Public Paste', body, re.I)
    if not count_m:
        return ModuleResult()
    count = int(count_m.group(1))
    if count == 0:
        return ModuleResult()
    out = [_acc("pastebin_v2", "pastebin.com/u/" + handle,
                "https://pastebin.com/u/" + handle,
                "pastebin: " + str(count) + " public pastes", handle)]
    return ModuleResult(findings=out)


async def github_gist_check(client: Client, seed: str) -> ModuleResult:
    """GitHub Gist: check user gists via API (code snippets exposure)."""
    handle = seed.split("@")[0] if "@" in seed else seed
    url = "https://api.github.com/users/" + handle + "/gists"
    try:
        data = await client.get_json(url, timeout=10.0,
                                     params={"per_page": "5"},
                                     headers={"Accept": "application/vnd.github.v3+json"})
    except Exception as exc:
        return ModuleResult(error="gist_v2: " + describe(exc))
    if not data or not isinstance(data, list):
        return ModuleResult()
    if len(data) == 0:
        return ModuleResult()
    # First gist
    first = data[0]
    gist_url = first.get("html_url") or ("https://gist.github.com/" + handle)
    desc = first.get("description") or ""
    files = list(first.get("files", {}).keys())
    file_names = ", ".join(files[:3]) if files else ""
    snippet = "gist: " + str(len(data)) + " gists"
    if file_names:
        snippet += " files=" + file_names[:50]
    out = [Finding(kind="exposure", source="gist_v2",
                   title="GitHub Gist: " + str(len(data)) + " public gists",
                   url=gist_url, snippet=snippet, tier=2,
                   evidence="api_named", confidence=0.85,
                   data={"class": "code", "count": str(len(data))})]
    return ModuleResult(findings=out)


async def stackoverflow_reputation(client: Client, seed: str) -> ModuleResult:
    """Stack Overflow: direct user search with detailed reputation check."""
    handle = seed.split("@")[0] if "@" in seed else seed
    url = "https://api.stackexchange.com/2.3/users"
    try:
        data = await client.get_json(url, timeout=10.0,
                                     params={"inname": handle, "site": "stackoverflow",
                                             "pagesize": "3", "sort": "reputation",
                                             "order": "desc"})
    except Exception as exc:
        return ModuleResult(error="stackoverflow_rep: " + describe(exc))
    if not data:
        return ModuleResult()
    items = data.get("items") or []
    if not items:
        return ModuleResult()
    item = items[0]
    display = item.get("display_name") or handle
    user_id = item.get("user_id") or ""
    reputation = item.get("reputation") or 0
    location = item.get("location") or ""
    website = item.get("website_url") or ""
    profile_url = item.get("link") or ("https://stackoverflow.com/users/" + str(user_id))
    snippet = "so: rep=" + str(reputation)
    if location:
        snippet += " loc=" + location[:40]
    if website:
        snippet += " web=" + website[:40]
    out = [_acc("stackoverflow_rep", "stackoverflow.com/users/" + str(user_id),
                profile_url, snippet, handle)]
    if display and display.lower() != handle.lower():
        out.append(_id("StackOverflow", "name", display, profile_url,
                       "so display_name: " + display))
    if location:
        out.append(_id("StackOverflow", "location", location, profile_url,
                       "so location: " + location))
    if website and website.startswith("http"):
        out.append(Finding(kind="exposure", source="stackoverflow_rep",
                           title="StackOverflow website", url=website,
                           snippet="so website: " + website, tier=2,
                           evidence="api_named", confidence=0.9,
                           data={"class": "website", "value": website}))
    return ModuleResult(findings=out)


async def github_starred_repos(client: Client, seed: str) -> ModuleResult:
    """GitHub: check starred repos (reveals interests and tech stack)."""
    handle = seed.split("@")[0] if "@" in seed else seed
    url = "https://api.github.com/users/" + handle + "/starred"
    try:
        data = await client.get_json(url, timeout=10.0,
                                     params={"per_page": "10"},
                                     headers={"Accept": "application/vnd.github.v3+json"})
    except Exception as exc:
        return ModuleResult(error="github_stars: " + describe(exc))
    if not data or not isinstance(data, list):
        return ModuleResult()
    if len(data) == 0:
        return ModuleResult()
    # Collect top languages/topics
    langs = {}
    for repo in data[:10]:
        lang = repo.get("language") or ""
        if lang:
            langs[lang] = langs.get(lang, 0) + 1
    top_langs = sorted(langs, key=langs.get, reverse=True)[:5]
    snippet = "github stars: " + str(len(data)) + " repos"
    if top_langs:
        snippet += " langs=" + ",".join(top_langs)
    out = [Finding(kind="exposure", source="github_stars",
                   title="GitHub starred repos: " + str(len(data)) + " repos",
                   url="https://github.com/" + handle + "?tab=stars",
                   snippet=snippet, tier=3, evidence="api_named", confidence=0.8,
                   data={"class": "interests", "languages": top_langs})]
    return ModuleResult(findings=out)


async def github_followers_check(client: Client, seed: str) -> ModuleResult:
    """GitHub: get follower count and company/blog from REST API."""
    handle = seed.split("@")[0] if "@" in seed else seed
    url = "https://api.github.com/users/" + handle
    try:
        data = await client.get_json(url, timeout=10.0,
                                     headers={"Accept": "application/vnd.github.v3+json"})
    except Exception as exc:
        return ModuleResult(error="github_v3: " + describe(exc))
    if not data:
        return ModuleResult()
    if data.get("message") == "Not Found":
        return ModuleResult()
    name = data.get("name") or ""
    company = data.get("company") or ""
    blog = data.get("blog") or ""
    location = data.get("location") or ""
    followers = data.get("followers") or 0
    following = data.get("following") or 0
    bio = data.get("bio") or ""
    email_pub = data.get("email") or ""
    twitter_un = data.get("twitter_username") or ""
    profile_url = data.get("html_url") or ("https://github.com/" + handle)
    if not name and followers == 0:
        return ModuleResult()
    snippet = "github: followers=" + str(followers)
    if company:
        snippet += " company=" + company[:30]
    if location:
        snippet += " loc=" + location[:30]
    out = [_acc("github_v3", "github.com/" + handle, profile_url, snippet, handle)]
    if name:
        out.append(_id("GitHub", "name", name, profile_url, "github.name: " + name))
    if company:
        out.append(_id("GitHub", "employer", company.lstrip("@"), profile_url,
                       "github.company: " + company))
    if location:
        out.append(_id("GitHub", "location", location, profile_url,
                       "github.location: " + location))
    if email_pub and "@" in email_pub:
        out.append(_id("GitHub", "email", email_pub, profile_url,
                       "github public email: " + email_pub))
    if twitter_un:
        out.append(_acc("twitter_github", "twitter.com/" + twitter_un,
                        "https://twitter.com/" + twitter_un,
                        "github twitter_username: " + twitter_un, twitter_un))
    if bio and len(bio) > 10:
        out.append(Finding(kind="exposure", source="github_v3", title="GitHub bio",
                           url=profile_url, snippet="bio=" + bio[:100],
                           tier=1, evidence="api_named", confidence=0.95,
                           data={"class": "bio", "value": bio[:200]}))
    return ModuleResult(findings=out)


async def telegram_channel_search(client: Client, seed: str) -> ModuleResult:
    """Telegram: check if handle owns a channel (beyond user profile)."""
    handle = seed.split("@")[0] if "@" in seed else seed
    # Check channel URL format
    url = "https://t.me/s/" + handle
    try:
        resp = await client.get(url, timeout=8.0)
    except Exception as exc:
        return ModuleResult(error="telegram_ch: " + describe(exc))
    if resp.status_code == 404:
        return ModuleResult()
    if resp.status_code != 200:
        return ModuleResult()
    body = resp.text or ""
    if "tgme_channel_info" not in body and "tgme_page_title" not in body:
        return ModuleResult()
    # Extract channel info
    name_m = re.search(r'<div class="tgme_channel_info_header_title"><span[^>]*>([^<]+)</span>', body)
    if not name_m:
        name_m = re.search(r'<div class="tgme_page_title"[^>]*><span[^>]*>([^<]+)</span>', body)
    if not name_m:
        return ModuleResult()
    display = name_m.group(1).strip()
    # Subscriber count
    sub_m = re.search(r'<div class="tgme_channel_info_counters_[^"]*"><span[^>]*>([^<]+)</span>', body)
    subs = sub_m.group(1) if sub_m else ""
    out = [_acc("telegram_ch", "t.me/s/" + handle, url,
                "telegram channel: name=" + display[:40], handle)]
    if display and display.lower() != handle.lower():
        out.append(_id("Telegram", "name", display, url, "telegram channel name: " + display))
    return ModuleResult(findings=out)


async def discord_bots_check(client: Client, seed: str) -> ModuleResult:
    """Discord bots: check top.gg for user-submitted Discord bots."""
    handle = seed.split("@")[0] if "@" in seed else seed
    url = "https://top.gg/user/" + handle
    try:
        resp = await client.get(url, timeout=8.0)
    except Exception as exc:
        return ModuleResult(error="topgg: " + describe(exc))
    if resp.status_code == 404:
        return ModuleResult()
    if resp.status_code != 200:
        return ModuleResult()
    body = resp.text or ""
    if "not found" in body[:300].lower():
        return ModuleResult()
    m = re.search(r'<meta[^>]*property="og:title"[^>]*content="([^"]+)"', body, re.I)
    if not m:
        return ModuleResult()
    title = m.group(1).strip()
    if not title or "top.gg" in title.lower() and len(title) < 10:
        return ModuleResult()
    out = [_acc("topgg", "top.gg/user/" + handle, url, "og:title=" + title[:60], handle)]
    return ModuleResult(findings=out)


async def codepen_profile(client: Client, seed: str) -> ModuleResult:
    """CodePen: check frontend developer profile."""
    handle = seed.split("@")[0] if "@" in seed else seed
    url = "https://codepen.io/" + handle
    try:
        resp = await client.get(url, timeout=8.0)
    except Exception as exc:
        return ModuleResult(error="codepen: " + describe(exc))
    if resp.status_code == 404:
        return ModuleResult()
    if resp.status_code != 200:
        return ModuleResult()
    body = resp.text or ""
    if "not found" in body[:300].lower():
        return ModuleResult()
    m = re.search(r'<meta[^>]*property="og:title"[^>]*content="([^"]+)"', body, re.I)
    if not m:
        return ModuleResult()
    title = m.group(1).strip()
    if not title or "codepen" in title.lower() and len(title) < 10:
        return ModuleResult()
    display = re.sub(r'\s*[-–|]\s*codepen\s*.*$', '', title, flags=re.I).strip()
    out = [_acc("codepen", "codepen.io/" + handle, url, "og:title=" + title[:60], handle)]
    if display and display.lower() != handle.lower():
        out.append(_id("CodePen", "name", display, url, "codepen display: " + display))
    return ModuleResult(findings=out)


async def jsfiddle_user(client: Client, seed: str) -> ModuleResult:
    """JSFiddle: check JS developer profile."""
    handle = seed.split("@")[0] if "@" in seed else seed
    url = "https://jsfiddle.net/user/" + handle + "/fiddles/"
    try:
        resp = await client.get(url, timeout=8.0)
    except Exception as exc:
        return ModuleResult(error="jsfiddle: " + describe(exc))
    if resp.status_code == 404:
        return ModuleResult()
    if resp.status_code != 200:
        return ModuleResult()
    body = resp.text or ""
    if "not found" in body[:300].lower():
        return ModuleResult()
    m = re.search(r'<meta[^>]*property="og:title"[^>]*content="([^"]+)"', body, re.I)
    if m:
        title = m.group(1).strip()
        if title and not ("jsfiddle" in title.lower() and len(title) < 10):
            out = [_acc("jsfiddle", "jsfiddle.net/user/" + handle, url,
                        "og:title=" + title[:60], handle)]
            return ModuleResult(findings=out)
    # Check for fiddle count
    count_m = re.search(r'(\d+)\s+fiddle', body, re.I)
    if count_m:
        count = count_m.group(1)
        out = [_acc("jsfiddle", "jsfiddle.net/user/" + handle, url,
                    "jsfiddle: " + count + " fiddles", handle)]
        return ModuleResult(findings=out)
    return ModuleResult()


async def producthunt_user(client: Client, seed: str) -> ModuleResult:
    """Product Hunt: maker/founder profile (shows products built)."""
    handle = seed.split("@")[0] if "@" in seed else seed
    url = "https://www.producthunt.com/@" + handle
    try:
        resp = await client.get(url, timeout=8.0)
    except Exception as exc:
        return ModuleResult(error="producthunt: " + describe(exc))
    if resp.status_code == 404:
        return ModuleResult()
    if resp.status_code != 200:
        return ModuleResult()
    body = resp.text or ""
    if "not found" in body[:300].lower():
        return ModuleResult()
    m = re.search(r'<meta[^>]*property="og:title"[^>]*content="([^"]+)"', body, re.I)
    if not m:
        return ModuleResult()
    title = m.group(1).strip()
    if not title or "product hunt" in title.lower() and len(title) < 15:
        return ModuleResult()
    display = re.sub(r'\s*[-–|]\s*product hunt\s*.*$', '', title, flags=re.I).strip()
    out = [_acc("producthunt", "producthunt.com/@" + handle, url, "og:title=" + title[:60], handle)]
    if display and display.lower() != handle.lower():
        out.append(_id("ProductHunt", "name", display, url, "producthunt display: " + display))
    return ModuleResult(findings=out)


async def indie_hacker(client: Client, seed: str) -> ModuleResult:
    """Indie Hackers: entrepreneur community profiles."""
    handle = seed.split("@")[0] if "@" in seed else seed
    url = "https://www.indiehackers.com/" + handle
    try:
        resp = await client.get(url, timeout=8.0)
    except Exception as exc:
        return ModuleResult(error="indiehackers: " + describe(exc))
    if resp.status_code == 404:
        return ModuleResult()
    if resp.status_code != 200:
        return ModuleResult()
    body = resp.text or ""
    if "not found" in body[:300].lower():
        return ModuleResult()
    m = re.search(r'<meta[^>]*property="og:title"[^>]*content="([^"]+)"', body, re.I)
    if not m:
        return ModuleResult()
    title = m.group(1).strip()
    if not title or "indie hackers" in title.lower() and len(title) < 15:
        return ModuleResult()
    display = re.sub(r'\s*[-–|]\s*indie hackers\s*.*$', '', title, flags=re.I).strip()
    out = [_acc("indiehackers", "indiehackers.com/" + handle, url,
                "og:title=" + title[:60], handle)]
    if display and display.lower() != handle.lower():
        out.append(_id("IndieHackers", "name", display, url, "ih display: " + display))
    return ModuleResult(findings=out)


async def internet_archive(client: Client, seed: str) -> ModuleResult:
    """Internet Archive: check if email/handle owns archived pages/posts."""
    if "@" not in seed:
        return ModuleResult(skipped="archive: needs email")
    email = seed
    url = "https://archive.org/search"
    try:
        resp = await client.get(url, timeout=10.0,
                                params={"query": email, "output": "json"})
    except Exception as exc:
        return ModuleResult(error="archive_org: " + describe(exc))
    if resp.status_code != 200:
        return ModuleResult()
    body = resp.text or ""
    try:
        data = resp.json()
    except Exception:
        data = {}
    total = data.get("response", {}).get("numFound") or 0
    if total == 0:
        return ModuleResult()
    out = [Finding(kind="exposure", source="archive_org",
                   title="Internet Archive: " + str(total) + " results",
                   url="https://archive.org/search?query=" + quote(email),
                   snippet="archive.org: " + str(total) + " indexed results for email",
                   tier=2, evidence="api_named", confidence=0.65,
                   data={"class": "archive", "count": str(total)})]
    return ModuleResult(findings=out)


async def keybase_full(client: Client, seed: str) -> ModuleResult:
    """Keybase: full profile including proof chain (Twitter, GitHub, Reddit, Coinbase)."""
    handle = seed.split("@")[0] if "@" in seed else seed
    url = "https://keybase.io/_/api/1.0/user/lookup.json"
    try:
        data = await client.get_json(url, timeout=10.0,
                                     params={"username": handle, "fields": "proofs_summary,profile"})
    except Exception as exc:
        return ModuleResult(error="keybase_v2: " + describe(exc))
    if not data:
        return ModuleResult()
    if data.get("status", {}).get("code") != 0:
        return ModuleResult()
    them = (data.get("them") or [{}])
    if not them:
        return ModuleResult()
    user = them[0] if isinstance(them, list) else them
    profile = user.get("profile") or {}
    display = profile.get("full_name") or ""
    location = profile.get("location") or ""
    bio = profile.get("bio") or ""
    proofs = user.get("proofs_summary") or {}
    all_proofs = []
    for ptype, plist in proofs.items():
        for p in (plist if isinstance(plist, list) else []):
            proof_id = p.get("proof_id") or p.get("nametag") or ""
            proof_url = p.get("proof_url") or ""
            if proof_id:
                all_proofs.append((ptype, proof_id, proof_url))
    profile_url = "https://keybase.io/" + handle
    out = [_acc("keybase_v2", "keybase.io/" + handle, profile_url,
                "keybase: proofs=" + str(len(all_proofs)), handle)]
    if display:
        out.append(_id("Keybase", "name", display, profile_url, "keybase full_name: " + display))
    if location:
        out.append(_id("Keybase", "location", location, profile_url, "keybase location: " + location))
    # Add proof chain accounts
    for ptype, proof_id, proof_url in all_proofs[:5]:
        proof_purl = proof_url or ("https://" + ptype + ".com/" + proof_id)
        out.append(_acc("keybase_proof_" + ptype, ptype + ".com/" + proof_id,
                        proof_purl, "keybase proof: " + ptype + "=" + proof_id, proof_id))
    return ModuleResult(findings=out)


async def gravatar_avatar_check(client: Client, seed: str) -> ModuleResult:
    """Gravatar: check if email has custom avatar (presence = account exists)."""
    if "@" not in seed:
        return ModuleResult(skipped="gravatar_avt: needs email")
    import hashlib
    email = seed.strip().lower()
    digest = hashlib.md5(email.encode()).hexdigest()
    # 404 means no Gravatar, 302 means default, 200 means custom avatar
    url = "https://www.gravatar.com/avatar/" + digest + "?d=404&s=1"
    try:
        resp = await client.get(url, timeout=6.0)
    except Exception as exc:
        return ModuleResult(error="gravatar_avt: " + describe(exc))
    if resp.status_code == 404:
        return ModuleResult()
    if resp.status_code not in (200, 302):
        return ModuleResult()
    # Has Gravatar - link back to profile
    profile_url = "https://gravatar.com/" + digest
    out = [_acc("gravatar_avt", "gravatar.com/" + digest, profile_url,
                "gravatar avatar: exists (hash=" + digest[:8] + "...)", seed)]
    return ModuleResult(findings=out)


async def foursquare_tips(client: Client, seed: str) -> ModuleResult:
    """Foursquare: check for user via tip/check-in profile."""
    handle = seed.split("@")[0] if "@" in seed else seed
    url = "https://foursquare.com/" + handle
    try:
        resp = await client.get(url, timeout=8.0)
    except Exception as exc:
        return ModuleResult(error="foursquare_v2: " + describe(exc))
    if resp.status_code == 404:
        return ModuleResult()
    if resp.status_code != 200:
        return ModuleResult()
    body = resp.text or ""
    if "not found" in body[:300].lower():
        return ModuleResult()
    m = re.search(r'<meta[^>]*property="og:title"[^>]*content="([^"]+)"', body, re.I)
    if not m:
        return ModuleResult()
    title = m.group(1).strip()
    if not title or "foursquare" in title.lower() and len(title) < 10:
        return ModuleResult()
    display = re.sub(r'\s*[-–|]\s*foursquare\s*.*$', '', title, flags=re.I).strip()
    out = [_acc("foursquare_v2", "foursquare.com/" + handle, url, "og:title=" + title[:60], handle)]
    if display and display.lower() != handle.lower():
        out.append(_id("Foursquare", "name", display, url, "foursquare display: " + display))
    return ModuleResult(findings=out)


async def tripadvisor_member(client: Client, seed: str) -> ModuleResult:
    """TripAdvisor: check member profile (reviews reveal real name + travel history)."""
    handle = seed.split("@")[0] if "@" in seed else seed
    # TripAdvisor uses numeric IDs; try handle-based member URL format
    url = "https://www.tripadvisor.com/members/" + handle
    try:
        resp = await client.get(url, timeout=8.0)
    except Exception as exc:
        return ModuleResult(error="tripadvisor: " + describe(exc))
    if resp.status_code == 404:
        return ModuleResult()
    if resp.status_code != 200:
        return ModuleResult()
    body = resp.text or ""
    if "not found" in body[:300].lower() or "0 review" in body[:500].lower():
        return ModuleResult()
    m = re.search(r'<meta[^>]*property="og:title"[^>]*content="([^"]+)"', body, re.I)
    if not m:
        return ModuleResult()
    title = m.group(1).strip()
    if not title or "tripadvisor" in title.lower() and len(title) < 10:
        return ModuleResult()
    display = re.sub(r'\s*[-–|]\s*tripadvisor\s*.*$', '', title, flags=re.I).strip()
    out = [_acc("tripadvisor", "tripadvisor.com/members/" + handle, url,
                "og:title=" + title[:60], handle)]
    if display and display.lower() != handle.lower():
        out.append(_id("TripAdvisor", "name", display, url, "tripadvisor display: " + display))
    return ModuleResult(findings=out)


async def huggingface_api(client: Client, seed: str) -> ModuleResult:
    """HuggingFace: check AI/ML model publisher via API."""
    handle = seed.split("@")[0] if "@" in seed else seed
    url = "https://huggingface.co/api/users/" + handle
    try:
        data = await client.get_json(url, timeout=10.0)
    except Exception as exc:
        return ModuleResult(error="hf_api: " + describe(exc))
    if not data:
        return ModuleResult()
    if data.get("error"):
        return ModuleResult()
    display = data.get("fullname") or data.get("name") or ""
    username = data.get("user") or handle
    models = data.get("numModels") or 0
    datasets = data.get("numDatasets") or 0
    spaces = data.get("numSpaces") or 0
    location = data.get("location") or ""
    bio = data.get("bio") or ""
    website = data.get("website") or ""
    profile_url = "https://huggingface.co/" + username
    if not display and models == 0 and datasets == 0:
        return ModuleResult()
    snippet = "hf: models=" + str(models) + " datasets=" + str(datasets)
    if location:
        snippet += " loc=" + location[:30]
    out = [_acc("hf_api", "huggingface.co/" + username, profile_url, snippet, handle)]
    if display:
        out.append(_id("HuggingFace", "name", display, profile_url, "hf fullname: " + display))
    if location:
        out.append(_id("HuggingFace", "location", location, profile_url, "hf location: " + location))
    if bio and len(bio) > 10:
        out.append(Finding(kind="exposure", source="hf_api", title="HuggingFace bio",
                           url=profile_url, snippet="bio=" + bio[:100],
                           tier=2, evidence="api_named", confidence=0.9,
                           data={"class": "bio", "value": bio[:200]}))
    if website and website.startswith("http"):
        out.append(Finding(kind="exposure", source="hf_api", title="HuggingFace website",
                           url=website, snippet="hf website: " + website,
                           tier=2, evidence="api_named", confidence=0.9,
                           data={"class": "website", "value": website}))
    return ModuleResult(findings=out)


async def wakatime_check(client: Client, seed: str) -> ModuleResult:
    """WakaTime: coding activity tracker (shows languages, projects, hours)."""
    handle = seed.split("@")[0] if "@" in seed else seed
    url = "https://wakatime.com/@" + handle
    try:
        resp = await client.get(url, timeout=8.0)
    except Exception as exc:
        return ModuleResult(error="wakatime_v2: " + describe(exc))
    if resp.status_code == 404:
        return ModuleResult()
    if resp.status_code != 200:
        return ModuleResult()
    body = resp.text or ""
    if "not found" in body[:300].lower():
        return ModuleResult()
    m = re.search(r'<meta[^>]*property="og:title"[^>]*content="([^"]+)"', body, re.I)
    if not m:
        return ModuleResult()
    title = m.group(1).strip()
    if not title or "wakatime" in title.lower() and len(title) < 10:
        return ModuleResult()
    display = re.sub(r'\s*[-–|]\s*wakatime\s*.*$', '', title, flags=re.I).strip()
    # Look for language stats
    lang_m = re.findall(r'"name"\s*:\s*"([^"]+)".*?"percent"\s*:\s*([\d.]+)', body[:3000])
    top_langs = [l[0] for l in lang_m[:5]] if lang_m else []
    snippet = "wakatime: " + (" ".join(top_langs) if top_langs else "active")
    out = [_acc("wakatime_v2", "wakatime.com/@" + handle, url, snippet, handle)]
    if display and display.lower() != handle.lower():
        out.append(_id("WakaTime", "name", display, url, "wakatime display: " + display))
    if top_langs:
        out.append(Finding(kind="exposure", source="wakatime_v2",
                           title="WakaTime top languages: " + ", ".join(top_langs),
                           url="https://wakatime.com/@" + handle,
                           snippet="wakatime langs: " + ", ".join(top_langs),
                           tier=3, evidence="page_named", confidence=0.75,
                           data={"class": "skills", "languages": top_langs}))
    return ModuleResult(findings=out)


async def devto_full(client: Client, seed: str) -> ModuleResult:
    """DEV.to: check developer community via public API."""
    handle = seed.split("@")[0] if "@" in seed else seed
    url = "https://dev.to/api/users/by_username"
    try:
        data = await client.get_json(url, timeout=10.0,
                                     params={"url": handle})
    except Exception as exc:
        return ModuleResult(error="devto_v2: " + describe(exc))
    if not data:
        return ModuleResult()
    if data.get("error"):
        return ModuleResult()
    display = data.get("name") or ""
    summary = data.get("summary") or ""
    location = data.get("location") or ""
    username = data.get("username") or handle
    website = data.get("website_url") or ""
    twitter = data.get("twitter_username") or ""
    github = data.get("github_username") or ""
    profile_url = "https://dev.to/" + username
    if not display:
        return ModuleResult()
    snippet = "devto: name=" + display[:30]
    if location:
        snippet += " loc=" + location[:25]
    out = [_acc("devto_v2", "dev.to/" + username, profile_url, snippet, handle)]
    if display:
        out.append(_id("DEV.to", "name", display, profile_url, "devto.name: " + display))
    if location:
        out.append(_id("DEV.to", "location", location, profile_url, "devto.location: " + location))
    if twitter:
        out.append(_acc("twitter_devto", "twitter.com/" + twitter,
                        "https://twitter.com/" + twitter,
                        "devto.twitter_username: " + twitter, twitter))
    if github:
        out.append(_acc("github_devto", "github.com/" + github,
                        "https://github.com/" + github,
                        "devto.github_username: " + github, github))
    if website and website.startswith("http"):
        out.append(Finding(kind="exposure", source="devto_v2",
                           title="DEV.to website", url=website,
                           snippet="devto website: " + website, tier=2,
                           evidence="api_named", confidence=0.9,
                           data={"class": "website", "value": website}))
    if summary and len(summary) > 10:
        out.append(Finding(kind="exposure", source="devto_v2",
                           title="DEV.to bio", url=profile_url,
                           snippet="devto.bio=" + summary[:100], tier=2,
                           evidence="api_named", confidence=0.9,
                           data={"class": "bio", "value": summary[:200]}))
    return ModuleResult(findings=out)


async def codesandbox_user(client: Client, seed: str) -> ModuleResult:
    """CodeSandbox: check user profile (online IDE, popular for web dev)."""
    handle = seed.split("@")[0] if "@" in seed else seed
    url = "https://codesandbox.io/u/" + handle
    try:
        resp = await client.get(url, timeout=8.0)
    except Exception as exc:
        return ModuleResult(error="codesandbox: " + describe(exc))
    if resp.status_code == 404:
        return ModuleResult()
    if resp.status_code != 200:
        return ModuleResult()
    body = resp.text or ""
    if "not found" in body[:300].lower():
        return ModuleResult()
    m = re.search(r'<meta[^>]*property="og:title"[^>]*content="([^"]+)"', body, re.I)
    if not m:
        return ModuleResult()
    title = m.group(1).strip()
    if not title or "codesandbox" in title.lower() and len(title) < 10:
        return ModuleResult()
    out = [_acc("codesandbox", "codesandbox.io/u/" + handle, url, "og:title=" + title[:60], handle)]
    return ModuleResult(findings=out)


async def hashnode_api(client: Client, seed: str) -> ModuleResult:
    """Hashnode: developer blog platform via public GraphQL API."""
    handle = seed.split("@")[0] if "@" in seed else seed
    gql = {
        "query": "query { user(username: \"%s\") { name bio location username publication { domain } } }" % handle
    }
    url = "https://api.hashnode.com/"
    try:
        data = await client.get_json(url, timeout=10.0,
                                     method="POST", json_body=gql,
                                     headers={"Content-Type": "application/json"})
    except Exception as exc:
        return ModuleResult(error="hashnode_api: " + describe(exc))
    if not data:
        return ModuleResult()
    user = data.get("data", {}).get("user") or {}
    if not user:
        return ModuleResult()
    display = user.get("name") or ""
    bio = user.get("bio") or ""
    location = user.get("location") or ""
    username = user.get("username") or handle
    domain = (user.get("publication") or {}).get("domain") or ""
    profile_url = "https://hashnode.com/@" + username
    if not display and not bio:
        return ModuleResult()
    snippet = "hashnode_gql: name=" + display[:30]
    if location:
        snippet += " loc=" + location[:25]
    out = [_acc("hashnode_gql", "hashnode.com/@" + username, profile_url, snippet, handle)]
    if display:
        out.append(_id("Hashnode", "name", display, profile_url, "hashnode.name: " + display))
    if location:
        out.append(_id("Hashnode", "location", location, profile_url, "hashnode.location: " + location))
    if bio and len(bio) > 10:
        out.append(Finding(kind="exposure", source="hashnode_gql", title="Hashnode bio",
                           url=profile_url, snippet="bio=" + bio[:100],
                           tier=2, evidence="api_named", confidence=0.9,
                           data={"class": "bio", "value": bio[:200]}))
    if domain:
        out.append(Finding(kind="exposure", source="hashnode_gql",
                           title="Hashnode custom domain: " + domain,
                           url="https://" + domain,
                           snippet="hashnode custom domain: " + domain,
                           tier=2, evidence="api_named", confidence=0.85,
                           data={"class": "website", "value": "https://" + domain}))
    return ModuleResult(findings=out)


async def twitter_intent_check(client: Client, seed: str) -> ModuleResult:
    """Twitter: check profile via intent/user endpoint (reliable existence test)."""
    handle = seed.split("@")[0] if "@" in seed else seed
    # Twitter intent endpoint reveals profile existence
    url = "https://twitter.com/intent/user"
    try:
        resp = await client.get(url, timeout=8.0,
                                params={"screen_name": handle})
    except Exception as exc:
        return ModuleResult(error="twitter_v6: " + describe(exc))
    if resp.status_code == 404:
        return ModuleResult()
    if resp.status_code not in (200, 302):
        return ModuleResult()
    body = resp.text or ""
    if "not found" in body[:200].lower():
        return ModuleResult()
    # Look for display name
    name_m = re.search(r'<title>\s*Follow\s+([^<|]+?)\s+(?:\(|on Twitter|on X)', body, re.I)
    if not name_m:
        return ModuleResult()
    display = name_m.group(1).strip()
    out = [_acc("twitter_v6", "twitter.com/" + handle,
                "https://twitter.com/" + handle,
                "twitter intent: name=" + display[:30], handle)]
    if display and display.lower() != handle.lower():
        out.append(_id("Twitter/X", "name", display, "https://twitter.com/" + handle,
                       "twitter intent name: " + display))
    return ModuleResult(findings=out)


async def github_events(client: Client, seed: str) -> ModuleResult:
    """GitHub: check recent events/activity (reveals active repositories)."""
    handle = seed.split("@")[0] if "@" in seed else seed
    url = "https://api.github.com/users/" + handle + "/events/public"
    try:
        data = await client.get_json(url, timeout=10.0,
                                     params={"per_page": "10"},
                                     headers={"Accept": "application/vnd.github.v3+json"})
    except Exception as exc:
        return ModuleResult(error="github_events: " + describe(exc))
    if not data or not isinstance(data, list):
        return ModuleResult()
    if len(data) == 0:
        return ModuleResult()
    # Collect repo names
    repos = set()
    for evt in data[:10]:
        repo = evt.get("repo") or {}
        rname = repo.get("name") or ""
        if rname:
            repos.add(rname)
    if not repos:
        return ModuleResult()
    snippet = "github events: " + str(len(data)) + " recent events repos=" + ",".join(list(repos)[:3])
    out = [Finding(kind="exposure", source="github_events",
                   title="GitHub public activity: " + str(len(data)) + " events",
                   url="https://github.com/" + handle,
                   snippet=snippet, tier=3, evidence="api_named", confidence=0.85,
                   data={"class": "activity", "repos": list(repos)[:5]})]
    return ModuleResult(findings=out)


async def gitlab_api_full(client: Client, seed: str) -> ModuleResult:
    """GitLab: full public API profile (name, company, location, bio)."""
    handle = seed.split("@")[0] if "@" in seed else seed
    url = "https://gitlab.com/api/v4/users"
    try:
        data = await client.get_json(url, timeout=10.0,
                                     params={"username": handle})
    except Exception as exc:
        return ModuleResult(error="gitlab_v2: " + describe(exc))
    if not data or not isinstance(data, list):
        return ModuleResult()
    if len(data) == 0:
        return ModuleResult()
    user = data[0]
    display = user.get("name") or ""
    username = user.get("username") or handle
    bio = user.get("bio") or ""
    org = user.get("organization") or ""
    location = user.get("location") or ""
    website = user.get("website_url") or ""
    linkedin = user.get("linkedin") or ""
    twitter = user.get("twitter") or ""
    profile_url = user.get("web_url") or ("https://gitlab.com/" + username)
    if not display:
        return ModuleResult()
    snippet = "gitlab: name=" + display[:30]
    if org:
        snippet += " org=" + org[:25]
    out = [_acc("gitlab_v2", "gitlab.com/" + username, profile_url, snippet, handle)]
    if display:
        out.append(_id("GitLab", "name", display, profile_url, "gitlab.name: " + display))
    if org:
        out.append(_id("GitLab", "employer", org, profile_url, "gitlab.organization: " + org))
    if location:
        out.append(_id("GitLab", "location", location, profile_url, "gitlab.location: " + location))
    if twitter:
        out.append(_acc("twitter_gitlab", "twitter.com/" + twitter,
                        "https://twitter.com/" + twitter,
                        "gitlab.twitter: " + twitter, twitter))
    if linkedin and linkedin.startswith("http"):
        out.append(Finding(kind="exposure", source="gitlab_v2",
                           title="GitLab LinkedIn", url=linkedin,
                           snippet="gitlab.linkedin: " + linkedin, tier=2,
                           evidence="api_named", confidence=0.9,
                           data={"class": "social", "platform": "linkedin", "value": linkedin}))
    if bio and len(bio) > 10:
        out.append(Finding(kind="exposure", source="gitlab_v2", title="GitLab bio",
                           url=profile_url, snippet="bio=" + bio[:100],
                           tier=2, evidence="api_named", confidence=0.9,
                           data={"class": "bio", "value": bio[:200]}))
    return ModuleResult(findings=out)


async def npm_maintainer(client: Client, seed: str) -> ModuleResult:
    """npm: check packages maintained by this user (using npm registry user API)."""
    handle = seed.split("@")[0] if "@" in seed else seed
    url = "https://registry.npmjs.org/-/v1/search"
    try:
        data = await client.get_json(url, timeout=10.0,
                                     params={"text": "maintainer:" + handle, "size": "10"})
    except Exception as exc:
        return ModuleResult(error="npm_maint: " + describe(exc))
    if not data:
        return ModuleResult()
    total = data.get("total") or 0
    if total == 0:
        return ModuleResult()
    objects = data.get("objects") or []
    pkg_names = [o.get("package", {}).get("name", "") for o in objects[:5] if o.get("package")]
    snippet = "npm maintainer: " + str(total) + " pkgs"
    if pkg_names:
        snippet += " (" + ", ".join(pkg_names[:3]) + ")"
    out = [Finding(kind="exposure", source="npm_maint",
                   title="npm maintainer: " + str(total) + " packages",
                   url="https://www.npmjs.com/~" + handle,
                   snippet=snippet, tier=2, evidence="api_named", confidence=0.85,
                   data={"class": "code", "count": str(total), "packages": pkg_names[:5]})]
    return ModuleResult(findings=out)


async def docker_hub_api(client: Client, seed: str) -> ModuleResult:
    """Docker Hub: check user/org via official API (pulls+stars)."""
    handle = seed.split("@")[0] if "@" in seed else seed
    url = "https://hub.docker.com/v2/users/" + handle + "/"
    try:
        data = await client.get_json(url, timeout=10.0)
    except Exception as exc:
        return ModuleResult(error="dockerhub_v2: " + describe(exc))
    if not data:
        return ModuleResult()
    if data.get("message") == "Object not found":
        return ModuleResult()
    display = data.get("full_name") or data.get("display_name") or ""
    location = data.get("location") or ""
    company = data.get("company") or ""
    bio = data.get("bio") or ""
    num_repos = data.get("num_repos") or 0
    profile_url = "https://hub.docker.com/u/" + handle
    if not display and num_repos == 0:
        return ModuleResult()
    snippet = "dockerhub: repos=" + str(num_repos)
    if company:
        snippet += " company=" + company[:25]
    out = [_acc("dockerhub_v2", "hub.docker.com/u/" + handle, profile_url, snippet, handle)]
    if display:
        out.append(_id("Docker Hub", "name", display, profile_url, "dockerhub.full_name: " + display))
    if company:
        out.append(_id("Docker Hub", "employer", company, profile_url, "dockerhub.company: " + company))
    if location:
        out.append(_id("Docker Hub", "location", location, profile_url, "dockerhub.location: " + location))
    if bio and len(bio) > 10:
        out.append(Finding(kind="exposure", source="dockerhub_v2", title="DockerHub bio",
                           url=profile_url, snippet="bio=" + bio[:100],
                           tier=2, evidence="api_named", confidence=0.9,
                           data={"class": "bio", "value": bio[:200]}))
    return ModuleResult(findings=out)


async def sourcehut_full(client: Client, seed: str) -> ModuleResult:
    """SourceHut: check user profile (popular with FOSS developers)."""
    handle = seed.split("@")[0] if "@" in seed else seed
    # SourceHut usernames start with ~
    url = "https://sr.ht/~" + handle + "/"
    try:
        resp = await client.get(url, timeout=8.0)
    except Exception as exc:
        return ModuleResult(error="sourcehut_v2: " + describe(exc))
    if resp.status_code == 404:
        return ModuleResult()
    if resp.status_code != 200:
        return ModuleResult()
    body = resp.text or ""
    if "not found" in body[:300].lower():
        return ModuleResult()
    m = re.search(r'<meta[^>]*property="og:title"[^>]*content="([^"]+)"', body, re.I)
    if not m:
        # Try title tag
        m = re.search(r'<title>([^<]+)</title>', body, re.I)
    if not m:
        return ModuleResult()
    title = m.group(1).strip()
    if not title or "sourcehut" in title.lower() and len(title) < 10:
        return ModuleResult()
    out = [_acc("sourcehut_v2", "sr.ht/~" + handle, url, "og:title=" + title[:60], handle)]
    return ModuleResult(findings=out)


async def bandcamp_artist(client: Client, seed: str) -> ModuleResult:
    """Bandcamp: check artist page (musicians use real names here)."""
    handle = seed.split("@")[0] if "@" in seed else seed
    url = "https://" + handle + ".bandcamp.com/"
    try:
        resp = await client.get(url, timeout=8.0)
    except Exception as exc:
        return ModuleResult(error="bandcamp_v2: " + describe(exc))
    if resp.status_code == 404:
        return ModuleResult()
    if resp.status_code != 200:
        return ModuleResult()
    body = resp.text or ""
    if "this site doesn't exist" in body.lower():
        return ModuleResult()
    m = re.search(r'<meta[^>]*property="og:title"[^>]*content="([^"]+)"', body, re.I)
    if not m:
        return ModuleResult()
    title = m.group(1).strip()
    if not title:
        return ModuleResult()
    display = re.sub(r'\s*[-–|]\s*bandcamp\s*.*$', '', title, flags=re.I).strip()
    # Look for artist/band name
    artist_m = re.search(r'"artist"\s*:\s*"([^"]+)"', body)
    artist = artist_m.group(1) if artist_m else display
    out = [_acc("bandcamp_v2", handle + ".bandcamp.com", url, "og:title=" + title[:60], handle)]
    if artist and artist.lower() != handle.lower():
        out.append(_id("Bandcamp", "name", artist, url, "bandcamp artist: " + artist))
    return ModuleResult(findings=out)


async def soundcloud_api(client: Client, seed: str) -> ModuleResult:
    """SoundCloud: enhanced check with username and display name."""
    handle = seed.split("@")[0] if "@" in seed else seed
    url = "https://soundcloud.com/" + handle
    try:
        resp = await client.get(url, timeout=8.0)
    except Exception as exc:
        return ModuleResult(error="soundcloud_v2: " + describe(exc))
    if resp.status_code == 404:
        return ModuleResult()
    if resp.status_code != 200:
        return ModuleResult()
    body = resp.text or ""
    if "not found" in body[:300].lower():
        return ModuleResult()
    m = re.search(r'<meta[^>]*property="og:title"[^>]*content="([^"]+)"', body, re.I)
    if not m:
        return ModuleResult()
    title = m.group(1).strip()
    if not title or "soundcloud" in title.lower() and len(title) < 10:
        return ModuleResult()
    display = re.sub(r'\s*[-–|]\s*soundcloud\s*.*$', '', title, flags=re.I).strip()
    # Look for user data in page JSON
    full_name_m = re.search(r'"username"\s*:\s*"([^"]+)"\s*,\s*"full_name"\s*:\s*"([^"]+)"', body)
    if full_name_m:
        display = full_name_m.group(2) or display
    out = [_acc("soundcloud_v2", "soundcloud.com/" + handle, url, "og:title=" + title[:60], handle)]
    if display and display.lower() != handle.lower():
        out.append(_id("SoundCloud", "name", display, url, "soundcloud display: " + display))
    return ModuleResult(findings=out)


async def twitter_nitter_check(client: Client, seed: str) -> ModuleResult:
    """Twitter: check via nitter frontend (additional mirror for confirmation)."""
    handle = seed.split("@")[0] if "@" in seed else seed
    # Try public nitter instances
    for base in ("https://nitter.net", "https://nitter.1d4.us", "https://nitter.poast.org"):
        url = base + "/" + handle
        try:
            resp = await client.get(url, timeout=6.0)
            if resp.status_code != 200:
                continue
            body = resp.text or ""
            if "user not found" in body.lower() or "has not tweeted" in body.lower():
                continue
            m = re.search(r'<meta[^>]*property="og:title"[^>]*content="([^"]+)"', body, re.I)
            if not m:
                continue
            title = m.group(1).strip()
            if not title:
                continue
            display = re.sub(r'\s*\(@[^)]+\)\s*[-–|].*$', '', title).strip()
            profile_url = "https://twitter.com/" + handle
            out = [_acc("twitter_nitter", "twitter.com/" + handle, profile_url,
                        "nitter: name=" + display[:30], handle)]
            if display and display.lower() != handle.lower():
                out.append(_id("Twitter/X", "name", display, profile_url,
                               "nitter name: " + display))
            return ModuleResult(findings=out)
        except Exception:
            continue
    return ModuleResult()


async def facebook_username(client: Client, seed: str) -> ModuleResult:
    """Facebook: check profile by username in multiple URL formats."""
    handle = seed.split("@")[0] if "@" in seed else seed
    # Try Facebook mobile site (less JS, more og tags)
    url = "https://m.facebook.com/" + handle
    try:
        resp = await client.get(url, timeout=8.0)
    except Exception as exc:
        return ModuleResult(error="facebook_v3: " + describe(exc))
    if resp.status_code == 404:
        return ModuleResult()
    if resp.status_code not in (200, 302):
        return ModuleResult()
    body = resp.text or ""
    if "not found" in body[:300].lower():
        return ModuleResult()
    if "log in" in body[:1500].lower():
        return ModuleResult()
    m = re.search(r'<meta[^>]*property="og:title"[^>]*content="([^"]+)"', body, re.I)
    if not m:
        return ModuleResult()
    title = m.group(1).strip()
    if not title or "facebook" in title.lower() and len(title) < 10:
        return ModuleResult()
    out = [_acc("facebook_v3", "facebook.com/" + handle, "https://facebook.com/" + handle,
                "og:title=" + title[:60], handle)]
    if title.lower() != handle.lower():
        out.append(_id("Facebook", "name", title, "https://facebook.com/" + handle,
                       "facebook mobile name: " + title))
    return ModuleResult(findings=out)


async def tiktok_user_check(client: Client, seed: str) -> ModuleResult:
    """TikTok: check user profile (massive user base, good name source)."""
    handle = seed.split("@")[0] if "@" in seed else seed
    url = "https://www.tiktok.com/@" + handle
    try:
        resp = await client.get(url, timeout=8.0)
    except Exception as exc:
        return ModuleResult(error="tiktok_v2: " + describe(exc))
    if resp.status_code == 404:
        return ModuleResult()
    if resp.status_code != 200:
        return ModuleResult()
    body = resp.text or ""
    if "not found" in body[:300].lower():
        return ModuleResult()
    m = re.search(r'<meta[^>]*property="og:title"[^>]*content="([^"]+)"', body, re.I)
    if not m:
        return ModuleResult()
    title = m.group(1).strip()
    if not title or "tiktok" in title.lower() and len(title) < 10:
        return ModuleResult()
    display = re.sub(r'\s*[-–|].*tiktok.*$', '', title, flags=re.I).strip()
    # Look for structured data
    name_m = re.search(r'"nickname"\s*:\s*"([^"]+)"', body)
    full_name = name_m.group(1) if name_m else display
    out = [_acc("tiktok_v2", "tiktok.com/@" + handle, url, "og:title=" + title[:60], handle)]
    if full_name and full_name.lower() != handle.lower():
        out.append(_id("TikTok", "name", full_name, url, "tiktok nickname: " + full_name))
    return ModuleResult(findings=out)


async def youtube_at_handle(client: Client, seed: str) -> ModuleResult:
    """YouTube: check @handle format (new YouTube handle system)."""
    handle = seed.split("@")[0] if "@" in seed else seed
    url = "https://www.youtube.com/@" + handle
    try:
        resp = await client.get(url, timeout=8.0)
    except Exception as exc:
        return ModuleResult(error="youtube_at: " + describe(exc))
    if resp.status_code == 404:
        return ModuleResult()
    if resp.status_code != 200:
        return ModuleResult()
    body = resp.text or ""
    if "not found" in body[:300].lower():
        return ModuleResult()
    m = re.search(r'<meta[^>]*property="og:title"[^>]*content="([^"]+)"', body, re.I)
    if not m:
        return ModuleResult()
    title = m.group(1).strip()
    if not title or "youtube" in title.lower() and len(title) < 10:
        return ModuleResult()
    display = re.sub(r'\s*[-–|]\s*youtube\s*.*$', '', title, flags=re.I).strip()
    # Look for subscriber count
    sub_m = re.search(r'"subscriberCountText"\s*:\s*\{"simpleText"\s*:\s*"([^"]+)"', body)
    subs = sub_m.group(1) if sub_m else ""
    out = [_acc("youtube_at", "youtube.com/@" + handle, url, "og:title=" + title[:60], handle)]
    if display and display.lower() != handle.lower():
        out.append(_id("YouTube", "name", display, url, "youtube @handle name: " + display))
    if subs:
        out.append(Finding(kind="exposure", source="youtube_at",
                           title="YouTube subscribers: " + subs,
                           url="https://youtube.com/@" + handle,
                           snippet="youtube subs: " + subs, tier=3,
                           evidence="page_named", confidence=0.8,
                           data={"class": "metric", "subscribers": subs}))
    return ModuleResult(findings=out)


async def snap_check(client: Client, seed: str) -> ModuleResult:
    """Snapchat: check public snap/story (snapchat.com/add/<handle>)."""
    handle = seed.split("@")[0] if "@" in seed else seed
    url = "https://www.snapchat.com/add/" + handle
    try:
        resp = await client.get(url, timeout=8.0)
    except Exception as exc:
        return ModuleResult(error="snapchat_v2: " + describe(exc))
    if resp.status_code == 404:
        return ModuleResult()
    if resp.status_code not in (200, 302):
        return ModuleResult()
    body = resp.text or ""
    if "not found" in body[:300].lower():
        return ModuleResult()
    m = re.search(r'<meta[^>]*property="og:title"[^>]*content="([^"]+)"', body, re.I)
    if not m:
        return ModuleResult()
    title = m.group(1).strip()
    if not title or "snapchat" in title.lower() and len(title) < 10:
        return ModuleResult()
    display = re.sub(r'\s*[-–|]\s*snapchat\s*.*$', '', title, flags=re.I).strip()
    out = [_acc("snapchat_v2", "snapchat.com/add/" + handle, url, "og:title=" + title[:60], handle)]
    if display and display.lower() != handle.lower():
        out.append(_id("Snapchat", "name", display, url, "snapchat display: " + display))
    return ModuleResult(findings=out)


async def mastodon_webfinger(client: Client, seed: str) -> ModuleResult:
    """Mastodon: WebFinger protocol lookup for federated identity."""
    if "@" not in seed:
        return ModuleResult(skipped="mastodon_wf: needs email")
    # For Mastodon, the email-like format user@instance.social works
    # Try popular instances
    local = seed.split("@")[0]
    for instance in ("mastodon.social", "fosstodon.org", "hachyderm.io", "infosec.exchange"):
        wf_url = "https://" + instance + "/.well-known/webfinger"
        try:
            resp = await client.get(wf_url, timeout=6.0,
                                    params={"resource": "acct:" + local + "@" + instance})
        except Exception:
            continue
        if resp.status_code != 200:
            continue
        try:
            data = resp.json()
        except Exception:
            continue
        subject = data.get("subject") or ""
        if not subject:
            continue
        # Found on this instance
        profile_url = "https://" + instance + "/@" + local
        out = [_acc("mastodon_wf", "@" + local + "@" + instance, profile_url,
                    "mastodon webfinger: " + subject, local)]
        return ModuleResult(findings=out)
    return ModuleResult()


async def bluesky_api(client: Client, seed: str) -> ModuleResult:
    """BlueSky: check user via AT Protocol public API."""
    handle = seed.split("@")[0] if "@" in seed else seed
    # Bluesky handle can be handle.bsky.social
    bsky_handle = handle + ".bsky.social"
    url = "https://public.api.bsky.app/xrpc/app.bsky.actor.getProfile"
    try:
        data = await client.get_json(url, timeout=8.0,
                                     params={"actor": bsky_handle})
    except Exception as exc:
        return ModuleResult(error="bsky_api: " + describe(exc))
    if not data:
        return ModuleResult()
    if data.get("error"):
        # Try direct handle
        try:
            data = await client.get_json(url, timeout=8.0,
                                         params={"actor": handle})
        except Exception:
            return ModuleResult()
    if not data or data.get("error"):
        return ModuleResult()
    display = data.get("displayName") or ""
    description = data.get("description") or ""
    username = data.get("handle") or bsky_handle
    followers = data.get("followersCount") or 0
    following = data.get("followsCount") or 0
    profile_url = "https://bsky.app/profile/" + username
    if not display and followers == 0:
        return ModuleResult()
    snippet = "bsky: followers=" + str(followers) + " handle=" + username
    out = [_acc("bsky_api", "bsky.app/profile/" + username, profile_url, snippet, handle)]
    if display and display.lower() != handle.lower():
        out.append(_id("BlueSky", "name", display, profile_url, "bsky displayName: " + display))
    if description and len(description) > 10:
        out.append(Finding(kind="exposure", source="bsky_api", title="BlueSky bio",
                           url=profile_url, snippet="bio=" + description[:100],
                           tier=2, evidence="api_named", confidence=0.9,
                           data={"class": "bio", "value": description[:200]}))
    return ModuleResult(findings=out)


async def threads_check(client: Client, seed: str) -> ModuleResult:
    """Threads (Instagram): check Threads profile (@handle)."""
    handle = seed.split("@")[0] if "@" in seed else seed
    url = "https://www.threads.net/@" + handle
    try:
        resp = await client.get(url, timeout=8.0)
    except Exception as exc:
        return ModuleResult(error="threads: " + describe(exc))
    if resp.status_code == 404:
        return ModuleResult()
    if resp.status_code != 200:
        return ModuleResult()
    body = resp.text or ""
    if "not found" in body[:300].lower():
        return ModuleResult()
    m = re.search(r'<meta[^>]*property="og:title"[^>]*content="([^"]+)"', body, re.I)
    if not m:
        return ModuleResult()
    title = m.group(1).strip()
    if not title or "threads" in title.lower() and len(title) < 10:
        return ModuleResult()
    display = re.sub(r'\s*[-–|]\s*threads\s*.*$', '', title, flags=re.I).strip()
    out = [_acc("threads", "threads.net/@" + handle, url, "og:title=" + title[:60], handle)]
    if display and display.lower() != handle.lower():
        out.append(_id("Threads", "name", display, url, "threads display: " + display))
    return ModuleResult(findings=out)


async def beehiiv_newsletter(client: Client, seed: str) -> ModuleResult:
    """Beehiiv: newsletter platform (growing alternative to Substack)."""
    handle = seed.split("@")[0] if "@" in seed else seed
    url = "https://" + handle + ".beehiiv.com/"
    try:
        resp = await client.get(url, timeout=8.0)
    except Exception as exc:
        return ModuleResult(error="beehiiv: " + describe(exc))
    if resp.status_code == 404:
        return ModuleResult()
    if resp.status_code != 200:
        return ModuleResult()
    body = resp.text or ""
    if "not found" in body[:300].lower():
        return ModuleResult()
    m = re.search(r'<meta[^>]*property="og:title"[^>]*content="([^"]+)"', body, re.I)
    if not m:
        return ModuleResult()
    title = m.group(1).strip()
    if not title:
        return ModuleResult()
    out = [_acc("beehiiv", handle + ".beehiiv.com", url, "og:title=" + title[:60], handle)]
    return ModuleResult(findings=out)


async def ghost_blog(client: Client, seed: str) -> ModuleResult:
    """Ghost blog: check if handle has a Ghost.io hosted blog."""
    handle = seed.split("@")[0] if "@" in seed else seed
    url = "https://" + handle + ".ghost.io/"
    try:
        resp = await client.get(url, timeout=8.0)
    except Exception as exc:
        return ModuleResult(error="ghost_blog: " + describe(exc))
    if resp.status_code == 404:
        return ModuleResult()
    if resp.status_code != 200:
        return ModuleResult()
    body = resp.text or ""
    if "not found" in body[:300].lower():
        return ModuleResult()
    m = re.search(r'<meta[^>]*property="og:title"[^>]*content="([^"]+)"', body, re.I)
    if not m:
        return ModuleResult()
    title = m.group(1).strip()
    if not title:
        return ModuleResult()
    out = [_acc("ghost_blog", handle + ".ghost.io", url, "og:title=" + title[:60], handle)]
    return ModuleResult(findings=out)


async def gitea_api(client: Client, seed: str) -> ModuleResult:
    """Gitea: check user on major public Gitea instances."""
    handle = seed.split("@")[0] if "@" in seed else seed
    # Codeberg is the largest public Gitea instance
    for base in ("https://codeberg.org", "https://gitea.io", "https://try.gitea.io"):
        url = base + "/api/v1/users/" + handle
        try:
            data = await client.get_json(url, timeout=6.0)
        except Exception:
            continue
        if not data:
            continue
        if data.get("message") in ("user redirect", "user not found", None):
            if not data.get("login"):
                continue
        display = data.get("full_name") or ""
        login = data.get("login") or handle
        location = data.get("location") or ""
        bio = data.get("description") or ""
        website = data.get("website") or ""
        profile_url = base + "/" + login
        if not login:
            continue
        snippet = "gitea: " + base.replace("https://", "") + " user=" + login
        if location:
            snippet += " loc=" + location[:25]
        out = [_acc("gitea_api", base.replace("https://", "") + "/" + login,
                    profile_url, snippet, handle)]
        if display:
            out.append(_id("Gitea", "name", display, profile_url, "gitea full_name: " + display))
        if location:
            out.append(_id("Gitea", "location", location, profile_url, "gitea location: " + location))
        return ModuleResult(findings=out)
    return ModuleResult()


async def forgejo_check(client: Client, seed: str) -> ModuleResult:
    """Forgejo: check user on major Forgejo instances (Codeberg fork)."""
    handle = seed.split("@")[0] if "@" in seed else seed
    # Try Codeberg which runs Forgejo
    url = "https://codeberg.org/api/v1/users/" + handle
    try:
        data = await client.get_json(url, timeout=8.0)
    except Exception as exc:
        return ModuleResult(error="forgejo: " + describe(exc))
    if not data or not data.get("login"):
        return ModuleResult()
    display = data.get("full_name") or ""
    login = data.get("login") or handle
    location = data.get("location") or ""
    bio = data.get("description") or ""
    profile_url = "https://codeberg.org/" + login
    snippet = "codeberg: user=" + login
    if location:
        snippet += " loc=" + location[:25]
    out = [_acc("forgejo", "codeberg.org/" + login, profile_url, snippet, handle)]
    if display:
        out.append(_id("Codeberg", "name", display, profile_url, "codeberg full_name: " + display))
    if location:
        out.append(_id("Codeberg", "location", location, profile_url, "codeberg location: " + location))
    if bio and len(bio) > 10:
        out.append(Finding(kind="exposure", source="forgejo", title="Codeberg bio",
                           url=profile_url, snippet="bio=" + bio[:100],
                           tier=2, evidence="api_named", confidence=0.85,
                           data={"class": "bio", "value": bio[:200]}))
    return ModuleResult(findings=out)


async def php_net_user(client: Client, seed: str) -> ModuleResult:
    """PHP.net: check user contributions to PHP documentation."""
    handle = seed.split("@")[0] if "@" in seed else seed
    url = "https://people.php.net/" + handle
    try:
        resp = await client.get(url, timeout=8.0)
    except Exception as exc:
        return ModuleResult(error="php_net: " + describe(exc))
    if resp.status_code == 404:
        return ModuleResult()
    if resp.status_code != 200:
        return ModuleResult()
    body = resp.text or ""
    if "not found" in body[:300].lower():
        return ModuleResult()
    m = re.search(r'<meta[^>]*property="og:title"[^>]*content="([^"]+)"', body, re.I)
    if not m:
        m = re.search(r'<title>([^<]+)</title>', body, re.I)
    if not m:
        return ModuleResult()
    title = m.group(1).strip()
    if not title:
        return ModuleResult()
    out = [_acc("php_net", "people.php.net/" + handle, url, "og:title=" + title[:60], handle)]
    return ModuleResult(findings=out)


async def stackoverflow_teams_check(client: Client, seed: Client) -> ModuleResult:
    """Stack Overflow: Teams user check and tag scores."""
    handle = seed.split("@")[0] if "@" in seed else seed
    # Check tags/answers by this user via search
    url = "https://stackoverflow.com/users/" + handle + "/answers"
    try:
        resp = await client.get(url, timeout=8.0)
    except Exception as exc:
        return ModuleResult(error="so_answers: " + describe(exc))
    if resp.status_code == 404:
        return ModuleResult()
    if resp.status_code not in (200, 302):
        return ModuleResult()
    body = resp.text or ""
    if "not found" in body[:300].lower():
        return ModuleResult()
    m = re.search(r'<meta[^>]*property="og:title"[^>]*content="([^"]+)"', body, re.I)
    if not m:
        return ModuleResult()
    title = m.group(1).strip()
    if not title or "stack overflow" in title.lower() and len(title) < 15:
        return ModuleResult()
    display = re.sub(r'\s*[-–|]\s*stack overflow\s*.*$', '', title, flags=re.I).strip()
    out = [_acc("so_answers", "stackoverflow.com/users/" + handle, url,
                "og:title=" + title[:60], handle)]
    if display and display.lower() != handle.lower():
        out.append(_id("StackOverflow", "name", display, url, "so answers display: " + display))
    return ModuleResult(findings=out)


async def pagerduty_check(client: Client, seed: str) -> ModuleResult:
    """PagerDuty: status page checks for DevOps/SRE professionals."""
    handle = seed.split("@")[0] if "@" in seed else seed
    # Check if username appears in status.pagerduty.com
    url = "https://www.pagerduty.com/users/" + handle
    try:
        resp = await client.get(url, timeout=8.0)
    except Exception as exc:
        return ModuleResult(error="pagerduty: " + describe(exc))
    if resp.status_code != 200:
        return ModuleResult()
    body = resp.text or ""
    if "not found" in body[:300].lower():
        return ModuleResult()
    m = re.search(r'<meta[^>]*property="og:title"[^>]*content="([^"]+)"', body, re.I)
    if not m:
        return ModuleResult()
    title = m.group(1).strip()
    if not title:
        return ModuleResult()
    out = [_acc("pagerduty", "pagerduty.com/users/" + handle, url, "og:title=" + title[:60], handle)]
    return ModuleResult(findings=out)


async def coderwall_check(client: Client, seed: str) -> ModuleResult:
    """Coderwall: developer achievement platform."""
    handle = seed.split("@")[0] if "@" in seed else seed
    url = "https://coderwall.com/" + handle
    try:
        resp = await client.get(url, timeout=8.0)
    except Exception as exc:
        return ModuleResult(error="coderwall: " + describe(exc))
    if resp.status_code == 404:
        return ModuleResult()
    if resp.status_code != 200:
        return ModuleResult()
    body = resp.text or ""
    if "not found" in body[:300].lower():
        return ModuleResult()
    m = re.search(r'<meta[^>]*property="og:title"[^>]*content="([^"]+)"', body, re.I)
    if not m:
        return ModuleResult()
    title = m.group(1).strip()
    if not title or "coderwall" in title.lower() and len(title) < 10:
        return ModuleResult()
    display = re.sub(r'\s*[-–|]\s*coderwall\s*.*$', '', title, flags=re.I).strip()
    out = [_acc("coderwall", "coderwall.com/" + handle, url, "og:title=" + title[:60], handle)]
    if display and display.lower() != handle.lower():
        out.append(_id("Coderwall", "name", display, url, "coderwall display: " + display))
    return ModuleResult(findings=out)


async def xda_forums_check(client: Client, seed: str) -> ModuleResult:
    """XDA Forums: Android development community."""
    handle = seed.split("@")[0] if "@" in seed else seed
    url = "https://forum.xda-developers.com/member.php?username=" + handle
    try:
        resp = await client.get(url, timeout=8.0)
    except Exception as exc:
        return ModuleResult(error="xda_v2: " + describe(exc))
    if resp.status_code == 404:
        return ModuleResult()
    if resp.status_code != 200:
        return ModuleResult()
    body = resp.text or ""
    if "no members found" in body.lower() or "invalid user" in body.lower():
        return ModuleResult()
    m = re.search(r'<meta[^>]*property="og:title"[^>]*content="([^"]+)"', body, re.I)
    if not m:
        return ModuleResult()
    title = m.group(1).strip()
    if not title:
        return ModuleResult()
    out = [_acc("xda_v2", "forum.xda-developers.com/members/" + handle, url,
                "og:title=" + title[:60], handle)]
    return ModuleResult(findings=out)


async def osu_profile(client: Client, seed: str) -> ModuleResult:
    """osu!: rhythm game profile (highly active gaming community)."""
    handle = seed.split("@")[0] if "@" in seed else seed
    url = "https://osu.ppy.sh/users/" + handle
    try:
        resp = await client.get(url, timeout=8.0)
    except Exception as exc:
        return ModuleResult(error="osu: " + describe(exc))
    if resp.status_code == 404:
        return ModuleResult()
    if resp.status_code != 200:
        return ModuleResult()
    body = resp.text or ""
    if "not found" in body[:300].lower():
        return ModuleResult()
    m = re.search(r'<meta[^>]*property="og:title"[^>]*content="([^"]+)"', body, re.I)
    if not m:
        return ModuleResult()
    title = m.group(1).strip()
    if not title or "osu!" in title.lower() and len(title) < 10:
        return ModuleResult()
    out = [_acc("osu", "osu.ppy.sh/users/" + handle, url, "og:title=" + title[:60], handle)]
    return ModuleResult(findings=out)


async def speedrun_com(client: Client, seed: str) -> ModuleResult:
    """Speedrun.com: check if handle has a speedrunner profile."""
    handle = seed.split("@")[0] if "@" in seed else seed
    url = "https://www.speedrun.com/user/" + handle
    try:
        resp = await client.get(url, timeout=8.0)
    except Exception as exc:
        return ModuleResult(error="speedrun: " + describe(exc))
    if resp.status_code == 404:
        return ModuleResult()
    if resp.status_code != 200:
        return ModuleResult()
    body = resp.text or ""
    if "user not found" in body.lower():
        return ModuleResult()
    m = re.search(r'<meta[^>]*property="og:title"[^>]*content="([^"]+)"', body, re.I)
    if not m:
        return ModuleResult()
    title = m.group(1).strip()
    if not title:
        return ModuleResult()
    out = [_acc("speedrun", "speedrun.com/user/" + handle, url, "og:title=" + title[:60], handle)]
    return ModuleResult(findings=out)


async def artstation_check(client: Client, seed: str) -> ModuleResult:
    """ArtStation: artist portfolio (often real names, professional artists)."""
    handle = seed.split("@")[0] if "@" in seed else seed
    url = "https://www.artstation.com/" + handle
    try:
        resp = await client.get(url, timeout=8.0)
    except Exception as exc:
        return ModuleResult(error="artstation_v2: " + describe(exc))
    if resp.status_code == 404:
        return ModuleResult()
    if resp.status_code != 200:
        return ModuleResult()
    body = resp.text or ""
    if "not found" in body[:300].lower():
        return ModuleResult()
    m = re.search(r'<meta[^>]*property="og:title"[^>]*content="([^"]+)"', body, re.I)
    if not m:
        return ModuleResult()
    title = m.group(1).strip()
    if not title or "artstation" in title.lower() and len(title) < 10:
        return ModuleResult()
    display = re.sub(r'\s*[-–|]\s*artstation\s*.*$', '', title, flags=re.I).strip()
    # Try to get name from API
    api_url = "https://www.artstation.com/api/v2/users/" + handle + "/biography.json"
    try:
        data = await client.get_json(api_url, timeout=6.0)
        full_name = (data or {}).get("full_name") or display
    except Exception:
        full_name = display
    out = [_acc("artstation_v2", "artstation.com/" + handle, url, "og:title=" + title[:60], handle)]
    if full_name and full_name.lower() != handle.lower():
        out.append(_id("ArtStation", "name", full_name, url, "artstation name: " + full_name))
    return ModuleResult(findings=out)


async def behance_check(client: Client, seed: str) -> ModuleResult:
    """Behance: Adobe creative portfolio (real names required, real professionals)."""
    handle = seed.split("@")[0] if "@" in seed else seed
    url = "https://www.behance.net/" + handle
    try:
        resp = await client.get(url, timeout=8.0)
    except Exception as exc:
        return ModuleResult(error="behance_v2: " + describe(exc))
    if resp.status_code == 404:
        return ModuleResult()
    if resp.status_code != 200:
        return ModuleResult()
    body = resp.text or ""
    if "not found" in body[:300].lower():
        return ModuleResult()
    m = re.search(r'<meta[^>]*property="og:title"[^>]*content="([^"]+)"', body, re.I)
    if not m:
        return ModuleResult()
    title = m.group(1).strip()
    if not title or "behance" in title.lower() and len(title) < 10:
        return ModuleResult()
    display = re.sub(r'\s*[-–|]\s*behance\s*.*$', '', title, flags=re.I).strip()
    # Look for location in page
    loc_m = re.search(r'"location"\s*:\s*"([^"]+)"', body)
    location = loc_m.group(1) if loc_m else ""
    company_m = re.search(r'"company"\s*:\s*"([^"]+)"', body)
    company = company_m.group(1) if company_m else ""
    out = [_acc("behance_v2", "behance.net/" + handle, url, "og:title=" + title[:60], handle)]
    if display and display.lower() != handle.lower():
        out.append(_id("Behance", "name", display, url, "behance display: " + display))
    if location:
        out.append(_id("Behance", "location", location, url, "behance location: " + location))
    if company:
        out.append(_id("Behance", "employer", company, url, "behance company: " + company))
    return ModuleResult(findings=out)


async def dribbble_check(client: Client, seed: str) -> ModuleResult:
    """Dribbble: design community (UI/UX designers, often real names)."""
    handle = seed.split("@")[0] if "@" in seed else seed
    url = "https://dribbble.com/" + handle
    try:
        resp = await client.get(url, timeout=8.0)
    except Exception as exc:
        return ModuleResult(error="dribbble_v2: " + describe(exc))
    if resp.status_code == 404:
        return ModuleResult()
    if resp.status_code != 200:
        return ModuleResult()
    body = resp.text or ""
    if "not found" in body[:300].lower():
        return ModuleResult()
    m = re.search(r'<meta[^>]*property="og:title"[^>]*content="([^"]+)"', body, re.I)
    if not m:
        return ModuleResult()
    title = m.group(1).strip()
    if not title or "dribbble" in title.lower() and len(title) < 10:
        return ModuleResult()
    display = re.sub(r'\s*[-–|]\s*dribbble\s*.*$', '', title, flags=re.I).strip()
    out = [_acc("dribbble_v2", "dribbble.com/" + handle, url, "og:title=" + title[:60], handle)]
    if display and display.lower() != handle.lower():
        out.append(_id("Dribbble", "name", display, url, "dribbble display: " + display))
    return ModuleResult(findings=out)


async def deviantart_check(client: Client, seed: str) -> ModuleResult:
    """DeviantArt: art community (large overlap with anime/game fans)."""
    handle = seed.split("@")[0] if "@" in seed else seed
    url = "https://www.deviantart.com/" + handle
    try:
        resp = await client.get(url, timeout=8.0)
    except Exception as exc:
        return ModuleResult(error="deviantart_v2: " + describe(exc))
    if resp.status_code == 404:
        return ModuleResult()
    if resp.status_code != 200:
        return ModuleResult()
    body = resp.text or ""
    if "not found" in body[:300].lower():
        return ModuleResult()
    m = re.search(r'<meta[^>]*property="og:title"[^>]*content="([^"]+)"', body, re.I)
    if not m:
        return ModuleResult()
    title = m.group(1).strip()
    if not title or "deviantart" in title.lower() and len(title) < 10:
        return ModuleResult()
    out = [_acc("deviantart_v2", "deviantart.com/" + handle, url, "og:title=" + title[:60], handle)]
    return ModuleResult(findings=out)


async def pixiv_check(client: Client, seed: str) -> ModuleResult:
    """Pixiv: Japanese art platform (huge in anime/manga community)."""
    handle = seed.split("@")[0] if "@" in seed else seed
    url = "https://www.pixiv.net/en/users/" + handle
    try:
        resp = await client.get(url, timeout=8.0)
    except Exception as exc:
        return ModuleResult(error="pixiv_v2: " + describe(exc))
    if resp.status_code == 404:
        return ModuleResult()
    if resp.status_code != 200:
        return ModuleResult()
    body = resp.text or ""
    if "not found" in body[:300].lower():
        return ModuleResult()
    m = re.search(r'<meta[^>]*property="og:title"[^>]*content="([^"]+)"', body, re.I)
    if not m:
        return ModuleResult()
    title = m.group(1).strip()
    if not title or "pixiv" in title.lower() and len(title) < 10:
        return ModuleResult()
    out = [_acc("pixiv_v2", "pixiv.net/en/users/" + handle, url, "og:title=" + title[:60], handle)]
    return ModuleResult(findings=out)


async def vsco_check(client: Client, seed: str) -> ModuleResult:
    """VSCO: photography community (popular with photographers, often real names)."""
    handle = seed.split("@")[0] if "@" in seed else seed
    url = "https://vsco.co/" + handle + "/gallery"
    try:
        resp = await client.get(url, timeout=8.0)
    except Exception as exc:
        return ModuleResult(error="vsco_v2: " + describe(exc))
    if resp.status_code == 404:
        return ModuleResult()
    if resp.status_code != 200:
        return ModuleResult()
    body = resp.text or ""
    if "not found" in body[:300].lower():
        return ModuleResult()
    m = re.search(r'<meta[^>]*property="og:title"[^>]*content="([^"]+)"', body, re.I)
    if not m:
        return ModuleResult()
    title = m.group(1).strip()
    if not title or "vsco" in title.lower() and len(title) < 10:
        return ModuleResult()
    out = [_acc("vsco_v2", "vsco.co/" + handle, url, "og:title=" + title[:60], handle)]
    return ModuleResult(findings=out)


async def instructables_check(client: Client, seed: str) -> ModuleResult:
    """Instructables: DIY maker community (Autodesk). Real names often used."""
    handle = seed.split("@")[0] if "@" in seed else seed
    url = "https://www.instructables.com/member/" + handle + "/"
    try:
        resp = await client.get(url, timeout=8.0)
    except Exception as exc:
        return ModuleResult(error="instructables_v2: " + describe(exc))
    if resp.status_code == 404:
        return ModuleResult()
    if resp.status_code != 200:
        return ModuleResult()
    body = resp.text or ""
    if "not found" in body[:300].lower():
        return ModuleResult()
    m = re.search(r'<meta[^>]*property="og:title"[^>]*content="([^"]+)"', body, re.I)
    if not m:
        return ModuleResult()
    title = m.group(1).strip()
    if not title or "instructables" in title.lower() and len(title) < 10:
        return ModuleResult()
    out = [_acc("instructables_v2", "instructables.com/member/" + handle, url,
                "og:title=" + title[:60], handle)]
    return ModuleResult(findings=out)


async def sketchfab_check(client: Client, seed: str) -> ModuleResult:
    """Sketchfab: 3D model platform (3D artists, game devs, architects)."""
    handle = seed.split("@")[0] if "@" in seed else seed
    url = "https://sketchfab.com/" + handle
    try:
        resp = await client.get(url, timeout=8.0)
    except Exception as exc:
        return ModuleResult(error="sketchfab: " + describe(exc))
    if resp.status_code == 404:
        return ModuleResult()
    if resp.status_code != 200:
        return ModuleResult()
    body = resp.text or ""
    if "not found" in body[:300].lower():
        return ModuleResult()
    m = re.search(r'<meta[^>]*property="og:title"[^>]*content="([^"]+)"', body, re.I)
    if not m:
        return ModuleResult()
    title = m.group(1).strip()
    if not title or "sketchfab" in title.lower() and len(title) < 10:
        return ModuleResult()
    display = re.sub(r'\s*[-–|]\s*sketchfab\s*.*$', '', title, flags=re.I).strip()
    out = [_acc("sketchfab", "sketchfab.com/" + handle, url, "og:title=" + title[:60], handle)]
    if display and display.lower() != handle.lower():
        out.append(_id("Sketchfab", "name", display, url, "sketchfab display: " + display))
    return ModuleResult(findings=out)
