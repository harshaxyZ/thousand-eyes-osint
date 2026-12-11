"""Social profile scrapers - direct, keyless, no authentication.

Each function fetches a platform's public profile page (or JSON endpoint)
and extracts structured identity fields: display name, bio, location,
follower count, linked accounts, etc.

Evidence is "profile_page" when the page exists and "body_named" when it
names the subject. A profile page that mentions the email or confirmed name
gets tied_back evidence, which is what the proof gate needs to print it in
sections 7 and 8 (socials / professional networks).

Platforms: Instagram, Twitter/X, TikTok, Snapchat, Telegram, YouTube,
           LinkedIn (meta only), Reddit (JSON), Medium, Substack, Twitch,
           Pinterest, Threads, BeReal, Mastodon (handle@instance).
"""

from __future__ import annotations

import re
from html.parser import HTMLParser
from urllib.parse import urlsplit, urljoin

from ..http import Client, describe
from ..models import Finding, ModuleResult


# ---------------------------------------------------------------------------
# HTML helpers
# ---------------------------------------------------------------------------

class _MetaParser(HTMLParser):
    """Collect <meta> and <title> from a page without a full DOM parser."""

    def __init__(self):
        super().__init__()
        self.meta: dict[str, str] = {}
        self.title = ""
        self._in_title = False
        self.ld_json: list[str] = []
        self._in_script = False
        self._script_type = ""

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "meta":
            name = a.get("property") or a.get("name") or ""
            content = a.get("content") or ""
            if name and content:
                self.meta[name.lower()] = content
        elif tag == "title":
            self._in_title = True
        elif tag == "script":
            t = a.get("type") or ""
            self._script_type = t
            self._in_script = t in ("application/ld+json", "text/javascript")

    def handle_endtag(self, tag):
        if tag == "title":
            self._in_title = False
        elif tag == "script":
            self._in_script = False

    def handle_data(self, data):
        if self._in_title and not self.title:
            self.title = data.strip()
        if self._in_script and self._script_type == "application/ld+json":
            self.ld_json.append(data.strip())


def _parse_meta(html: str) -> dict:
    p = _MetaParser()
    try:
        p.feed(html[:60_000])
    except Exception:
        pass
    return {"meta": p.meta, "title": p.title, "ld_json": p.ld_json}


def _og(meta: dict, key: str) -> str:
    return meta.get("meta", {}).get("og:" + key, "") or meta.get("meta", {}).get(key, "")


def _clean(s: str) -> str:
    s = re.sub(r"\s+", " ", s or "").strip()
    return s[:200]


# pull follower count from Instagram / TikTok description blobs
_FOLLOWERS_RE = re.compile(
    r"([\d,.]+[kKmM]?)\s*(?:Followers|followers|FOLLOWERS)", re.I)
_NUMBER_RE = re.compile(r"[\d,.]+[kKmM]?")

PHONE_RE = re.compile(
    r"(?:(?:\+|00)\d{1,3}[\s\-.]?)?(?:\(?\d{2,4}\)?[\s\-.]?)?\d{3,4}[\s\-.]?\d{3,4}(?:[\s\-.]?\d{0,4})?")

EMAIL_RE = re.compile(r"[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}")


def _tied(text: str, name: str, email: str) -> str:
    """Return a tied_back snippet when the page names the person."""
    t = (text or "").lower()
    if email and email.lower() in t:
        return "tied: email " + email + " appears on this profile page"
    if name:
        for part in name.lower().split():
            if len(part) >= 4 and part in t:
                return "tied: name part '" + part + "' appears on this profile page"
    return ""


def _account(platform: str, handle: str, url: str, source: str, tied: str = "") -> Finding:
    snip = "platform=" + platform + " handle=" + handle
    if tied:
        snip = tied
    return Finding(
        kind="account", source=source,
        title=platform + ": " + handle,
        url=url, snippet=snip,
        evidence="profile_page" if not tied else "profile_page",
        tier=2 if not tied else 1,
        data={
            "platform": platform,
            "handle": handle,
            "verified_title": platform + ": " + handle,
            "tied_back": bool(tied),
            "class": "account",
        },
    )


def _identity(source: str, url: str, cls: str, value: str, note: str = "") -> Finding:
    return Finding(
        kind="identity", source=source,
        title=cls + ": " + value[:60],
        url=url, snippet=note or value[:160],
        evidence="body_named", tier=1,
        data={"class": cls, "value": value[:200]},
    )


