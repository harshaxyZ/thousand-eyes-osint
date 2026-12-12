"""Government and public records intelligence arms.

15 arms covering government databases, campaign finance, public records,
parliamentary records, and international accountability platforms.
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


async def govinfo_intel(client: Client, seed: str) -> ModuleResult:
    """USA.gov jobs/search JSON API — public government search."""
    h = _h(seed)
    try:
        r = await client.get(
            f"https://api.usa.gov/jobs/search.json?query={h}&size=1",
            headers=_UA,
        )
    except Exception:
        return ModuleResult()
    if r.status_code != 200:
        return ModuleResult()
    try:
        data = r.json()
    except Exception:
        return ModuleResult()
    if not data or not isinstance(data, list) or len(data) == 0:
        return ModuleResult()
    first = data[0]
    title = first.get("position_title") or first.get("organization_name") or h
    org = first.get("organization_name") or ""
    snippet = f"USA.gov: job={title}" + (f" org={org}" if org else "")
    return ModuleResult(findings=[Finding(
        kind="account", source="govinfo_intel",
        title=f"USA.gov: {title}",
        url=f"https://www.usajobs.gov/search/results/?k={h}",
        snippet=snippet,
        evidence="public_record", tier=2,
        data={"class": "account", "platform": "usajobs", "value": h},
    )])


async def opensecrets_intel(client: Client, seed: str) -> ModuleResult:
    """OpenSecrets.org politician/donor search — campaign finance."""
    h = _h(seed)
    url = f"https://www.opensecrets.org/members-of-congress/summary?cid={h}"
    try:
        r = await client.get(url, headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200:
        return ModuleResult()
    og = _strip(_og(r.text), " | OpenSecrets", " - OpenSecrets")
    if not og or "opensecrets" in og.lower():
        return ModuleResult()
    return ModuleResult(findings=[Finding(
        kind="account", source="opensecrets_intel",
        title=f"OpenSecrets: {og}",
        url=url,
        snippet=f"OpenSecrets campaign finance: {og}",
        evidence="profile_page", tier=2,
        data={"class": "account", "platform": "opensecrets", "value": h,
              "display_name": og},
    )])


async def fec_intel(client: Client, seed: str) -> ModuleResult:
    """FEC.gov campaign finance JSON API — federal election commission."""
    h = _h(seed)
    try:
        r = await client.get(
            f"https://api.open.fec.gov/v1/candidates/search/?q={h}&per_page=1&api_key=DEMO_KEY",
            headers=_UA,
        )
    except Exception:
        return ModuleResult()
    if r.status_code != 200:
        return ModuleResult()
    try:
        data = r.json()
    except Exception:
        return ModuleResult()
    results = (data.get("results") or []) if isinstance(data, dict) else []
    if not results:
        return ModuleResult()
    cand = results[0]
    name = cand.get("name") or h
    party = cand.get("party_full") or cand.get("party") or ""
    office = cand.get("office_full") or ""
    snippet = f"FEC: {name}" + (f" party={party}" if party else "") + (f" office={office}" if office else "")
    return ModuleResult(findings=[Finding(
        kind="account", source="fec_intel",
        title=f"FEC: {name}",
        url=f"https://www.fec.gov/data/candidate/{cand.get('candidate_id', h)}/",
        snippet=snippet,
        evidence="public_record", tier=1,
        data={"class": "account", "platform": "fec", "value": name,
              "party": party, "office": office},
    )])


async def congress_intel(client: Client, seed: str) -> ModuleResult:
    """Congress.gov member search — legislative records."""
    h = _h(seed)
    url = (
        f"https://www.congress.gov/search?q=%7B%22source%22%3A%22members%22"
        f"%2C%22search%22%3A%22{h}%22%7D"
    )
    try:
        r = await client.get(url, headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200:
        return ModuleResult()
    og = _strip(_og(r.text), " | Congress.gov", " - Congress.gov", " | Library of Congress")
    if not og or "congress" in og.lower()[:8]:
        return ModuleResult()
    return ModuleResult(findings=[Finding(
        kind="account", source="congress_intel",
        title=f"Congress.gov: {og}",
        url=url,
        snippet=f"Congress.gov member search: {og}",
        evidence="profile_page", tier=2,
        data={"class": "account", "platform": "congress", "value": h,
              "display_name": og},
    )])


async def whitehouse_intel(client: Client, seed: str) -> ModuleResult:
    """WhiteHouse.gov search — official US government mentions."""
    h = _h(seed)
    url = f"https://www.whitehouse.gov/?s={h}"
    try:
        r = await client.get(url, headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200:
        return ModuleResult()
    og = _strip(_og(r.text), " | The White House", " - The White House")
    if not og or "white house" in og.lower():
        return ModuleResult()
    return ModuleResult(findings=[Finding(
        kind="account", source="whitehouse_intel",
        title=f"WhiteHouse.gov: {og}",
        url=url,
        snippet=f"WhiteHouse.gov search result: {og}",
        evidence="profile_page", tier=2,
        data={"class": "account", "platform": "whitehouse", "value": h},
    )])


async def govtrack_intel(client: Client, seed: str) -> ModuleResult:
    """GovTrack.us politician legislative record search."""
    h = _h(seed)
    url = f"https://www.govtrack.us/congress/members/current?name={h}"
    try:
        r = await client.get(url, headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200:
        return ModuleResult()
    og = _strip(_og(r.text), " | GovTrack.us", " - GovTrack.us")
    if not og or "govtrack" in og.lower():
        return ModuleResult()
    return ModuleResult(findings=[Finding(
        kind="account", source="govtrack_intel",
        title=f"GovTrack: {og}",
        url=url,
        snippet=f"GovTrack legislative member: {og}",
        evidence="profile_page", tier=2,
        data={"class": "account", "platform": "govtrack", "value": h,
              "display_name": og},
    )])


async def ballot_pedia_intel(client: Client, seed: str) -> ModuleResult:
    """Ballotpedia politician/election search."""
    h = _h(seed)
    url = f"https://ballotpedia.org/Special:Search?search={h}"
    try:
        r = await client.get(url, headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200:
        return ModuleResult()
    og = _strip(_og(r.text), " - Ballotpedia", " | Ballotpedia")
    if not og or "ballotpedia" in og.lower():
        return ModuleResult()
    return ModuleResult(findings=[Finding(
        kind="account", source="ballot_pedia_intel",
        title=f"Ballotpedia: {og}",
        url=url,
        snippet=f"Ballotpedia politician search: {og}",
        evidence="profile_page", tier=2,
        data={"class": "account", "platform": "ballotpedia", "value": h,
              "display_name": og},
    )])


async def open_data_intel(client: Client, seed: str) -> ModuleResult:
    """Data.gov dataset search JSON — public open data records."""
    h = _h(seed)
    try:
        r = await client.get(
            f"https://catalog.data.gov/api/3/action/package_search?q={h}&rows=1",
            headers=_UA,
        )
    except Exception:
        return ModuleResult()
    if r.status_code != 200:
        return ModuleResult()
    try:
        data = r.json()
    except Exception:
        return ModuleResult()
    result = (data.get("result") or {}) if isinstance(data, dict) else {}
    count = result.get("count") or 0
    if not count:
        return ModuleResult()
    packages = result.get("results") or []
    title = packages[0].get("title") if packages else str(count) + " datasets"
    snippet = f"Data.gov: {count} dataset(s) for '{h}'; top={title}"
    return ModuleResult(findings=[Finding(
        kind="account", source="open_data_intel",
        title=f"Data.gov: {count} dataset(s) for '{h}'",
        url=f"https://catalog.data.gov/dataset?q={h}",
        snippet=snippet,
        evidence="public_record", tier=2,
        data={"class": "account", "platform": "datagov", "value": h,
              "count": count},
    )])


async def uk_parliament_intel(client: Client, seed: str) -> ModuleResult:
    """UK Parliament Members search — House of Commons/Lords."""
    h = _h(seed)
    url = f"https://members.parliament.uk/members/Commons?Name={h}"
    try:
        r = await client.get(url, headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200:
        return ModuleResult()
    og = _strip(_og(r.text), " - UK Parliament", " | UK Parliament")
    if not og or "parliament" in og.lower():
        return ModuleResult()
    return ModuleResult(findings=[Finding(
        kind="account", source="uk_parliament_intel",
        title=f"UK Parliament: {og}",
        url=url,
        snippet=f"UK Parliament member: {og}",
        evidence="profile_page", tier=1,
        data={"class": "account", "platform": "uk_parliament", "value": h,
              "display_name": og},
    )])


async def eu_parliament_intel(client: Client, seed: str) -> ModuleResult:
    """EU Parliament MEP search table."""
    h = _h(seed)
    url = f"https://www.europarl.europa.eu/meps/en/search/table?name={h}"
    try:
        r = await client.get(url, headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200:
        return ModuleResult()
    og = _strip(_og(r.text), " | European Parliament", " - European Parliament")
    if not og or "parliament" in og.lower():
        return ModuleResult()
    return ModuleResult(findings=[Finding(
        kind="account", source="eu_parliament_intel",
        title=f"EU Parliament MEP: {og}",
        url=url,
        snippet=f"EU Parliament MEP search: {og}",
        evidence="profile_page", tier=1,
        data={"class": "account", "platform": "eu_parliament", "value": h,
              "display_name": og},
    )])


async def world_bank_intel(client: Client, seed: str) -> ModuleResult:
    """World Bank projects JSON API — development finance records."""
    h = _h(seed)
    try:
        r = await client.get(
            f"https://search.worldbank.org/api/v2/projects?qterm={h}&format=json&rows=1",
            headers=_UA,
        )
    except Exception:
        return ModuleResult()
    if r.status_code != 200:
        return ModuleResult()
    try:
        data = r.json()
    except Exception:
        return ModuleResult()
    total = 0
    if isinstance(data, dict):
        total = data.get("total") or data.get("totalrecords") or 0
    if not total:
        return ModuleResult()
    snippet = f"World Bank: {total} project(s) matching '{h}'"
    return ModuleResult(findings=[Finding(
        kind="account", source="world_bank_intel",
        title=f"World Bank: {total} project(s) for '{h}'",
        url=f"https://projects.worldbank.org/en/projects-operations/projects-list?search={h}",
        snippet=snippet,
        evidence="public_record", tier=2,
        data={"class": "account", "platform": "worldbank", "value": h,
              "count": total},
    )])


async def transparency_intel(client: Client, seed: str) -> ModuleResult:
    """USASpending.gov autocomplete JSON — federal spending transparency."""
    h = _h(seed)
    try:
        r = await client.get(
            f"https://api.usaspending.gov/api/v2/autocomplete/awarding_agency/?search_text={h}&limit=1",
            headers=_UA,
        )
    except Exception:
        return ModuleResult()
    if r.status_code != 200:
        return ModuleResult()
    try:
        data = r.json()
    except Exception:
        return ModuleResult()
    results = (data.get("results") or []) if isinstance(data, dict) else []
    if not results:
        return ModuleResult()
    agency = results[0]
    name = (
        agency.get("agency_name")
        or (agency.get("subtier_agency") or {}).get("name")
        or h
    )
    snippet = f"USASpending.gov agency: {name}"
    return ModuleResult(findings=[Finding(
        kind="account", source="transparency_intel",
        title=f"USASpending.gov: {name}",
        url=f"https://www.usaspending.gov/search/?query={h}",
        snippet=snippet,
        evidence="public_record", tier=2,
        data={"class": "account", "platform": "usaspending", "value": name},
    )])


async def open_corporates_deep_intel(client: Client, seed: str) -> ModuleResult:
    """OpenCorporates JSON API officer/director search — public corporate records."""
    h = _h(seed)
    try:
        r = await client.get(
            f"https://api.opencorporates.com/v0.4/officers/search?q={h}&per_page=1",
            headers=_UA,
        )
    except Exception:
        return ModuleResult()
    if r.status_code != 200:
        return ModuleResult()
    try:
        data = r.json()
    except Exception:
        return ModuleResult()
    results_obj = (data.get("results") or {}) if isinstance(data, dict) else {}
    officers = results_obj.get("officers") or []
    if not officers:
        return ModuleResult()
    officer = officers[0].get("officer") or officers[0]
    name = officer.get("name") or h
    company = ""
    comp_obj = officer.get("company") or {}
    if isinstance(comp_obj, dict):
        company = comp_obj.get("name") or ""
    snippet = f"OpenCorporates officer: {name}" + (f" at {company}" if company else "")
    return ModuleResult(findings=[Finding(
        kind="account", source="open_corporates_deep_intel",
        title=f"OpenCorporates: {name}",
        url=f"https://opencorporates.com/officers?q={h}",
        snippet=snippet,
        evidence="public_record", tier=1,
        data={"class": "account", "platform": "opencorporates", "value": name,
              "company": company},
    )])


async def sanction_list_intel(client: Client, seed: str) -> ModuleResult:
    """OpenSanctions OFAC SDN sanction list check — US Treasury sanctions."""
    h = _h(seed)
    try:
        r = await client.get(
            f"https://api.opensanctions.org/entities/_all?q={h}&dataset=us_ofac_sdn&limit=1",
            headers=_UA,
        )
    except Exception:
        return ModuleResult()
    if r.status_code != 200:
        return ModuleResult()
    try:
        data = r.json()
    except Exception:
        return ModuleResult()
    results = (data.get("results") or []) if isinstance(data, dict) else []
    total_obj = data.get("total") or {} if isinstance(data, dict) else {}
    total = total_obj.get("value") or len(results) if isinstance(total_obj, dict) else len(results)
    if not results:
        return ModuleResult()
    entity = results[0]
    caption = entity.get("caption") or h
    schema = entity.get("schema") or ""
    snippet = f"OFAC SDN MATCH: {caption}" + (f" [{schema}]" if schema else "")
    return ModuleResult(findings=[Finding(
        kind="breach", source="sanction_list_intel",
        title=f"OFAC Sanctions: {caption}",
        url=f"https://www.opensanctions.org/entities/{entity.get('id', '')}",
        snippet=snippet,
        evidence="public_record", tier=1,
        data={"class": "sanction", "platform": "ofac_sdn", "value": caption,
              "schema": schema, "total_hits": total},
    )])


async def integrity_watch_intel(client: Client, seed: str) -> ModuleResult:
    """EU Integrity Watch MEP transparency — lobbying and financial interests."""
    h = _h(seed)
    # Try JSON API endpoint for MEP data
    try:
        api_r = await client.get(
            f"https://www.integritywatch.eu/api/mep?name={h}",
            headers=_UA,
        )
        if api_r.status_code == 200:
            try:
                data = api_r.json()
                results = (
                    (data.get("results") or data) if isinstance(data, dict)
                    else (data if isinstance(data, list) else [])
                )
                if results and isinstance(results, list) and len(results) > 0:
                    mep = results[0]
                    name = mep.get("name") or mep.get("full_name") or h
                    snippet = f"EU Integrity Watch MEP: {name}"
                    return ModuleResult(findings=[Finding(
                        kind="account", source="integrity_watch_intel",
                        title=f"EU Integrity Watch: {name}",
                        url=f"https://www.integritywatch.eu/#mep/{mep.get('id', h)}",
                        snippet=snippet,
                        evidence="public_record", tier=1,
                        data={"class": "account", "platform": "integrity_watch",
                              "value": name},
                    )])
            except Exception:
                pass
    except Exception:
        pass
    # Fall back to og:title from main page
    try:
        r = await client.get("https://www.integritywatch.eu/", headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200:
        return ModuleResult()
    og = _strip(_og(r.text), " | Integrity Watch EU", " - Integrity Watch EU")
    if not og or "integrity watch" in og.lower():
        return ModuleResult()
    return ModuleResult(findings=[Finding(
        kind="account", source="integrity_watch_intel",
        title=f"EU Integrity Watch: {og}",
        url="https://www.integritywatch.eu/",
        snippet=f"EU Integrity Watch: {og}",
        evidence="profile_page", tier=2,
        data={"class": "account", "platform": "integrity_watch", "value": h},
    )])
