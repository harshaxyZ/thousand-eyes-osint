"""OPSEC exposure and digital footprint arms.

Covers:
  - Google / Bing / DuckDuckGo search footprint detection
  - Web mentions count
  - Pastebin user profile
  - Scribd document author
  - SlideShare presentations
  - Google Docs public exposure
  - Cloud storage (Dropbox, Box, OneDrive) public links
  - GitHub Gists user count
  - CodePen, JSFiddle, Replit profiles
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
        html, re.I,
    )
    return (m.group(1) or m.group(2) or "").strip() if m else ""


def _strip(title: str, *suffixes: str) -> str:
    for suf in suffixes:
        title = re.sub(re.escape(suf) + r"$", "", title, flags=re.I).strip()
    return title


# ---------------------------------------------------------------------------
# 1. google_footprint_intel — Google site: search
# ---------------------------------------------------------------------------
async def google_footprint_intel(client: Client, seed: str) -> ModuleResult:
    """Google footprint: site-search links for username — estimates search presence."""
    h = _h(seed)
    if not h or " " in h:
        return ModuleResult(skipped="google_footprint_intel: need handle")
    google_url = f"https://www.google.com/search?q=%22{h}%22"
    snippet = f"Google search: \"{h}\" — check web footprint"
    return ModuleResult(findings=[Finding(
        kind="account", source="google_footprint_intel",
        title=f"Google: \"{h}\"",
        url=google_url,
        snippet=snippet,
        evidence="search_footprint", tier=3,
        data={"class": "handle", "platform": "google_footprint", "value": h,
              "url": google_url},
    )])


# ---------------------------------------------------------------------------
# 2. bing_footprint_intel — Bing search footprint
# ---------------------------------------------------------------------------

async def bing_footprint_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Bing footprint: search for username mentions across the web."""
        h = _h(seed)
        if not h or " " in h:
            return ModuleResult(skipped="bing_footprint_intel: need handle")
        bing_url = f"https://www.bing.com/search?q=%22{h}%22"
        r = await client.get(bing_url, headers=_UA)
        if r.status_code != 200:
            return ModuleResult()
        text = r.text or ""
        # Try to extract result count hint from Bing
        m = re.search(r'([\d,]+)\s+results', text, re.I)
        count = m.group(1).replace(",", "") if m else ""
        snippet = f"Bing: \"{h}\" mentions"
        if count:
            snippet += f" — ~{count} results"
        return ModuleResult(findings=[Finding(
            kind="account", source="bing_footprint_intel",
            title=f"Bing: \"{h}\"",
            url=bing_url,
            snippet=snippet,
            evidence="search_footprint", tier=3,
            data={"class": "handle", "platform": "bing_footprint", "value": h,
                  "url": bing_url},
        )])


    # ---------------------------------------------------------------------------
    # 3. duckduckgo_footprint_intel — DuckDuckGo username search
    # ---------------------------------------------------------------------------
    except Exception:
        return ModuleResult()

async def duckduckgo_footprint_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """DuckDuckGo footprint: check for username mentions."""
        h = _h(seed)
        if not h or " " in h:
            return ModuleResult(skipped="duckduckgo_footprint_intel: need handle")
        ddg_url = f"https://duckduckgo.com/html/?q=%22{h}%22"
        r = await client.get(ddg_url, headers=_UA)
        if r.status_code != 200:
            return ModuleResult()
        text = r.text or ""
        # Count result snippets
        hits = len(re.findall(r'class=["\']result["\']', text, re.I))
        snippet = f"DuckDuckGo: \"{h}\" — {hits} visible results" if hits else f"DuckDuckGo: \"{h}\""
        ddg_clean = f"https://duckduckgo.com/?q=%22{h}%22"
        return ModuleResult(findings=[Finding(
            kind="account", source="duckduckgo_footprint_intel",
            title=f"DuckDuckGo: \"{h}\"",
            url=ddg_clean,
            snippet=snippet,
            evidence="search_footprint", tier=3,
            data={"class": "handle", "platform": "ddg_footprint", "value": h,
                  "url": ddg_clean},
        )])


    # ---------------------------------------------------------------------------
    # 4. web_mentions_intel — General web mentions via Brave search
    # ---------------------------------------------------------------------------
    except Exception:
        return ModuleResult()