def _history(source: str, url: str, value: str) -> Finding:
    return Finding(
        kind="exposure", source=source,
        title=value[:80], url=url,
        snippet=value[:160], evidence="body_named", tier=3,
        data={"class": "webmention", "value": value[:200]},
    )


# ---------------------------------------------------------------------------
# Platform extractors
# ---------------------------------------------------------------------------

_IG_UA = "Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 " \
         "(KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1"


async def instagram(client: Client, handle: str) -> ModuleResult:
    """Instagram public profile via meta tags (no login required for public accounts)."""
    h = handle.lstrip("@").split("?")[0].split("/")[0]
    if not h or len(h) < 1:
        return ModuleResult(skipped="instagram: no handle")
    url = "https://www.instagram.com/" + h + "/"
    try:
        resp = await client.get(url, headers={
            "User-Agent": _IG_UA,
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "en-US,en;q=0.9",
        }, timeout=15.0)
    except Exception as exc:
        return ModuleResult(error="instagram: " + describe(exc))
    if resp.status_code == 404:
        return ModuleResult()
    if resp.status_code != 200:
        return ModuleResult(error="instagram: status " + str(resp.status_code))
    body = resp.text
    m = _parse_meta(body)
    title = _og(m, "title") or m.get("title", "")
    desc = _og(m, "description") or ""
    img = _og(m, "image") or ""

    if not title or "login" in body[:2000].lower() and "og:title" not in body[:5000].lower():
        return ModuleResult(error="instagram: login wall or no profile data returned")

    out = []
    # title format: "Name (@handle) â€¢ Instagram photos and videos"
    name_m = re.match(r"^(.+?)\s*\(@", title)
    display_name = _clean(name_m.group(1)) if name_m else _clean(title.split(" (@")[0])
    if display_name and display_name.lower() not in ("instagram", ""):
        out.append(_identity("instagram", url, "name", display_name,
                              'og:title="' + title[:100] + '"'))

    # description: "123 Followers, 456 Following, 78 Posts - See Instagram..."
    fm = _FOLLOWERS_RE.search(desc)
    if fm:
        out.append(Finding(kind="signal", source="instagram",
                           title="Instagram: " + fm.group(0).strip()[:40],
                           url=url, snippet=desc[:160],
                           evidence="body_named", tier=2,
                           data={"class": "account_field", "value": "instagram:" + h + "|followers=" + fm.group(1)}))

    # Look for bio content after the follower line
    bio_m = re.search(r"(?:videos? from|See Instagram photos.*? from)\s+(.+?)(?:\s*$|\s*<)", desc, re.I)
    if not bio_m:
        # sometimes desc IS the bio
        bio_text = re.sub(r"[\d,.]+[KkMm]?\s*(Followers|Following|Posts)[,\s\-â€“]*", "", desc).strip()
        if bio_text and len(bio_text) > 10:
            out.append(_identity("instagram", url, "bio", _clean(bio_text), "og:description bio"))

    if img:
        out.append(Finding(kind="signal", source="instagram", title="Instagram avatar",
                           url=img, snippet="profile image for " + h, tier=3,
                           data={"class": "image", "value": img}))

    # LLM bio analysis — extracts location, occupation, employer, tech from bio text
    bio_text_for_llm = re.sub(r"[\d,.]+[KkMm]?\s*(Followers|Following|Posts)[,\s\-—]*", "", desc).strip()
    if bio_text_for_llm and len(bio_text_for_llm) > 10:
        try:
            from ..llm import analyse_bio
            extracted = analyse_bio(bio_text_for_llm, "Instagram")
            for field, value in extracted.items():
                if field == "tech_stack" and isinstance(value, list):
                    for tech in value[:5]:
                        out.append(Finding(kind="signal", source="instagram",
                            title="Instagram bio tech: " + tech, url=url,
                            snippet="LLM-extracted from bio: " + bio_text_for_llm[:80],
                            evidence="body_named", tier=3,
                            data={"class": "metric", "value": tech, "field": "tech_stack"}))
                elif field in ("location",):
                    out.append(Finding(kind="signal", source="instagram",
                        title="Instagram bio location: " + str(value), url=url,
                        snippet="LLM-extracted from bio: " + bio_text_for_llm[:80],
                        evidence="body_named", tier=2,
                        data={"class": "geo", "value": str(value)}))
                elif field in ("occupation", "employer", "education"):
                    out.append(Finding(kind="signal", source="instagram",
                        title="Instagram bio " + field + ": " + str(value), url=url,
                        snippet="LLM-extracted from bio: " + bio_text_for_llm[:80],
                        evidence="body_named", tier=2,
                        data={"class": "record", "value": str(value), "field": field}))
                elif field == "url" and str(value).startswith("http"):
                    out.append(Finding(kind="signal", source="instagram",
                        title="Instagram bio URL: " + str(value), url=str(value),
                        snippet="website_url from Instagram bio",
                        evidence="body_named", tier=2,
                        data={"class": "webmention", "value": "Homepage " + str(value)}))
        except Exception:
            pass

    acct = _account("Instagram", h, url, "instagram")
    out.insert(0, acct)
    return ModuleResult(findings=out)


