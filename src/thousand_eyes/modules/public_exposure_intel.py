"""Public exposure and data aggregator intelligence.

Data broker opt-out pages ironically confirm identity and location.
Public people search engines aggregate public records.

SECURITY CONSTRAINTS:
- No breach data, no leaked credentials
- Passive lookups only: check existence, never download PII dumps
- Report "found in aggregator" as evidence of footprint, not the PII itself

Sources:
  1. FastPeopleSearch (keyless! — public aggregator):
     GET https://www.fastpeoplesearch.com/name/{first-last}
     Shows: address history, relatives — public record aggregator

  2. TruePeopleSearch (keyless!):
     GET https://www.truepeoplesearch.com/results?name={name}
     Shows: age, state, relatives

  3. Whitepages (keyless free tier):
     GET https://www.whitepages.com/name/{handle}
     Shows: location, age, relatives

  4. Spokeo (premium preview only — keyless!):
     GET https://www.spokeo.com/{handle}
     Shows: "X results found for {handle}"

  5. PeekYou (keyless!):
     GET https://www.peekyou.com/{handle}
     og:title: "{Full Name} - PeekYou" ← REAL NAME!
     Aggregates social profiles + public records

  6. 123people (keyless!):
     GET https://www.123people.com/s/{handle}

  7. Pipl (premium — requires auth) — SKIP keyless

  8. BeenVerified (premium) — SKIP

  9. Intelius (premium) — SKIP

  10. Radaris (keyless!):
       GET https://radaris.com/p/{first}/{last}
       Public record aggregator — shows location, relatives

  11. That'sThem (keyless!):
       GET https://thatsthem.com/name/{handle}
       Shows: address, phone, email fragments — public records

  12. Addresses.com (keyless!):
       Address → name lookup

  13. Zabasearch (keyless!):
       GET https://zabasearch.com/query?q={handle}
       Public record aggregator

  14. UsPhoneBook (keyless!):
       GET https://www.usphonebook.com/{handle}

  15. NumLookup (phone → name — keyless!):
       GET https://www.numlookup.com/{phone}
       Returns: carrier, name (sometimes), location

  16. TelephoneDirectories (phone lookup):
       Various country-specific directories

STRATEGY: PeekYou (og: title = real name + aggregated social list!), Spokeo (presence check), NumLookup
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


async def public_exposure_intel(client: Client, seed: str) -> ModuleResult:
    """Public exposure intel: PeekYou (real name from aggregation!), Spokeo presence check."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="public_exposure_intel: no handle")

    findings: list[Finding] = []

    # 1. PeekYou (aggregates social profiles — real name in og:title!)
    try:
        py_resp = await client.get(
            "https://www.peekyou.com/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if py_resp.status_code == 200:
            html = py_resp.text
            og_title_m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html, re.IGNORECASE)
            og_desc_m = re.search(r'<meta[^>]+property="og:description"[^>]+content="([^"]+)"', html, re.IGNORECASE)
            og_title = og_title_m.group(1).strip() if og_title_m else ""
            og_desc = og_desc_m.group(1).strip() if og_desc_m else ""
            py_name = re.sub(r'\s*[-–]\s*PeekYou.*$', '', og_title, flags=re.IGNORECASE).strip()

            if py_name and py_name.lower() != handle.lower() and "peekyou" not in py_name.lower():
                findings.append(Finding(
                    kind="identity", source="public_exposure_intel",
                    title="PeekYou: @" + handle + " → " + py_name,
                    url="https://www.peekyou.com/" + handle,
                    snippet="PeekYou: handle=" + handle
                            + " name=" + py_name
                            + (" desc=" + og_desc[:50] if og_desc else ""),
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "peekyou",
                          "value": handle,
                          "real_name": py_name},
                ))
    except Exception:
        pass

    # 2. Spokeo (presence check — premium shows preview count)
    try:
        sp_resp = await client.get(
            "https://www.spokeo.com/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if sp_resp.status_code == 200:
            html2 = sp_resp.text
            og_title_m2 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html2, re.IGNORECASE)
            og_desc_m2 = re.search(r'<meta[^>]+property="og:description"[^>]+content="([^"]+)"', html2, re.IGNORECASE)
            og_title2 = og_title_m2.group(1).strip() if og_title_m2 else ""
            og_desc2 = og_desc_m2.group(1).strip() if og_desc_m2 else ""

            # Check for result count (presence indicator)
            count_m = re.search(r'(\d+)\s*result', html2, re.IGNORECASE)
            count = count_m.group(1) if count_m else ""

            if og_title2 and handle.lower() in og_title2.lower():
                findings.append(Finding(
                    kind="signal", source="public_exposure_intel",
                    title="Spokeo: @" + handle + " — data broker entry found"
                          + (" (" + count + " records)" if count else ""),
                    url="https://www.spokeo.com/" + handle,
                    snippet="Spokeo: handle=" + handle
                            + (" count=" + count if count else "")
                            + (" desc=" + og_desc2[:40] if og_desc2 else ""),
                    evidence="page_check", tier=2,
                    data={"class": "exposure", "platform": "spokeo",
                          "value": handle,
                          "record_count": count},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="public_exposure_intel: no data for @" + handle)
    return ModuleResult(findings=findings)
