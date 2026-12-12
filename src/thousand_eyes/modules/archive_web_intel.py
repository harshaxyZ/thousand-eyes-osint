"""Web archive intelligence and business directory arms.

Covers:
  - Wayback Machine (CDX API, availability, snapshots)
  - Archive.today / archive.ph
  - Google Cache
  - TimeTravel Memento Web
  - Internet Archive user accounts
  - OpenCorporates company search (JSON API)
  - NorthData, CorpWatch, BBB, Yelp Biz, Google My Business,
    Foursquare Venue, TripAdvisor Business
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
# 1. wayback_machine_intel — Availability API (JSON)
# ---------------------------------------------------------------------------
async def wayback_machine_intel(client: Client, seed: str) -> ModuleResult:
    """Wayback Machine availability API: check if URL/domain has any snapshot."""
    h = _h(seed)
    if not (h.startswith("http") or "." in h):
        return ModuleResult(skipped="wayback_machine_intel: not a URL/domain")
    url = h if h.startswith("http") else f"http://{h}"
    r = await client.get(
        f"https://archive.org/wayback/available?url={url}",
        headers={"Accept": "application/json"},
    )
    if r.status_code != 200:
        return ModuleResult()
    try:
        data = r.json()
    except Exception:
        return ModuleResult()
    snap = (data.get("archived_snapshots") or {}).get("closest") or {}
    if not snap.get("available"):
        return ModuleResult()
    snap_url = snap.get("url", "")
    ts = snap.get("timestamp", "")
    year = ts[:4] if len(ts) >= 4 else ""
    snippet = f"Wayback Machine: {url}"
    if year:
        snippet += f" — closest snapshot {year}"
    return ModuleResult(findings=[Finding(
        kind="account", source="wayback_machine_intel",
        title=f"Wayback: {url[:60]}",
        url=snap_url or f"https://web.archive.org/web/*/{url}",
        snippet=snippet,
        evidence="web_archive", tier=2,
        data={"class": "domain", "platform": "wayback", "value": url, "url": snap_url},
    )])


# ---------------------------------------------------------------------------
# 2. wayback_snapshots_intel — CDX API (snapshot count + first year)
# ---------------------------------------------------------------------------

async def wayback_snapshots_intel(client: Client, seed: str) -> ModuleResult:
    """Wayback Machine CDX API: snapshot count and earliest year for a URL/domain."""
    h = _h(seed)
    if not (h.startswith("http") or "." in h):
        return ModuleResult(skipped="wayback_snapshots_intel: not a URL/domain")
    url = h if h.startswith("http") else f"http://{h}"
    r = await client.get(
        f"http://web.archive.org/cdx/search/cdx?url={url}&output=json&limit=1"
        f"&fl=timestamp,original&collapse=urlkey",
        headers={"Accept": "application/json"},
    )
    if r.status_code != 200:
        return ModuleResult()
    try:
        rows = r.json() or []
    except Exception:
        return ModuleResult()
    # First row is header
    if len(rows) < 2:
        return ModuleResult()
    # Count total snapshots
    r2 = await client.get(
        f"http://web.archive.org/cdx/search/cdx?url={url}&output=json&limit=1"
        f"&fl=timestamp&showNumPages=true",
        headers={"Accept": "application/json"},
    )
    count_text = r2.text.strip() if r2.status_code == 200 else ""
    earliest = rows[1][0] if len(rows[1]) > 0 else ""
    earliest_year = earliest[:4] if len(earliest) >= 4 else ""
    snapshot_url = f"https://web.archive.org/web/{earliest if earliest else '*'}/{url}"
    snippet = f"Wayback Machine: {url}"
    if earliest_year:
        snippet += f" — first snapshot {earliest_year}"
    if count_text and count_text.isdigit():
        snippet += f", ~{int(count_text) * 10} total"
    return ModuleResult(findings=[Finding(
        kind="account", source="wayback_snapshots_intel",
        title=f"Wayback: {url[:60]}",
        url=snapshot_url,
        snippet=snippet,
        evidence="web_archive", tier=2,
        data={"class": "domain", "platform": "wayback", "value": url, "url": snapshot_url},
    )])


# ---------------------------------------------------------------------------
# 3. archive_today_intel — Archive.today / archive.ph presence check
# ---------------------------------------------------------------------------

async def archive_today_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Archive.today: check if a URL/domain has been saved to archive.ph."""
        h = _h(seed)
        if not (h.startswith("http") or "." in h):
            return ModuleResult(skipped="archive_today_intel: not a URL/domain")
        url = h if h.startswith("http") else f"https://{h}"
        check_url = f"https://archive.ph/{url}"
        r = await client.get(check_url, headers=_UA)
        if r.status_code not in (200, 302):
            return ModuleResult()
        text = r.text or ""
        if "No results" in text or "not archived" in text.lower():
            return ModuleResult()
        # Look for timestamp markers in the archive.ph response
        m = re.search(r'(\d{4} \w+ \d+)', text)
        year_hint = m.group(1) if m else ""
        snippet = f"Archive.today: {url}"
        if year_hint:
            snippet += f" — archived {year_hint}"
        return ModuleResult(findings=[Finding(
            kind="account", source="archive_today_intel",
            title=f"Archive.today: {h[:60]}",
            url=check_url,
            snippet=snippet,
            evidence="web_archive", tier=3,
            data={"class": "domain", "platform": "archive_today", "value": url},
        )])


    # ---------------------------------------------------------------------------
    # 4. cachedview_intel — Google Cache link for a URL
    # ---------------------------------------------------------------------------
    except Exception:
        return ModuleResult()

