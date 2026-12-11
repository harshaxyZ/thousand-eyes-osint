"""Name intelligence — advanced person search, name-to-handle pivot.

When we have a real name (from previous findings), we can:
  1. Search for all accounts with that name
  2. Find family members / relatives
  3. Cross-reference public records
  4. Find obituaries / news articles

Sources:
  1. Google/Brave name search DORKS:
     site:linkedin.com "{Full Name}"
     site:github.com "{Full Name}"
     "{Full Name}" email
     "{Full Name}" twitter OR instagram OR facebook
     (Already done in osint_dorker.py for handles)

  2. Wikipedia name search:
     GET https://en.wikipedia.org/w/api.php?action=opensearch&search={name}&limit=5
     Returns: article titles (name matches) + URLs

  3. Wikidata entity search (keyless!):
     GET https://www.wikidata.org/w/api.php?action=wbsearchentities&search={name}&language=en&type=item
     Returns: entities with descriptions (can find public figures by name!)

  4. Google Scholar (keyless!):
     GET https://scholar.google.com/scholar?q={name}
     Returns: academic papers, affiliation!
     (Rate limited but accessible)

  5. Semantic Scholar (keyless!):
     GET https://api.semanticscholar.org/graph/v1/author/search?query={name}&fields=name,affiliations,paperCount,hIndex
     Returns: academic profile!
     Already in academic_intel.py

  6. CrossRef (academic, keyless!):
     GET https://api.crossref.org/works?query.author={name}&rows=5
     Returns: papers and author affiliations!

  7. ORCID API (keyless!):
     GET https://pub.orcid.org/v3.0/search?q={name}&rows=5
     Returns: ORCID profiles with affiliation, works
     Already in academic_intel.py

  8. GitHub name search (keyless!):
     GET https://api.github.com/search/users?q={name}+in:name&sort=best-match
     Returns: GitHub users by name!

  9. Twitter name search:
     GET https://nitter.net/search?q={name}&f=users
     Returns: Twitter users matching name

  10. LinkedIn name search (keyless scraping, partial):
      GET https://www.linkedin.com/pub/dir/{firstname}/{lastname}
      Returns: LinkedIn profiles with this name

  11. Namor (name analysis):
      Analyze name for cultural origin → nationality hint

  12. GDPR-compliant EU company directors:
      GET https://opencorporates.com/officers/search?q={name}
      Returns: company officer records (registered directors!)

  13. OpenCorporates (keyless!):
      GET https://api.opencorporates.com/v0.4/officers/search?q={name}&per_page=5
      Returns: company officer records with company name + jurisdiction!
      → Find if person is a registered company director!

STRATEGY: GitHub name search, OpenCorporates officers, Wikipedia match
"""
from __future__ import annotations

import re
from urllib.parse import quote_plus

from ..http import Client
from ..models import Finding, ModuleResult


async def name_intel(client: Client, seed: str) -> ModuleResult:
    """Name intel: GitHub name search, OpenCorporates officers, Wikipedia entity."""
    # This arm takes a real name (space-separated)
    name = seed.strip()
    # Names typically have spaces
    if not name or len(name) < 3:
        return ModuleResult(skipped="name_intel: too short")

    findings: list[Finding] = []

    # 1. GitHub user search by name
    try:
        gh_data = await client.get_json(
            "https://api.github.com/search/users?q=" + quote_plus(name) + "+in:name&per_page=3",
            headers={"Accept": "application/vnd.github.v3+json",
                     "User-Agent": "Mozilla/5.0"},
        )
        if isinstance(gh_data, dict):
            items = gh_data.get("items") or []
            for user in items[:2]:
                login = user.get("login") or ""
                html_url = user.get("html_url") or ""
                # Get full profile to check name match
                profile = await client.get_json(
                    "https://api.github.com/users/" + login,
                    headers={"Accept": "application/vnd.github.v3+json",
                             "User-Agent": "Mozilla/5.0"},
                )
                if isinstance(profile, dict):
                    gh_name = profile.get("name") or ""
                    if gh_name and name.lower() in gh_name.lower():
                        location = profile.get("location") or ""
                        company = profile.get("company") or ""
                        email = profile.get("email") or ""

                        findings.append(Finding(
                            kind="signal", source="name_intel",
                            title="GitHub name match: " + gh_name + " → @" + login,
                            url=html_url,
                            snippet="GitHub name_search: name=" + gh_name
                                    + " login=" + login
                                    + (" loc=" + location if location else ""),
                            evidence="api_check", tier=2,
                            data={"class": "account", "platform": "github",
                                  "value": login},
                        ))

                        if email:
                            findings.append(Finding(
                                kind="identity", source="name_intel",
                                title="GitHub email (name match): " + email,
                                url=html_url,
                                snippet="GitHub name_search: email=" + email,
                                evidence="api_check", tier=1,
                                data={"class": "email", "value": email},
                                emit_lead={"kind": "email", "value": email},
                            ))
    except Exception:
        pass

    # 2. OpenCorporates company officer search (registered directors!)
    try:
        oc_data = await client.get_json(
            "https://api.opencorporates.com/v0.4/officers/search?q="
            + quote_plus(name) + "&per_page=3",
        )
        if isinstance(oc_data, dict):
            results = (oc_data.get("results") or {}).get("officers") or []
            for officer_wrap in results[:3]:
                officer = officer_wrap.get("officer") or {}
                officer_name = officer.get("name") or ""
                position = officer.get("position") or ""
                company = officer.get("company") or {}
                company_name = company.get("name") or ""
                jurisdiction = company.get("jurisdiction_code") or ""

                if name.lower() in officer_name.lower():
                    findings.append(Finding(
                        kind="identity", source="name_intel",
                        title="Company officer: " + officer_name + " — " + position + " at " + company_name,
                        url="https://opencorporates.com/officers/" + str(officer.get("id") or ""),
                        snippet="OpenCorporates: name=" + officer_name
                                + " position=" + position
                                + " company=" + company_name
                                + (" " + jurisdiction if jurisdiction else ""),
                        evidence="api_check", tier=1,
                        data={"class": "affiliation",
                              "value": "director=" + officer_name
                                       + " company=" + company_name
                                       + " position=" + position},
                    ))
    except Exception:
        pass

    # 3. Wikipedia entity search
    try:
        wiki_data = await client.get_json(
            "https://en.wikipedia.org/w/api.php?action=opensearch&search="
            + quote_plus(name) + "&limit=3&format=json",
        )
        if isinstance(wiki_data, list) and len(wiki_data) >= 4:
            titles = wiki_data[1] or []
            descriptions = wiki_data[2] or []
            urls = wiki_data[3] or []

            for title, desc, url in zip(titles[:2], descriptions[:2], urls[:2]):
                # Check if this is about a person (not just any article)
                if title and name.lower() in title.lower():
                    findings.append(Finding(
                        kind="signal", source="name_intel",
                        title="Wikipedia: " + title,
                        url=url,
                        snippet="Wikipedia: " + desc[:80] if desc else "Wikipedia: " + title,
                        evidence="api_check", tier=1,
                        data={"class": "identity", "value": "wikipedia_match=" + title},
                    ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="name_intel: no results for name: " + name)
    return ModuleResult(findings=findings)