async def web_mentions_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Web mentions: query Brave Search HTML for mention count of a username."""
        h = _h(seed)
        if not h or " " in h:
            return ModuleResult(skipped="web_mentions_intel: need handle")
        brave_url = f"https://search.brave.com/search?q=%22{h}%22"
        r = await client.get(brave_url, headers=_UA)
        if r.status_code != 200:
            return ModuleResult()
        text = r.text or ""
        # Brave shows "about X results"
        m = re.search(r'about\s+([\d,]+)\s+results', text, re.I)
        count = m.group(1).replace(",", "") if m else ""
        snippet = f"Brave Search: \"{h}\" — {count} results" if count else f"Brave: \"{h}\""
        return ModuleResult(findings=[Finding(
            kind="account", source="web_mentions_intel",
            title=f"Web mentions: {h}",
            url=brave_url,
            snippet=snippet,
            evidence="search_footprint", tier=3,
            data={"class": "handle", "platform": "web_mentions", "value": h,
                  "url": brave_url},
        )])


    # ---------------------------------------------------------------------------
    # 5. pastebin_search_intel — Pastebin user profile
    # ---------------------------------------------------------------------------
    except Exception:
        return ModuleResult()

async def pastebin_search_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Pastebin: check for a public user profile."""
        h = _h(seed)
        if not h or " " in h:
            return ModuleResult(skipped="pastebin_search_intel: need handle")
        profile_url = f"https://pastebin.com/u/{h}"
        r = await client.get(profile_url, headers=_UA)
        if r.status_code != 200:
            return ModuleResult()
        text = r.text or ""
        if "Not Found" in text or "does not exist" in text.lower():
            return ModuleResult()
        # Count public pastes
        m = re.search(r'Public Pastes\s*\((\d+)\)', text, re.I)
        count = m.group(1) if m else ""
        title = _og(text) or f"Pastebin: {h}"
        title = _strip(title, " - Pastebin.com", " | Pastebin.com")
        if not title or len(title) < 3:
            title = f"Pastebin: {h}"
        snippet = f"Pastebin user: {h}"
        if count:
            snippet += f" — {count} public pastes"
        return ModuleResult(findings=[Finding(
            kind="account", source="pastebin_search_intel",
            title=title,
            url=profile_url,
            snippet=snippet,
            evidence="profile_page", tier=2,
            data={"class": "handle", "platform": "pastebin", "value": h, "url": profile_url},
        )])


    # ---------------------------------------------------------------------------
    # 6. scribd_intel — Scribd document author
    # ---------------------------------------------------------------------------
    except Exception:
        return ModuleResult()

