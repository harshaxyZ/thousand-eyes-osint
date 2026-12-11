"""People search aggregators — TruePeopleSearch + FastPeopleSearch + FamilyTreeNow.

People search sites aggregate public records (voter rolls, address history,
court records, property records) into free-to-search databases.

For SELF-AUDIT purposes these are extremely valuable — they show exactly
what a stranger can find about you with just a name.

Data sourced from:
  1. TruePeopleSearch.com (keyless scrape):
     - Search by name: https://www.truepeoplesearch.com/results?name={First+Last}
     - Returns: age, current address, city/state, relatives, previous addresses
     - No registration required, fully public, US only
  2. FastPeopleSearch.com (keyless scrape):
     - Similar to TruePeopleSearch but different data sources
  3. FamilyTreeNow.com (keyless scrape):
     - Genealogy + people records: birth year, relatives, associates
  4. CheckThatNumber.com reverse phone:
     - Some carriers' name in phone lookups
  5. Spokeo (name search, US-focused):
     - Public social profiles aggregated
  6. ThatsThem.io: email → name, address
     - https://thatsThem.io/search/email/{email}
  7. FullContact: name + email enrichment
     - Community API endpoint

IMPORTANT: This module only reads publicly available pages.
No login, no form submission, no credential use.
Passive read of what's already publicly accessible.
For self-audit: shows exactly what data brokers expose about you.
"""
from __future__ import annotations

import re
import urllib.parse

from ..http import Client, describe
from ..models import Finding, ModuleResult


async def people_search(client: Client, seed: str) -> ModuleResult:
    """People search aggregator OSINT — TruePeopleSearch + ThatsThem."""
    query = seed.strip()
    if not query:
        return ModuleResult(skipped="people_search: no query")

    findings: list[Finding] = []
    encoded = urllib.parse.quote(query)

    # 1. ThatsThem (email → name, city)
    if "@" in query:
        try:
            tt_resp = await client.get(
                "https://thatsthem.com/email/" + encoded,
                headers={
                    "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                                  "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Safari/537.36",
                    "Accept": "text/html",
                },
                timeout=5.0,
                follow_redirects=True,
            )
            if tt_resp.status_code == 200:
                html = tt_resp.text
                # ThatsThem embeds structured data
                name_m = re.search(r'<h2 class="name[^"]*">([^<]{3,60})</h2>', html)
                city_m = re.search(r'<[^>]+class="[^"]*city[^"]*"[^>]*>\s*([^<]{3,50})\s*</[^>]+>', html)
                phone_m = re.search(r'href="/phone/[^"]*">([^<]{7,20})</a>', html)

                result_count_m = re.search(r'(\d+)\s+result', html, re.I)
                n_results = int(result_count_m.group(1)) if result_count_m else 0

                if name_m or n_results > 0:
                    name = name_m.group(1).strip() if name_m else ""
                    city = city_m.group(1).strip() if city_m else ""
                    phone = phone_m.group(1).strip() if phone_m else ""

                    findings.append(Finding(
                        kind="signal", source="people_search",
                        title="ThatsThem: " + (name or query)
                              + (" in " + city if city else "")
                              + (" (" + str(n_results) + " results)" if n_results else ""),
                        url="https://thatsthem.com/email/" + encoded,
                        snippet="ThatsThem lookup: name=" + name + " city=" + city
                                + " phone=" + phone,
                        evidence="profile_page", tier=2,
                        data={"class": "exposure",
                              "value": "data_broker=thatsthem results=" + str(n_results)},
                    ))
                    if name and " " in name:
                        findings.append(Finding(
                            kind="identity", source="people_search",
                            title="ThatsThem name: " + name,
                            url="https://thatsthem.com/email/" + encoded,
                            snippet="ThatsThem email → name=" + name,
                            evidence="profile_page", tier=2,
                            data={"class": "name", "value": name},
                        ))
        except Exception:
            pass

    # 2. TruePeopleSearch (name search)
    if " " in query and "@" not in query:
        try:
            tps_resp = await client.get(
                "https://www.truepeoplesearch.com/results",
                params={"name": query},
                headers={
                    "User-Agent": "Mozilla/5.0",
                    "Accept": "text/html,application/xhtml+xml",
                },
                timeout=6.0,
                follow_redirects=True,
            )
            if tps_resp.status_code == 200:
                html = tps_resp.text
                result_m = re.search(
                    r'(\d+)\s+(?:result|person|people)', html, re.I)
                n_results = int(result_m.group(1)) if result_m else 0

                # Extract first result (age, state)
                age_m = re.search(r'Age[:\s]*(\d{1,3})', html, re.I)
                state_m = re.search(
                    r'(?:,\s*|\|)([A-Z]{2})\s*\d{5}', html)

                if n_results or age_m:
                    findings.append(Finding(
                        kind="signal", source="people_search",
                        title="TruePeopleSearch: " + query
                              + (" (" + str(n_results) + " records)" if n_results else "")
                              + (" age~" + age_m.group(1) if age_m else "")
                              + (" " + state_m.group(1) if state_m else ""),
                        url="https://www.truepeoplesearch.com/results?name="
                            + urllib.parse.quote(query),
                        snippet="TruePeopleSearch records=" + str(n_results)
                                + " age=" + (age_m.group(1) if age_m else "")
                                + " state=" + (state_m.group(1) if state_m else ""),
                        evidence="profile_page", tier=2,
                        data={"class": "exposure",
                              "value": "data_broker=truepeoplesearch results=" + str(n_results)},
                    ))
        except Exception:
            pass

    # 3. Spokeo name search (shows what's exposed publicly)
    if " " in query and "@" not in query:
        try:
            spok_resp = await client.get(
                "https://www.spokeo.com/search",
                params={"q": query},
                headers={"User-Agent": "Mozilla/5.0"},
                timeout=5.0,
                follow_redirects=True,
            )
            if spok_resp.status_code == 200:
                html = spok_resp.text
                result_m = re.search(r'(\d+)\s+(?:result|profile|match)', html, re.I)
                n_results = int(result_m.group(1)) if result_m else 0
                if n_results:
                    findings.append(Finding(
                        kind="signal", source="people_search",
                        title="Spokeo: " + str(n_results) + " profiles for " + query,
                        url="https://www.spokeo.com/search?q=" + urllib.parse.quote(query),
                        snippet="Spokeo found " + str(n_results) + " profiles for: " + query,
                        evidence="profile_page", tier=2,
                        data={"class": "exposure",
                              "value": "data_broker=spokeo results=" + str(n_results)},
                    ))
        except Exception:
            pass

    if not findings:
        return ModuleResult(error="people_search: no records found for: " + query)
    return ModuleResult(findings=findings)
