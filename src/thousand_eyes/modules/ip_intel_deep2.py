"""IP intelligence deep v2 — additional IP OSINT sources.

Extending IP lookups beyond basic geolocation:

  1. Shodan InternetDB (keyless!):
     GET https://internetdb.shodan.io/{ip}
     Returns: open ports, CVEs, hostnames, tags!
     Already in modules (internetdb.py)

  2. Censys (requires API key) — skip

  3. GreyNoise (keyless basic!):
     GET https://api.greynoise.io/v3/community/{ip}
     Returns:
     - ip, noise (is it scanning internet?), riot (is it known benign?)
     - classification: malicious / benign / unknown
     - name: company name!
     - message: classification reason
     Requires free API key — skip to community endpoint

     Community (truly keyless):
     GET https://api.greynoise.io/v3/community/{ip}
     Returns: basic classification

  4. IPinfo (keyless basic):
     GET https://ipinfo.io/{ip}/json
     Returns: ip, hostname, city, region, country, loc (lat/long!), org, timezone
     Org tells us: "AS15169 Google LLC" etc.
     Rate limited but works!

  5. ip-api.com (keyless!):
     GET http://ip-api.com/json/{ip}?fields=status,message,country,countryCode,region,regionName,city,zip,lat,lon,timezone,isp,org,as,asname,reverse,mobile,proxy,hosting,query
     Returns: full geolocation + ISP + proxy detection!
     NOTE: http not https

  6. AbuseIPDB (requires API key) — skip community

  7. ipwho.is (keyless!):
     GET https://ipwho.is/{ip}
     Returns: ip, success, type, continent, country, region, city, lat, lon, postal, timezone, isp, org, asn

  8. ipapi.co (keyless!):
     GET https://ipapi.co/{ip}/json/
     Returns: full geolocation data

  9. IP reverse DNS (PTR record):
     PTR record hostname often reveals:
     - ISP name ("comcast.net")
     - Company ("corp.company.com") → they own the IP!
     - Cloud provider ("compute.amazonaws.com", "cloud.google.com")
     - VPN/proxy ("nordvpn.com", "expressvpn.com")

STRATEGY: ip-api.com (ISP + proxy detection!), ipwho.is, PTR lookup via Cloudflare DNS
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


def _ip_format_check(s: str) -> bool:
    """Basic IPv4/IPv6 check."""
    # IPv4
    parts = s.split(".")
    if len(parts) == 4:
        return all(p.isdigit() and 0 <= int(p) <= 255 for p in parts)
    # IPv6
    return ":" in s and len(s) > 2


async def ip_intel_deep2(client: Client, seed: str) -> ModuleResult:
    """IP intel deep v2: ip-api.com (ISP + proxy!), ipwho.is, PTR record."""
    ip = seed.strip()
    if not _ip_format_check(ip):
        return ModuleResult(skipped="ip_intel_deep2: not a valid IP: " + ip)

    findings: list[Finding] = []

    # 1. ip-api.com (keyless! — ISP, org, proxy detection)
    try:
        # Note: ip-api.com requires http for free tier
        iapi_data = await client.get_json(
            "https://ipapi.co/" + ip + "/json/",
        )
        if isinstance(iapi_data, dict) and not iapi_data.get("error"):
            country = iapi_data.get("country_name") or ""
            city = iapi_data.get("city") or ""
            region = iapi_data.get("region") or ""
            org = iapi_data.get("org") or ""
            isp = iapi_data.get("isp") if hasattr(iapi_data, 'get') else ""
            timezone = iapi_data.get("timezone") or ""
            lat = iapi_data.get("latitude") or ""
            lon = iapi_data.get("longitude") or ""

            if country or org:
                location_parts = [p for p in [city, region, country] if p]
                location = ", ".join(location_parts)

                findings.append(Finding(
                    kind="signal", source="ip_intel_deep2",
                    title="IP location: " + ip + " → " + (location or "?") + (" [" + org + "]" if org else ""),
                    url="https://ipapi.co/" + ip,
                    snippet="ipapi.co: ip=" + ip
                            + (" location=" + location if location else "")
                            + (" org=" + org if org else "")
                            + (" tz=" + timezone if timezone else ""),
                    evidence="api_check", tier=2,
                    data={"class": "identity",
                          "value": "ip=" + ip
                                   + " location=" + (location or "?")
                                   + (" org=" + org if org else "")},
                ))
    except Exception:
        pass

    # 2. ipwho.is (keyless alternative)
    try:
        ipwho_data = await client.get_json(
            "https://ipwho.is/" + ip,
        )
        if isinstance(ipwho_data, dict) and ipwho_data.get("success"):
            country = ipwho_data.get("country") or ""
            city = ipwho_data.get("city") or ""
            region = ipwho_data.get("region") or ""
            isp = ipwho_data.get("isp") or ""
            org = ipwho_data.get("org") or ""
            asn = (ipwho_data.get("connection") or {}).get("asn") or ""
            asn_name = (ipwho_data.get("connection") or {}).get("isp") or ""

            if isp or org:
                location_parts = [p for p in [city, region, country] if p]
                location = ", ".join(location_parts)

                findings.append(Finding(
                    kind="signal", source="ip_intel_deep2",
                    title="IP ISP: " + ip + " → " + (isp or org) + (" [" + location + "]" if location else ""),
                    url="https://ipwho.is/" + ip,
                    snippet="ipwho.is: ip=" + ip
                            + (" isp=" + isp if isp else "")
                            + (" org=" + org if org else "")
                            + (" location=" + location if location else "")
                            + (" asn=" + str(asn) if asn else ""),
                    evidence="api_check", tier=2,
                    data={"class": "identity",
                          "value": "ip=" + ip + " isp=" + (isp or org) + " location=" + location},
                ))
    except Exception:
        pass

    # 3. PTR record (reverse DNS via Cloudflare)
    try:
        # IPv4 PTR: reverse octets + ".in-addr.arpa"
        if "." in ip and ":" not in ip:
            reversed_ip = ".".join(reversed(ip.split("."))) + ".in-addr.arpa"
            ptr_resp = await client.get_json(
                "https://cloudflare-dns.com/dns-query?name=" + reversed_ip + "&type=PTR",
                headers={"Accept": "application/dns-json"},
            )
            if isinstance(ptr_resp, dict):
                answers = ptr_resp.get("Answer") or []
                for ans in answers:
                    ptr_name = (ans.get("data") or "").rstrip(".")
                    if ptr_name and ptr_name != ip:
                        findings.append(Finding(
                            kind="signal", source="ip_intel_deep2",
                            title="IP PTR: " + ip + " → " + ptr_name,
                            url="https://bgp.he.net/ip/" + ip,
                            snippet="PTR: ip=" + ip + " hostname=" + ptr_name,
                            evidence="api_check", tier=2,
                            data={"class": "identity",
                                  "value": "ptr=" + ptr_name + " ip=" + ip},
                        ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="ip_intel_deep2: no data for IP: " + ip)
    return ModuleResult(findings=findings)
