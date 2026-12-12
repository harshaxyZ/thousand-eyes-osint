"""Google ecosystem intelligence arms.

Covers:
  - Google Scholar author profile
  - YouTube channel (subscriber count from og:description)
  - Google Maps contributions
  - Google Play app reviews
  - Gmail existence check (public API)
  - Google Calendar public embed
  - Google Sites
  - Blogger / blogspot profile
  - Google Groups
  - Picasa / Google Photos archive
  - Google Classroom public
  - Google Meet profile
  - Google Drive shared folders
  - Google My Activity reference
  - Google+ archive search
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
# 1. google_plus_intel — Google+ archive search
# ---------------------------------------------------------------------------
async def google_plus_intel(client: Client, seed: str) -> ModuleResult:
    """Google+ archive: search for handle in archived G+ content."""
    h = _h(seed)
    if not h or " " in h:
        return ModuleResult(skipped="google_plus_intel: need handle")
    # Google+ is shut down; check web archive for old profiles
    wayback_url = (
        f"http://web.archive.org/cdx/search/cdx?url=plus.google.com/*{h}*"
        f"&output=json&limit=1&fl=timestamp,original&collapse=urlkey"
    )
    r = await client.get(wayback_url, headers={"Accept": "application/json"})
    if r.status_code != 200:
        return ModuleResult()
    try:
        rows = r.json() or []
    except Exception:
        return ModuleResult()
    if len(rows) < 2:
        return ModuleResult()
    orig_url = rows[1][1] if len(rows[1]) > 1 else ""
    ts = rows[1][0] if rows[1] else ""
    year = ts[:4] if len(ts) >= 4 else ""
    archive_url = f"https://web.archive.org/web/{ts}/{orig_url}" if ts and orig_url else ""
    if not archive_url:
        return ModuleResult()
    snippet = f"Google+ archive: {h}"
    if year:
        snippet += f" — found activity from {year}"
    return ModuleResult(findings=[Finding(
        kind="account", source="google_plus_intel",
        title=f"Google+: {h}",
        url=archive_url,
        snippet=snippet,
        evidence="web_archive", tier=3,
        data={"class": "handle", "platform": "google_plus", "value": h,
              "url": archive_url},
    )])


# ---------------------------------------------------------------------------
# 2. google_scholar_intel — Google Scholar author
# ---------------------------------------------------------------------------

async def google_scholar_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Google Scholar: search for author profile by name or handle."""
        h = _h(seed)
        # Convert handle to search query (underscores/dashes → spaces)
        name = h.replace('_', ' ').replace('-', ' ').replace('.', ' ')
        if not name or len(name) < 3:
            return ModuleResult(skipped="google_scholar_intel: name too short")
        search_url = f"https://scholar.google.com/scholar?q={name.replace(' ', '+')}"
        r = await client.get(search_url, headers=_UA)
        if r.status_code != 200:
            return ModuleResult()
        text = r.text or ""
        # Look for user profile links in results
        m = re.search(r'/citations\?user=([A-Za-z0-9_-]+)', text)
        if not m:
            return ModuleResult()
        user_id = m.group(1)
        profile_url = f"https://scholar.google.com/citations?user={user_id}"
        # Fetch profile for name/affiliation
        r2 = await client.get(profile_url, headers=_UA)
        if r2.status_code != 200:
            return ModuleResult()
        text2 = r2.text or ""
        nm = re.search(r'<div[^>]+id=["\']gsc_prf_in["\'][^>]*>([^<]+)</div>', text2, re.I)
        aff = re.search(r'<div[^>]+class=["\']gsc_prf_il["\'][^>]*>([^<]+)</div>', text2, re.I)
        scholar_name = nm.group(1).strip() if nm else name
        affiliation = aff.group(1).strip() if aff else ""
        snippet = f"Google Scholar: {scholar_name}"
        if affiliation:
            snippet += f" — {affiliation}"
        return ModuleResult(findings=[Finding(
            kind="account", source="google_scholar_intel",
            title=scholar_name,
            url=profile_url,
            snippet=snippet,
            evidence="profile_page", tier=2,
            data={"class": "handle", "platform": "google_scholar", "value": user_id,
                  "url": profile_url},
        )])


    # ---------------------------------------------------------------------------
    # 3. youtube_channel_intel — YouTube channel subscriber count
    # ---------------------------------------------------------------------------
    except Exception:
        return ModuleResult()