async def scribd_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Scribd: check for a public document author profile."""
        h = _h(seed)
        if not h or " " in h:
            return ModuleResult(skipped="scribd_intel: need handle")
        profile_url = f"https://www.scribd.com/{h}"
        r = await client.get(profile_url, headers=_UA)
        if r.status_code != 200:
            return ModuleResult()
        text = r.text or ""
        if "Page Not Found" in text or "user_not_found" in text.lower():
            return ModuleResult()
        title = _og(text) or f"Scribd: {h}"
        title = _strip(title, " - Scribd", " | Scribd")
        if not title or len(title) < 3:
            title = f"Scribd: {h}"
        # Doc count hint
        m = re.search(r'(\d+)\s+(?:documents?|uploads?)', text, re.I)
        count = m.group(1) if m else ""
        snippet = f"Scribd documents: {title}"
        if count:
            snippet += f" — {count} docs"
        return ModuleResult(findings=[Finding(
            kind="account", source="scribd_intel",
            title=title,
            url=profile_url,
            snippet=snippet,
            evidence="profile_page", tier=2,
            data={"class": "handle", "platform": "scribd", "value": h, "url": profile_url},
        )])


    # ---------------------------------------------------------------------------
    # 7. slideshare_deep_intel — SlideShare presentations
    # ---------------------------------------------------------------------------
    except Exception:
        return ModuleResult()

async def slideshare_deep_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """SlideShare: check for public presentations by a username."""
        h = _h(seed)
        if not h or " " in h:
            return ModuleResult(skipped="slideshare_deep_intel: need handle")
        profile_url = f"https://www.slideshare.net/{h}/presentations"
        r = await client.get(profile_url, headers=_UA)
        if r.status_code != 200:
            return ModuleResult()
        text = r.text or ""
        if "Profile Not Found" in text or "not found" in text.lower():
            return ModuleResult()
        title = _og(text) or f"SlideShare: {h}"
        title = _strip(title, " - SlideShare", " | SlideShare")
        if not title or len(title) < 3:
            title = f"SlideShare: {h}"
        # Presentation count
        m = re.search(r'(\d+)\s+(?:presentation|slideshows)', text, re.I)
        count = m.group(1) if m else ""
        snippet = f"SlideShare presentations: {title}"
        if count:
            snippet += f" — {count} files"
        return ModuleResult(findings=[Finding(
            kind="account", source="slideshare_deep_intel",
            title=title,
            url=profile_url,
            snippet=snippet,
            evidence="profile_page", tier=2,
            data={"class": "handle", "platform": "slideshare", "value": h, "url": profile_url},
        )])


    # ---------------------------------------------------------------------------
    # 8. google_docs_intel — Google Docs public exposure check
    # ---------------------------------------------------------------------------
    except Exception:
        return ModuleResult()

async def google_docs_intel(client: Client, seed: str) -> ModuleResult:
    """Google Docs: search link to find publicly shared documents by email."""
    h = _h(seed)
    if not h:
        return ModuleResult(skipped="google_docs_intel: need handle")
    # Can't directly check without auth; provide search link
    query = f"site:docs.google.com \"{h}\""
    search_url = f"https://www.google.com/search?q={query.replace(' ', '+')}"
    snippet = f"Google Docs search: publicly shared docs referencing \"{h}\""
    return ModuleResult(findings=[Finding(
        kind="account", source="google_docs_intel",
        title=f"Google Docs: {h}",
        url=search_url,
        snippet=snippet,
        evidence="search_footprint", tier=3,
        data={"class": "handle", "platform": "google_docs", "value": h, "url": search_url},
    )])


# ---------------------------------------------------------------------------
# 9. dropbox_intel — Dropbox public folder/file link check
# ---------------------------------------------------------------------------

async def dropbox_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Dropbox: check for a public shared folder/profile link."""
        h = _h(seed)
        if not h or " " in h:
            return ModuleResult(skipped="dropbox_intel: need handle")
        # Try Dropbox paper profile
        profile_url = f"https://www.dropbox.com/sh/{h}"
        r = await client.get(profile_url, headers=_UA)
        if r.status_code == 200:
            text = r.text or ""
            if "not found" not in text.lower() and len(text) > 300:
                snippet = f"Dropbox public: possible shared folder for {h}"
                return ModuleResult(findings=[Finding(
                    kind="account", source="dropbox_intel",
                    title=f"Dropbox: {h}",
                    url=profile_url,
                    snippet=snippet,
                    evidence="cloud_storage", tier=3,
                    data={"class": "handle", "platform": "dropbox", "value": h,
                          "url": profile_url},
                )])
        # Fallback: search link
        search_url = f"https://www.google.com/search?q=site:dropbox.com+%22{h}%22"
        snippet = f"Dropbox: Google dork for dropbox.com shared content referencing {h}"
        return ModuleResult(findings=[Finding(
            kind="account", source="dropbox_intel",
            title=f"Dropbox search: {h}",
            url=search_url,
            snippet=snippet,
            evidence="search_footprint", tier=3,
            data={"class": "handle", "platform": "dropbox", "value": h, "url": search_url},
        )])


    # ---------------------------------------------------------------------------
    # 10. box_intel — Box.com public link check
    # ---------------------------------------------------------------------------
    except Exception:
        return ModuleResult()