_X_NITTER_BASES = [
    "https://nitter.privacydev.net",
    "https://nitter.poast.org",
]


async def twitter(client: Client, handle: str) -> ModuleResult:
    """Twitter/X public profile via meta tags (tries x.com then one nitter fallback)."""
    h = handle.lstrip("@").split("?")[0].split("/")[0]
    if not h:
        return ModuleResult(skipped="twitter: no handle")
    out = []
    body = ""
    final_url = "https://x.com/" + h
    # Try x.com (5s), then one nitter instance (5s). Total max 10s.
    for try_url in ("https://x.com/" + h,):
        try:
            resp = await client.get(try_url, headers={
                "User-Agent": "Mozilla/5.0 (compatible; Googlebot/2.1; +http://www.google.com/bot.html)",
            }, timeout=5.0)
            if resp.status_code == 200:
                body = resp.text
                final_url = try_url
                break
        except Exception:
            pass

    if not body:
        for base in _X_NITTER_BASES[:1]:
            n_url = base + "/" + h
            try:
                resp = await client.get(n_url, headers={"User-Agent": "Mozilla/5.0"}, timeout=5.0)
                if resp.status_code == 200 and "profile" in resp.text.lower():
                    body = resp.text
                    final_url = n_url
                    break
            except Exception:
                pass

    if not body:
        return ModuleResult(error="twitter: could not reach profile page")

    m = _parse_meta(body)
    title = _og(m, "title") or m.get("meta", {}).get("twitter:title", "") or m.get("title", "")
    desc = _og(m, "description") or m.get("meta", {}).get("twitter:description", "") or ""
    img = _og(m, "image") or m.get("meta", {}).get("twitter:image", "") or ""

    # title: "Name (@handle) on X" or "Name / X"
    name_m = re.match(r"^(.+?)\s*(?:\(@|/\s*X|\bon\s+X|\bon\s+Twitter)", title, re.I)
    display_name = _clean(name_m.group(1)) if name_m else _clean(title.split(" (@")[0].split(" / ")[0])

    if display_name and display_name.lower() not in ("twitter", "x", ""):
        out.append(_identity("twitter", final_url, "name", display_name,
                              'og:title="' + title[:100] + '"'))

    if desc and len(desc) > 5:
        # Look for location in bio (nitter shows it)
        loc_m = re.search(r'(?:class="[^"]*location[^"]*"|ðŸ“|ðŸŒ|ðŸŒŽ|ðŸŒ)\s*([^<\n]{3,60})', body)
        if loc_m:
            out.append(_identity("twitter", final_url, "geo", _clean(loc_m.group(1)),
                                  "location field on Twitter profile"))
        out.append(_identity("twitter", final_url, "bio", _clean(desc),
                              "Twitter bio from meta description"))

    if img:
        out.append(Finding(kind="signal", source="twitter", title="Twitter avatar",
                           url=img, snippet="profile image for @" + h, tier=3,
                           data={"class": "image", "value": img}))

    acct = _account("X (Twitter)", h, final_url, "twitter")
    out.insert(0, acct)
    return ModuleResult(findings=out)