async def cachedview_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Google Cache: construct cache link for a URL/domain."""
        h = _h(seed)
        if not (h.startswith("http") or "." in h):
            return ModuleResult(skipped="cachedview_intel: not a URL/domain")
        url = h if h.startswith("http") else f"https://{h}"
        cache_url = f"https://webcache.googleusercontent.com/search?q=cache:{url}"
        r = await client.get(cache_url, headers=_UA)
        if r.status_code != 200:
            return ModuleResult()
        text = r.text or ""
        if len(text) < 500 or "not in Google's cache" in text.lower():
            return ModuleResult()
        snippet = f"Google Cache: {url} — cached copy available"
        return ModuleResult(findings=[Finding(
            kind="account", source="cachedview_intel",
            title=f"Google Cache: {h[:60]}",
            url=cache_url,
            snippet=snippet,
            evidence="web_cache", tier=3,
            data={"class": "domain", "platform": "google_cache", "value": url},
        )])


    # ---------------------------------------------------------------------------
    # 5. timetravel_mementos_intel — TimeTravel.mementoweb.org
    # ---------------------------------------------------------------------------
    except Exception:
        return ModuleResult()

async def timetravel_mementos_intel(client: Client, seed: str) -> ModuleResult:
    """TimeTravel (mementoweb.org): how many archives have captured a URL."""
    h = _h(seed)
    if not (h.startswith("http") or "." in h):
        return ModuleResult(skipped="timetravel_mementos_intel: not a URL/domain")
    url = h if h.startswith("http") else f"http://{h}"
    api_url = f"http://timetravel.mementoweb.org/api/json/{url}"
    r = await client.get(api_url, headers={"Accept": "application/json"})
    if r.status_code != 200:
        return ModuleResult()
    try:
        data = r.json()
    except Exception:
        return ModuleResult()
    mementos = data.get("mementos") or {}
    first_dt = (mementos.get("first") or {}).get("datetime", "")
    last_dt = (mementos.get("last") or {}).get("datetime", "")
    first_url = (mementos.get("first") or {}).get("uri", "")
    if not first_url:
        return ModuleResult()
    year = first_dt[:4] if len(first_dt) >= 4 else ""
    snippet = f"TimeTravel mementos: {url}"
    if year:
        snippet += f" — first archived {year}"
    if last_dt:
        snippet += f", last {last_dt[:4]}"
    return ModuleResult(findings=[Finding(
        kind="account", source="timetravel_mementos_intel",
        title=f"TimeTravel: {url[:60]}",
        url=first_url,
        snippet=snippet,
        evidence="web_archive", tier=3,
        data={"class": "domain", "platform": "timetravel", "value": url},
    )])


# ---------------------------------------------------------------------------
# 6. googlecache_intel — Google cache search link (search engine check)
# ---------------------------------------------------------------------------

async def googlecache_intel(client: Client, seed: str) -> ModuleResult:
    """Google Cache search: check if Google indexes/caches a domain via search."""
    h = _h(seed)
    if not (h.startswith("http") or "." in h):
        return ModuleResult(skipped="googlecache_intel: not a URL/domain")
    domain = re.sub(r'^https?://', '', h).rstrip("/")
    search_url = f"https://www.google.com/search?q=cache:{domain}"
    snippet = f"Google Cache search link for {domain}"
    return ModuleResult(findings=[Finding(
        kind="account", source="googlecache_intel",
        title=f"Google Cache link: {domain}",
        url=search_url,
        snippet=snippet,
        evidence="search_link", tier=3,
        data={"class": "domain", "platform": "google_cache_link", "value": domain},
    )])


# ---------------------------------------------------------------------------
# 7. archive_org_account_intel — Internet Archive user account
# ---------------------------------------------------------------------------

async def archive_org_account_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Internet Archive user account: check for a public profile."""
        h = _h(seed)
        if not h or " " in h:
            return ModuleResult(skipped="archive_org_account_intel: need handle")
        profile_url = f"https://archive.org/details/@{h}"
        r = await client.get(profile_url, headers=_UA)
        if r.status_code != 200:
            return ModuleResult()
        text = r.text or ""
        if "Page Not Found" in text or "does not exist" in text.lower():
            return ModuleResult()
        title = _og(text)
        if not title:
            m = re.search(r'<title>([^<]+)</title>', text, re.I)
            title = m.group(1).strip() if m else f"Internet Archive: @{h}"
        title = _strip(title, " : Free Download, Borrow, and Streaming : Internet Archive",
                       " : Internet Archive")
        if not title or len(title) < 3:
            title = f"Internet Archive: @{h}"
        snippet = f"Internet Archive account: archive.org/@{h}"
        return ModuleResult(findings=[Finding(
            kind="account", source="archive_org_account_intel",
            title=title,
            url=profile_url,
            snippet=snippet,
            evidence="profile_page", tier=2,
            data={"class": "handle", "platform": "internet_archive", "value": h,
                  "url": profile_url},
        )])


    # ---------------------------------------------------------------------------
    # 8. opencorporates_intel — OpenCorporates company search (JSON API)
    # ---------------------------------------------------------------------------
    except Exception:
        return ModuleResult()

