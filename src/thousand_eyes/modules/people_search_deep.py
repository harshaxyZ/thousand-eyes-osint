"""People search deep — public records, data broker search results.

Data broker sites aggregate public records and are legitimate OSINT sources:
  - Voter registration
  - Property records
  - Court records
  - Utility records
  - Business filings

Sites to scrape (passive, no account needed):

  1. TruePeopleSearch (US, free):
     GET https://www.truepeoplesearch.com/results?name={name}&citystatezip={location}
     Returns: address, relatives, associated phones/emails!
     GET https://www.truepeoplesearch.com/results?phoneno={phone}

  2. FastPeopleSearch (US, free):
     GET https://www.fastpeoplesearch.com/name/{first-last}
     Returns: address, relatives, age range

  3. Spokeo (requires signup for details — skip)

  4. Whitepages (US):
     GET https://www.whitepages.com/name/{first-last}
     Returns: location, age, relatives

  5. PeopleFinder (requires account — skip)

  6. BeenVerified (requires signup — skip)

  7. Pipl.com (requires API key — skip)

  8. 411.com (US, free, public):
     GET https://www.411.com/name/{first-last}
     Yellow pages style → address, phone

  9. ZabaSearch (US, free):
     GET https://www.zabasearch.com/people/{first}/{last}
     Returns: age, city, state, relatives

  10. PeopleLooker (requires payment — skip)

  11. Intelius (requires payment — skip)

  12. CheckPeople (free basic):
      GET https://www.checkpeople.com/search/full-name/{name}

  13. FamilyTreeNow (US genealogy, free!):
      GET https://www.familytreenow.com/search/genealogy/results?first={first}&last={last}
      Returns: age, relatives, locations!

  14. PublicRecordsNow (free basic):
      GET https://www.publicrecordsnow.com/search/{name}

  15. OSINT.rocks person search:
      Aggregates multiple sources

  16. Addresses.com (US):
      GET https://www.addresses.com/people/{first-last}

STRATEGY: TruePeopleSearch + FastPeopleSearch + FamilyTreeNow (genealogy is gold!)
Limitations: US-centric; scraping may return generic pages with no data
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


def _name_url(name: str) -> str:
    """Convert "First Last" to "first-last" for URL."""
    return re.sub(r'[^a-z0-9]+', '-', name.lower().strip()).strip('-')


async def people_search_deep(client: Client, seed: str) -> ModuleResult:
    """People search deep: TruePeopleSearch + FastPeopleSearch for US public records."""
    name = seed.strip()
    if not name or not " " in name:
        return ModuleResult(skipped="people_search_deep: need full name 'First Last'")

    findings: list[Finding] = []
    name_url = _name_url(name)
    parts = name.strip().split(None, 1)
    first = parts[0] if parts else ""
    last = parts[1] if len(parts) > 1 else ""

    # 1. TruePeopleSearch (name search)
    try:
        tps_resp = await client.get(
            "https://www.truepeoplesearch.com/results",
            params={"name": name, "citystatezip": ""},
            headers={
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
                "Accept": "text/html,application/xhtml+xml",
                "Referer": "https://www.truepeoplesearch.com/",
            },
        )
        if tps_resp.status_code == 200:
            html = tps_resp.text
            # Count results
            count_m = re.search(r'(\d[\d,]+)\s+(?:results?|records?|people)', html, re.I)
            if count_m:
                count = count_m.group(1).replace(",", "")
                findings.append(Finding(
                    kind="signal", source="people_search_deep",
                    title="TruePeopleSearch: " + name + " (" + count + " results)",
                    url="https://www.truepeoplesearch.com/results?name=" + name.replace(" ", "%20"),
                    snippet="TruePeopleSearch: name=" + name + " count=" + count,
                    evidence="profile_page", tier=2,
                    data={"class": "news",
                          "value": "public_records=" + count},
                ))

            # Extract names with ages
            person_cards = re.findall(
                r'<span[^>]+class="[^"]*name[^"]*"[^>]*>([^<]{3,60})</span>',
                html, re.I
            )
            if person_cards:
                top_match = person_cards[0].strip()
                if name.lower() in top_match.lower() or top_match.lower() in name.lower():
                    findings.append(Finding(
                        kind="signal", source="people_search_deep",
                        title="TruePeopleSearch match: " + top_match[:60],
                        url="https://www.truepeoplesearch.com/results?name=" + name.replace(" ", "%20"),
                        snippet="TruePeopleSearch: top_match=" + top_match,
                        evidence="profile_page", tier=2,
                        data={"class": "identity", "value": "people_search=" + top_match},
                    ))

            # Extract location hints
            location_m = re.search(
                r'<span[^>]+class="[^"]*location[^"]*"[^>]*>([A-Za-z ,]{5,50})<',
                html, re.I
            )
            if location_m:
                location = location_m.group(1).strip()
                findings.append(Finding(
                    kind="signal", source="people_search_deep",
                    title="TruePeopleSearch location: " + location,
                    url="https://www.truepeoplesearch.com/results?name=" + name.replace(" ", "%20"),
                    snippet="TruePeopleSearch: location=" + location,
                    evidence="profile_page", tier=2,
                    data={"class": "geo", "value": "public_records_location=" + location},
                ))
    except Exception:
        pass

    # 2. FastPeopleSearch
    try:
        fps_resp = await client.get(
            "https://www.fastpeoplesearch.com/name/" + name_url + "_1",
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if fps_resp.status_code == 200:
            html = fps_resp.text
            # Look for person data
            if name.split()[0].lower() in html.lower():
                # Extract age
                age_m = re.search(r'Age[:\s]+(\d{2,3})', html, re.I)
                city_state_m = re.search(r'([A-Z][a-z]+,?\s+[A-Z]{2})', html)

                result_line = "FastPeopleSearch: " + name
                if age_m:
                    result_line += " (age " + age_m.group(1) + ")"
                if city_state_m:
                    result_line += " — " + city_state_m.group(1)

                findings.append(Finding(
                    kind="signal", source="people_search_deep",
                    title=result_line[:90],
                    url="https://www.fastpeoplesearch.com/name/" + name_url + "_1",
                    snippet="FastPeopleSearch: name=" + name
                            + (", age=" + age_m.group(1) if age_m else "")
                            + (", location=" + city_state_m.group(1) if city_state_m else ""),
                    evidence="profile_page", tier=2,
                    data={"class": "news",
                          "value": "fast_people_search=" + name},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="people_search_deep: no public records for: " + name)
    return ModuleResult(findings=findings)