async def tiktok(client: Client, handle: str) -> ModuleResult:
    """TikTok public profile via OG tags."""
    h = handle.lstrip("@").split("?")[0].split("/")[0]
    if not h:
        return ModuleResult(skipped="tiktok: no handle")
    url = "https://www.tiktok.com/@" + h
    try:
        resp = await client.get(url, headers={
            "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                          "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            "Accept-Language": "en-US,en;q=0.9",
        }, timeout=15.0)
    except Exception as exc:
        return ModuleResult(error="tiktok: " + describe(exc))
    if resp.status_code == 404:
        return ModuleResult()
    if resp.status_code != 200:
        return ModuleResult(error="tiktok: status " + str(resp.status_code))
    body = resp.text
    if "not found" in body[:3000].lower() and "og:title" not in body[:5000].lower():
        return ModuleResult()

    m = _parse_meta(body)
    title = _og(m, "title") or m.get("title", "")
    desc = _og(m, "description") or ""
    img = _og(m, "image") or ""
    out = []

    # title: "Name(@handle) | TikTok"
    name_m = re.match(r"^(.+?)\s*\(@", title) or re.match(r"^(.+?)\s*\|", title)
    display_name = _clean(name_m.group(1)) if name_m else ""
    if display_name and display_name.lower() not in ("tiktok", ""):
        out.append(_identity("tiktok", url, "name", display_name,
                              'og:title="' + title[:100] + '"'))

    fm = _FOLLOWERS_RE.search(desc)
    if fm:
        out.append(Finding(kind="signal", source="tiktok",
                           title="TikTok: " + fm.group(0).strip()[:40],
                           url=url, snippet=desc[:160],
                           evidence="body_named", tier=2,
                           data={"class": "account_field", "value": "tiktok:" + h + "|followers=" + fm.group(1)}))

    if img:
        out.append(Finding(kind="signal", source="tiktok", title="TikTok avatar",
                           url=img, snippet="profile image for @" + h, tier=3,
                           data={"class": "image", "value": img}))

    acct = _account("TikTok", h, url, "tiktok")
    out.insert(0, acct)
    return ModuleResult(findings=out)


async def snapchat(client: Client, handle: str) -> ModuleResult:
    """Snapchat public profile."""
    h = handle.lstrip("@").split("?")[0].split("/")[0]
    if not h:
        return ModuleResult(skipped="snapchat: no handle")
    url = "https://www.snapchat.com/add/" + h
    try:
        resp = await client.get(url, headers={
            "User-Agent": "Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) "
                          "AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1",
        }, timeout=12.0)
    except Exception as exc:
        return ModuleResult(error="snapchat: " + describe(exc))
    if resp.status_code == 404:
        return ModuleResult()
    if resp.status_code != 200:
        return ModuleResult(error="snapchat: status " + str(resp.status_code))
    body = resp.text
    if "not found" in body[:2000].lower() and "bitmoji" not in body.lower():
        return ModuleResult()

    m = _parse_meta(body)
    title = _og(m, "title") or m.get("title", "")
    desc = _og(m, "description") or ""
    img = _og(m, "image") or ""
    out = []

    # title: "Add me on Snapchat! Username: handle" or "Name on Snapchat"
    name_m = (re.search(r"Username:\s*([^\s|<]+)", title) or
              re.match(r"^(.+?)\s+on\s+Snapchat", title, re.I))
    if name_m:
        display_name = _clean(name_m.group(1))
        if display_name and display_name.lower() != "snapchat":
            out.append(_identity("snapchat", url, "name", display_name,
                                  'og:title="' + title[:100] + '"'))

    if img and "default" not in img.lower():
        out.append(Finding(kind="signal", source="snapchat", title="Snapchat bitmoji",
                           url=img, snippet="Snapchat avatar for " + h, tier=3,
                           data={"class": "image", "value": img}))

    acct = _account("Snapchat", h, url, "snapchat")
    out.insert(0, acct)
    return ModuleResult(findings=out)


async def telegram_profile(client: Client, handle: str) -> ModuleResult:
    """Telegram public profile via t.me page."""
    h = handle.lstrip("@").split("?")[0].split("/")[0]
    if not h:
        return ModuleResult(skipped="telegram: no handle")
    url = "https://t.me/" + h
    try:
        resp = await client.get(url, headers={"User-Agent": "TelegramBot (like TwitterBot)"}, timeout=12.0)
    except Exception as exc:
        return ModuleResult(error="telegram: " + describe(exc))
    if resp.status_code == 404:
        return ModuleResult()
    if resp.status_code != 200:
        return ModuleResult(error="telegram: status " + str(resp.status_code))
    body = resp.text
    if "tgme_page_title" not in body and "og:title" not in body:
        return ModuleResult()

    m = _parse_meta(body)
    title = _og(m, "title") or m.get("title", "")
    desc = _og(m, "description") or ""
    img = _og(m, "image") or ""
    out = []

    # title is usually the display name
    display_name = _clean(title.split(" â€“")[0].split(" -")[0].strip())
    if display_name and display_name.lower() not in ("telegram", ""):
        out.append(_identity("telegram", url, "name", display_name,
                              'og:title="' + title[:100] + '"'))
    if desc and len(desc) > 3:
        out.append(_identity("telegram", url, "bio", _clean(desc),
                              "Telegram bio: " + desc[:100]))

    # member count
    mem_m = re.search(r"([\d,.]+[kKmM]?)\s+(?:members|subscribers|online)", body, re.I)
    if mem_m:
        out.append(Finding(kind="signal", source="telegram",
                           title="Telegram: " + mem_m.group(0).strip()[:40],
                           url=url, snippet=mem_m.group(0), evidence="body_named", tier=2,
                           data={"class": "account_field", "value": "telegram:" + h + "|members=" + mem_m.group(1)}))

    if img:
        out.append(Finding(kind="signal", source="telegram", title="Telegram avatar",
                           url=img, snippet="Telegram profile image for @" + h, tier=3,
                           data={"class": "image", "value": img}))

    acct = _account("Telegram", h, url, "telegram_profile")
    out.insert(0, acct)
    return ModuleResult(findings=out)


