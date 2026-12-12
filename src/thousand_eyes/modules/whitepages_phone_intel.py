"""Whitepages phone intelligence — phone → real name, address city+state.

Sources:
  - whitepages.com phone lookup og:meta
  - 411.com phone lookup
  - anywho.com phone lookup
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


def _format_us_phone(digits: str) -> str:
    """Format as XXX-XXX-XXXX for US-style lookups."""
    d = digits.lstrip("1") if digits.startswith("1") and len(digits) == 11 else digits
    if len(d) == 10:
        return f"{d[:3]}-{d[3:6]}-{d[6:]}"
    return digits


async def whitepages_phone_intel(client: Client, seed: str) -> ModuleResult:
    """Whitepages + 411 + AnyWho: resolve phone → name and address."""
    phone = _normalise_phone(seed)
    if not phone or len(phone) < 7:
        return ModuleResult(skipped="whitepages_phone_intel: invalid phone: " + seed[:20])

    digits = _digits_only(phone)
    us_fmt = _format_us_phone(digits)

    findings: list[Finding] = []
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                      "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Accept": "text/html,application/xhtml+xml,*/*;q=0.8",
        "Accept-Language": "en-US,en;q=0.5",
    }

    # 1. Whitepages.com phone lookup
    try:
        wp_resp = await client.get(
            f"https://www.whitepages.com/phone/{digits}",
            headers=headers,
        )
        if wp_resp.status_code == 200:
            html = wp_resp.text or ""
            # og:title: "Name - Phone Number - Whitepages"
            og_title = re.search(r'<meta[^>]+property=["\']og:title["\'][^>]+content=["\']([^"\']+)["\']', html)
            if not og_title:
                og_title = re.search(r'<meta[^>]+content=["\']([^"\']+)["\'][^>]+property=["\']og:title["\']', html)

            og_desc = re.search(r'<meta[^>]+(?:property=["\']og:description["\']|name=["\']description["\'])[^>]+content=["\']([^"\']+)["\']', html)

            name = ""
            address = ""
            if og_title:
                raw = og_title.group(1).strip()
                # "Name - Phone - Whitepages" or "Name | Whitepages"
                parts = re.split(r'\s*[-|–]\s*', raw)
                if len(parts) >= 2 and "whitepages" not in parts[0].lower():
                    name = parts[0].strip()
                elif len(parts) == 1 and "whitepages" not in parts[0].lower():
                    name = parts[0].strip()

            if og_desc:
                desc = og_desc.group(1).strip()
                # Extract address city/state: "in City, State"
                addr_m = re.search(r'\bin\s+([A-Z][a-zA-Z ]+,\s*[A-Z]{2})', desc)
                if addr_m:
                    address = addr_m.group(1).strip()
                # Might also be "Name lives in City, ST"
                addr_m2 = re.search(r'([A-Z][a-zA-Z ]+,\s*[A-Z]{2})', desc)
                if addr_m2 and not address:
                    address = addr_m2.group(1).strip()

            # Also look for structured data in page
            carrier_m = re.search(r'(?:carrier|provider|line type)["\s:>]+([A-Za-z0-9 \-]+)', html, re.IGNORECASE)
            carrier = carrier_m.group(1).strip()[:50] if carrier_m else ""

            if name or address or carrier:
                snippet_parts = []
                if name:
                    snippet_parts.append(f"name={name}")
                if address:
                    snippet_parts.append(f"address={address}")
                if carrier:
                    snippet_parts.append(f"carrier={carrier}")

                findings.append(Finding(
                    kind="identity", source="whitepages_phone_intel",
                    title=f"Whitepages: {phone}" + (f" — {name}" if name else ""),
                    url=f"https://www.whitepages.com/phone/{digits}",
                    snippet=" | ".join(snippet_parts),
                    evidence="body_named", tier=1,
                    data={"class": "identity", "phone": phone,
                          "name": name, "address": address, "carrier": carrier},
                ))
    except Exception:
        pass

    # 2. 411.com phone lookup
    try:
        four_resp = await client.get(
            f"https://www.411.com/phone/{us_fmt}",
            headers=headers,
        )
        if four_resp.status_code == 200:
            html2 = four_resp.text or ""
            og_title2 = re.search(r'<meta[^>]+property=["\']og:title["\'][^>]+content=["\']([^"\']+)["\']', html2)
            if not og_title2:
                og_title2 = re.search(r'<title>([^<]+)</title>', html2)

            if og_title2:
                raw2 = og_title2.group(1).strip()
                # "Who is calling from phone? - 411.com"
                parts2 = re.split(r'\s*[-|–|?]\s*', raw2)
                name2 = ""
                for part in parts2:
                    if "411" not in part.lower() and "who is" not in part.lower() and len(part.strip()) > 2:
                        name2 = part.strip()
                        break

                carrier_m2 = re.search(r'(?:carrier|provider)["\s:>]+([A-Za-z0-9 \-]+)', html2, re.IGNORECASE)
                location_m2 = re.search(r'(?:located|from|city)["\s:>]+([A-Za-z ,]+)', html2, re.IGNORECASE)

                carrier2 = carrier_m2.group(1).strip()[:50] if carrier_m2 else ""
                location2 = location_m2.group(1).strip()[:60] if location_m2 else ""

                if name2 or carrier2 or location2:
                    snippet2_parts = []
                    if name2:
                        snippet2_parts.append(f"name={name2}")
                    if carrier2:
                        snippet2_parts.append(f"carrier={carrier2}")
                    if location2:
                        snippet2_parts.append(f"location={location2}")
                    findings.append(Finding(
                        kind="identity", source="whitepages_phone_intel",
                        title=f"411.com: {phone}" + (f" — {name2}" if name2 else ""),
                        url=f"https://www.411.com/phone/{us_fmt}",
                        snippet=" | ".join(snippet2_parts),
                        evidence="body_named", tier=1,
                        data={"class": "identity", "phone": phone,
                              "name": name2, "carrier": carrier2, "location": location2, "source": "411"},
                    ))
    except Exception:
        pass

    # 3. AnyWho.com phone lookup
    try:
        aw_resp = await client.get(
            f"https://www.anywho.com/tel/{us_fmt}",
            headers=headers,
        )
        if aw_resp.status_code == 200:
            html3 = aw_resp.text or ""
            og_title3 = re.search(r'<meta[^>]+property=["\']og:title["\'][^>]+content=["\']([^"\']+)["\']', html3)
            if not og_title3:
                og_title3 = re.search(r'<title>([^<]+)</title>', html3)

            name3 = ""
            if og_title3:
                raw3 = og_title3.group(1).strip()
                parts3 = re.split(r'\s*[-|–]\s*', raw3)
                for p in parts3:
                    p = p.strip()
                    if p and "anywho" not in p.lower() and "phone" not in p.lower() and len(p) > 2:
                        name3 = p
                        break

            location3_m = re.search(r'([A-Z][a-zA-Z ]+,\s*[A-Z]{2})', html3)
            location3 = location3_m.group(1).strip() if location3_m else ""

            if name3 and name3.lower() not in ("phone lookup", "reverse phone lookup", ""):
                findings.append(Finding(
                    kind="identity", source="whitepages_phone_intel",
                    title=f"AnyWho: {phone} — {name3}",
                    url=f"https://www.anywho.com/tel/{us_fmt}",
                    snippet=f"name={name3}" + (f" | location={location3}" if location3 else ""),
                    evidence="body_named", tier=1,
                    data={"class": "identity", "phone": phone,
                          "name": name3, "location": location3, "source": "anywho"},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error=f"whitepages_phone_intel: no data for {phone}")
    return ModuleResult(findings=findings)