async def youtube_channel_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """YouTube channel: og:description for subscriber count and channel info."""
        h = _h(seed)
        if not h or " " in h:
            return ModuleResult(skipped="youtube_channel_intel: need handle")
        channel_url = f"https://www.youtube.com/@{h}"
        r = await client.get(channel_url, headers=_UA)
        if r.status_code != 200:
            return ModuleResult()
        text = r.text or ""
        if "not found" in text.lower() or '"error"' in text:
            return ModuleResult()
        title = _og(text)
        if not title:
            m = re.search(r'<title>([^<]+)</title>', text, re.I)
            title = m.group(1).strip() if m else f"YouTube: {h}"
        title = _strip(title, " - YouTube", " | YouTube")
        # og:description often has subscriber count
        desc_m = re.search(
            r'<meta[^>]+(?:property=["\']og:description["\'][^>]+content=["\']([^"\']+)["\']'
            r'|content=["\']([^"\']+)["\'][^>]+property=["\']og:description["\'])',
            text, re.I,
        )
        desc = (desc_m.group(1) or desc_m.group(2) or "").strip() if desc_m else ""
        # Subscriber count
        sub_m = re.search(r'([\d,.]+[KMB]?)\s+subscribers?', desc, re.I)
        subs = sub_m.group(1) if sub_m else ""
        snippet = f"YouTube channel: {title}"
        if subs:
            snippet += f" — {subs} subscribers"
        elif desc:
            snippet += f" — {desc[:80]}"
        return ModuleResult(findings=[Finding(
            kind="account", source="youtube_channel_intel",
            title=title,
            url=channel_url,
            snippet=snippet,
            evidence="profile_page", tier=2,
            data={"class": "handle", "platform": "youtube_channel", "value": h,
                  "url": channel_url},
        )])


    # ---------------------------------------------------------------------------
    # 4. google_maps_intel — Google Maps reviewer / Local Guide
    # ---------------------------------------------------------------------------
    except Exception:
        return ModuleResult()

async def google_maps_intel(client: Client, seed: str) -> ModuleResult:
    """Google Maps: search for Local Guide / reviewer activity by name."""
    h = _h(seed)
    if not h:
        return ModuleResult(skipped="google_maps_intel: need handle")
    name = h.replace('_', ' ').replace('-', ' ')
    maps_url = f"https://www.google.com/maps/search/{name}"
    snippet = f"Google Maps: reviewer / Local Guide search for {name}"
    return ModuleResult(findings=[Finding(
        kind="account", source="google_maps_intel",
        title=f"Google Maps: {name}",
        url=maps_url,
        snippet=snippet,
        evidence="search_link", tier=3,
        data={"class": "handle", "platform": "google_maps", "value": h, "url": maps_url},
    )])


# ---------------------------------------------------------------------------
# 5. google_play_deep — Google Play app developer profile
# ---------------------------------------------------------------------------

async def google_play_deep(client: Client, seed: str) -> ModuleResult:
    try:
        """Google Play: search for apps published by a developer username."""
        h = _h(seed)
        if not h:
            return ModuleResult(skipped="google_play_deep: need handle")
        dev_url = f"https://play.google.com/store/apps/developer?id={h}"
        r = await client.get(dev_url, headers=_UA)
        if r.status_code != 200:
            return ModuleResult()
        text = r.text or ""
        if "not found" in text.lower() or len(text) < 300:
            return ModuleResult()
        title = _og(text) or f"Google Play: {h}"
        title = _strip(title, " - Apps on Google Play", " | Google Play")
        if not title or len(title) < 3:
            title = f"Google Play: {h}"
        # App count
        m = re.search(r'(\d+)\s+apps?', text, re.I)
        count = m.group(1) if m else ""
        snippet = f"Google Play developer: {title}"
        if count:
            snippet += f" — {count} apps published"
        return ModuleResult(findings=[Finding(
            kind="account", source="google_play_deep",
            title=title,
            url=dev_url,
            snippet=snippet,
            evidence="profile_page", tier=2,
            data={"class": "handle", "platform": "google_play", "value": h, "url": dev_url},
        )])


    # ---------------------------------------------------------------------------
    # 6. gmail_check_intel — Gmail address existence check
    # ---------------------------------------------------------------------------
    except Exception:
        return ModuleResult()

