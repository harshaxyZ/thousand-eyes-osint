"""Legal, law, court, and professional licensing platform intelligence — 15 arms.

Covers lawyer directories, court records, legal research platforms, patent/trademark
databases, and professional licensing registries.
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
        html,
        re.I,
    )
    return (m.group(1) or m.group(2) or "").strip() if m else ""


def _strip(title: str, *suffixes: str) -> str:
    for suf in suffixes:
        title = re.sub(re.escape(suf) + r"$", "", title, flags=re.I).strip()
    return title


# ---------------------------------------------------------------------------
# 1. avvo_intel
# ---------------------------------------------------------------------------
async def avvo_intel(client: Client, seed: str) -> ModuleResult:
    try:
        h = _h(seed)
        url = f"https://www.avvo.com/attorneys/{h}.html"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200:
            return ModuleResult()
        title = _strip(_og(r.text), " - Avvo")
        if not title:
            return ModuleResult()
        snippet = f"Avvo: {title}"
        return ModuleResult(findings=[Finding(
            kind="account", source="avvo_intel",
            title=f"Avvo: {title}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "avvo", "value": h, "url": url,
                  "display_name": title},
        )])


    # ---------------------------------------------------------------------------
    # 2. martindale_intel
    # ---------------------------------------------------------------------------
    except Exception:
        return ModuleResult()

async def martindale_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    url = f"https://www.martindale.com/attorney-search.cfm?search={h}"
    try:
        r = await client.get(url, headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200:
        return ModuleResult()
    title = _og(r.text)
    if not title:
        return ModuleResult()
    snippet = f"Martindale-Hubbell: {title}"
    return ModuleResult(findings=[Finding(
        kind="account", source="martindale_intel",
        title=f"Martindale: {title}",
        url=url, snippet=snippet,
        evidence="profile_page", tier=1,
        data={"class": "account", "platform": "martindale", "value": h, "url": url,
              "display_name": title},
    )])


# ---------------------------------------------------------------------------
# 3. findlaw_intel
# ---------------------------------------------------------------------------

async def findlaw_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    url = f"https://lawyers.findlaw.com/{h}"
    try:
        r = await client.get(url, headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200:
        return ModuleResult()
    title = _og(r.text)
    if not title:
        return ModuleResult()
    snippet = f"FindLaw: {title}"
    return ModuleResult(findings=[Finding(
        kind="account", source="findlaw_intel",
        title=f"FindLaw: {title}",
        url=url, snippet=snippet,
        evidence="profile_page", tier=1,
        data={"class": "account", "platform": "findlaw", "value": h, "url": url,
              "display_name": title},
    )])


# ---------------------------------------------------------------------------
# 4. justia_intel
# ---------------------------------------------------------------------------

async def justia_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    url = f"https://lawyers.justia.com/{h}/"
    try:
        r = await client.get(url, headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200:
        return ModuleResult()
    title = _strip(_og(r.text), " | Justia")
    if not title:
        return ModuleResult()
    snippet = f"Justia: {title}"
    return ModuleResult(findings=[Finding(
        kind="account", source="justia_intel",
        title=f"Justia: {title}",
        url=url, snippet=snippet,
        evidence="profile_page", tier=1,
        data={"class": "account", "platform": "justia", "value": h, "url": url,
              "display_name": title},
    )])


# ---------------------------------------------------------------------------
# 5. law_com_intel
# ---------------------------------------------------------------------------

async def law_com_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    url = f"https://www.law.com/author/profile/{h}/"
    try:
        r = await client.get(url, headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200:
        return ModuleResult()
    title = _strip(_og(r.text), " | Law.com")
    if not title:
        return ModuleResult()
    snippet = f"Law.com: {title}"
    return ModuleResult(findings=[Finding(
        kind="account", source="law_com_intel",
        title=f"Law.com: {title}",
        url=url, snippet=snippet,
        evidence="profile_page", tier=1,
        data={"class": "account", "platform": "law_com", "value": h, "url": url,
              "display_name": title},
    )])


# ---------------------------------------------------------------------------
# 6. above_law_intel
# ---------------------------------------------------------------------------

async def above_law_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    url = f"https://abovethelaw.com/author/{h}/"
    try:
        r = await client.get(url, headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200:
        return ModuleResult()
    title = _strip(_og(r.text), " | Above the Law")
    if not title:
        return ModuleResult()
    snippet = f"Above the Law: {title}"
    return ModuleResult(findings=[Finding(
        kind="account", source="above_law_intel",
        title=f"Above the Law: {title}",
        url=url, snippet=snippet,
        evidence="profile_page", tier=1,
        data={"class": "account", "platform": "above_the_law", "value": h, "url": url,
              "display_name": title},
    )])


# ---------------------------------------------------------------------------
# 7. lexology_intel
# ---------------------------------------------------------------------------

async def lexology_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    url = f"https://www.lexology.com/contributors/{h}"
    try:
        r = await client.get(url, headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200:
        return ModuleResult()
    title = _og(r.text)
    if not title:
        return ModuleResult()
    snippet = f"Lexology: {title}"
    return ModuleResult(findings=[Finding(
        kind="account", source="lexology_intel",
        title=f"Lexology: {title}",
        url=url, snippet=snippet,
        evidence="profile_page", tier=1,
        data={"class": "account", "platform": "lexology", "value": h, "url": url,
              "display_name": title},
    )])


# ---------------------------------------------------------------------------
# 8. courtlistener_intel
# ---------------------------------------------------------------------------

async def courtlistener_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    url = f"https://www.courtlistener.com/?q={h}&type=p"
    try:
        r = await client.get(url, headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200:
        return ModuleResult()
    title = _og(r.text)
    if not title:
        return ModuleResult()
    snippet = f"CourtListener PACER: {title}"
    return ModuleResult(findings=[Finding(
        kind="account", source="courtlistener_intel",
        title=f"CourtListener: {title}",
        url=url, snippet=snippet,
        evidence="profile_page", tier=2,
        data={"class": "account", "platform": "courtlistener", "value": h, "url": url},
    )])


# ---------------------------------------------------------------------------
# 9. recap_intel
# ---------------------------------------------------------------------------

async def recap_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    url = f"https://www.courtlistener.com/docket/?q={h}"
    try:
        r = await client.get(url, headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200:
        return ModuleResult()
    title = _og(r.text)
    if not title:
        return ModuleResult()
    snippet = f"RECAP/CourtListener dockets: {title}"
    return ModuleResult(findings=[Finding(
        kind="account", source="recap_intel",
        title=f"RECAP: {title}",
        url=url, snippet=snippet,
        evidence="profile_page", tier=2,
        data={"class": "account", "platform": "recap_courtlistener", "value": h, "url": url},
    )])


# ---------------------------------------------------------------------------
# 10. casetext_intel
# ---------------------------------------------------------------------------

async def casetext_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    url = f"https://casetext.com/search#query={h}"
    try:
        r = await client.get(url, headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200:
        return ModuleResult()
    title = _og(r.text)
    if not title:
        return ModuleResult()
    snippet = f"Casetext: {title}"
    return ModuleResult(findings=[Finding(
        kind="account", source="casetext_intel",
        title=f"Casetext: {title}",
        url=url, snippet=snippet,
        evidence="profile_page", tier=2,
        data={"class": "account", "platform": "casetext", "value": h, "url": url},
    )])


# ---------------------------------------------------------------------------
# 11. patent_full_intel  — Google Patents JSON
# ---------------------------------------------------------------------------

async def patent_full_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    url = f"https://patents.google.com/xhr/query?url=inventor%3D{h}&exp=&download=false"
    try:
        r = await client.get(url, headers={**_UA, "Accept": "application/json"})
    except Exception:
        return ModuleResult()
    if r.status_code != 200:
        return ModuleResult()
    try:
        d = r.json() or {}
    except Exception:
        return ModuleResult()
    results = d.get("results") or {}
    cluster = results.get("cluster") or []
    if not cluster:
        return ModuleResult()
    count = len(cluster)
    snippet = f"Google Patents inventor: {h} ({count} patent cluster(s) found)"
    base_url = f"https://patents.google.com/?inventor={h}"
    return ModuleResult(findings=[Finding(
        kind="account", source="patent_full_intel",
        title=f"Google Patents: {h}",
        url=base_url, snippet=snippet,
        evidence="api_response", tier=1,
        data={"class": "account", "platform": "google_patents", "value": h,
              "url": base_url, "patent_count": count},
    )])


# ---------------------------------------------------------------------------
# 12. trademark_intel
# ---------------------------------------------------------------------------

async def trademark_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    url = f"https://tsdr.uspto.gov/#caseNumber={h}&caseType=US_APPLICATION&searchType=statusSearch"
    try:
        r = await client.get(url, headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200:
        return ModuleResult()
    title = _og(r.text)
    if not title:
        return ModuleResult()
    snippet = f"USPTO TSDR trademark: {title}"
    return ModuleResult(findings=[Finding(
        kind="account", source="trademark_intel",
        title=f"USPTO TSDR: {title}",
        url=url, snippet=snippet,
        evidence="profile_page", tier=1,
        data={"class": "account", "platform": "uspto_tsdr", "value": h, "url": url},
    )])


# ---------------------------------------------------------------------------
# 13. open_secrets_pac_intel
# ---------------------------------------------------------------------------

async def open_secrets_pac_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    url = f"https://www.opensecrets.org/donor-lookup/results?name={h}"
    try:
        r = await client.get(url, headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200:
        return ModuleResult()
    title = _og(r.text)
    if not title:
        return ModuleResult()
    snippet = f"OpenSecrets donor/PAC: {title}"
    return ModuleResult(findings=[Finding(
        kind="account", source="open_secrets_pac_intel",
        title=f"OpenSecrets: {title}",
        url=url, snippet=snippet,
        evidence="profile_page", tier=1,
        data={"class": "account", "platform": "opensecrets", "value": h, "url": url},
    )])


# ---------------------------------------------------------------------------
# 14. npi_intel  — NPI Registry JSON
# ---------------------------------------------------------------------------

async def npi_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    url = f"https://npiregistry.cms.hhs.gov/api/?number={h}&version=2.1"
    try:
        r = await client.get(url, headers={**_UA, "Accept": "application/json"})
    except Exception:
        return ModuleResult()
    if r.status_code != 200:
        return ModuleResult()
    try:
        d = r.json() or {}
    except Exception:
        return ModuleResult()
    result_count = d.get("result_count") or 0
    if not result_count:
        return ModuleResult()
    results = d.get("results") or []
    names = []
    for entry in results[:3]:
        basic = entry.get("basic") or {}
        first = basic.get("first_name") or ""
        last = basic.get("last_name") or ""
        org = basic.get("organization_name") or ""
        name = f"{first} {last}".strip() if (first or last) else org
        if name:
            names.append(name)
    display = ", ".join(names) if names else h
    snippet = f"NPI Registry: {display} ({result_count} result(s))"
    base_url = f"https://npiregistry.cms.hhs.gov/search?number={h}"
    return ModuleResult(findings=[Finding(
        kind="account", source="npi_intel",
        title=f"NPI Registry: {display}",
        url=base_url, snippet=snippet,
        evidence="api_response", tier=1,
        data={"class": "account", "platform": "npi_registry", "value": h,
              "url": base_url, "result_count": result_count, "names": names},
    )])


# ---------------------------------------------------------------------------
# 15. license_intel
# ---------------------------------------------------------------------------

async def license_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    url = f"https://lic.oha.wa.gov/pls/licc/f?p=100:5:0::NO::P5_NAMELAST:{h}"
    try:
        r = await client.get(url, headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200:
        return ModuleResult()
    title = _og(r.text)
    if not title:
        return ModuleResult()
    snippet = f"License.gov WA: {title}"
    return ModuleResult(findings=[Finding(
        kind="account", source="license_intel",
        title=f"License.gov: {title}",
        url=url, snippet=snippet,
        evidence="profile_page", tier=2,
        data={"class": "account", "platform": "license_gov", "value": h, "url": url},
    )])

