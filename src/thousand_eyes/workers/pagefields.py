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


def _host_of(url: str) -> str:
    from urllib.parse import urlparse
    try:
        return (urlparse(url).netloc or "").lower().replace("www.", "")
    except Exception:
        return ""


def _site(url: str) -> str:
    """The site a url belongs to: docs.github.com and github.com are one site.

    Compared by the last two labels, because GitHub's own footer links (docs.github.com,
    learn.github.com) are a different host and were printed as the subject's links.
    """
    host = _host_of(url)
    parts = [p for p in host.split(".") if p]
    return ".".join(parts[-2:]) if len(parts) >= 2 else host


def _links(html: str, page_url: str) -> list:
    """The links the page offers as HIS, not the site's own navigation.

    Two filters, and both were needed: measured on a GitHub profile, a plain "known hosts"
    filter returned github.com/platform, github.com/features/copilot and
    github.com/features/actions - the site's own menu, printed as if they were his links.
    So a link must leave the page's own host, and must be either a rel=me/nofollow link
    (what a profile uses for the owner's other homes) or a known profile host.
    """
    page_site = _site(page_url)
    seen, out = set(), []
    for tag_href in _ANCHOR.findall(html or ""):
        h = _html.unescape(tag_href[0].strip())
        if not h.startswith("http"):
            continue
        host = _host_of(h)
        if not host or _site(h) == page_site:
            continue
        if not any(host.endswith(x) for x in _LINK_HOSTS):
            continue
        if h in seen:
            continue
        seen.add(h)
        out.append(h)
        if len(out) >= 3:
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
        # A profile that marks its own name up (GitHub's vcard does) states it directly.
        m = re.search(r'<span[^>]*class="[^"]*p-name[^"]*"[^>]*>(.*?)</span>', body, re.I | re.S)
        if m:
            name = _clean(m.group(1))
    if not name:
        m = re.search(r'itemprop="name"[^>]*content="([^"]+)"', body, re.I)
        if m:
            name = _clean(m.group(1))
    if not name:
        name = meta.get("og:title") or meta.get("profile:first_name") or ""
    if name:
        # "harshaxyZ - Overview" is a page title, not a display name; and a name identical
        # to the handle states nothing the account line did not already say.
        name = name.split(" | ")[0].strip()          # "Xyz - Profile | Pinterest"
        name = re.sub(r"\s+[-\u00b7]\s+[^-\u00b7]{1,20}$", "", name).strip()
        name = re.sub(r"\s*\(" + re.escape(handle) + r"\)\s*$", "", name,
                      flags=re.I).strip()
        if name and name.lower() not in (handle.lower(), handle.lower() + "'s profile"):
            out["display_name"] = name[:80]

    bio = ""
    for block in _jsonld_blocks(body):
        if block.get("description"):
            bio = _clean(block.get("description"))
            break
    if not bio:
        bio = meta.get("og:description") or meta.get("description") or ""
    if bio:
        # og:description on a profile often ends with the site's own suffix.
        bio = re.sub(r"\s+[-\u00b7|]\s+" + re.escape(handle) + r"\s*$", "", bio,
                     flags=re.I).strip()
        # A bio that names the handle is the site talking about itself, not the person:
        # measured, Telegram states "You can contact @handle right away." and Pinterest
        # states "See what Xyz (handle) has discovered on Pinterest...". Neither is a bio.
        if handle.lower() in bio.lower():
            bio = ""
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
    order = ("display_name", "bio", "location", "links", "joined", "followers")
    return {LABELS[k]: (got[k], url) for k in order if k in got and got[k]}


def _page_like(url: str) -> bool:
    """A url worth reading as a profile page: not a search query, not an API endpoint."""
    low = str(url or "").lower()
    if not low.startswith("http"):
        return False
    return not ("/api/" in low or "?q=" in low or "/search" in low)


async def attach(ctx, limit: int = 10) -> int:
    """Read the page behind every printed account, once, and record what it states.

    Called by the pipeline once the accounts are settled: an account line says a handle
    exists on a site, and this is the pass that says who the person behind it is. Bounded
    on purpose - one fetch per account, at most `limit` accounts, and it stops rather than
    eating the run's last seconds, because a dossier that prints four lines and no proofs
    is worse than one that prints four lines with them.

    Each field is recorded as an `account_field` claim keyed to its account, carrying the
    page's url as its proof, so the dossier can print it under that account and nowhere
    else. A page that states nothing writes nothing.
    """
    from ..identity.claim import Proof

    claims = []
    for fld in ("social", "network", "account"):
        claims.extend(ctx.ledger.claims(fld))
    # Which page to read, when a claim carries more than one url: a profile page, never a
    # search or API endpoint. The mastodon arm records its search query as the proof url,
    # and reading that returns a JSON blob that states nothing about the person.
    cands = []
    for c in claims:
        platform, _, handle = str(c.value or "").partition(":")
        urls = [u for u in c.urls() if _page_like(u)]
        if not urls:
            continue      # a registration check has no page to read
        cands.append((0 if getattr(c, "email_keyed", False) else 1,
                      platform.strip(), handle.strip(), urls[0]))
    # Tied to the address first: those are the accounts whose page is certainly his.
    cands.sort()
    seen, read, written = set(), 0, 0
    for _tie, platform, handle, page in cands:
        key = (platform.lower(), handle.lower())
        if key in seen:
            continue
        seen.add(key)
        if read >= limit or ctx.remaining() < 1.5:
            break
        read += 1
        got = await extract(ctx.client, page, handle or platform)
        is_keyed = (_tie == 0)
        for label, (value, url) in got.items():
            made = ctx.ledger.add(
                "account_field",
                "%s:%s|%s=%s" % (platform.strip(), handle.strip(), label, value),
                Proof(source="profile_page", url=url, snippet=value[:120],
                      evidence="profile_page"))
            if made is not None:
                written += 1
            # For email-keyed accounts, the display name on the profile page IS the
            # person's real name — promote it to full_name so section 1 can appear.
            if is_keyed and label in ("display name", "name", "real name", "full name"):
                from ..identity.claim import Proof as _P
                from ..workers.mapping import _is_handle_shaped
                clean = str(value or "").strip()
                if clean and not _is_handle_shaped(clean, ctx):
                    ctx.ledger.add("full_name", clean,
                                   _P(source="profile_page", url=url,
                                      snippet="display_name=" + clean[:120],
                                      evidence="email_keyed"))
    return written