async def gmail_check_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Gmail: check if a Gmail address has a public Google account via recovery API."""
        h = _h(seed)
        if not h:
            return ModuleResult(skipped="gmail_check_intel: need handle")
        # Use Google's credential type endpoint (public)
        email = h if "@" in seed else f"{h}@gmail.com"
        url = (
            "https://accounts.google.com/_/lookup/accountlookup?continue=https://accounts.google.com"
            f"&Email={email}&hl=en"
        )
        r = await client.get(url, headers=_UA)
        if r.status_code not in (200, 302):
            return ModuleResult()
        text = r.text or ""
        # If redirected to password page, account exists
        exists = "password" in text.lower() or "signin" in text.lower()
        if not exists:
            return ModuleResult()
        snippet = f"Gmail: {email} — Google account appears to exist"
        profile_url = f"https://www.google.com/search?q={email}"
        return ModuleResult(findings=[Finding(
            kind="account", source="gmail_check_intel",
            title=f"Gmail: {email}",
            url=profile_url,
            snippet=snippet,
            evidence="account_check", tier=2,
            data={"class": "handle", "platform": "gmail", "value": email,
                  "url": profile_url},
        )])


    # ---------------------------------------------------------------------------
    # 7. google_calendar_intel — Google Calendar public embed
    # ---------------------------------------------------------------------------
    except Exception:
        return ModuleResult()

async def google_calendar_intel(client: Client, seed: str) -> ModuleResult:
    """Google Calendar: check/link for public calendar by email."""
    h = _h(seed)
    if not h:
        return ModuleResult(skipped="google_calendar_intel: need handle")
    email = h if "@" in seed else f"{h}@gmail.com"
    cal_url = f"https://calendar.google.com/calendar/embed?src={email}"
    snippet = f"Google Calendar public embed: {email}"
    return ModuleResult(findings=[Finding(
        kind="account", source="google_calendar_intel",
        title=f"Google Calendar: {email}",
        url=cal_url,
        snippet=snippet,
        evidence="search_link", tier=3,
        data={"class": "handle", "platform": "google_calendar", "value": email,
              "url": cal_url},
    )])


# ---------------------------------------------------------------------------
# 8. google_sites_intel — Google Sites profile
# ---------------------------------------------------------------------------

async def google_sites_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Google Sites: check for a public site by username."""
        h = _h(seed)
        if not h or " " in h:
            return ModuleResult(skipped="google_sites_intel: need handle")
        site_url = f"https://sites.google.com/view/{h}"
        r = await client.get(site_url, headers=_UA)
        if r.status_code != 200:
            return ModuleResult()
        text = r.text or ""
        if "Page Not Found" in text or "not found" in text.lower():
            return ModuleResult()
        title = _og(text)
        if not title:
            m = re.search(r'<title>([^<]+)</title>', text, re.I)
            title = m.group(1).strip() if m else f"Google Sites: {h}"
        title = _strip(title, " - Google Sites", " | Sites")
        if not title or len(title) < 3:
            title = f"Google Sites: {h}"
        snippet = f"Google Sites: public site at sites.google.com/view/{h}"
        return ModuleResult(findings=[Finding(
            kind="account", source="google_sites_intel",
            title=title,
            url=site_url,
            snippet=snippet,
            evidence="profile_page", tier=2,
            data={"class": "handle", "platform": "google_sites", "value": h,
                  "url": site_url},
        )])


    # ---------------------------------------------------------------------------
    # 9. blogger_intel — Blogger / blogspot profile
    # ---------------------------------------------------------------------------
    except Exception:
        return ModuleResult()

