"""A sweep result is a candidate, not an account.

Measured on a real handle, the three sweeps returned 14 URLs, and three of them were not
profiles at all: a 404 that echoed the handle back in the page, a Twitch page that answers
200 for any string at all, and two username-availability endpoints whose whole purpose is
to answer "is this name free". A check that asks "does the page mention the handle" passes
all of them, because a not-found page repeats the URL you asked for.

So a candidate becomes an account only when its own page names the handle in the title or
the og:title, the title is not a generic wall, and the response was a 200. Anything else is
dropped with a reason, and the count of drops is reported - a page that was fetched and
refused is a gap with a cause, not an absence.
"""

from __future__ import annotations

import re

PROBE_MARKERS = (
    "/usernames/validate", "username_available", "username-check", "username_check",
    "/users/check", "/api/v1/users/", "check_username", "usernameexists",
)

# Titles a site serves when there is no profile behind the URL: a login wall, a bot wall,
# or the site's own name with nothing else in it.
GENERIC_TITLES = {
    "", "twitch", "youtube", "instagram", "facebook", "pinterest", "tiktok", "x",
    "just a moment...", "attention required! | cloudflare", "access denied",
    "log in", "login", "sign in", "sign up", "error", "404", "404 not found",
    "page not found", "not found", "forbidden", "redirecting...",
}

_TITLE = re.compile(r"<title[^>]*>(.*?)</title>", re.S | re.I)
_OG = re.compile(
    r'<meta[^>]+(?:property|name)=["\']og:title["\'][^>]*content=["\']([^"\']*)', re.I)


def is_probe(url: str) -> bool:
    u = str(url or "").lower()
    return any(m in u for m in PROBE_MARKERS)


def page_titles(html: str):
    """(title, og:title), whitespace-collapsed, first 200 characters each."""
    def one(m):
        return " ".join((m.group(1) if m else "").split())[:200]
    return one(_TITLE.search(html or "")), one(_OG.search(html or ""))


def names_handle(title: str, og: str, handle: str) -> bool:
    """The page names this handle, and is not merely the site's own name."""
    h = str(handle or "").strip().lstrip("@").lower()
    if not h:
        return False
    for t in (title, og):
        low = str(t or "").strip().lower()
        if low in GENERIC_TITLES:
            continue
        if h in low:
            return True
    return False


def ties_back(html: str, handle: str, names, email: str = "") -> str:
    """How the profile itself points back at the person, if it does.

    A profile at the right handle is not proof the account is theirs - someone else can
    hold the same handle on another site, and on a real run the display names disagreed
    with each other. So this looks for the profile saying something that only he would
    say: his proved name, his address, or a link to the account that is provably his.
    """
    body = (html or "")[:400000]
    low = body.lower()
    if email and email.lower() in low:
        return "the profile prints this address"
    for n in names:
        n = str(n or "").strip()
        if len(n) >= 4 and n.lower() in low:
            return "the profile names " + n
    if handle and ("github.com/" + handle.lower()) in low:
        return "the profile links to github.com/" + handle
    return ""


_OG_IMAGE = re.compile(
    r'<meta[^>]+(?:property|name)=["\']og:image["\'][^>]*content=["\']([^"\']+)', re.I)
_IMG = re.compile(r'<img[^>]+src=["\']([^"\']+)', re.I)


def pick_image(html: str, base: str = "") -> str:
    """The one image a profile serves about itself: og:image first, then the first <img>.

    One image per candidate on purpose. A page can carry a dozen, and fetching them all to
    hunt for a match is how a verification step eats a run's clock for a maybe.
    """
    from urllib.parse import urljoin
    body = html or ""
    for pattern in (_OG_IMAGE, _IMG):
        got = pattern.findall(body)
        if got:
            u = str(got[0]).strip()
            if u.startswith("//"):
                u = "https:" + u
            elif u and not u.startswith("http"):
                u = urljoin(base or "", u)
            return u if u.startswith("http") else ""
    return ""


def artifact_match(digest_hex: str, keyed: dict) -> dict:
    """An EXACT byte match against a keyed image, or nothing.

    Exact only. A resized or re-encoded copy of the same picture is the same picture to a
    person and a different hash to this function, and that is deliberate: a near match is
    how a dossier prints a false line that looks like a triumph. Two images are the same
    image here only when they are the same bytes.
    """
    if not digest_hex:
        return {}
    return dict((keyed or {}).get(digest_hex) or {})


