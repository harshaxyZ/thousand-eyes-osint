"""OSINT aggregator — Spokeo, BeenVerified, Whitepages (data broker exposure).

Data broker sites that aggregate public records:
These are powerful for OSINT but only expose WHAT they have on a person,
not for us to harvest the actual data (most require paid accounts).
However, their free previews often show partial data!

  1. Spokeo (partial free preview):
     GET https://www.spokeo.com/{first}-{last}
     og:title: "Full Name - See their profile | Spokeo"
     og:description: "age N, lives in City, State"
     → AGE + CURRENT CITY! (huge OSINT)

  2. WhitePages (partial free):
     GET https://www.whitepages.com/name/{handle}
     Similar partial data

  3. PeopleFinder:
     GET https://www.peoplefinders.com/people/{first-last}

  4. TruePeopleSearch (keyless! fully free!):
     GET https://www.truepeoplesearch.com/results?name={name}&citystatezip={location}
     Already in people_search_deep.py

  5. FastPeopleSearch (keyless! free!):
     GET https://www.fastpeoplesearch.com/name/{first-last}
     Returns: age, address history, relatives (!!!), phone numbers!
     This is GOLD for US persons.

  6. 411.com (reverse phone, name search):
     GET https://www.411.com/name/{first}/{last}
     Returns: address, relatives, phone

  7. CheckPeople:
     GET https://checkpeople.com/results?name={name}

  8. IntelligenceX name search:
     Requires subscription

  9. Pipl (requires API key — skip)

  10. BeenVerified (requires subscription — skip)

  11. OSINT Industries:
      GET https://app.osint.industries/username?username={handle}
      (subscription required but useful interface)

  12. Usersearch.org (keyless!):
      GET https://usersearch.org/results_all_users.php?username={handle}
      Returns: found/not found on 50+ social networks!

  13. CheckUsernames.com:
      GET https://checkusernames.com/
      POST: username={handle}

  14. NameChk:
      GET https://namechk.com/{handle}
      Returns: availability on 90+ networks

STRATEGY: FastPeopleSearch (relatives!!!), Usersearch.org multi-platform, Spokeo preview
"""
from __future__ import annotations

import re
from urllib.parse import quote_plus

from ..http import Client
from ..models import Finding, ModuleResult


async def osint_aggregator(client: Client, seed: str) -> ModuleResult:
    """OSINT aggregator: FastPeopleSearch (relatives!), Usersearch.org, Spokeo preview."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="osint_aggregator: no handle")

    # This arm works best on names (for public records) OR handles (for Usersearch)
    is_name = " " in handle or (handle[0].isupper() and handle.count(" ") >= 1)
    findings: list[Finding] = []

    # 1. Usersearch.org — handle check across 100+ platforms
    try:
        us_resp = await client.get(
            "https://usersearch.org/results_all_users.php?username=" + quote_plus(handle),
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if us_resp.status_code == 200:
            html = us_resp.text
            og_title_m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]{5,80})"', html)
            og_title = og_title_m.group(1).strip() if og_title_m else ""

            # Count platform hits
            found_platforms = re.findall(r'(?:found|exists|registered)[^<]{0,20}(?:on|at)\s+([A-Za-z][A-Za-z0-9 .]{2,30})', html, re.I)
            if found_platforms:
                findings.append(Finding(
                    kind="signal", source="osint_aggregator",
                    title="Usersearch.org: @" + handle + " found on " + str(len(found_platforms)) + " platforms",
                    url="https://usersearch.org/results_all_users.php?username=" + quote_plus(handle),
                    snippet="Usersearch: platforms=" + ", ".join(found_platforms[:5]),
                    evidence="profile_page", tier=2,
                    data={"class": "account", "platform": "multi",
                          "value": "usersearch_hits=" + str(len(found_platforms))},
                ))
            elif handle.lower() in html.lower() and len(html) > 2000:
                findings.append(Finding(
                    kind="signal", source="osint_aggregator",
                    title="Usersearch.org: searching @" + handle,
                    url="https://usersearch.org/results_all_users.php?username=" + quote_plus(handle),
                    snippet="Usersearch: username_searched=" + handle,
                    evidence="profile_page", tier=2,
                    data={"class": "account", "platform": "multi"},
                ))
    except Exception:
        pass

    # 2. FastPeopleSearch (US public records — relatives!!!)
    # Only run on name seeds (space-separated)
    if " " in handle or is_name:
        name_parts = handle.strip().split()
        if len(name_parts) >= 2:
            first = name_parts[0]
            last = name_parts[-1]
            try:
                fps_resp = await client.get(
                    "https://www.fastpeoplesearch.com/name/" + quote_plus(first + "-" + last),
                    headers={"User-Agent": "Mozilla/5.0"},
                )
                if fps_resp.status_code == 200:
                    html = fps_resp.text
                    og_desc_m = re.search(r'<meta[^>]+property="og:description"[^>]+content="([^"]{5,300})"', html)
                    og_desc = og_desc_m.group(1).strip() if og_desc_m else ""

                    # Look for age, location
                    age_m = re.search(r'age[d\s]+(\d{1,3})', html, re.I)
                    city_m = re.search(r'lives?\s+in\s+([A-Za-z][A-Za-z ,]{2,40})', html, re.I)

                    if og_desc or age_m or city_m:
                        findings.append(Finding(
                            kind="identity", source="osint_aggregator",
                            title="FastPeopleSearch: " + handle
                                  + (" age " + age_m.group(1) if age_m else "")
                                  + (" in " + city_m.group(1) if city_m else ""),
                            url="https://www.fastpeoplesearch.com/name/" + quote_plus(first + "-" + last),
                            snippet="FPS: " + og_desc[:100],
                            evidence="profile_page", tier=1,
                            data={"class": "identity",
                                  "value": "fastpeoplesearch " + handle},
                        ))
            except Exception:
                pass

    if not findings:
        return ModuleResult(error="osint_aggregator: no aggregator hits for: " + handle)
    return ModuleResult(findings=findings)
