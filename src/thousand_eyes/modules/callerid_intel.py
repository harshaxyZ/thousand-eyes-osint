"""Caller ID and phone OSINT — phone → carrier, name, location via multiple sources.

Sources:
  - calleridtest.com web scrape
  - whosenumber.info web scrape
  - phoneinfoga CRVX free OSINT scanner
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


def _normalise_phone(phone: str) -> str:
    p = re.sub(r"[^\d+]", "", phone.strip())
    if p.startswith("00"):
        p = "+" + p[2:]
    return p


def _digits_only(phone: str) -> str:
    return re.sub(r"[^\d]", "", phone)


async def callerid_intel(client: Client, seed: str) -> ModuleResult:
    """Caller ID: resolve phone via public lookup services."""
    phone = _normalise_phone(seed)
    if not phone or len(phone) < 7:
        return ModuleResult(skipped="callerid_intel: invalid phone: " + seed[:20])

    digits = _digits_only(phone)
    findings: list[Finding] = []
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                      "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Accept": "text/html,application/json,*/*",
        "Accept-Language": "en-US,en;q=0.5",
    }

    # 1. CallerIDTest.com
    try:
        cid_resp = await client.get(
            f"https://calleridtest.com/lookup/{digits}",
            headers=headers,
        )
        if cid_resp.status_code == 200:
            html = cid_resp.text or ""
            # Look for caller name, carrier, location
            name_m = re.search(r'(?:caller[\s_]?name|name)["\s:>]+([A-Za-z\s\-\.]+)', html, re.IGNORECASE)
            carrier_m = re.search(r'(?:carrier|provider|operator)["\s:>]+([A-Za-z0-9 \-]+)', html, re.IGNORECASE)
            location_m = re.search(r'(?:location|city|state)["\s:>]+([A-Za-z ,]+)', html, re.IGNORECASE)

            name = name_m.group(1).strip()[:60] if name_m else ""
            carrier = carrier_m.group(1).strip()[:60] if carrier_m else ""
            location = location_m.group(1).strip()[:60] if location_m else ""

            if any([name, carrier, location]):
                snippet_parts = []
                if name:
                    snippet_parts.append(f"name={name}")
                if carrier:
                    snippet_parts.append(f"carrier={carrier}")
                if location:
                    snippet_parts.append(f"location={location}")
                findings.append(Finding(
                    kind="identity", source="callerid_intel",
                    title=f"CallerID: {phone}" + (f" — {name}" if name else ""),
                    url=f"https://calleridtest.com/lookup/{digits}",
                    snippet=" | ".join(snippet_parts),
                    evidence="body_named", tier=1,
                    data={"class": "identity", "phone": phone,
                          "name": name, "carrier": carrier, "location": location},
                ))
    except Exception:
        pass

    # 2. WhoseNumber.info
    try:
        wn_resp = await client.get(
            f"https://www.whosenumber.info/{digits}",
            headers=headers,
        )
        if wn_resp.status_code == 200:
            html2 = wn_resp.text or ""
            # og:title or page title
            og_title = re.search(r'<meta[^>]+(?:property=["\']og:title["\']|name=["\']title["\'])[^>]+content=["\']([^"\']+)["\']', html2)
            if not og_title:
                og_title = re.search(r'<title>([^<]+)</title>', html2)
            carrier_m2 = re.search(r'(?:carrier|provider)["\s:>]+([A-Za-z0-9 \-]+)', html2, re.IGNORECASE)
            location_m2 = re.search(r'(?:location|city|country)["\s:>]+([A-Za-z ,]+)', html2, re.IGNORECASE)

            title_text = og_title.group(1).strip() if og_title else ""
            carrier2 = carrier_m2.group(1).strip()[:60] if carrier_m2 else ""
            location2 = location_m2.group(1).strip()[:60] if location_m2 else ""

            if title_text and "not found" not in title_text.lower() and digits not in title_text:
                snippet2_parts = [f"title={title_text[:80]}"]
                if carrier2:
                    snippet2_parts.append(f"carrier={carrier2}")
                if location2:
                    snippet2_parts.append(f"location={location2}")
                findings.append(Finding(
                    kind="identity", source="callerid_intel",
                    title=f"WhoseNumber: {phone} — {title_text[:60]}",
                    url=f"https://www.whosenumber.info/{digits}",
                    snippet=" | ".join(snippet2_parts),
                    evidence="body_named", tier=1,
                    data={"class": "identity", "phone": phone,
                          "title": title_text, "carrier": carrier2, "location": location2},
                ))
    except Exception:
        pass

    # 3. PhoneInfoga CRVX free OSINT scanner — Google search results for phone
    try:
        pif_resp = await client.get(
            f"https://phoneinfoga.crvx.fr/api/v2/numbers/{phone}/scanners/googlesearch",
            headers={**headers, "Accept": "application/json"},
        )
        if pif_resp.status_code == 200:
            try:
                pif_data = pif_resp.json()
                if isinstance(pif_data, dict):
                    result = pif_data.get("result") or pif_data
                    links = result.get("googleSearchPhoneResultLinks") or result.get("links") or []
                    for link in (links if isinstance(links, list) else [])[:5]:
                        if isinstance(link, str) and link.startswith("http"):
                            findings.append(Finding(
                                kind="exposure", source="callerid_intel",
                                title=f"PhoneInfoga Google hit: {phone}",
                                url=link,
                                snippet=f"PhoneInfoga found this phone in Google search: {link[:100]}",
                                evidence="body_named", tier=2,
                                data={"class": "exposure", "phone": phone, "source_url": link},
                            ))
                        elif isinstance(link, dict):
                            href = link.get("url", link.get("link", ""))
                            text = link.get("title", link.get("text", ""))
                            if href:
                                findings.append(Finding(
                                    kind="exposure", source="callerid_intel",
                                    title=f"PhoneInfoga: {text[:60] or phone}",
                                    url=href,
                                    snippet=f"PhoneInfoga Google result for {phone}: {text[:100]}",
                                    evidence="body_named", tier=2,
                                    data={"class": "exposure", "phone": phone, "text": text},
                                ))
            except Exception:
                pass
    except Exception:
        pass

    # 4. NumLookup API fallback
    try:
        nl_resp = await client.get(
            f"https://www.numlookupapi.com/api/v1/{digits}",
            headers={**headers, "Accept": "application/json"},
        )
        if nl_resp.status_code == 200 and not findings:
            try:
                nl_data = nl_resp.json()
                if isinstance(nl_data, dict):
                    carrier_nl = nl_data.get("carrier", "")
                    country = nl_data.get("country_name", "")
                    line_type = nl_data.get("line_type", "")
                    if carrier_nl or country:
                        findings.append(Finding(
                            kind="identity", source="callerid_intel",
                            title=f"NumLookup: {phone}" + (f" ({carrier_nl})" if carrier_nl else ""),
                            url=f"https://www.numlookupapi.com/lookup/{digits}",
                            snippet=f"carrier={carrier_nl} | country={country} | type={line_type}",
                            evidence="body_named", tier=1,
                            data={"class": "identity", "phone": phone,
                                  "carrier": carrier_nl, "country": country, "line_type": line_type},
                        ))
            except Exception:
                pass
    except Exception:
        pass

    if not findings:
        return ModuleResult(error=f"callerid_intel: no data for {phone}")
    return ModuleResult(findings=findings)
