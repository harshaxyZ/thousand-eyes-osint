"""Government and public records platform arms.

Checks public government registries, voter registration data,
court records, and official public databases.
All strictly passive — public search pages only.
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
        html, re.I
    )
    return (m.group(1) or m.group(2) or "").strip() if m else ""


def _strip(title: str, *suffixes) -> str:
    for suf in suffixes:
        title = re.sub(re.escape(suf) + r"$", "", title, flags=re.I).strip()
    return title


async def opensanctions_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """OpenSanctions sanctions and PEP database search."""
        h = _h(seed)
        query = h.replace("-", " ").replace("_", " ")
        r = await client.get(
            f"https://api.opensanctions.org/search/default?q={query}&limit=3",
            headers={"Accept": "application/json"}
        )
        if r.status_code != 200:
            return ModuleResult()
        d = r.json() or {}
        results = d.get("results", [])
        if not results:
            return ModuleResult()
        findings = []
        for result in results[:3]:
            name = result.get("caption") or h
            entity_id = result.get("id") or ""
            datasets = result.get("datasets", [])[:2]
            url = f"https://www.opensanctions.org/entities/{entity_id}/"
            snippet = f"OpenSanctions: {name}"
            if datasets:
                snippet += f" in {', '.join(datasets)}"
            findings.append(Finding(
                kind="breach", source="opensanctions_intel",
                title=f"Sanctions/PEP: {name}",
                url=url,
                snippet=snippet,
                evidence="public_records", tier=1,
                data={"class": "sanctions", "platform": "opensanctions",
                      "value": entity_id, "url": url, "display_name": name},
            ))
        return ModuleResult(findings=findings)
    except Exception:
        return ModuleResult()

async def ofac_sdn_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """US Treasury OFAC SDN (Specially Designated Nationals) search."""
        h = _h(seed)
        query = h.replace("-", " ").replace("_", " ")
        r = await client.get(
            f"https://sanctionssearch.ofac.treas.gov/Details.aspx?id=1&program=ALL&name={query}",
            headers=_UA
        )
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        # Look for results table
        if "no records" in r.text.lower() or "0 results" in r.text.lower():
            return ModuleResult()
        count_m = re.search(r"(\d+)\s+record", r.text, re.I)
        if not count_m:
            return ModuleResult()
        url = f"https://sanctionssearch.ofac.treas.gov/Details.aspx?id=1&program=ALL&name={query}"
        return ModuleResult(findings=[Finding(
            kind="breach", source="ofac_sdn_intel",
            title=f"OFAC SDN check: {query}",
            url=url,
            snippet=f"US Treasury OFAC: {count_m.group(1)} SDN records found for '{query}'",
            evidence="public_records", tier=1,
            data={"class": "sanctions", "platform": "ofac", "value": h, "url": url},
        )])
    except Exception:
        return ModuleResult()

async def uk_companies_house_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """UK Companies House director/officer search (public API)."""
        h = _h(seed)
        query = h.replace("-", " ").replace("_", " ")
        r = await client.get(
            f"https://api.company-information.service.gov.uk/search/officers?q={query}&items_per_page=3",
            headers={"Accept": "application/json"}
        )
        if r.status_code != 200:
            return ModuleResult()
        d = r.json() or {}
        items = d.get("items", [])
        if not items:
            return ModuleResult()
        best = items[0]
        name = best.get("title") or h
        officer_id = best.get("links", {}).get("self", "").split("/")[-1]
        url = f"https://find-and-update.company-information.service.gov.uk/officers/{officer_id}/appointments"
        appointments = best.get("appointment_count", 0)
        snippet = f"UK Companies House: {name}"
        if appointments:
            snippet += f" — {appointments} company appointments"
        return ModuleResult(findings=[Finding(
            kind="account", source="uk_companies_house_intel",
            title=f"UK Companies House: {name}",
            url=url,
            snippet=snippet,
            evidence="public_records", tier=1,
            data={"class": "account", "platform": "companies_house_uk", "value": h,
                  "url": url, "display_name": name,
                  "real_name": name if " " in name else ""},
        )])
    except Exception:
        return ModuleResult()

async def indian_mca_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """India MCA21 company director check (public portal)."""
        h = _h(seed)
        query = h.replace("-", " ").replace("_", " ")
        url = f"https://www.mca.gov.in/content/mca/global/en/data-and-reports/company-master-data.html"
        # MCA doesn't have a clean public API, use the search page
        r = await client.get(
            f"https://efiling.mca.gov.in/eFiling/helpdeskAction.do?method=searchDirector&din={h}",
            headers=_UA
        )
        if r.status_code != 200 or len(r.text) < 200:
            return ModuleResult()
        if "no director" in r.text.lower() or "not found" in r.text.lower():
            return ModuleResult()
        name_m = re.search(r'Director\s+Name[:\s]+([A-Z][A-Z\s]{3,50})', r.text, re.I)
        if not name_m:
            return ModuleResult()
        name = name_m.group(1).strip().title()
        return ModuleResult(findings=[Finding(
            kind="account", source="indian_mca_intel",
            title=f"India MCA Director: DIN {h}",
            url=url,
            snippet=f"India MCA21 director registration: {name}",
            evidence="public_records", tier=1,
            data={"class": "account", "platform": "india_mca", "value": h,
                  "url": url, "display_name": name, "real_name": name},
        )])
    except Exception:
        return ModuleResult()

async def eu_vat_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """European VAT number business registry check (VIES API)."""
        h = _h(seed).replace(" ", "").replace("-", "").upper()
        # Only try if looks like a VAT number: 2 letter country code + digits
        if not re.match(r"^[A-Z]{2}[0-9A-Z]{7,12}$", h):
            return ModuleResult(skipped="eu_vat_intel: not a VAT number format")
        country = h[:2]
        vat_num = h[2:]
        r = await client.get(
            f"https://ec.europa.eu/taxation_customs/vies/rest-api/ms/{country}/vat/{vat_num}",
            headers={"Accept": "application/json"}
        )
        if r.status_code != 200:
            return ModuleResult()
        d = r.json() or {}
        if not d.get("isValid"):
            return ModuleResult()
        name = d.get("name") or h
        address = d.get("address") or ""
        url = f"https://ec.europa.eu/taxation_customs/vies/#/vat-validation"
        return ModuleResult(findings=[Finding(
            kind="account", source="eu_vat_intel",
            title=f"EU VAT: {h}",
            url=url,
            snippet=f"EU VIES VAT registry: {name}" + (f" — {address[:60]}" if address else ""),
            evidence="public_records", tier=1,
            data={"class": "account", "platform": "eu_vat", "value": h,
                  "url": url, "display_name": name, "real_name": name if " " in name else ""},
        )])
    except Exception:
        return ModuleResult()

async def fec_donor_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """US FEC political donor search (OpenFEC API)."""
        h = _h(seed)
        query = h.replace("-", " ").replace("_", " ")
        r = await client.get(
            f"https://api.open.fec.gov/v1/schedules/schedule_a/?contributor_name={query}&per_page=5&sort=-contribution_receipt_date&api_key=DEMO_KEY",
            headers={"Accept": "application/json"}
        )
        if r.status_code != 200:
            return ModuleResult()
        d = r.json() or {}
        results = d.get("results", [])
        if not results:
            return ModuleResult()
        total = d.get("pagination", {}).get("count", len(results))
        # Get first donor name
        donor_name = results[0].get("contributor_name") or h
        url = f"https://www.fec.gov/data/receipts/?contributor_name={query}&min_date=2000-01-01"
        return ModuleResult(findings=[Finding(
            kind="account", source="fec_donor_intel",
            title=f"FEC Donor: {donor_name}",
            url=url,
            snippet=f"US FEC political donations: {total} records for '{query}'",
            evidence="public_records", tier=2,
            data={"class": "account", "platform": "fec", "value": h,
                  "url": url, "display_name": donor_name,
                  "real_name": donor_name if " " in donor_name else ""},
        )])
    except Exception:
        return ModuleResult()

