"""People search engines — scrape public people-finder sites for name, phone, address."""
from __future__ import annotations

import re
import urllib.parse

from ..http import Client
from ..models import Finding, ModuleResult

_PHONE_RE = re.compile(
    r'(\+?1?[-.\s]?)?'
    r'(?:\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4})'
)
_EMAIL_RE = re.compile(r'[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}')


def _extract_phones(html: str) -> list[str]:
    hits = _PHONE_RE.findall(html)
    out = []
    for h in hits:
        if isinstance(h, tuple):
            full = ''.join(h)
        else:
            full = h
        digits = re.sub(r'\D', '', full)
        if len(digits) >= 10:
            out.append(full.strip())
    return list(dict.fromkeys(out))[:5]


async def people_search_intel(client: Client, seed: str) -> ModuleResult:
    """Scrape public people-search sites for phone, name, and address linked to email."""
    email = seed.strip()
    if '@' not in email:
        return ModuleResult(skipped="people_search_intel: not an email")

    findings: list[Finding] = []

    # 1. FastPeopleSearch by email
    try:
        resp = await client.get(
            f"https://www.fastpeoplesearch.com/email/{urllib.parse.quote(email)}",
            headers={
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                              "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
                "Accept": "text/html",
            },
        )
        if resp.status_code == 200:
            html = resp.text
            phones = _extract_phones(html)
            # Extract name from og:title: "John Doe - FastPeopleSearch"
            og = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html, re.I)
            name = ""
            if og:
                name = re.sub(r'\s*[-–]\s*FastPeopleSearch.*$', '', og.group(1), flags=re.I).strip()
            # Extract address patterns
            addr_m = re.search(r'(\d+\s+[A-Z][a-z]+\s+(?:St|Ave|Rd|Blvd|Dr|Ln|Way|Ct)[,\s]+[A-Z][a-z]+)', html)
            addr = addr_m.group(1) if addr_m else ""

            if name and 'people' not in name.lower() and len(name) > 2:
                findings.append(Finding(
                    kind="identity",
                    source="people_search_intel",
                    title=f"FastPeopleSearch: {email} → {name}",
                    url=f"https://www.fastpeoplesearch.com/email/{urllib.parse.quote(email)}",
                    snippet=f"FastPeopleSearch: email={email} name={name} phones={phones} addr={addr}",
                    evidence="page_check",
                    tier=1,
                    data={"class": "identity", "platform": "fastpeoplesearch",
                          "value": email, "real_name": name, "phones": phones, "address": addr},
                ))
            for ph in phones:
                findings.append(Finding(
                    kind="phone",
                    source="people_search_intel",
                    title=f"FastPeopleSearch phone for {email}: {ph}",
                    url=f"https://www.fastpeoplesearch.com/email/{urllib.parse.quote(email)}",
                    snippet=f"FastPeopleSearch: email={email} phone={ph} name={name}",
                    evidence="body_named",
                    tier=1,
                    data={"class": "phone", "value": ph, "source_email": email},
                ))
    except Exception:
        pass

    # 2. Spokeo (may show name from og:title without login)
    try:
        resp2 = await client.get(
            f"https://www.spokeo.com/search?q={urllib.parse.quote(email)}",
            headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"},
        )
        if resp2.status_code == 200:
            html2 = resp2.text
            og2 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html2, re.I)
            if og2:
                sp_name = re.sub(r'\s*[-–|]\s*Spokeo.*$', '', og2.group(1), flags=re.I).strip()
                if sp_name and 'spokeo' not in sp_name.lower() and 'search' not in sp_name.lower() and len(sp_name) > 2:
                    findings.append(Finding(
                        kind="identity",
                        source="people_search_intel",
                        title=f"Spokeo: {email} → {sp_name}",
                        url=f"https://www.spokeo.com/search?q={urllib.parse.quote(email)}",
                        snippet=f"Spokeo: email={email} name={sp_name}",
                        evidence="page_check",
                        tier=2,
                        data={"class": "identity", "platform": "spokeo",
                              "value": email, "real_name": sp_name},
                    ))
    except Exception:
        pass

    # 3. TruePeopleSearch by email
    try:
        resp3 = await client.get(
            f"https://www.truepeoplesearch.com/results?email={urllib.parse.quote(email)}",
            headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"},
        )
        if resp3.status_code == 200:
            html3 = resp3.text
            phones3 = _extract_phones(html3)
            og3 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html3, re.I)
            tps_name = ""
            if og3:
                tps_name = re.sub(r'\s*[-–]\s*TruePeopleSearch.*$', '', og3.group(1), flags=re.I).strip()
            if tps_name and 'people' not in tps_name.lower() and len(tps_name) > 2:
                findings.append(Finding(
                    kind="identity",
                    source="people_search_intel",
                    title=f"TruePeopleSearch: {email} → {tps_name}",
                    url=f"https://www.truepeoplesearch.com/results?email={urllib.parse.quote(email)}",
                    snippet=f"TruePeopleSearch: email={email} name={tps_name} phones={phones3}",
                    evidence="page_check",
                    tier=1,
                    data={"class": "identity", "platform": "truepeoplesearch",
                          "value": email, "real_name": tps_name, "phones": phones3},
                ))
            for ph3 in phones3:
                findings.append(Finding(
                    kind="phone",
                    source="people_search_intel",
                    title=f"TruePeopleSearch phone: {ph3}",
                    url=f"https://www.truepeoplesearch.com/results?email={urllib.parse.quote(email)}",
                    snippet=f"TruePeopleSearch: email={email} phone={ph3}",
                    evidence="body_named",
                    tier=1,
                    data={"class": "phone", "value": ph3, "source_email": email},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error=f"people_search_intel: no data for {email}")
    return ModuleResult(findings=findings)
