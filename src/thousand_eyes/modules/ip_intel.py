"""IP intelligence — geolocation, ASN, reverse PTR, and attack surface.

For IP addresses found in the dossier (from DNS A records, whois, etc.):
  - ip-api.com: free geolocation (city, region, country, ISP, org, timezone)
  - ipinfo.io: hostname, ASN, org
  - reverse PTR lookup via Google DoH
  - Shodan internetdb: open ports, CVEs, hostnames

This arm runs on IP seeds discovered from other arms.
"""
from __future__ import annotations

import re

from ..http import Client, describe
from ..models import Finding, ModuleResult

_DNS_API = "https://dns.google/resolve"


async def ip_intel(client: Client, seed: str) -> ModuleResult:
    """Gather intelligence on an IP address."""
    # Validate it looks like an IP
    ip = seed.strip()
    if not re.match(r"^\d{1,3}(\.\d{1,3}){3}$", ip):
        return ModuleResult(skipped="ip_intel: not an IP address")
    # Skip private/loopback
    octets = ip.split(".")
    if (ip.startswith("10.") or ip.startswith("192.168.") or ip.startswith("127.")
            or (ip.startswith("172.") and 16 <= int(octets[1]) <= 31)):
        return ModuleResult(skipped="ip_intel: private IP")

    findings: list[Finding] = []

    # 1. ip-api.com geolocation (free, no key)
    try:
        data = await client.get_json(
            "http://ip-api.com/json/" + ip,
            params={"fields": "status,country,regionName,city,zip,lat,lon,timezone,isp,org,as"},
            timeout=6.0,
        )
        if data and data.get("status") == "success":
            city = data.get("city") or ""
            region = data.get("regionName") or ""
            country = data.get("country") or ""
            isp = data.get("isp") or ""
            org = data.get("org") or ""
            tz = data.get("timezone") or ""
            asn = data.get("as") or ""

            location_parts = [p for p in [city, region, country] if p]
            if location_parts:
                loc = ", ".join(location_parts)
                findings.append(Finding(
                    kind="signal", source="ip_intel",
                    title="IP location: " + loc,
                    url="https://ip-api.com/#" + ip,
                    snippet="ip-api.com: city=" + city + " region=" + region + " country=" + country,
                    evidence="profile_page", tier=2,
                    data={"class": "geo", "value": loc},
                ))
            if isp or org:
                provider = org or isp
                findings.append(Finding(
                    kind="signal", source="ip_intel",
                    title="IP ISP/Org: " + provider,
                    url="https://ip-api.com/#" + ip,
                    snippet="ISP: " + isp + " Org: " + org,
                    evidence="profile_page", tier=3,
                    data={"class": "record", "value": "Hosting/ISP: " + provider,
                          "field": "history"},
                ))
            if tz:
                findings.append(Finding(
                    kind="signal", source="ip_intel",
                    title="IP timezone: " + tz,
                    url="https://ip-api.com/#" + ip,
                    snippet="timezone=" + tz,
                    evidence="profile_page", tier=3,
                    data={"class": "geo", "value": tz, "field": "timezone"},
                ))
    except Exception as exc:
        pass  # ip-api is optional

    # 2. Shodan internetdb — open ports and CVEs
    try:
        shodan_data = await client.get_json(
            "https://internetdb.shodan.io/" + ip,
            timeout=6.0,
        )
        if shodan_data and not shodan_data.get("detail"):
            ports = shodan_data.get("ports") or []
            cpes = shodan_data.get("cpes") or []
            hostnames = shodan_data.get("hostnames") or []
            vulns = shodan_data.get("vulns") or []
            tags = shodan_data.get("tags") or []

            if ports:
                findings.append(Finding(
                    kind="signal", source="ip_intel",
                    title="IP open ports: " + ", ".join(str(p) for p in ports[:10]),
                    url="https://internetdb.shodan.io/" + ip,
                    snippet="Shodan internetdb: ports=" + str(ports[:10]),
                    evidence="profile_page", tier=2,
                    data={"class": "metric", "value": "Open ports: " + str(ports[:10]),
                          "field": "history"},
                ))
            if cpes:
                tech = [c.split(":")[4] for c in cpes[:5] if ":" in c]
                if tech:
                    findings.append(Finding(
                        kind="signal", source="ip_intel",
                        title="IP software: " + ", ".join(tech[:5]),
                        url="https://internetdb.shodan.io/" + ip,
                        snippet="CPEs from Shodan: " + str(cpes[:3]),
                        evidence="profile_page", tier=3,
                        data={"class": "record", "value": "Tech: " + ", ".join(tech[:5]),
                              "field": "tech_stack"},
                    ))
            if vulns:
                findings.append(Finding(
                    kind="signal", source="ip_intel",
                    title="IP CVEs: " + ", ".join(list(vulns)[:3]),
                    url="https://internetdb.shodan.io/" + ip,
                    snippet="Shodan CVEs: " + str(list(vulns)[:3]),
                    evidence="profile_page", tier=1,
                    data={"class": "metric", "value": "Known vulns: " + ", ".join(list(vulns)[:3]),
                          "field": "history"},
                ))
            for hostname in hostnames[:3]:
                findings.append(Finding(
                    kind="signal", source="ip_intel",
                    title="IP hostname: " + hostname,
                    url="https://internetdb.shodan.io/" + ip,
                    snippet="Shodan hostname for " + ip,
                    evidence="profile_page", tier=2,
                    data={"class": "webmention", "value": "Hostname: " + hostname},
                ))
    except Exception:
        pass

    # 3. Reverse PTR
    try:
        ptr_data = await client.get_json(_DNS_API,
                                         params={"name": ".".join(reversed(octets)) + ".in-addr.arpa",
                                                 "type": "PTR"},
                                         timeout=5.0)
        answers = (ptr_data or {}).get("Answer") or []
        for a in answers[:2]:
            ptr = str(a.get("data") or "").rstrip(".")
            if ptr:
                findings.append(Finding(
                    kind="signal", source="ip_intel",
                    title="IP PTR: " + ptr,
                    url="https://dns.google/resolve?name=" + ptr + "&type=A",
                    snippet="Reverse PTR for " + ip + " = " + ptr,
                    evidence="profile_page", tier=3,
                    data={"class": "webmention", "value": "PTR: " + ptr},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="ip_intel: no data found for " + ip)
    return ModuleResult(findings=findings)
