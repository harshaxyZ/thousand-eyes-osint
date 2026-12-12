"""Real phone finder — extract actual phone digits from public people-search pages.

Given an email address, this module probes people-search and reverse-lookup
sites for any associated phone numbers, using regex extraction from HTML.

HIGH PRIORITY arm: extracts real phone digits from public HTML pages.
"""
from __future__ import annotations

import re
from urllib.parse import quote

from ..http import Client
from ..models import Finding, ModuleResult

# US/international phone regex — extracts digit groups from raw HTML
_PHONE_RE = re.compile(
    r'(?<!\d)'
    r'(\+?1?\s*[\(]?\d{3}[\)]?[\s\-\.‐‑‒–—]{0,2}\d{3}[\s\-\.‐‑‒–—]{0,2}\d{4})'
    r'(?!\d)',
    re.UNICODE,
)

# Indian phone regex
_IN_PHONE_RE = re.compile(
    r'(?<!\d)(\+?91[\s\-]?[6-9]\d{9}|[6-9]\d{9})(?!\d)'
)


def _extract_phones(html: str) -> list[str]:
    """Extract and deduplicate phone numbers from HTML."""
    found = []
    seen: set[str] = set()
    for m in _PHONE_RE.finditer(html):
        raw = m.group(1)
        digits_only = re.sub(r"\D", "", raw)
        # skip if too short or looks like a year/zip
        if len(digits_only) < 10:
            continue
        # normalise
        normalised = re.sub(r"[^\d+]", "", raw)
        if normalised not in seen:
            seen.add(normalised)
            found.append(raw.strip())
    for m in _IN_PHONE_RE.finditer(html):
        raw = m.group(1)
        normalised = re.sub(r"[^\d+]", "", raw)
        if normalised not in seen and len(normalised) >= 10:
            seen.add(normalised)
            found.append(raw.strip())
    return found[:5]  # top 5 unique numbers


async def real_phone_finder(client: Client, seed: str) -> ModuleResult:
    """Search people-lookup sites for phone numbers associated with the email."""
    if "@" not in seed:
        return ModuleResult(skipped="real_phone_finder: needs email, got: " + seed[:30])

    email = seed.strip().lower()
    local = email.split("@")[0].split("+")[0]

    if not local:
        return ModuleResult(skipped="real_phone_finder: empty local part")

    findings: list[Finding] = []
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                      "(KHTML, like Gecko) Chrome/122.0 Safari/537.36",
        "Accept": "text/html,application/xhtml+xml",
        "Accept-Language": "en-US,en;q=0.9",
    }

    # 1. FastPeopleSearch by email
    fps_url = "https://www.fastpeoplesearch.com/email/" + quote(email)
    try:
        r = await client.get(fps_url, headers=headers)
        if r.status_code == 200:
            phones = _extract_phones(r.text)
            for ph in phones:
                findings.append(Finding(
                    kind="identity", source="real_phone_finder",
                    title="Phone found (FastPeopleSearch): " + ph,
                    url=fps_url,
                    snippet="FastPeopleSearch email lookup: " + email + " → phone: " + ph,
                    evidence="body_named", tier=1,
                    data={"class": "identity", "field": "phone", "value": ph,
                          "source_site": "fastpeoplesearch.com", "email": email},
                ))
    except Exception:
        pass

    # 2. Whitepages person search by email prefix (name)
    wp_url = "https://www.whitepages.com/search/FindPerson?full_name=" + quote(local)
    try:
        r = await client.get(wp_url, headers=headers)
        if r.status_code == 200:
            phones = _extract_phones(r.text)
            for ph in phones:
                if not any(f.data.get("value") == re.sub(r"\D", "", ph) for f in findings):
                    findings.append(Finding(
                        kind="identity", source="real_phone_finder",
                        title="Phone found (Whitepages): " + ph,
                        url=wp_url,
                        snippet="Whitepages name search: " + local + " → phone: " + ph,
                        evidence="body_named", tier=2,
                        data={"class": "identity", "field": "phone", "value": ph,
                              "source_site": "whitepages.com", "email": email},
                    ))
    except Exception:
        pass

    # 3. Truecaller web search by email prefix
    tc_url = "https://www.truecaller.com/search/in/" + quote(local)
    try:
        r = await client.get(tc_url, headers=headers)
        if r.status_code == 200:
            phones = _extract_phones(r.text)
            for ph in phones:
                findings.append(Finding(
                    kind="identity", source="real_phone_finder",
                    title="Phone found (Truecaller): " + ph,
                    url=tc_url,
                    snippet="Truecaller web: " + local + " → phone: " + ph,
                    evidence="body_named", tier=1,
                    data={"class": "identity", "field": "phone", "value": ph,
                          "source_site": "truecaller.com", "email": email},
                ))
    except Exception:
        pass

    # 4. CallerSmart search
    cs_url = "https://www.callersmart.com/search/" + quote(local)
    try:
        r = await client.get(cs_url, headers=headers)
        if r.status_code == 200:
            phones = _extract_phones(r.text)
            for ph in phones:
                findings.append(Finding(
                    kind="identity", source="real_phone_finder",
                    title="Phone found (CallerSmart): " + ph,
                    url=cs_url,
                    snippet="CallerSmart search: " + local + " → phone: " + ph,
                    evidence="body_named", tier=2,
                    data={"class": "identity", "field": "phone", "value": ph,
                          "source_site": "callersmart.com", "email": email},
                ))
    except Exception:
        pass

    # Deduplicate by normalised digits
    seen_digits: set[str] = set()
    deduped: list[Finding] = []
    for f in findings:
        d = re.sub(r"\D", "", str(f.data.get("value", "")))
        if d not in seen_digits:
            seen_digits.add(d)
            deduped.append(f)

    if not deduped:
        return ModuleResult(error="real_phone_finder: no phone numbers found for " + email[:60])
    return ModuleResult(findings=deduped)
