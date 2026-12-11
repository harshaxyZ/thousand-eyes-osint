"""Page fields: what a profile page says about its owner, read off the page itself.

An account line says "this handle exists on this site". The person reading the dossier
wants the page behind it: the display name, the bio, the links out, when the account was
made, where they say they are, how many people follow them. Those are on the page, in the
page's own metadata, so this module reads them and nothing else.

THE RULES, and they are the whole design:
  * The page must name the handle. A 200 for a lookalike, or a site that answers 200 for
    anything, never yields a field - the same gate the account line itself passed.
  * A field exists only when the page states it. There is no default, no inference from a
    URL pattern, no filling a location because the site is country-specific.
  * Every field keeps the URL it was read from, so the dossier can print the proof on the
    same line. A field without a proof is not printed at all.
  * A field the page does not show is absent, not empty. The dossier omits it.
"""

from __future__ import annotations

import html as _html
import json
import re

# Labels are the words the dossier prints. Keep them short and literal: "display name",
# "bio", "links", "joined", "location", "followers".
LABELS = {
    "display_name": "display name",
    "bio": "bio",
    "links": "links",
    "joined": "joined",
    "location": "location",
    "followers": "followers",
}

_META = re.compile(r"<meta\s+[^>]*>", re.I)
_ATTR = re.compile(r'([a-zA-Z:_-]+)\s*=\s*"([^"]*)"')
_JSONLD = re.compile(r'<script[^>]+application/ld\+json[^>]*>(.*?)</script>', re.I | re.S)
_TITLE = re.compile(r"<title[^>]*>(.*?)</title>", re.I | re.S)
_ANCHOR = re.compile(r'<a\s+[^>]*href="([^"]+)"[^>]*>(.*?)</a>', re.I | re.S)
_TAG = re.compile(r"<[^>]+>")
_FOLLOWERS = re.compile(r"([\d][\d,.\s]{0,12})\s*(followers|followers\b|subscribers)", re.I)
_JOINED = re.compile(r"(?:joined|member since|joined on)\s*[:<]?\s*([A-Za-z]{3,9}\.?\s+\d{1,2},?\s+\d{4}|\d{4}-\d{2}-\d{2}|[A-Za-z]{3,9}\.?\s+\d{4})", re.I)
_LINK_HOSTS = ("github.com", "twitter.com", "x.com", "linkedin.com", "instagram.com",
               "youtube.com", "t.me", "mastodon", "bsky.app", "keybase.io", "gitlab.com")


def _clean(s: str) -> str:
    s = _html.unescape(_TAG.sub(" ", str(s or "")))
    return " ".join(s.split())


def _meta_map(html: str) -> dict:
    out = {}
    for tag in _META.findall(html or ""):
        attrs = dict(_ATTR.findall(tag))
        key = (attrs.get("property") or attrs.get("name") or "").lower()
        val = attrs.get("content") or ""
        if key and val and key not in out:
            out[key] = _clean(val)
    return out


def _jsonld_blocks(html: str) -> list:
    out = []
    for raw in _JSONLD.findall(html or ""):
        try:
            d = json.loads(raw.strip())
        except Exception:
            continue
        for item in (d if isinstance(d, list) else [d]):
            if isinstance(item, dict):
                out.append(item)
                graph = item.get("@graph")
                if isinstance(graph, list):
                    out.extend([g for g in graph if isinstance(g, dict)])
    return out


def _links(html: str, page_url: str) -> list:
    seen, out = set(), []
    for href, text in _ANCHOR.findall(html or ""):
        h = _html.unescape(href.strip())
        if not h.startswith("http"):
            continue
        if h.rstrip("/") == page_url.rstrip("/"):
            continue
        low = h.lower()
        if not any(host in low for host in _LINK_HOSTS):
            continue
        if h in seen:
            continue
        seen.add(h)
        out.append(h)
        if len(out) >= 5:
            break
    return out


def _fmt_count(raw: str) -> str:
    digits = re.sub(r"[^\d]", "", raw or "")
    if not digits:
        return ""
    n = int(digits)
    if n >= 1_000_000:
        return ("%.1fm" % (n / 1_000_000.0)).replace(".0m", "m")
    if n >= 1_000:
        return ("%.1fk" % (n / 1_000.0)).replace(".0k", "k")
    return str(n)


def fields_from_html(html: str, handle: str, page_url: str) -> dict:
    """Read the fields the page states. Returns {} when the page does not name the handle.

    Pure function so it can be tested without the network: the network wrapper below is
    the only part that needs a client.
    """
    body = html or ""
    if not handle or handle.lower() not in body.lower():
        # The page never mentions the handle, so it is not this person's page and nothing
        # on it can be printed as a field of theirs. This is the same rule the account
        # line passed to get here.
        return {}
    meta = _meta_map(body)
    out = {}

    title = _clean(_TITLE.search(body).group(1)) if _TITLE.search(body) else ""
    name = ""
    for block in _jsonld_blocks(body):
        if not name and str(block.get("@type", "")).lower() in (
                "person", "profilepage", "organization"):
            cand = block.get("name") or block.get("alternateName")
            if cand:
                name = _clean(cand)
        if not name and block.get("givenName"):
            name = _clean((block.get("givenName") or "") + " " + (block.get("familyName") or ""))
    if not name:
        name = meta.get("og:title") or meta.get("profile:first_name") or ""
    if name:
        out["display_name"] = name[:80]

    bio = ""
    for block in _jsonld_blocks(body):
        if block.get("description"):
            bio = _clean(block.get("description"))
            break
    if not bio:
        bio = meta.get("og:description") or meta.get("description") or ""
    if bio and bio.lower() != out.get("display_name", "").lower():
        out["bio"] = bio[:200]

    links = _links(body, page_url)
    if links:
        out["links"] = ", ".join(links[:3])

    m = _JOINED.search(body)
    if m:
        out["joined"] = _clean(m.group(1))

    loc = ""
    for block in _jsonld_blocks(body):
        addr = block.get("address")
        if isinstance(addr, dict):
            loc = ", ".join([str(addr.get(k)) for k in ("addressLocality", "addressCountry")
                             if addr.get(k)])
        elif isinstance(addr, str):
            loc = addr
        if loc:
            break
    if not loc:
        loc = meta.get("profile:location") or meta.get("og:locality") or ""
    if loc:
        out["location"] = _clean(loc)[:80]

    m = _FOLLOWERS.search(body)
    if m:
        c = _fmt_count(m.group(1))
        if c:
            out["followers"] = c
    return out


async def extract(client, url: str, handle: str, timeout: float = 8.0) -> dict:
    """Fetch one profile page and return the fields it states, each with its proof URL.

    Returns {label: (value, url)} ready to print, or {} when the page does not name the
    handle or states nothing.
    """
    if not url or not handle:
        return {}
    try:
        r = await client.get(url, cache=True, timeout=timeout)
    except Exception:
        return {}
    if r.status_code != 200:
        return {}
    got = fields_from_html(r.text or "", handle, url)
    return {LABELS[k]: (v, url) for k, v in got.items() if k in LABELS and v}