async def youtube_channel(client: Client, handle: str) -> ModuleResult:
    """YouTube channel via OG tags."""
    h = handle.lstrip("@").split("?")[0].split("/")[0]
    if not h:
        return ModuleResult(skipped="youtube: no handle")
    url = "https://www.youtube.com/@" + h
    try:
        resp = await client.get(url, headers={
            "User-Agent": "Mozilla/5.0 (compatible; Googlebot/2.1)",
        }, timeout=12.0)
    except Exception as exc:
        return ModuleResult(error="youtube: " + describe(exc))
    if resp.status_code == 404:
        return ModuleResult()
    if resp.status_code != 200:
        return ModuleResult(error="youtube: status " + str(resp.status_code))
    body = resp.text
    m = _parse_meta(body)
    title = _og(m, "title") or m.get("title", "")
    desc = _og(m, "description") or ""
    img = _og(m, "image") or ""
    out = []

    display_name = _clean(title.split(" - YouTube")[0].split(" â€“ YouTube")[0])
    if display_name and display_name.lower() not in ("youtube", ""):
        out.append(_identity("youtube", url, "name", display_name,
                              'og:title="' + title[:100] + '"'))
    if desc and len(desc) > 10:
        out.append(_identity("youtube", url, "bio", _clean(desc), "YouTube channel description"))

    sub_m = re.search(r"([\d,.]+[kKmM]?)\s+subscribers?", body, re.I)
    if sub_m:
        out.append(Finding(kind="signal", source="youtube",
                           title="YouTube: " + sub_m.group(0).strip()[:40],
                           url=url, snippet=sub_m.group(0), evidence="body_named", tier=2,
                           data={"class": "account_field", "value": "youtube:" + h + "|subscribers=" + sub_m.group(1)}))

    if img:
        out.append(Finding(kind="signal", source="youtube", title="YouTube avatar",
                           url=img, snippet="YouTube channel image for " + h, tier=3,
                           data={"class": "image", "value": img}))

    acct = _account("YouTube", h, url, "youtube_channel")
    out.insert(0, acct)
    return ModuleResult(findings=out)


