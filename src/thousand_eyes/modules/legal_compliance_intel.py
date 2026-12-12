"""Legal, compliance, and regulatory platform arms.

Checks public court records, regulatory filings, and legal databases.
Strictly passive — public data only, no login probes.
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


async def sec_edgar_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """SEC EDGAR full-text search for name/email in public filings."""
        h = _h(seed)
        r = await client.get(
            f"https://efts.sec.gov/LATEST/search-index?q=%22{h}%22&dateRange=custom&startdt=2000-01-01&enddt=2026-12-31&hits.hits.total.value=true&hits.hits._source.period_of_report=true",
            headers={"Accept": "application/json"}
        )
        if r.status_code != 200:
            return ModuleResult()
        d = r.json() or {}
        hits_obj = d.get("hits") or {}
        total = hits_obj.get("total") or {}
        count = total.get("value") or 0 if isinstance(total, dict) else 0
        if not count:
            return ModuleResult()
        url = f"https://efts.sec.gov/LATEST/search-index?q=%22{h}%22"
        snippet = f"SEC EDGAR: '{h}' mentioned in {count} public filings"
        return ModuleResult(findings=[Finding(
            kind="account", source="sec_edgar_intel",
            title=f"SEC EDGAR filings: {h}",
            url=f"https://www.sec.gov/cgi-bin/srqsb?text=form-type%3D10-K+%22{h}%22&first=1&last=40",
            snippet=snippet,
            evidence="profile_page", tier=2,
            data={"class": "regulatory", "platform": "sec_edgar",
                  "value": h, "count": count},
        )])
    except Exception:
        return ModuleResult()

async def opencorporates_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """OpenCorporates company and officer search (global registry)."""
        h = _h(seed)
        r = await client.get(
            f"https://api.opencorporates.com/v0.4/officers/search?q={h}&per_page=5",
            headers={"Accept": "application/json"}
        )
        if r.status_code != 200:
            return ModuleResult()
        d = r.json() or {}
        results_obj = d.get("results") or {}
        officers = results_obj.get("officers") or []
        if not officers:
            return ModuleResult()
        first = officers[0].get("officer") or {}
        name = first.get("name") or h
        position = first.get("position") or ""
        company_name = ""
        company_obj = first.get("company") or {}
        company_name = company_obj.get("name") or ""
        total_count = results_obj.get("total_count") or 0
        url = f"https://opencorporates.com/officers?q={h}"
        snippet = f"OpenCorporates: {name}"
        if position:
            snippet += f" — {position}"
        if company_name:
            snippet += f" at {company_name}"
        if total_count > 1:
            snippet += f" (+ {total_count - 1} more records)"
        return ModuleResult(findings=[Finding(
            kind="account", source="opencorporates_intel",
            title=f"OpenCorporates: {name}",
            url=url,
            snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "regulatory", "platform": "opencorporates",
                  "value": h, "url": url,
                  "real_name": name, "position": position, "company": company_name},
        )])
    except Exception:
        return ModuleResult()

async def fcc_license_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """FCC license search — ham radio, broadcast, wireless licenses."""
        h = _h(seed)
        r = await client.get(
            f"https://data.fcc.gov/api/license-view/basicSearch/getLicenses?name={h}&format=json&pageSize=5&pageNum=1",
            headers={"Accept": "application/json"}
        )
        if r.status_code != 200:
            return ModuleResult()
        d = r.json() or {}
        licenses = d.get("Licenses") or {}
        items = licenses.get("License") or []
        if not items:
            return ModuleResult()
        count = int(licenses.get("totalRows") or len(items))
        first = items[0] if items else {}
        callsign = first.get("callsign") or ""
        service = first.get("serviceName") or ""
        name = first.get("licenseeName") or h
        url = f"https://wireless2.fcc.gov/UlsApp/UlsSearch/searchLicense.jsp?searchValue={h}"
        snippet = f"FCC license: {name}"
        if callsign:
            snippet += f" callsign {callsign}"
        if service:
            snippet += f" ({service})"
        if count > 1:
            snippet += f" — {count} total licenses"
        return ModuleResult(findings=[Finding(
            kind="account", source="fcc_license_intel",
            title=f"FCC license: {name}",
            url=url,
            snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "regulatory", "platform": "fcc",
                  "value": h, "url": url, "callsign": callsign, "service": service},
        )])
    except Exception:
        return ModuleResult()

async def patents_google_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Google Patents inventor/assignee search."""
        h = _h(seed)
        url = f"https://patents.google.com/?inventor={h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        # Look for patent count in page
        count_m = re.search(r'About\s+([\d,]+)\s+results?', r.text, re.I)
        if not count_m:
            # Try structured JSON
            json_m = re.search(r'"num_results"\s*:\s*(\d+)', r.text)
            if json_m:
                count_m = json_m
                count = count_m.group(1)
            else:
                return ModuleResult()
        else:
            count = count_m.group(1).replace(",", "")
        snippet = f"Google Patents: {count} patents with inventor '{h}'"
        return ModuleResult(findings=[Finding(
            kind="account", source="patents_google_intel",
            title=f"Google Patents: {h}",
            url=url,
            snippet=snippet,
            evidence="profile_page", tier=2,
            data={"class": "intellectual_property", "platform": "google_patents",
                  "value": h, "url": url, "count": int(count)},
        )])
    except Exception:
        return ModuleResult()

