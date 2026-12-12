"""Pipl and people-search intelligence — email → real name, age, location.

Sources:
  - pipl.com web og:meta scrape
  - spokeo.com email search og:meta
  - whitepages.com email search
"""
from __future__ import annotations

import re
from urllib.parse import quote

from ..http import Client
from ..models import Finding, ModuleResult


async def pipl_intel(client: Client, seed: str) -> ModuleResult:
    """Pipl + Spokeo: resolve email → real name, age, location."""
    email = seed.strip().lower()
    if "@" not in email:
        return ModuleResult(skipped="pipl_intel: not an email")

    findings: list[Finding] = []
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                      "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Accept": "text/html,application/xhtml+xml,*/*;q=0.8",
        "Accept-Language": "en-US,en;q=0.5",
    }

    # 1. Pipl web — og:meta for name + location
    try:
        pipl_resp = await client.get(
            f"https://pipl.com/search/?q={quote(email)}",
            headers=headers,
        )
        if pipl_resp.status_code == 200:
            html = pipl_resp.text or ""

            og_title = re.search(r'<meta[^>]+property=["\']og:title["\'][^>]+content=["\']([^"\']+)["\']', html)
            if not og_title:
                og_title = re.search(r'<meta[^>]+content=["\']([^"\']+)["\'][^>]+property=["\']og:title["\']', html)

            og_desc = re.search(r'<meta[^>]+property=["\']og:description["\'][^>]+content=["\']([^"\']+)["\']', html)
            if not og_desc:
                og_desc = re.search(r'<meta[^>]+name=["\']description["\'][^>]+content=["\']([^"\']+)["\']', html)

            # JSON-LD for structured data
            jsonld_m = re.search(r'<script[^>]+type=["\']application/ld\+json["\'][^>]*>(.*?)</script>', html, re.DOTALL)
            jsonld_text = jsonld_m.group(1) if jsonld_m else ""

            name_jld = re.search(r'"name"\s*:\s*"([^"]+)"', jsonld_text) if jsonld_text else None
            age_jld = re.search(r'"age"\s*:\s*(\d+)', jsonld_text) if jsonld_text else None
            location_jld = re.search(r'"(?:address|location)"[^}]*"(?:city|addressLocality)"\s*:\s*"([^"]+)"', jsonld_text) if jsonld_text else None

            name = (name_jld.group(1).strip() if name_jld else "") or ""
            age = (age_jld.group(1) if age_jld else "") or ""
            location = (location_jld.group(1).strip() if location_jld else "") or ""

            # Fall back to og:title
            if not name and og_title:
                raw = og_title.group(1).strip()
                if "pipl" not in raw.lower() and "search" not in raw.lower():
                    name = raw.split("|")[0].strip()

            description = og_desc.group(1).strip() if og_desc else ""

            # Extract age from description if not found
            if not age and description:
                age_m = re.search(r'\b(\d{2})\s*(?:years? old|yr)', description, re.IGNORECASE)
                if age_m:
                    age = age_m.group(1)

            if name or description:
                snippet = f"name={name}" if name else ""
                if age:
                    snippet += f" | age={age}"
                if location:
                    snippet += f" | location={location}"
                if description and not snippet:
                    snippet = description[:120]
                elif description:
                    snippet += f" | {description[:80]}"

                findings.append(Finding(
                    kind="identity", source="pipl_intel",
                    title=f"Pipl: {email}" + (f" — {name}" if name else ""),
                    url=f"https://pipl.com/search/?q={quote(email)}",
                    snippet=snippet.strip(),
                    evidence="body_named", tier=1,
                    data={"class": "identity", "email": email,
                          "name": name, "age": age, "location": location},
                ))
    except Exception:
        pass

    # 2. Spokeo email search — og:title has name
    try:
        spokeo_resp = await client.get(
            f"https://www.spokeo.com/email-search/results/{quote(email)}",
            headers=headers,
        )
        if spokeo_resp.status_code == 200:
            html2 = spokeo_resp.text or ""
            og_title2 = re.search(r'<meta[^>]+property=["\']og:title["\'][^>]+content=["\']([^"\']+)["\']', html2)
            if not og_title2:
                og_title2 = re.search(r'<meta[^>]+content=["\']([^"\']+)["\'][^>]+property=["\']og:title["\']', html2)

            og_desc2 = re.search(r'<meta[^>]+name=["\']description["\'][^>]+content=["\']([^"\']+)["\']', html2)

            if og_title2:
                raw2 = og_title2.group(1).strip()
                # "Name | Spokeo" or "Name - Spokeo" pattern
                name2 = ""
                for sep in (" | Spokeo", " - Spokeo", " – Spokeo"):
                    if sep in raw2:
                        name2 = raw2.replace(sep, "").strip()
                        break
                if not name2 and "spokeo" not in raw2.lower():
                    name2 = raw2

                desc2 = og_desc2.group(1).strip() if og_desc2 else ""

                # Extract location from description
                location2_m = re.search(r'\bin\s+([A-Z][a-z]+(?:,\s*[A-Z]{2})?)', desc2)
                location2 = location2_m.group(1) if location2_m else ""

                if name2 and "search" not in name2.lower() and "email" not in name2.lower():
                    snippet2 = f"name={name2}"
                    if location2:
                        snippet2 += f" | location={location2}"
                    if desc2:
                        snippet2 += f" | {desc2[:80]}"
                    findings.append(Finding(
                        kind="identity", source="pipl_intel",
                        title=f"Spokeo: {email} — {name2}",
                        url=f"https://www.spokeo.com/email-search/results/{quote(email)}",
                        snippet=snippet2,
                        evidence="body_named", tier=1,
                        data={"class": "identity", "email": email,
                              "name": name2, "location": location2, "source": "spokeo"},
                    ))
    except Exception:
        pass

    # 3. That'sThem email search — alternative people finder
    try:
        tt_resp = await client.get(
            f"https://thatsthem.com/email/{quote(email)}",
            headers=headers,
        )
        if tt_resp.status_code == 200:
            html3 = tt_resp.text or ""
            # Extract name patterns from HTML
            name_m3 = re.search(r'<h[123][^>]*>\s*([A-Z][a-z]+ [A-Z][a-z]+)\s*</h[123]>', html3)
            location_m3 = re.search(r'(?:lives? in|from|located in)\s+([A-Z][a-z]+(?:,\s*[A-Z]{2})?)', html3, re.IGNORECASE)

            if name_m3:
                name3 = name_m3.group(1).strip()
                location3 = location_m3.group(1).strip() if location_m3 else ""
                findings.append(Finding(
                    kind="identity", source="pipl_intel",
                    title=f"ThatsThem: {email} — {name3}",
                    url=f"https://thatsthem.com/email/{quote(email)}",
                    snippet=f"name={name3}" + (f" | location={location3}" if location3 else ""),
                    evidence="body_named", tier=1,
                    data={"class": "identity", "email": email,
                          "name": name3, "location": location3, "source": "thatsthem"},
                ))
    except Exception:
        pass

    # 4. BeenVerified web probe
    try:
        bv_resp = await client.get(
            f"https://www.beenverified.com/email/{quote(email)}/",
            headers=headers,
        )
        if bv_resp.status_code == 200 and not findings:
            html4 = bv_resp.text or ""
            og_title4 = re.search(r'<meta[^>]+property=["\']og:title["\'][^>]+content=["\']([^"\']+)["\']', html4)
            if og_title4:
                raw4 = og_title4.group(1).strip()
                if "beenverified" not in raw4.lower() and len(raw4) > 3:
                    findings.append(Finding(
                        kind="identity", source="pipl_intel",
                        title=f"BeenVerified: {email} — {raw4[:60]}",
                        url=f"https://www.beenverified.com/email/{quote(email)}/",
                        snippet=f"BeenVerified: {raw4[:120]}",
                        evidence="body_named", tier=2,
                        data={"class": "identity", "email": email, "source": "beenverified"},
                    ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error=f"pipl_intel: no data for {email}")
    return ModuleResult(findings=findings)