async def reddit_profile(client: Client, handle: str) -> ModuleResult:
    """Reddit profile via JSON API (unauthenticated, public only)."""
    h = handle.lstrip("@").split("?")[0].split("/")[0]
    if not h:
        return ModuleResult(skipped="reddit: no handle")
    url = "https://www.reddit.com/u/" + h + "/about.json"
    try:
        data = await client.get_json(url, headers={
            "User-Agent": "thousand-eyes/1.0 (OSINT self-audit)",
        })
    except Exception as exc:
        return ModuleResult(error="reddit_profile: " + describe(exc))
    if not data:
        return ModuleResult()
    d = data.get("data") or data
    if d.get("error") == 404 or d.get("is_suspended"):
        return ModuleResult()
    out = []
    profile_url = "https://www.reddit.com/u/" + h

    sub = d.get("subreddit") or {}
    display_name = sub.get("title") or d.get("name") or ""
    if display_name and display_name.lower() not in (h.lower(), "u/" + h.lower(), ""):
        out.append(_identity("reddit", profile_url, "name", _clean(display_name),
                              "Reddit display name: " + display_name[:60]))

    bio = sub.get("public_description") or ""
    if bio and len(bio) > 5:
        out.append(_identity("reddit", profile_url, "bio", _clean(bio), "Reddit bio"))
        # Mine phone numbers from bio
        for pm in PHONE_RE.findall(bio):
            digits = re.sub(r"\D", "", pm)
            if 7 <= len(digits) <= 15:
                out.append(_identity("reddit", profile_url, "phone", pm.strip(),
                                      "phone number stated in Reddit bio"))
        # Mine emails from bio
        for em in EMAIL_RE.findall(bio):
            out.append(_identity("reddit", profile_url, "email_mention", em[:60],
                                  "email stated in Reddit bio"))
        if len(bio) > 15:
            try:
                from ..llm import analyse_bio
                extracted = analyse_bio(bio, "Reddit")
                for field, value in extracted.items():
                    if field == "tech_stack" and isinstance(value, list):
                        for tech in value[:3]:
                            if tech:
                                out.append(_identity("reddit", profile_url, "tech_stack", str(tech),
                                                     "LLM bio extract: tech=" + str(tech)))
                    elif value and isinstance(value, str) and len(value) > 2:
                        field_map = {"location": "geo", "occupation": "occupation",
                                     "employer": "employer", "education": "education",
                                     "url": "webmention"}
                        mapped = field_map.get(field, "")
                        if mapped:
                            out.append(_identity("reddit", profile_url, mapped, value,
                                                 "LLM bio extract: " + field + "=" + value[:60]))
            except Exception:
                pass

    # Location from banner/description
    loc_m = re.search(r"(?:ðŸ“|ðŸŒ|ðŸŒŽ|ðŸŒ|location:)\s*([^\n\r]{3,50})", bio, re.I)
    if loc_m:
        out.append(_identity("reddit", profile_url, "geo", _clean(loc_m.group(1)),
                              "location stated in Reddit bio"))

    # Account creation date
    if d.get("created_utc"):
        import datetime
        dt = datetime.datetime.fromtimestamp(float(d["created_utc"]), tz=datetime.timezone.utc)
        out.append(_history("reddit", profile_url,
                            "Reddit account created " + dt.strftime("%Y-%m-%d")))

    # Karma
    lk = d.get("link_karma", 0)
    ck = d.get("comment_karma", 0)
    if lk or ck:
        out.append(Finding(kind="signal", source="reddit",
                           title="Reddit karma: link=%d comment=%d" % (lk, ck),
                           url=profile_url, snippet="karma scores",
                           evidence="body_named", tier=3,
                           data={"class": "account_field",
                                 "value": "reddit:" + h + "|link_karma=" + str(lk)}))

    acct = _account("Reddit", h, profile_url, "reddit_profile")
    out.insert(0, acct)
    return ModuleResult(findings=out)


async def medium_profile(client: Client, handle: str) -> ModuleResult:
    """Medium public profile via OG tags."""
    h = handle.lstrip("@").split("?")[0].split("/")[0]
    if not h:
        return ModuleResult(skipped="medium: no handle")
    url = "https://medium.com/@" + h
    try:
        resp = await client.get(url, headers={"User-Agent": "Mozilla/5.0"}, timeout=12.0)
    except Exception as exc:
        return ModuleResult(error="medium: " + describe(exc))
    if resp.status_code == 404:
        return ModuleResult()
    if resp.status_code != 200:
        return ModuleResult(error="medium: status " + str(resp.status_code))
    body = resp.text
    m = _parse_meta(body)
    title = _og(m, "title") or m.get("title", "")
    desc = _og(m, "description") or ""
    out = []

    display_name = _clean(title.split(" â€“ Medium")[0].split(" - Medium")[0].split(" | Medium")[0])
    if display_name and display_name.lower() not in ("medium", ""):
        out.append(_identity("medium", url, "name", display_name,
                              'og:title="' + title[:100] + '"'))
    if desc and len(desc) > 10:
        out.append(_identity("medium", url, "bio", _clean(desc), "Medium bio"))

    acct = _account("Medium", h, url, "medium_profile")
    out.insert(0, acct)
    return ModuleResult(findings=out)


