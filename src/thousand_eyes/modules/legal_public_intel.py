"""Legal and public records intelligence (passive / keyless only).

Political donations, court records, and public records are searchable by email.

Sources:
  1. FEC Campaign Donations (keyless!):
     GET https://efts.fec.gov/legal/search/individuals/?q={email}
     Returns: { results: [{ name, employer, occupation, state, city, ... }] }
     Shows: political donation history by email!

  2. OpenSecrets donor lookup (keyless!):
     GET https://www.opensecrets.org/donor-lookup/results?name={name_part}
     Shows: donor name, employer, amount, recipient

  3. CourtListener / PACER (keyless!):
     GET https://www.courtlistener.com/?q={email}&type=p
     og:title / search results: court cases, parties

  4. LinkedIn public people search by email (keyless!):
     GET https://www.linkedin.com/pub/dir/?email={email}
     og:title: may contain name

STRATEGY: FEC API is the most reliable (keyless JSON!), CourtListener public search,
          LinkedIn email directory
"""
from __future__ import annotations

import re
from urllib.parse import quote

from ..http import Client
from ..models import Finding, ModuleResult


async def legal_public_intel(client: Client, seed: str) -> ModuleResult:
    """Legal/public intel: FEC donations (keyless!), CourtListener, LinkedIn email search."""
    email = seed.strip()
    if "@" not in email:
        return ModuleResult(skipped="legal_public_intel: requires email seed")

    findings: list[Finding] = []
    name_part = email.split("@")[0].replace(".", " ").replace("_", " ").replace("-", " ")

    # 1. FEC campaign finance donor search (keyless JSON API!)
    try:
        from typing import Any
        fec_data: Any = await client.get_json(
            "https://efts.fec.gov/legal/search/individuals/",
            params={"q": email, "per_page": "5"},
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if isinstance(fec_data, dict):
            hits = fec_data.get("results") or []
            for hit in hits[:3]:
                donor_name = hit.get("name") or hit.get("contributor_name") or ""
                employer = hit.get("employer") or hit.get("contributor_employer") or ""
                occupation = hit.get("occupation") or hit.get("contributor_occupation") or ""
                state = hit.get("contributor_state") or hit.get("state") or ""
                city = hit.get("contributor_city") or hit.get("city") or ""

                if donor_name:
                    snippet_parts = ["FEC: email=" + email, "name=" + donor_name]
                    if employer:
                        snippet_parts.append("employer=" + employer)
                    if occupation:
                        snippet_parts.append("occupation=" + occupation)
                    if city and state:
                        snippet_parts.append("location=" + city + ", " + state)
                    findings.append(Finding(
                        kind="identity", source="legal_public_intel",
                        title="FEC Donor: " + donor_name
                              + (" @ " + employer if employer else ""),
                        url="https://www.fec.gov/data/receipts/individual-contributions/?contributor_name=" + quote(donor_name),
                        snippet=" ".join(snippet_parts) + " [federal campaign donation record]",
                        evidence="api_check", tier=1,
                        data={"class": "identity", "platform": "fec",
                              "value": email,
                              "real_name": donor_name,
                              "employer": employer,
                              "occupation": occupation,
                              "state": state},
                    ))
                    break
    except Exception:
        pass

    # 2. CourtListener (PACER) case search
    try:
        cl_resp = await client.get(
            "https://www.courtlistener.com/",
            params={"q": email, "type": "p"},
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if cl_resp.status_code == 200:
            html2 = cl_resp.text
            # Look for person name in results
            # Pattern: class="name" or similar
            result_m = re.search(
                r'class="[^"]*name[^"]*"[^>]*>([^<]{3,80})<',
                html2, re.IGNORECASE
            )
            og_title_m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html2, re.IGNORECASE)
            og_title = og_title_m.group(1).strip() if og_title_m else ""

            # Count results
            count_m = re.search(r'(\d[\d,]*)\s+(?:result|person|record)', html2, re.IGNORECASE)
            count = count_m.group(1) if count_m else ""

            if count and count not in {"0"}:
                cl_name = result_m.group(1).strip() if result_m else ""
                findings.append(Finding(
                    kind="exposure", source="legal_public_intel",
                    title="CourtListener: " + email + (" → " + cl_name if cl_name else "")
                          + " [" + count + " results]",
                    url="https://www.courtlistener.com/?q=" + quote(email) + "&type=p",
                    snippet="CourtListener PACER: email=" + email
                            + (" name=" + cl_name if cl_name else "")
                            + " count=" + count + " [public court records]",
                    evidence="page_check", tier=2,
                    data={"class": "exposure", "platform": "courtlistener",
                          "value": email,
                          "real_name": cl_name,
                          "count": count},
                ))
    except Exception:
        pass

    # 3. FEC donor lookup by name part (broader search)
    if not findings and name_part and len(name_part) > 3:
        try:
            from typing import Any
            fec2_data: Any = await client.get_json(
                "https://efts.fec.gov/legal/search/individuals/",
                params={"q": name_part, "per_page": "3"},
                headers={"User-Agent": "Mozilla/5.0"},
            )
            if isinstance(fec2_data, dict):
                hits2 = fec2_data.get("results") or []
                for hit2 in hits2[:2]:
                    donor_name2 = hit2.get("name") or hit2.get("contributor_name") or ""
                    employer2 = hit2.get("employer") or hit2.get("contributor_employer") or ""
                    state2 = hit2.get("contributor_state") or hit2.get("state") or ""

                    if donor_name2:
                        findings.append(Finding(
                            kind="identity", source="legal_public_intel",
                            title="FEC Donor (name match): " + donor_name2
                                  + (" @ " + employer2 if employer2 else ""),
                            url="https://www.fec.gov/data/receipts/individual-contributions/?contributor_name=" + quote(donor_name2),
                            snippet="FEC: name_query=" + name_part + " match=" + donor_name2
                                    + (" employer=" + employer2 if employer2 else "")
                                    + (" state=" + state2 if state2 else "")
                                    + " [federal campaign donation - possible match]",
                            evidence="api_check", tier=2,
                            data={"class": "identity", "platform": "fec",
                                  "value": email,
                                  "real_name": donor_name2,
                                  "employer": employer2},
                        ))
                        break
        except Exception:
            pass

    # 4. LinkedIn public email directory
    try:
        li_resp = await client.get(
            "https://www.linkedin.com/pub/dir/",
            params={"email": email},
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if li_resp.status_code == 200:
            html4 = li_resp.text
            og_title_m4 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html4, re.IGNORECASE)
            og_title4 = og_title_m4.group(1).strip() if og_title_m4 else ""
            # Look for profile names in search results
            li_name_m = re.search(r'class="actor-name"[^>]*>([^<]{3,80})<', html4)
            li_name = li_name_m.group(1).strip() if li_name_m else ""

            if li_name and li_name.lower() not in {"linkedin", ""}:
                findings.append(Finding(
                    kind="identity", source="legal_public_intel",
                    title="LinkedIn email search: " + email + " → " + li_name,
                    url="https://www.linkedin.com/pub/dir/?email=" + quote(email),
                    snippet="LinkedIn: email=" + email + " name=" + li_name + " [professional profile]",
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "linkedin",
                          "value": email, "real_name": li_name},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="legal_public_intel: no public records for " + email)
    return ModuleResult(findings=findings)