async def blogger_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Blogger: check for blogspot subdomain and Blogger profile by handle."""
        h = _h(seed)
        if not h or " " in h:
            return ModuleResult(skipped="blogger_intel: need handle")
        blog_url = f"https://{h}.blogspot.com"
        r = await client.get(blog_url, headers=_UA)
        if r.status_code == 200:
            text = r.text or ""
            if len(text) > 500 and "blogspot" in text.lower():
                title = _og(text)
                if not title:
                    m = re.search(r'<title>([^<]+)</title>', text, re.I)
                    title = m.group(1).strip() if m else f"Blogger: {h}"
                title = _strip(title, " - Blogger", " | Blogger")
                if not title or len(title) < 3:
                    title = f"Blogger: {h}"
                snippet = f"Blogger blog: {title} at {h}.blogspot.com"
                return ModuleResult(findings=[Finding(
                    kind="account", source="blogger_intel",
                    title=title,
                    url=blog_url,
                    snippet=snippet,
                    evidence="profile_page", tier=2,
                    data={"class": "handle", "platform": "blogger", "value": h,
                          "url": blog_url},
                )])
        # Try Blogger profile ID search
        profile_url = f"https://www.blogger.com/profile/{h}"
        r2 = await client.get(profile_url, headers=_UA)
        if r2.status_code != 200:
            return ModuleResult()
        text2 = r2.text or ""
        if "not found" in text2.lower() or len(text2) < 300:
            return ModuleResult()
        title = _og(text2) or f"Blogger: {h}"
        snippet = f"Blogger profile: {title}"
        return ModuleResult(findings=[Finding(
            kind="account", source="blogger_intel",
            title=title,
            url=profile_url,
            snippet=snippet,
            evidence="profile_page", tier=2,
            data={"class": "handle", "platform": "blogger", "value": h, "url": profile_url},
        )])


    # ---------------------------------------------------------------------------
    # 10. google_groups_intel — Google Groups
    # ---------------------------------------------------------------------------
    except Exception:
        return ModuleResult()

async def google_groups_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Google Groups: check for a group matching the handle."""
        h = _h(seed)
        if not h or " " in h:
            return ModuleResult(skipped="google_groups_intel: need handle")
        group_url = f"https://groups.google.com/u/0/g/{h}"
        r = await client.get(group_url, headers=_UA)
        if r.status_code != 200:
            return ModuleResult()
        text = r.text or ""
        if "not found" in text.lower() or len(text) < 300:
            return ModuleResult()
        title = _og(text)
        if not title:
            m = re.search(r'<title>([^<]+)</title>', text, re.I)
            title = m.group(1).strip() if m else f"Google Groups: {h}"
        title = _strip(title, " - Google Groups", " | Google Groups")
        if not title or len(title) < 3:
            title = f"Google Groups: {h}"
        snippet = f"Google Groups: {title}"
        return ModuleResult(findings=[Finding(
            kind="account", source="google_groups_intel",
            title=title,
            url=group_url,
            snippet=snippet,
            evidence="profile_page", tier=2,
            data={"class": "handle", "platform": "google_groups", "value": h,
                  "url": group_url},
        )])


    # ---------------------------------------------------------------------------
    # 11. picasa_intel — Picasa / Google Photos archive
    # ---------------------------------------------------------------------------
    except Exception:
        return ModuleResult()

async def picasa_intel(client: Client, seed: str) -> ModuleResult:
    """Picasa/Google Photos archive: search Wayback for old Picasa web albums."""
    h = _h(seed)
    if not h or " " in h:
        return ModuleResult(skipped="picasa_intel: need handle")
    # Picasa shut down — check Wayback for archives
    picasa_base = f"picasaweb.google.com/{h}"
    cdx_url = (
        f"http://web.archive.org/cdx/search/cdx?url={picasa_base}&output=json&limit=1"
        f"&fl=timestamp,original&collapse=urlkey"
    )
    r = await client.get(cdx_url, headers={"Accept": "application/json"})
    if r.status_code != 200:
        return ModuleResult()
    try:
        rows = r.json() or []
    except Exception:
        return ModuleResult()
    if len(rows) < 2:
        return ModuleResult()
    ts = rows[1][0] if rows[1] else ""
    year = ts[:4] if len(ts) >= 4 else ""
    archive_url = f"https://web.archive.org/web/{ts}/{picasa_base}" if ts else ""
    if not archive_url:
        return ModuleResult()
    snippet = f"Picasa Web Albums: {h}"
    if year:
        snippet += f" — archived from {year}"
    return ModuleResult(findings=[Finding(
        kind="account", source="picasa_intel",
        title=f"Picasa: {h}",
        url=archive_url,
        snippet=snippet,
        evidence="web_archive", tier=3,
        data={"class": "handle", "platform": "picasa", "value": h, "url": archive_url},
    )])