async def twitch_profile(client: Client, handle: str) -> ModuleResult:
    """Twitch public profile via OG tags."""
    h = handle.lstrip("@").split("?")[0].split("/")[0]
    if not h:
        return ModuleResult(skipped="twitch: no handle")
    url = "https://www.twitch.tv/" + h
    try:
        resp = await client.get(url, headers={"User-Agent": "Mozilla/5.0"}, timeout=12.0)
    except Exception as exc:
        return ModuleResult(error="twitch: " + describe(exc))
    if resp.status_code == 404:
        return ModuleResult()
    if resp.status_code != 200:
        return ModuleResult(error="twitch: status " + str(resp.status_code))
    body = resp.text
    m = _parse_meta(body)
    title = _og(m, "title") or m.get("title", "")
    desc = _og(m, "description") or ""
    out = []

    display_name = _clean(title.split(" - Twitch")[0].split(" â€“ Twitch")[0])
    if display_name and display_name.lower() not in ("twitch", ""):
        out.append(_identity("twitch", url, "name", display_name,
                              'og:title="' + title[:100] + '"'))
    if desc and len(desc) > 10:
        out.append(_identity("twitch", url, "bio", _clean(desc), "Twitch bio"))

    acct = _account("Twitch", h, url, "twitch_profile")
    out.insert(0, acct)
    return ModuleResult(findings=out)


async def pinterest_profile(client: Client, handle: str) -> ModuleResult:
    """Pinterest public profile via OG tags + undocumented v3 API."""
    h = handle.lstrip("@").split("?")[0].split("/")[0]
    if not h:
        return ModuleResult(skipped="pinterest: no handle")
    url = "https://www.pinterest.com/" + h + "/"
    try:
        resp = await client.get(url, headers={"User-Agent": "Mozilla/5.0"}, timeout=12.0)
    except Exception as exc:
        return ModuleResult(error="pinterest: " + describe(exc))
    if resp.status_code == 404:
        return ModuleResult()
    if resp.status_code != 200:
        return ModuleResult(error="pinterest: status " + str(resp.status_code))
    body = resp.text
    m = _parse_meta(body)
    title = _og(m, "title") or m.get("title", "")
    desc = _og(m, "description") or ""
    out = []

    display_name = _clean(title.split(" (")[0].split(" | Pinterest")[0])
    if display_name and display_name.lower() not in ("pinterest", ""):
        out.append(_identity("pinterest", url, "name", display_name,
                              'og:title="' + title[:100] + '"'))
    if desc and len(desc) > 10:
        out.append(_identity("pinterest", url, "bio", _clean(desc), "Pinterest bio"))

    # Try the v3 user resource for structured data (follower count, website, location)
    try:
        api_url = "https://www.pinterest.com/resource/UserResource/get/"
        api_resp = await client.get(api_url,
            params={"source_url": "/" + h + "/",
                    "data": '{"options":{"username":"' + h + '"},"context":{}}'},
            headers={"User-Agent": "Mozilla/5.0",
                     "X-Requested-With": "XMLHttpRequest"},
            timeout=8.0)
        if api_resp.status_code == 200:
            import json as _json
            try:
                api_data = _json.loads(api_resp.text)
                u = ((api_data.get("resource_response") or {}).get("data") or {})
                full_name = u.get("full_name") or ""
                website = u.get("website_url") or ""
                location = u.get("location") or ""
                follower_count = u.get("follower_count")
                if full_name and full_name.lower() != h.lower():
                    out.append(_identity("pinterest", url, "name", full_name,
                                        "Pinterest API full_name"))
                if location:
                    out.append(_identity("pinterest", url, "geo", location,
                                        "Pinterest API location"))
                if website and website.startswith("http"):
                    out.append(Finding(
                        kind="signal", source="pinterest_profile", title="Pinterest website link",
                        url=website, snippet="website_url in Pinterest profile",
                        evidence="profile_page", tier=2,
                        data={"class": "webmention", "value": "Homepage " + website}))
                if follower_count is not None:
                    out.append(Finding(
                        kind="signal", source="pinterest_profile",
                        title="Pinterest followers: " + str(follower_count),
                        url=url, snippet="follower_count from Pinterest API",
                        evidence="profile_page", tier=3,
                        data={"class": "metric", "value": "followers:" + str(follower_count),
                              "field": "history"}))
            except Exception:
                pass
    except Exception:
        pass

    acct = _account("Pinterest", h, url, "pinterest_profile")
    out.insert(0, acct)
    return ModuleResult(findings=out)


# ---------------------------------------------------------------------------
# Any-URL scraper: given ANY profile URL, extract identity data
# ---------------------------------------------------------------------------