async def keyed_avatars(ctx, email: str = "", handles=()) -> dict:
    """The images this run can key an account to: the address's Gravatar, and each proved
    handle's own avatar. sha256 -> {kind, url, for}.

    kind "gravatar" is derived from the address itself, so a match is address-keyed and
    confirms on its own. kind "handle" is keyed to an account that was proved from the
    address, so a match is inherited evidence and counts as one independent source - it
    cannot confirm a node alone.
    """
    import hashlib
    out = {}
    if email:
        addr = hashlib.md5(str(email).strip().lower().encode()).hexdigest()
        url = "https://gravatar.com/avatar/" + addr + "?d=404&s=200"
        try:
            r = await ctx.client.get(url, timeout=8.0)
        except Exception:
            r = None
        if r is not None and r.status_code == 200 and r.content:
            out[hashlib.sha256(r.content).hexdigest()] = {
                "kind": "gravatar", "url": url, "for": email}
    for h in list(handles or ())[:4]:
        try:
            d = await ctx.client.get_json("https://api.github.com/users/" + str(h))
        except Exception:
            continue
        av = (d or {}).get("avatar_url") or ""
        if not av:
            continue
        try:
            r = await ctx.client.get(av, timeout=8.0)
        except Exception:
            continue
        if r is not None and r.status_code == 200 and r.content:
            out[hashlib.sha256(r.content).hexdigest()] = {
                "kind": "handle", "url": str(d.get("html_url") or av), "for": str(h)}
    return out


async def avatar_tie(ctx, html: str, base: str = "") -> dict:
    """Does the candidate page serve an image that is byte-identical to a keyed one?"""
    import hashlib
    keyed = getattr(ctx, "keyed_avatars", None) or {}
    if not keyed:
        return {}
    url = pick_image(html, base)
    if not url:
        return {}
    try:
        r = await ctx.client.get(url, timeout=8.0)
    except Exception:
        return {}
    if r is None or r.status_code != 200 or not r.content:
        return {}
    got = artifact_match(hashlib.sha256(r.content).hexdigest(), keyed)
    if got:
        got = dict(got)
        got["image_url"] = url
        got["sha256"] = hashlib.sha256(r.content).hexdigest()
    return got


async def verify(ctx, url: str, handle: str) -> dict:
    """Fetch a candidate and say whether a profile is really there."""
    out = {"url": url, "ok": False, "reason": "", "title": "", "og": "", "html": ""}
    if is_probe(url):
        out["reason"] = "not a profile: a username-availability endpoint"
        return out
    try:
        r = await ctx.client.get(url, headers={
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"})
    except Exception as exc:
        out["reason"] = "fetch failed: " + type(exc).__name__
        return out
    if r.status_code != 200:
        out["reason"] = "status " + str(r.status_code)
        return out
    html = r.text or ""
    title, og = page_titles(html)
    out.update(title=title, og=og, html=html)
    # A handle that is the site's own subdomain is named by the page's address: substack
    # serves "Harsha Ramamurthy | Substack" at harshaxyz.substack.com, with the handle in
    # the hostname and nowhere in the title. Measured, and it was being thrown away.
    if handle and handle.lower() in url.lower().split("//")[-1].split("/")[0]:
        out["ok"] = True
        out["reason"] = "the handle is the page's own address"
        return out
    if not names_handle(title, og, handle):
        out["reason"] = ("page does not name the handle (title: " +
                         (title or "none")[:60] + ")")
        return out
    out["ok"] = True
    out["reason"] = "the page names the handle"
    return out


async def verify_findings(ctx, findings, handle: str, limit: int = 40,
                          seconds: float = 14.0, names=None, email: str = ""):
    """(kept, dropped) - only candidates whose own page proves a profile survive.

    Verification gets its own window rather than whatever the sweep left over. Measured:
    with the run's own remaining time, a funded sweep left 0s and all nine candidates were
    thrown away as "budget spent" - the run paid for the sweep and discarded the result.
    """
    import time

    kept, dropped = [], []
    deadline = time.time() + seconds
    for f in list(findings or [])[:limit]:
        if time.time() >= deadline:
            dropped.append((getattr(f, "url", ""), "verification window spent"))
            continue
        url = getattr(f, "url", "") or ""
        if not url:
            kept.append(f)
            continue
        res = await verify(ctx, url, handle)
        if res["ok"]:
            # The page proves the account exists. Whether it is HIS is a separate question,
            # and on a real address the owner had no account on four of the six sites that
            # answered to his handle. Only a page that points back at him earns the line;
            # everything else stays a lead.
            tied = ties_back(res["html"], handle, names or [], email)
            art = {} if tied else await avatar_tie(ctx, res["html"], url)
            try:
                f.data = dict(f.data or {})
                f.data["verified_title"] = res["title"] or res["og"]
                f.data["tied_back"] = tied
                if art:
                    f.data["avatar_match"] = art
                    f.snippet = ("avatar identical to " + art["kind"] + " image for "
                                 + str(art.get("for") or "") + " (sha256 " + art["sha256"][:16] + ")")
                elif tied:
                    f.snippet = "tied: " + tied
            except Exception:
                pass
            kept.append(f)
        else:
            dropped.append((url, res["reason"]))
    return kept, dropped