async def opencorporates_intel(client: Client, seed: str) -> ModuleResult:
    """OpenCorporates: search company registry for a name or domain."""
    h = _h(seed)
    # Strip domain TLD for name search
    name = re.sub(r'\.(com|net|org|io|co|app|dev)$', '', h).replace('-', ' ').replace('_', ' ')
    if len(name) < 3:
        return ModuleResult(skipped="opencorporates_intel: name too short")
    api_url = f"https://api.opencorporates.com/v0.4/companies/search?q={name}&format=json"
    r = await client.get(api_url, headers={"Accept": "application/json"})
    if r.status_code != 200:
        return ModuleResult()
    try:
        data = r.json()
    except Exception:
        return ModuleResult()
    companies = (data.get("results") or {}).get("companies") or []
    if not companies:
        return ModuleResult()
    first = (companies[0].get("company") or {})
    co_name = first.get("name", "")
    co_url = first.get("opencorporates_url", "")
    jurisdiction = first.get("jurisdiction_code", "")
    status = first.get("current_status", "")
    if not co_name or not co_url:
        return ModuleResult()
    snippet = f"OpenCorporates: {co_name}"
    if jurisdiction:
        snippet += f" ({jurisdiction.upper()})"
    if status:
        snippet += f" — {status}"
    total = (data.get("results") or {}).get("total_count", 0)
    if total and total > 1:
        snippet += f" — {total} matches"
    return ModuleResult(findings=[Finding(
        kind="account", source="opencorporates_intel",
        title=co_name,
        url=co_url,
        snippet=snippet,
        evidence="company_registry", tier=2,
        data={"class": "name", "platform": "opencorporates", "value": co_name,
              "url": co_url},
    )])


# ---------------------------------------------------------------------------
# 9. northdata_intel — NorthData business registry
# ---------------------------------------------------------------------------

async def northdata_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """NorthData: European company data search for a name."""
        h = _h(seed)
        name = re.sub(r'\.(com|net|org|io|co|app|dev)$', '', h).replace('-', ' ').replace('_', ' ')
        if len(name) < 3:
            return ModuleResult(skipped="northdata_intel: name too short")
        search_url = f"https://www.northdata.com/{name}"
        r = await client.get(search_url, headers=_UA)
        if r.status_code != 200:
            return ModuleResult()
        text = r.text or ""
        if "not found" in text.lower() or len(text) < 500:
            return ModuleResult()
        title = _og(text)
        if not title:
            m = re.search(r'<title>([^<]+)</title>', text, re.I)
            title = m.group(1).strip() if m else f"NorthData: {name}"
        title = _strip(title, " - NorthData", " | NorthData")
        if not title or len(title) < 3:
            title = f"NorthData: {name}"
        snippet = f"NorthData business registry: {title}"
        return ModuleResult(findings=[Finding(
            kind="account", source="northdata_intel",
            title=title,
            url=search_url,
            snippet=snippet,
            evidence="company_registry", tier=3,
            data={"class": "name", "platform": "northdata", "value": name, "url": search_url},
        )])


    # ---------------------------------------------------------------------------
    # 10. corpwatch_intel — CorpWatch corporate registry
    # ---------------------------------------------------------------------------
    except Exception:
        return ModuleResult()