# ---------------------------------------------------------------------------
# 12. google_classroom_intel — Google Classroom public
# ---------------------------------------------------------------------------

async def google_classroom_intel(client: Client, seed: str) -> ModuleResult:
    """Google Classroom: search for educator profile by name/handle."""
    h = _h(seed)
    if not h:
        return ModuleResult(skipped="google_classroom_intel: need handle")
    name = h.replace('_', ' ').replace('-', ' ')
    # Google Classroom doesn't have public profiles — search for educator content
    search_url = f"https://www.google.com/search?q=site:classroom.google.com+%22{h}%22"
    snippet = f"Google Classroom: search for educator content referencing {name}"
    return ModuleResult(findings=[Finding(
        kind="account", source="google_classroom_intel",
        title=f"Google Classroom: {name}",
        url=search_url,
        snippet=snippet,
        evidence="search_footprint", tier=3,
        data={"class": "handle", "platform": "google_classroom", "value": h,
              "url": search_url},
    )])


# ---------------------------------------------------------------------------
# 13. google_meet_intel — Google Meet profile reference
# ---------------------------------------------------------------------------

async def google_meet_intel(client: Client, seed: str) -> ModuleResult:
    """Google Meet: search for public meeting links and scheduled events by user."""
    h = _h(seed)
    if not h:
        return ModuleResult(skipped="google_meet_intel: need handle")
    # Google Meet links are transient; search for calendar-integrated events
    search_url = f"https://www.google.com/search?q=site:meet.google.com+%22{h}%22"
    snippet = f"Google Meet: search for public meeting links referencing {h}"
    return ModuleResult(findings=[Finding(
        kind="account", source="google_meet_intel",
        title=f"Google Meet: {h}",
        url=search_url,
        snippet=snippet,
        evidence="search_footprint", tier=3,
        data={"class": "handle", "platform": "google_meet", "value": h,
              "url": search_url},
    )])


# ---------------------------------------------------------------------------
# 14. google_drive_intel — Google Drive shared folders
# ---------------------------------------------------------------------------

async def google_drive_intel(client: Client, seed: str) -> ModuleResult:
    """Google Drive: search for publicly shared files and folders by username."""
    h = _h(seed)
    if not h:
        return ModuleResult(skipped="google_drive_intel: need handle")
    search_url = f"https://www.google.com/search?q=site:drive.google.com+%22{h}%22"
    snippet = f"Google Drive: publicly shared files referencing {h}"
    return ModuleResult(findings=[Finding(
        kind="account", source="google_drive_intel",
        title=f"Google Drive: {h}",
        url=search_url,
        snippet=snippet,
        evidence="search_footprint", tier=3,
        data={"class": "handle", "platform": "google_drive", "value": h,
              "url": search_url},
    )])


# ---------------------------------------------------------------------------
# 15. google_myactivity_intel — Google My Activity reference
# ---------------------------------------------------------------------------

async def google_myactivity_intel(client: Client, seed: str) -> ModuleResult:
    """Google My Activity: provide reference link (requires auth but useful for self-audit)."""
    h = _h(seed)
    if not h:
        return ModuleResult(skipped="google_myactivity_intel: need handle")
    email = h if "@" in seed else f"{h}@gmail.com"
    # Public search for activity traces
    search_url = f"https://www.google.com/search?q=%22{email}%22+site:google.com"
    myactivity_url = "https://myactivity.google.com/"
    snippet = (
        f"Google My Activity: self-audit reference for {email}. "
        f"Visit myactivity.google.com to review your data exposure."
    )
    return ModuleResult(findings=[Finding(
        kind="account", source="google_myactivity_intel",
        title=f"Google My Activity: {email}",
        url=myactivity_url,
        snippet=snippet,
        evidence="self_audit", tier=3,
        data={"class": "handle", "platform": "google_myactivity", "value": email,
              "url": myactivity_url},
    )])

