"""IP address deep intelligence — passive geolocation, ASN, reverse DNS, threat intel.

IP address OSINT reveals:
  - Physical location (city, region, country)
  - ISP / hosting provider
  - ASN and organization
  - Reverse DNS hostname (can reveal company!)
  - Threat intelligence (blacklists, TOR exit node, proxy)
  - Associated domains (reverse IP lookup)
  - Open ports (passive, via Shodan-like sources)

Keyless sources:

  1. ipapi.co (free, 1000 req/day):
     GET https://ipapi.co/{ip}/json/
     Returns: ip, city, region, country, postal, timezone, isp, org, asn

  2. ip-api.com (free, 45 req/min):
     GET http://ip-api.com/json/{ip}
     Returns: status, country, region, city, zip, lat, lon, timezone,
              isp, org, as, asname, mobile, proxy, hosting, reverse

  3. ipinfo.io (free tier, 50k/month):
     GET https://ipinfo.io/{ip}/json
     Returns: ip, hostname, city, region, country, loc, org, timezone

  4. InternetDB (Shodan lite, completely free!):
     GET https://internetdb.shodan.io/{ip}
     Returns: ip, hostnames, ports, cpes, tags, vulns
     Shows: open ports, CVEs, hostnames!
     NO rate limit!

  5. AbuseIPDB (requires free API key — skip)

  6. VirusTotal (requires API key — skip)

  7. AlienVault OTX (keyless basic):
     GET https://otx.alienvault.com/api/v1/indicators/IPv4/{ip}/general
     Returns: threat score, reputation, country, ASN, related domains!

  8. IPQualityScore (requires key — skip)

  9. ThreatFox (abuse.ch):
     GET https://threatfox-api.abuse.ch/api/v1/
     POST: {"query": "search_ioc", "search_term": "{ip}"}
     Returns: threat intelligence (keyless!)

  10. MXToolbox blacklist check:
      GET https://mxtoolbox.com/SuperTool.aspx?action=blacklist:{ip}
      (Requires scraping)

  11. BGPView (ASN info):
      GET https://api.bgpview.io/ip/{ip}
      Returns: ip, rir_allocation, country, is_bogon, is_datacenter, ...
      Completely keyless!

  12. RDAP for IP (keyless):
      GET https://rdap.arin.net/registry/ip/{ip}
      Returns: registration, name, org, country

  13. ip-data.net:
      GET https://api.ip-data.net/{ip}

STRATEGY: ip-api.com (best free data) + InternetDB (open ports, vulns) + BGPView (ASN)
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


def _is_private_ip(ip: str) -> bool:
    """Check if IP is in private ranges."""
    private_prefixes = [
        "10.", "192.168.", "172.16.", "172.17.", "172.18.", "172.19.",
        "172.20.", "172.21.", "172.22.", "172.23.", "172.24.", "172.25.",
        "172.26.", "172.27.", "172.28.", "172.29.", "172.30.", "172.31.",
        "127.", "169.254.", "::1", "fc00:", "fd00:", "fe80:",
    ]
    return any(ip.startswith(p) for p in private_prefixes)


async def ip_intel_deep(client: Client, seed: str) -> ModuleResult:
    """IP intel deep: ip-api geolocation, InternetDB open ports/vulns, BGPView ASN."""
    ip = seed.strip()
    # Basic validation
    if not re.match(r'^\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}$', ip) and ':' not in ip:
        return ModuleResult(skipped="ip_intel_deep: not an IP: " + ip)

    if _is_private_ip(ip):
        return ModuleResult(skipped="ip_intel_deep: private IP address: " + ip)

    findings: list[Finding] = []

    # 1. ip-api.com (best free geolocation + ISP)
    try:
        ipapi_data = await client.get_json(
            "http://ip-api.com/json/" + ip,
            params={"fields": "status,country,regionName,city,zip,lat,lon,timezone,isp,org,as,asname,reverse,mobile,proxy,hosting"},
        )
        if isinstance(ipapi_data, dict) and ipapi_data.get("status") == "success":
            city = ipapi_data.get("city") or ""
            region = ipapi_data.get("regionName") or ""
            country = ipapi_data.get("country") or ""
            isp = ipapi_data.get("isp") or ""
            org = ipapi_data.get("org") or ""
            asn = ipapi_data.get("as") or ""
            hostname = ipapi_data.get("reverse") or ""
            is_proxy = ipapi_data.get("proxy") or False
            is_hosting = ipapi_data.get("hosting") or False
            is_mobile = ipapi_data.get("mobile") or False
            lat = ipapi_data.get("lat") or 0
            lon = ipapi_data.get("lon") or 0

            location = ", ".join(x for x in [city, region, country] if x)
            tags = []
            if is_proxy:
                tags.append("PROXY")
            if is_hosting:
                tags.append("DATACENTER")
            if is_mobile:
                tags.append("MOBILE")

            findings.append(Finding(
                kind="signal", source="ip_intel_deep",
                title="IP " + ip + ": " + location
                      + (" [" + ", ".join(tags) + "]" if tags else ""),
                url="https://www.shodan.io/host/" + ip,
                snippet="ip-api: location=" + location + " isp=" + isp
                        + " org=" + org + " lat=" + str(lat) + " lon=" + str(lon),
                evidence="api_check", tier=1,
                data={"class": "geo",
                      "value": "ip=" + ip + " location=" + location
                               + " isp=" + isp + " asn=" + asn},
            ))

            if hostname:
                findings.append(Finding(
                    kind="signal", source="ip_intel_deep",
                    title="IP reverse DNS: " + hostname,
                    url="https://mxtoolbox.com/ReverseLookup.aspx?domain=" + ip,
                    snippet="ip-api: reverse_dns=" + hostname,
                    evidence="api_check", tier=1,
                    data={"class": "news", "value": "hostname=" + hostname},
                ))
    except Exception:
        pass

    # 2. InternetDB (Shodan-lite, open ports + CVEs, NO rate limit)
    try:
        idb_data = await client.get_json(
            "https://internetdb.shodan.io/" + ip,
        )
        if isinstance(idb_data, dict):
            ports = idb_data.get("ports") or []
            hostnames = idb_data.get("hostnames") or []
            cpes = idb_data.get("cpes") or []
            vulns = idb_data.get("vulns") or []
            tags = idb_data.get("tags") or []

            if ports:
                findings.append(Finding(
                    kind="signal", source="ip_intel_deep",
                    title="Open ports on " + ip + ": " + ", ".join(str(p) for p in ports[:6]),
                    url="https://www.shodan.io/host/" + ip,
                    snippet="InternetDB: ports=" + ", ".join(str(p) for p in ports[:8])
                            + (" cpes=" + ", ".join(cpes[:2]) if cpes else ""),
                    evidence="api_check", tier=1,
                    data={"class": "news",
                          "value": "open_ports=" + " ".join(str(p) for p in ports)},
                ))

            if vulns:
                findings.append(Finding(
                    kind="signal", source="ip_intel_deep",
                    title="CVEs on " + ip + ": " + ", ".join(vulns[:3]),
                    url="https://www.shodan.io/host/" + ip,
                    snippet="InternetDB: vulns=" + ", ".join(vulns[:5]),
                    evidence="api_check", tier=1,
                    data={"class": "breach",
                          "value": "cves=" + " ".join(vulns[:5])},
                ))

            for hostname in hostnames[:2]:
                if hostname:
                    findings.append(Finding(
                        kind="signal", source="ip_intel_deep",
                        title="IP hostname: " + hostname,
                        url="https://mxtoolbox.com/ReverseLookup.aspx?domain=" + ip,
                        snippet="InternetDB: hostname=" + hostname,
                        evidence="api_check", tier=1,
                        data={"class": "news", "value": "hostname=" + hostname},
                    ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="ip_intel_deep: no data for IP: " + ip)
    return ModuleResult(findings=findings)