async def corpwatch_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """CorpWatch: search corporate registry for SEC filings and connections."""
        h = _h(seed)
        name = re.sub(r'\.(com|net|org|io|co|app|dev)$', '', h).replace('-', ' ').replace('_', ' ')
        if len(name) < 3:
            return ModuleResult(skipped="corpwatch_intel: name too short")
        search_url = f"https://www.corpwatch.org/cgi-bin/cw.cgi?action=search&company_name={name}"
        r = await client.get(search_url, headers=_UA)
        if r.status_code != 200:
            return ModuleResult()
        text = r.text or ""
        if len(text) < 200 or "No results" in text:
            return ModuleResult()
        # Look for company links in results
        m = re.search(r'<a[^>]+href=["\']([^"\']+cw_id[^"\']+)["\'][^>]*>([^<]+)</a>', text, re.I)
        if not m:
            return ModuleResult()
        link = m.group(1)
        if not link.startswith("http"):
            link = "https://www.corpwatch.org" + link
        co_name = m.group(2).strip()
        snippet = f"CorpWatch: {co_name} — SEC corporate filings"
        return ModuleResult(findings=[Finding(
            kind="account", source="corpwatch_intel",
            title=co_name,
            url=link,
            snippet=snippet,
            evidence="company_registry", tier=3,
            data={"class": "name", "platform": "corpwatch", "value": co_name, "url": link},
        )])


    # ---------------------------------------------------------------------------
    # 11. bbb_intel — Better Business Bureau profile
    # ---------------------------------------------------------------------------
    except Exception:
        return ModuleResult()

async def bbb_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """BBB: Better Business Bureau business profile search."""
        h = _h(seed)
        name = re.sub(r'\.(com|net|org|io|co|app|dev)$', '', h).replace('-', ' ').replace('_', ' ')
        if len(name) < 3:
            return ModuleResult(skipped="bbb_intel: name too short")
        search_url = f"https://www.bbb.org/search?find_text={name}"
        r = await client.get(search_url, headers=_UA)
        if r.status_code != 200:
            return ModuleResult()
        text = r.text or ""
        # Look for business result links
        m = re.search(r'href=["\'](/us/[^"\']+/profile/[^"\']+)["\']', text, re.I)
        if not m:
            return ModuleResult()
        biz_url = "https://www.bbb.org" + m.group(1)
        # Find name from result
        nm = re.search(r'<h3[^>]*>([^<]+)</h3>', text, re.I)
        biz_name = nm.group(1).strip() if nm else name
        snippet = f"BBB profile: {biz_name}"
        return ModuleResult(findings=[Finding(
            kind="account", source="bbb_intel",
            title=biz_name,
            url=biz_url,
            snippet=snippet,
            evidence="business_directory", tier=3,
            data={"class": "name", "platform": "bbb", "value": biz_name, "url": biz_url},
        )])


    # ---------------------------------------------------------------------------
    # 12. yelp_biz_intel — Yelp business listing
    # ---------------------------------------------------------------------------
    except Exception:
        return ModuleResult()