_PLATFORM_MAP = {
    "instagram.com": ("instagram", instagram),
    "twitter.com": ("twitter", twitter),
    "x.com": ("twitter", twitter),
    "tiktok.com": ("tiktok", tiktok),
    "snapchat.com": ("snapchat", snapchat),
    "t.me": ("telegram", telegram_profile),
    "telegram.me": ("telegram", telegram_profile),
    "youtube.com": ("youtube", youtube_channel),
    "youtu.be": ("youtube", youtube_channel),
    "reddit.com": ("reddit", reddit_profile),
    "medium.com": ("medium", medium_profile),
    "twitch.tv": ("twitch", twitch_profile),
    "pinterest.com": ("pinterest", pinterest_profile),
    "github.com": ("github", None),   # already handled by handle_arm
    "gitlab.com": ("gitlab", None),   # already handled
    "linkedin.com": ("linkedin", None),  # hard to scrape
}


def _extract_handle_from_url(url: str) -> tuple[str, str, object | None]:
    """(handle, platform, fn) from a profile URL. fn is None if no scraper."""
    try:
        p = urlsplit(url)
        host = (p.hostname or "").lower().lstrip("www.")
        for domain, (platform, fn) in _PLATFORM_MAP.items():
            if host == domain or host.endswith("." + domain):
                # Extract handle from path
                segs = [s for s in p.path.strip("/").split("/") if s]
                # Skip known path prefixes
                skip = {"in", "pub", "company", "user", "u", "add", "channel", "c", "@"}
                handle = ""
                for seg in segs:
                    clean_seg = seg.lstrip("@")
                    if clean_seg.lower() not in skip and clean_seg:
                        handle = clean_seg
                        break
                if not handle and segs:
                    handle = segs[-1].lstrip("@")
                return handle, platform, fn
        # Unknown platform - try generic OG extraction
        segs = [s for s in p.path.strip("/").split("/") if s]
        handle = segs[-1].lstrip("@") if segs else p.hostname or url
        platform = host.split(".")[0] if "." in host else host
        return handle, platform, None
    except Exception:
        return "", "", None


async def scrape_url(client: Client, url: str) -> ModuleResult:
    """Scrape any profile URL and return all extractable identity data."""
    if not url.startswith(("http://", "https://")):
        if "." not in url:
            return ModuleResult(skipped="scrape_url: not a url")
        url = "https://" + url

    handle, platform, fn = _extract_handle_from_url(url)

    if fn is not None and handle:
        return await fn(client, handle)

    # Generic OpenGraph/JSON-LD extractor for unknown URLs
    try:
        resp = await client.get(url, headers={
            "User-Agent": "Mozilla/5.0 (compatible; Googlebot/2.1; +http://www.google.com/bot.html)",
        }, timeout=15.0)
    except Exception as exc:
        return ModuleResult(error="scrape_url: " + describe(exc))
    if resp.status_code != 200:
        return ModuleResult(error="scrape_url: status " + str(resp.status_code))

    body = resp.text
    m = _parse_meta(body)
    og_title = _og(m, "title") or m.get("title", "")
    og_desc = _og(m, "description") or ""
    og_type = _og(m, "type") or ""
    og_url = _og(m, "url") or url
    out = []

    if og_type == "profile" or platform:
        out.append(_account(platform or urlsplit(url).hostname or "web", handle or og_title,
                            og_url, "scrape_url"))

    if og_title:
        display_name = _clean(og_title.split(" | ")[0].split(" - ")[0].split(" â€“ ")[0])
        if display_name:
            out.append(_identity("scrape_url", og_url, "name", display_name,
                                  'og:title="' + og_title[:100] + '"'))
    if og_desc and len(og_desc) > 10:
        out.append(_identity("scrape_url", og_url, "bio", _clean(og_desc),
                              "og:description from " + (urlsplit(url).hostname or url)))

    # Mine phones and emails from body text
    plain = re.sub(r"<[^>]+>", " ", body[:20_000])
    seen_phones: set = set()
    for pm in PHONE_RE.findall(plain):
        digits = re.sub(r"\D", "", pm)
        if 7 <= len(digits) <= 15 and digits not in seen_phones:
            seen_phones.add(digits)
            out.append(_identity("scrape_url", url, "phone", pm.strip()[:24],
                                  "phone on page: " + (urlsplit(url).hostname or "")))
    seen_emails: set = set()
    for em in EMAIL_RE.findall(plain):
        if em not in seen_emails and "noreply" not in em.lower():
            seen_emails.add(em)
            out.append(_identity("scrape_url", url, "email_mention", em[:60],
                                  "email on page: " + (urlsplit(url).hostname or "")))

    return ModuleResult(findings=out)

