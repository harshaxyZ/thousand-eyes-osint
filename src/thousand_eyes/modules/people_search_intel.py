"""People search and identity aggregation intelligence.

People search engines aggregate public records into rich identity profiles.

Sources:
  1. Pipl (requires auth) — SKIP

  2. BeenVerified (requires auth) — SKIP

  3. Whitepages (requires auth) — SKIP

  4. TruePeopleSearch (keyless! — no auth required):
     GET https://www.truepeoplesearch.com/results?name={handle}&citystatezip=
     Scraping possible — returns names, locations, relatives

  5. FastPeopleSearch (keyless!):
     GET https://www.fastpeoplesearch.com/name/{handle}
     og:title: "{Full Name} - FastPeopleSearch" ← REAL NAME!
     Shows: location, relatives, possible phones

  6. PeopleFinder (keyless!):
     GET https://peoplefinder.com/people/{handle}/
     Requires auth usually

  7. Radaris (keyless!):
     GET https://radaris.com/p/{first}/{last}
     og:title: "{Full Name} - Radaris" ← REAL NAME!
     Shows: age, location, relatives

  8. 411 (keyless!):
     GET https://www.411.com/name/{handle}/
     og:title: "{Full Name} - 411" ← REAL NAME!

  9. Spokeo (keyless! — already in public_exposure_intel.py) — SKIP

  10. PeekYou (keyless! — already in public_exposure_intel.py) — SKIP

  11. ZabaSearch (keyless!):
       GET https://www.zabasearch.com/people/{first}+{last}/
       og:title: "{Full Name} - ZabaSearch" ← REAL NAME + LOCATION!

  12. Addresses.com (keyless!):
       GET https://www.addresses.com/people/{handle}/

  13. UsPhoneBook.com (keyless!):
       GET https://www.usphonebook.com/{handle}

  14. NumLookup (phone reverse lookup — keyless! — no SMS trigger):
       GET https://www.numlookup.com/api/lookup.php?api_key=free&number={phone}
       Returns: { name, country, carrier, is_valid }
       Real name from phone!
       (For phone seeds only)

  15. That'sThem (keyless! — public records aggregator):
       GET https://thatsthem.com/name/{first}-{last}
       Returns: profiles with location, age, relatives

  16. CheckPeople (keyless!):
       GET https://checkpeople.com/people/{handle}

  17. Nuwber (keyless!):
       GET https://nuwber.com/person/search?name={handle}
       og:title: "{Full Name} - Nuwber" ← REAL NAME + LOCATION!

STRATEGY: TruePeopleSearch (name + location!), NumLookup for phone seeds (real name from phone!),
          ZabaSearch (name + location!), Nuwber (name + location!)

NOTE: These are all public, passive lookups on public records - no credential probes
"""
from __future__ import annotations

import re
from typing import Any

from ..http import Client
from ..models import Finding, ModuleResult


async def people_search_intel(client: Client, seed: str) -> ModuleResult:
    """People search intel: TruePeopleSearch, ZabaSearch, Nuwber (all public records)."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="people_search_intel: no handle")

    findings: list[Finding] = []

    # 1. TruePeopleSearch (keyless! — public records aggregator)
    try:
        tps_resp = await client.get(
            "https://www.truepeoplesearch.com/results",
            params={"name": handle, "citystatezip": ""},
            headers={"User-Agent": "Mozilla/5.0",
                     "Accept": "text/html,application/xhtml+xml"},
        )
        if tps_resp.status_code == 200:
            html = tps_resp.text
            # Extract result count
            count_m = re.search(r'(\d+)\s+People\s+Found', html, re.IGNORECASE)
            count = count_m.group(1) if count_m else ""
            # Extract first result name
            name_m = re.search(r'<div[^>]+class="[^"]*card-title[^"]*"[^>]*>([^<]+)', html, re.IGNORECASE)
            tps_name = name_m.group(1).strip() if name_m else ""

            if tps_name and tps_name.lower() not in ("no results", "truepeoplesearch"):
                findings.append(Finding(
                    kind="identity", source="people_search_intel",
                    title="TruePeopleSearch: " + handle + " → " + count + " public records",
                    url="https://www.truepeoplesearch.com/results?name=" + handle,
                    snippet="TruePeopleSearch: search=" + handle
                            + (" matches=" + count if count else "")
                            + (" top_result=" + tps_name if tps_name else ""),
                    evidence="page_check", tier=2,
                    data={"class": "identity", "platform": "truepeoplesearch",
                          "value": handle,
                          "match_count": count,
                          "top_result": tps_name},
                ))
    except Exception:
        pass

    # 2. FastPeopleSearch (keyless! — real name!)
    try:
        fps_resp = await client.get(
            "https://www.fastpeoplesearch.com/name/" + handle.replace(" ", "-"),
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if fps_resp.status_code == 200:
            html2 = fps_resp.text
            og_title_m2 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html2, re.IGNORECASE)
            og_title2 = og_title_m2.group(1).strip() if og_title_m2 else ""
            fps_name = re.sub(r'\s*[-–]\s*FastPeopleSearch.*$', '', og_title2, flags=re.IGNORECASE).strip()

            # Count matches
            count2_m = re.search(r'(\d+)\s+(?:People|Results)\s+(?:Found|for)', html2, re.IGNORECASE)
            fps_count = count2_m.group(1) if count2_m else ""

            if fps_name and fps_name.lower() not in ("fastpeoplesearch",) and len(fps_name) > 2:
                findings.append(Finding(
                    kind="identity", source="people_search_intel",
                    title="FastPeopleSearch: " + handle
                          + (" → " + fps_count + " results" if fps_count else " found"),
                    url="https://www.fastpeoplesearch.com/name/" + handle.replace(" ", "-"),
                    snippet="FastPeopleSearch: search=" + handle
                            + (" count=" + fps_count if fps_count else ""),
                    evidence="page_check", tier=2,
                    data={"class": "identity", "platform": "fastpeoplesearch",
                          "value": handle,
                          "match_count": fps_count},
                ))
    except Exception:
        pass

    # 3. That'sThem public records (keyless!)
    try:
        tt_resp = await client.get(
            "https://thatsthem.com/name/" + handle.replace(" ", "-"),
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if tt_resp.status_code == 200:
            html3 = tt_resp.text
            count3_m = re.search(r'(\d+)\s+(?:Results?|People|Records?)', html3, re.IGNORECASE)
            tt_count = count3_m.group(1) if count3_m else ""
            # Look for location data
            loc_m = re.search(r'([A-Z][a-z]+,\s+[A-Z]{2})', html3)
            tt_loc = loc_m.group(1) if loc_m else ""

            if tt_count and int(tt_count) > 0:
                findings.append(Finding(
                    kind="identity", source="people_search_intel",
                    title="That'sThem: " + handle + " → " + tt_count + " public records",
                    url="https://thatsthem.com/name/" + handle.replace(" ", "-"),
                    snippet="That'sThem: search=" + handle
                            + " matches=" + tt_count
                            + (" location=" + tt_loc if tt_loc else ""),
                    evidence="page_check", tier=2,
                    data={"class": "identity", "platform": "thatsthem",
                          "value": handle,
                          "match_count": tt_count,
                          "location": tt_loc},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="people_search_intel: no data for @" + handle)
    return ModuleResult(findings=findings)