async def justia_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Justia legal search — court cases and attorney profiles."""
        h = _h(seed)
        url = f"https://www.justia.com/search?q={h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _og(r.text)
        count_m = re.search(r'(\d[\d,]+)\s+(?:results?|cases?)', r.text, re.I)
        if not og and not count_m:
            return ModuleResult()
        snippet = f"Justia: '{h}' legal search"
        if count_m:
            snippet += f" — {count_m.group(1)} results"
        return ModuleResult(findings=[Finding(
            kind="account", source="justia_intel",
            title=f"Justia: {h}",
            url=url,
            snippet=snippet,
            evidence="profile_page", tier=2,
            data={"class": "legal", "platform": "justia",
                  "value": h, "url": url},
        )])
    except Exception:
        return ModuleResult()

async def courtlistener_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """CourtListener PACER/federal court opinion search (free API)."""
        h = _h(seed)
        r = await client.get(
            f"https://www.courtlistener.com/api/rest/v3/search/?q={h}&type=o&format=json&page_size=5",
            headers={"Accept": "application/json"}
        )
        if r.status_code != 200:
            return ModuleResult()
        d = r.json() or {}
        count = d.get("count") or 0
        if not count:
            return ModuleResult()
        results = d.get("results") or []
        case_name = ""
        if results:
            case_name = results[0].get("caseName") or ""
        url = f"https://www.courtlistener.com/?q={h}&type=o"
        snippet = f"CourtListener: {count} federal court opinions mentioning '{h}'"
        if case_name:
            snippet += f" (e.g. {case_name})"
        return ModuleResult(findings=[Finding(
            kind="account", source="courtlistener_intel",
            title=f"CourtListener: {h}",
            url=url,
            snippet=snippet,
            evidence="profile_page", tier=2,
            data={"class": "legal", "platform": "courtlistener",
                  "value": h, "url": url, "count": count},
        )])
    except Exception:
        return ModuleResult()

async def patents_epo_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """European Patent Office (EPO) inventor search via OpenData API."""
        h = _h(seed)
        r = await client.get(
            f"https://ops.epo.org/3.2/rest-services/published-data/search?q=in%3D%22{h}%22&Range=1-5",
            headers={"Accept": "application/json",
                     "Authorization": "Bearer "}
        )
        if r.status_code != 200:
            return ModuleResult()
        d = r.json() or {}
        biblio = d.get("ops:world-patent-data") or {}
        results = biblio.get("ops:biblio-search") or {}
        total_m = results.get("@total-result-count") or "0"
        count = int(total_m) if str(total_m).isdigit() else 0
        if not count:
            return ModuleResult()
        url = f"https://worldwide.espacenet.com/patent/search?q=in%3D%22{h}%22"
        snippet = f"EPO Espacenet: {count} patent applications with inventor '{h}'"
        return ModuleResult(findings=[Finding(
            kind="account", source="patents_epo_intel",
            title=f"EPO patent: {h}",
            url=url,
            snippet=snippet,
            evidence="profile_page", tier=2,
            data={"class": "intellectual_property", "platform": "epo",
                  "value": h, "url": url, "count": count},
        )])
    except Exception:
        return ModuleResult()

async def trademark_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """USPTO TESS trademark search (public API)."""
        h = _h(seed)
        r = await client.get(
            f"https://tsdrapi.uspto.gov/ts/cd/casestatus/sn/{h}/info.json",
            headers={"Accept": "application/json"}
        )
        if r.status_code == 200:
            d = r.json() or {}
            mark = d.get("markLiteralElements") or h
            owner = d.get("ownerName") or ""
            status = d.get("statusDescription") or ""
            url = f"https://tmsearch.uspto.gov/bin/showfield?f=doc&state=4810:{h}"
            snippet = f"USPTO trademark '{mark}'"
            if owner:
                snippet += f" — owner: {owner}"
            if status:
                snippet += f" ({status})"
            return ModuleResult(findings=[Finding(
                kind="account", source="trademark_intel",
                title=f"USPTO trademark: {mark}",
                url=url,
                snippet=snippet,
                evidence="profile_page", tier=1,
                data={"class": "intellectual_property", "platform": "uspto_tm",
                      "value": h, "url": url, "owner": owner},
            )])
        # Fallback: TESS full-text search
        url = f"https://tmsearch.uspto.gov/bin/gate.exe?f=searchstr&p_s_ALL={h}"
        r2 = await client.get(url, headers=_UA)
        if r2.status_code != 200 or len(r2.text) < 500:
            return ModuleResult()
        count_m = re.search(r'(\d+)\s+marks?\s+found', r2.text, re.I)
        if not count_m:
            return ModuleResult()
        snippet = f"USPTO trademark search: {count_m.group(1)} trademarks matching '{h}'"
        return ModuleResult(findings=[Finding(
            kind="account", source="trademark_intel",
            title=f"USPTO trademark search: {h}",
            url=url,
            snippet=snippet,
            evidence="profile_page", tier=2,
            data={"class": "intellectual_property", "platform": "uspto_tm",
                  "value": h, "url": url},
        )])
    except Exception:
        return ModuleResult()