async def box_intel(client: Client, seed: str) -> ModuleResult:
    """Box.com: check for public shared content by handle."""
    h = _h(seed)
    if not h or " " in h:
        return ModuleResult(skipped="box_intel: need handle")
    search_url = f"https://www.google.com/search?q=site:box.com+%22{h}%22"
    snippet = f"Box.com: Google dork for publicly shared Box files referencing {h}"
    return ModuleResult(findings=[Finding(
        kind="account", source="box_intel",
        title=f"Box.com: {h}",
        url=search_url,
        snippet=snippet,
        evidence="search_footprint", tier=3,
        data={"class": "handle", "platform": "box", "value": h, "url": search_url},
    )])


# ---------------------------------------------------------------------------
# 11. onedrive_intel — OneDrive public link check
# ---------------------------------------------------------------------------

async def onedrive_intel(client: Client, seed: str) -> ModuleResult:
    """OneDrive: search for publicly shared OneDrive files by username."""
    h = _h(seed)
    if not h:
        return ModuleResult(skipped="onedrive_intel: need handle")
    search_url = f"https://www.google.com/search?q=site:onedrive.live.com+%22{h}%22"
    snippet = f"OneDrive: Google dork for public OneDrive files referencing {h}"
    return ModuleResult(findings=[Finding(
        kind="account", source="onedrive_intel",
        title=f"OneDrive: {h}",
        url=search_url,
        snippet=snippet,
        evidence="search_footprint", tier=3,
        data={"class": "handle", "platform": "onedrive", "value": h, "url": search_url},
    )])


# ---------------------------------------------------------------------------
# 12. gist_search_intel — GitHub Gists user count
# ---------------------------------------------------------------------------

async def gist_search_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """GitHub Gists: count public gists for a username."""
        h = _h(seed)
        if not h or " " in h:
            return ModuleResult(skipped="gist_search_intel: need handle")
        gists_url = f"https://gist.github.com/{h}"
        r = await client.get(gists_url, headers=_UA)
        if r.status_code != 200:
            return ModuleResult()
        text = r.text or ""
        if "Not Found" in text or "does not exist" in text.lower():
            return ModuleResult()
        # Count gists
        m = re.search(r'(\d+)\s+(?:public\s+)?gists?', text, re.I)
        count = m.group(1) if m else ""
        # Also look for file count in listing
        files = len(re.findall(r'<article', text, re.I))
        snippet = f"GitHub Gists: {h}"
        if count:
            snippet += f" — {count} public gists"
        elif files:
            snippet += f" — {files}+ gists visible"
        return ModuleResult(findings=[Finding(
            kind="account", source="gist_search_intel",
            title=f"GitHub Gists: {h}",
            url=gists_url,
            snippet=snippet,
            evidence="profile_page", tier=2,
            data={"class": "handle", "platform": "github_gists", "value": h,
                  "url": gists_url},
        )])


    # ---------------------------------------------------------------------------
    # 13. codepen_intel — CodePen profile
    # ---------------------------------------------------------------------------
    except Exception:
        return ModuleResult()

