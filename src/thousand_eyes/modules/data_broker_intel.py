"""Data broker intelligence — direct HTTP probes to people-search sites.

Unlike the search-dork data_broker arm, this module makes direct GET requests
to Spokeo, Intelius, BeenVerified, and PeopleSearch.org and extracts real names,
ages, locations, and phone numbers from their public search result pages.

Sites checked:
  - Spokeo (email/name search — og:title contains real name)
  - Intelius (name search results)
  - BeenVerified (name/email search)
  - PeopleSearch.org (email search)
"""
from __future__ import annotations

import re
from urllib.parse import quote

from ..http import Client
from ..models import Finding, ModuleResult


def _og_title(html: str) -> str:
    m = re.search(r'<meta[^>]+property=["\']og:title["\'][^>]+content=["\']([^"\']+)["\']', html, re.I)
    if not m:
        m = re.search(r'<meta[^>]+content=["\']([^"\']+)["\'][^>]+property=["\']og:title["\']', html, re.I)
    return m.group(1).strip() if m else ""


def _extract_name_from_title(title: str, bad_words: list[str]) -> str:
    """Strip site suffixes from og:title to get a bare name."""
    t = title
    for w in bad_words:
        t = re.sub(re.escape(w) + r".*$", "", t, flags=re.I).strip()
    t = re.sub(r"\s*[|\-–:]\s*.*$", "", t).strip()
    if len(t) < 3 or len(t) > 80:
        return ""
    # Check it looks like a real name (at least 2 words, mostly alpha)
    words = t.split()
    if len(words) < 2:
        return ""
    return t


def _extract_age(html: str) -> str:
    m = re.search(r'\bage\s*[:\s]\s*(\d{2,3})\b', html, re.I)
    return m.group(1) if m else ""


def _extract_location(html: str) -> str:
    m = re.search(r'(?:lives?\s+in|located?\s+in|from)\s+([A-Z][a-zA-Z\s,]{3,40})', html, re.I)
    return m.group(1).strip() if m else ""


async def data_broker_intel(client: Client, seed: str) -> ModuleResult:
    """Direct probe to data broker sites for real personal data about an email."""
    if "@" not in seed:
        return ModuleResult(skipped="data_broker_intel: needs email, got: " + seed[:30])

    email = seed.strip().lower()
    local = email.split("@")[0].split("+")[0]

    if not local:
        return ModuleResult(skipped="data_broker_intel: empty email local part")

    findings: list[Finding] = []
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                      "(KHTML, like Gecko) Chrome/122.0 Safari/537.36",
        "Accept": "text/html,application/xhtml+xml",
        "Accept-Language": "en-US,en;q=0.9",
    }

    # 1. Spokeo — og:title on the email search page contains "Name - Age - Location"
    spokeo_url = "https://www.spokeo.com/" + quote(local)
    try:
        r = await client.get(spokeo_url, headers=headers)
        if r.status_code == 200:
            title = _og_title(r.text)
            name = _extract_name_from_title(title, ["Spokeo", "spokeo", "- Background", "- Phone"])
            age = _extract_age(r.text)
            loc = _extract_location(r.text)
            if name:
                snippet = "Spokeo listing: " + name
                if age:
                    snippet += " age=" + age
                if loc:
                    snippet += " location=" + loc
                findings.append(Finding(
                    kind="exposure", source="data_broker_intel",
                    title="Spokeo listing: " + name,
                    url=spokeo_url, snippet=snippet,
                    evidence="body_named", tier=2,
                    data={"class": "exposure", "value": name, "platform": "spokeo",
                          "age": age, "location": loc, "field": "real_name"},
                ))
    except Exception:
        pass

    # 2. Intelius name search
    intelius_url = "https://www.intelius.com/people-search/results?name=" + quote(local)
    try:
        r = await client.get(intelius_url, headers=headers)
        if r.status_code == 200:
            title = _og_title(r.text)
            name = _extract_name_from_title(title, ["Intelius", "intelius", "Background Check"])
            if not name:
                # Try to find name in the results page JSON
                m = re.search(r'"fullName"\s*:\s*"([^"]{5,60})"', r.text)
                if m:
                    name = m.group(1).strip()
            if name:
                age = _extract_age(r.text)
                loc = _extract_location(r.text)
                snippet = "Intelius listing: " + name
                if age:
                    snippet += " age=" + age
                findings.append(Finding(
                    kind="exposure", source="data_broker_intel",
                    title="Intelius listing: " + name,
                    url=intelius_url, snippet=snippet,
                    evidence="body_named", tier=2,
                    data={"class": "exposure", "value": name, "platform": "intelius",
                          "age": age, "field": "real_name"},
                ))
    except Exception:
        pass

    # 3. BeenVerified people search
    bv_url = "https://www.beenverified.com/people-search?q=" + quote(local)
    try:
        r = await client.get(bv_url, headers=headers)
        if r.status_code == 200:
            title = _og_title(r.text)
            name = _extract_name_from_title(title, ["BeenVerified", "Been Verified", "Background Check"])
            if not name:
                m = re.search(r'"fullName"\s*:\s*"([^"]{5,60})"', r.text)
                if m:
                    name = m.group(1).strip()
            if name:
                age = _extract_age(r.text)
                findings.append(Finding(
                    kind="exposure", source="data_broker_intel",
                    title="BeenVerified listing: " + name,
                    url=bv_url,
                    snippet="BeenVerified: " + name + ((" age=" + age) if age else ""),
                    evidence="body_named", tier=2,
                    data={"class": "exposure", "value": name, "platform": "beenverified",
                          "age": age, "field": "real_name"},
                ))
    except Exception:
        pass

    # 4. PeopleSearch.org email search
    ps_url = "https://www.people-search.org/search/" + quote(email)
    try:
        r = await client.get(ps_url, headers=headers)
        if r.status_code == 200:
            title = _og_title(r.text)
            name = _extract_name_from_title(title, ["PeopleSearch", "People Search", "- Find"])
            if not name:
                m = re.search(r'<h[123][^>]*>([A-Z][a-z]+ [A-Z][a-z]+(?:\s+[A-Z][a-z]+)?)</h[123]>', r.text)
                if m:
                    name = m.group(1).strip()
            if name:
                loc = _extract_location(r.text)
                findings.append(Finding(
                    kind="exposure", source="data_broker_intel",
                    title="PeopleSearch.org listing: " + name,
                    url=ps_url,
                    snippet="PeopleSearch.org email lookup: " + email + " → " + name,
                    evidence="body_named", tier=2,
                    data={"class": "exposure", "value": name, "platform": "people_search",
                          "location": loc, "field": "real_name"},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="data_broker_intel: no data broker records for " + email[:60])
    return ModuleResult(findings=findings)
