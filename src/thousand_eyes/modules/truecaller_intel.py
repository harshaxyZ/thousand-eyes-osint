"""Truecaller phone intelligence — phone → real name, carrier, location.

Sources:
  - truecaller.com web og:meta scrape
  - search4.truecaller.com v2 search API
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


async def truecaller_intel(client: Client, seed: str) -> ModuleResult:
    """Truecaller: resolve phone → real name, carrier, location."""
    phone = _normalise_phone(seed)
    if not phone or len(phone) < 7:
        return ModuleResult(skipped="truecaller_intel: invalid phone: " + seed[:20])

    digits = _digits_only(phone)
    # E.164 without plus for URL
    e164_no_plus = digits if not phone.startswith("+") else digits

    findings: list[Finding] = []
    headers = {
        "User-Agent": "Mozilla/5.0 (Linux; Android 12; Pixel 6) AppleWebKit/537.36 "
                      "(KHTML, like Gecko) Chrome/120.0.0.0 Mobile Safari/537.36",
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        "Accept-Language": "en-US,en;q=0.5",
    }

    # 1. Truecaller web search — og:title contains name
    try:
        # Determine country code prefix for URL
        country_slug = "in"  # default India; adapt based on number prefix
        if phone.startswith("+1"):
            country_slug = "us"
        elif phone.startswith("+44"):
            country_slug = "gb"
        elif phone.startswith("+91") or digits.startswith("91"):
            country_slug = "in"

        tc_url = f"https://www.truecaller.com/search/{country_slug}/{e164_no_plus}"
        resp = await client.get(tc_url, headers=headers)
        if resp.status_code == 200:
            html = resp.text or ""
            # og:title: "Name | Truecaller"
            og_title = re.search(r'<meta[^>]+property=["\']og:title["\'][^>]+content=["\']([^"\']+)["\']', html)
            if not og_title:
                og_title = re.search(r'<meta[^>]+content=["\']([^"\']+)["\'][^>]+property=["\']og:title["\']', html)

            name = ""
            if og_title:
                raw = og_title.group(1).strip()
                # "Name | Truecaller" pattern
                if "|" in raw:
                    name = raw.split("|")[0].strip()
                elif "Truecaller" not in raw:
                    name = raw

            # Also look for operator/carrier in HTML
            carrier_m = re.search(r'(?:carrier|operator|network)["\s:>]+([A-Za-z0-9 \-]+)', html, re.IGNORECASE)
            carrier = carrier_m.group(1).strip()[:50] if carrier_m else ""

            location_m = re.search(r'(?:location|city|region)["\s:>]+([A-Za-z0-9 ,\-]+)', html, re.IGNORECASE)
            location = location_m.group(1).strip()[:60] if location_m else ""

            if name and name.lower() not in ("", "truecaller", "phone", "search"):
                snippet = f"name={name}"
                if carrier:
                    snippet += f" | carrier={carrier}"
                if location:
                    snippet += f" | location={location}"
                findings.append(Finding(
                    kind="identity", source="truecaller_intel",
                    title=f"Truecaller: {phone} — {name}",
                    url=tc_url,
                    snippet=snippet,
                    evidence="body_named", tier=1,
                    data={"class": "identity", "name": name, "phone": phone,
                          "carrier": carrier, "location": location},
                ))
    except Exception:
        pass

    # 2. Truecaller search4 API (v2)
    try:
        api_url = (
            f"https://search4.truecaller.com/v2/search"
            f"?q={e164_no_plus}&countryCode=IN&type=4&locAddr=&placement=SEARCHRESULTS%2CLOCATION"
        )
        api_resp = await client.get(
            api_url,
            headers={
                **headers,
                "Accept": "application/json",
                "Authorization": "Bearer null",  # probe without token
            },
        )
        if api_resp.status_code == 200:
            try:
                api_data = api_resp.json()
                data_list = api_data.get("data") or []
                for item in (data_list if isinstance(data_list, list) else [])[:3]:
                    if not isinstance(item, dict):
                        continue
                    name = item.get("name", "")
                    score = item.get("score", 0)
                    phones_data = item.get("phones") or [{}]
                    carrier = ""
                    region = ""
                    if isinstance(phones_data, list) and phones_data:
                        p0 = phones_data[0] if isinstance(phones_data[0], dict) else {}
                        carrier = p0.get("carrier", "")
                        region = p0.get("regionCode", "") or p0.get("countryCode", "")

                    if name:
                        snippet = f"name={name}"
                        if carrier:
                            snippet += f" | carrier={carrier}"
                        if region:
                            snippet += f" | region={region}"
                        findings.append(Finding(
                            kind="identity", source="truecaller_intel",
                            title=f"Truecaller API: {phone} — {name}",
                            url=f"https://www.truecaller.com/search/in/{e164_no_plus}",
                            snippet=snippet,
                            evidence="body_named", tier=1,
                            data={"class": "identity", "name": name, "phone": phone,
                                  "carrier": carrier, "region": region, "score": score},
                        ))
            except Exception:
                pass
    except Exception:
        pass

    # 3. Alternate country slugs for broader coverage
    for slug in ("us", "gb"):
        if any(f.data.get("name") for f in findings):
            break
        try:
            alt_url = f"https://www.truecaller.com/search/{slug}/{e164_no_plus}"
            resp2 = await client.get(alt_url, headers=headers)
            if resp2.status_code == 200:
                html2 = resp2.text or ""
                og2 = re.search(r'<meta[^>]+property=["\']og:title["\'][^>]+content=["\']([^"\']+)["\']', html2)
                if og2:
                    raw2 = og2.group(1).strip()
                    if "|" in raw2:
                        name2 = raw2.split("|")[0].strip()
                        if name2 and "truecaller" not in name2.lower():
                            findings.append(Finding(
                                kind="identity", source="truecaller_intel",
                                title=f"Truecaller ({slug}): {phone} — {name2}",
                                url=alt_url,
                                snippet=f"name={name2}",
                                evidence="body_named", tier=1,
                                data={"class": "identity", "name": name2, "phone": phone},
                            ))
        except Exception:
            pass

    if not findings:
        return ModuleResult(error=f"truecaller_intel: no data for {phone}")
    return ModuleResult(findings=findings)