async def codepen_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """CodePen: check for a public profile and pen count."""
        h = _h(seed)
        if not h or " " in h:
            return ModuleResult(skipped="codepen_intel: need handle")
        profile_url = f"https://codepen.io/{h}"
        r = await client.get(profile_url, headers=_UA)
        if r.status_code != 200:
            return ModuleResult()
        text = r.text or ""
        if "Page Not Found" in text or '"not_found"' in text:
            return ModuleResult()
        title = _og(text)
        if not title:
            m = re.search(r'<title>([^<]+)</title>', text, re.I)
            title = m.group(1).strip() if m else f"CodePen: {h}"
        title = _strip(title, " on CodePen", " — CodePen")
        if not title or len(title) < 3:
            title = f"CodePen: {h}"
        # Pen count
        m = re.search(r'(\d+)\s+(?:public\s+)?pens?', text, re.I)
        count = m.group(1) if m else ""
        snippet = f"CodePen profile: {title}"
        if count:
            snippet += f" — {count} public pens"
        return ModuleResult(findings=[Finding(
            kind="account", source="codepen_intel",
            title=title,
            url=profile_url,
            snippet=snippet,
            evidence="profile_page", tier=2,
            data={"class": "handle", "platform": "codepen", "value": h, "url": profile_url},
        )])


    # ---------------------------------------------------------------------------
    # 14. jsfiddle_intel — JSFiddle user profile
    # ---------------------------------------------------------------------------
    except Exception:
        return ModuleResult()

async def jsfiddle_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """JSFiddle: check for a public user profile and fiddle count."""
        h = _h(seed)
        if not h or " " in h:
            return ModuleResult(skipped="jsfiddle_intel: need handle")
        profile_url = f"https://jsfiddle.net/user/{h}/"
        r = await client.get(profile_url, headers=_UA)
        if r.status_code != 200:
            return ModuleResult()
        text = r.text or ""
        if "Page Not Found" in text or "user not found" in text.lower():
            return ModuleResult()
        title = _og(text) or f"JSFiddle: {h}"
        title = _strip(title, " - JSFiddle", " | JSFiddle")
        if not title or len(title) < 3:
            title = f"JSFiddle: {h}"
        # Fiddle count
        m = re.search(r'(\d+)\s+fiddles?', text, re.I)
        count = m.group(1) if m else ""
        snippet = f"JSFiddle profile: {title}"
        if count:
            snippet += f" — {count} public fiddles"
        return ModuleResult(findings=[Finding(
            kind="account", source="jsfiddle_intel",
            title=title,
            url=profile_url,
            snippet=snippet,
            evidence="profile_page", tier=2,
            data={"class": "handle", "platform": "jsfiddle", "value": h, "url": profile_url},
        )])


    # ---------------------------------------------------------------------------
    # 15. repl_it_intel — Replit profile
    # ---------------------------------------------------------------------------
    except Exception:
        return ModuleResult()

async def repl_it_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Replit: check for a public profile and repl count."""
        h = _h(seed)
        if not h or " " in h:
            return ModuleResult(skipped="repl_it_intel: need handle")
        profile_url = f"https://replit.com/@{h}"
        r = await client.get(profile_url, headers=_UA)
        if r.status_code != 200:
            return ModuleResult()
        text = r.text or ""
        if "Page Not Found" in text or '"error"' in text:
            return ModuleResult()
        title = _og(text)
        if not title:
            m = re.search(r'<title>([^<]+)</title>', text, re.I)
            title = m.group(1).strip() if m else f"Replit: {h}"
        title = _strip(title, " - Replit", " | Replit")
        if not title or len(title) < 3:
            title = f"Replit: {h}"
        # Bio / description
        dm = re.search(r'"description"\s*:\s*"([^"]{5,100})"', text)
        bio = dm.group(1).strip() if dm else ""
        snippet = f"Replit profile: {title}"
        if bio:
            snippet += f" — {bio[:80]}"
        return ModuleResult(findings=[Finding(
            kind="account", source="repl_it_intel",
            title=title,
            url=profile_url,
            snippet=snippet,
            evidence="profile_page", tier=2,
            data={"class": "handle", "platform": "replit", "value": h, "url": profile_url},
        )])
    except Exception:
        return ModuleResult()