async def yelp_biz_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Yelp: check for a business listing by name/handle."""
        h = _h(seed)
        name = re.sub(r'\.(com|net|org|io|co|app|dev)$', '', h).replace('_', '-')
        if len(name) < 3:
            return ModuleResult(skipped="yelp_biz_intel: name too short")
        biz_url = f"https://www.yelp.com/biz/{name}"
        r = await client.get(biz_url, headers=_UA)
        if r.status_code != 200:
            return ModuleResult()
        text = r.text or ""
        if "Page Not Found" in text or "business-not-found" in text:
            return ModuleResult()
        title = _og(text)
        if not title:
            m = re.search(r'<title>([^<]+)</title>', text, re.I)
            title = m.group(1).strip() if m else f"Yelp: {name}"
        title = _strip(title, " - Yelp", " | Yelp")
        if not title or len(title) < 3:
            title = f"Yelp: {name}"
        # Rating
        rm = re.search(r'"ratingValue"\s*:\s*"?([\d.]+)"?', text)
        rating = rm.group(1) if rm else ""
        snippet = f"Yelp business: {title}"
        if rating:
            snippet += f" — {rating}★"
        return ModuleResult(findings=[Finding(
            kind="account", source="yelp_biz_intel",
            title=title,
            url=biz_url,
            snippet=snippet,
            evidence="business_directory", tier=2,
            data={"class": "name", "platform": "yelp_biz", "value": name, "url": biz_url},
        )])


    # ---------------------------------------------------------------------------
    # 13. google_my_business_intel — Google My Business profile search
    # ---------------------------------------------------------------------------
    except Exception:
        return ModuleResult()

async def google_my_business_intel(client: Client, seed: str) -> ModuleResult:
    """Google My Business: search link for business profile lookup."""
    h = _h(seed)
    name = re.sub(r'\.(com|net|org|io|co|app|dev)$', '', h).replace('-', ' ').replace('_', ' ')
    if len(name) < 3:
        return ModuleResult(skipped="google_my_business_intel: name too short")
    maps_url = f"https://www.google.com/maps/search/{name}"
    snippet = f"Google My Business search: {name}"
    return ModuleResult(findings=[Finding(
        kind="account", source="google_my_business_intel",
        title=f"Google My Business: {name}",
        url=maps_url,
        snippet=snippet,
        evidence="search_link", tier=3,
        data={"class": "name", "platform": "google_my_business", "value": name,
              "url": maps_url},
    )])


# ---------------------------------------------------------------------------
# 14. foursquare_venue_intel — Foursquare venue
# ---------------------------------------------------------------------------

async def foursquare_venue_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Foursquare: check for a venue/place listing."""
        h = _h(seed)
        name = re.sub(r'\.(com|net|org|io|co|app|dev)$', '', h).replace('_', '-')
        if len(name) < 3:
            return ModuleResult(skipped="foursquare_venue_intel: name too short")
        # Try venue search via Foursquare web
        venue_url = f"https://foursquare.com/v/{name}"
        r = await client.get(venue_url, headers=_UA)
        if r.status_code == 200:
            text = r.text or ""
            if "Page Not Found" not in text and len(text) > 500:
                title = _og(text) or f"Foursquare: {name}"
                title = _strip(title, " - Foursquare", " | Foursquare")
                snippet = f"Foursquare venue: {title}"
                return ModuleResult(findings=[Finding(
                    kind="account", source="foursquare_venue_intel",
                    title=title,
                    url=venue_url,
                    snippet=snippet,
                    evidence="business_directory", tier=3,
                    data={"class": "name", "platform": "foursquare", "value": name,
                          "url": venue_url},
                )])
        return ModuleResult()


    # ---------------------------------------------------------------------------
    # 15. tripadvisor_biz_intel — TripAdvisor business search
    # ---------------------------------------------------------------------------
    except Exception:
        return ModuleResult()

async def tripadvisor_biz_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """TripAdvisor: search for a business/venue listing."""
        h = _h(seed)
        name = re.sub(r'\.(com|net|org|io|co|app|dev)$', '', h).replace('-', ' ').replace('_', ' ')
        if len(name) < 3:
            return ModuleResult(skipped="tripadvisor_biz_intel: name too short")
        search_url = f"https://www.tripadvisor.com/Search?q={name}"
        r = await client.get(search_url, headers=_UA)
        if r.status_code != 200:
            return ModuleResult()
        text = r.text or ""
        # Look for venue URL in results
        m = re.search(r'href=["\']/(Hotel_Review|Restaurant_Review|Attraction_Review)[^"\']+["\']',
                      text, re.I)
        if not m:
            return ModuleResult()
        # Extract result title
        nm = re.search(r'"name"\s*:\s*"([^"]+)"', text)
        biz_name = nm.group(1).strip() if nm else name
        biz_url = f"https://www.tripadvisor.com" + m.group(0).split('"')[1]
        snippet = f"TripAdvisor: {biz_name}"
        return ModuleResult(findings=[Finding(
            kind="account", source="tripadvisor_biz_intel",
            title=biz_name,
            url=biz_url,
            snippet=snippet,
            evidence="business_directory", tier=3,
            data={"class": "name", "platform": "tripadvisor_biz", "value": biz_name,
                  "url": biz_url},
        )])
    except Exception:
        return ModuleResult()

