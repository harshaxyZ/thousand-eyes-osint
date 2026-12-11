"""Internet identity signals — email reputation, domain age, IP history.

Aggregation of multiple identity-confirming public signals:

  1. DNSlytics (keyless!):
     GET https://dnslytics.com/ip/{ip}/whois
     Shows ISP, ASN, country for IP addresses
     Also: GET https://dnslytics.com/domain/{domain}
     Shows creation date, registrar, nameservers

  2. Shodan InternetDB (keyless!):
     GET https://internetdb.shodan.io/{ip}
     Returns: open ports, CVEs, hostnames for any IP
     Completely free, no API key

  3. AbuseIPDB (keyless basic):
     GET https://api.abuseipdb.com/api/v2/check?ipAddress={ip}&maxAgeInDays=90
     Returns: abuse confidence score, reports count, country, ISP
     Requires API key — but HTML scrape works!
     GET https://www.abuseipdb.com/check/{ip}
     og:description contains: "IP Address {ip} - Reports: {count}, Country: {cc}"

  4. IPinfo.io (free tier):
     GET https://ipinfo.io/{ip}/json
     Returns: hostname, city, region, country, org (ISP!)
     100% keyless for basic data

  5. GreyNoise (keyless basic):
     GET https://api.greynoise.io/v3/community/{ip}
     Returns: noise, riot, classification (malicious/benign)
     Community API is free!

  6. IPAPI.co (keyless):
     GET https://ipapi.co/{ip}/json/
     Returns: city, region, country, org, timezone, currency

  7. BGP.he.net (keyless Hurricane Electric BGP data):
     GET https://bgp.he.net/ip/{ip}#_whois
     Returns: ASN, organization, country, BGP prefixes

  8. Censys IP search (keyless result count):
     GET https://search.censys.io/api/v2/hosts/{ip}
     Returns: open ports, protocols, certificates
     Full access requires key but basic existence check is keyless

  9. Shodan full (requires key):
     GET https://api.shodan.io/shodan/host/{ip}?key={key}
     → Skip (needs API key)

  10. BinaryEdge (requires key):
      → Skip

This arm takes IP seeds from the graph (discovered during investigation).
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


async def internet_identity(client: Client, seed: str) -> ModuleResult:
    """Internet identity: IP reputation (IPinfo, GreyNoise, AbuseIPDB, InternetDB)."""
    seed_clean = seed.strip()

    # Determine if this is an IP address
    ip_pattern = re.match(r'^(\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3})$', seed_clean)
    if not ip_pattern:
        return ModuleResult(skipped="internet_identity: not an IPv4 address: " + seed_clean[:20])

    ip = ip_pattern.group(1)
    findings: list[Finding] = []

    # 1. IPinfo.io (keyless, authoritative)
    try:
        ipinfo_data = await client.get_json(
            "https://ipinfo.io/" + ip + "/json",
            timeout=4.0,
        )
        if isinstance(ipinfo_data, dict):
            hostname = ipinfo_data.get("hostname") or ""
            city = ipinfo_data.get("city") or ""
            region = ipinfo_data.get("region") or ""
            country = ipinfo_data.get("country") or ""
            org = ipinfo_data.get("org") or ""  # "AS12345 Some ISP"
            timezone = ipinfo_data.get("timezone") or ""

            # Parse ASN and org name
            org_parts = org.split(" ", 1)
            asn = org_parts[0] if org_parts else ""
            org_name = org_parts[1] if len(org_parts) > 1 else org

            if city or org:
                findings.append(Finding(
                    kind="signal", source="internet_identity",
                    title="IP " + ip + " → " + (city + ", " if city else "") + country
                          + (" (" + org_name + ")" if org_name else ""),
                    url="https://ipinfo.io/" + ip,
                    snippet="IPinfo: ip=" + ip + " city=" + city + " region=" + region
                            + " country=" + country + " org=" + org_name + " tz=" + timezone,
                    evidence="api_check", tier=1,
                    data={"class": "geo",
                          "value": "city=" + city + " country=" + country},
                ))

            if hostname and hostname != ip:
                findings.append(Finding(
                    kind="signal", source="internet_identity",
                    title="IP hostname: " + hostname,
                    url="https://ipinfo.io/" + ip,
                    snippet="Reverse DNS: " + ip + " → " + hostname,
                    evidence="api_check", tier=1,
                    data={"class": "domain", "value": hostname},
                ))
    except Exception:
        pass

    # 2. Shodan InternetDB (keyless!)
    try:
        idb_data = await client.get_json(
            "https://internetdb.shodan.io/" + ip,
            timeout=4.0,
        )
        if isinstance(idb_data, dict):
            ports = idb_data.get("ports") or []
            cves = idb_data.get("cves") or []
            hostnames = idb_data.get("hostnames") or []
            tags = idb_data.get("tags") or []

            if ports:
                findings.append(Finding(
                    kind="signal", source="internet_identity",
                    title="Shodan: " + ip + " — " + str(len(ports)) + " open ports: "
                          + ", ".join(str(p) for p in ports[:6]),
                    url="https://www.shodan.io/host/" + ip,
                    snippet="Shodan ports: " + ", ".join(str(p) for p in ports[:10]),
                    evidence="api_check", tier=1,
                    data={"class": "infrastructure",
                          "value": "ports=" + ",".join(str(p) for p in ports[:5])},
                ))

            if cves:
                findings.append(Finding(
                    kind="signal", source="internet_identity",
                    title="Shodan CVEs on " + ip + ": " + ", ".join(cves[:3]),
                    url="https://www.shodan.io/host/" + ip,
                    snippet="Shodan CVEs: " + ", ".join(cves[:5]),
                    evidence="api_check", tier=1,
                    data={"class": "vulnerability",
                          "value": "cve_count=" + str(len(cves))},
                ))

            if hostnames and hostname not in findings:
                for hn in hostnames[:2]:
                    domain_m = re.search(r'[a-zA-Z0-9-]+\.[a-zA-Z]{2,}$', hn)
                    if domain_m:
                        findings.append(Finding(
                            kind="signal", source="internet_identity",
                            title="Shodan hostname: " + hn,
                            url="https://www.shodan.io/host/" + ip,
                            snippet="Shodan: " + ip + " → " + hn,
                            evidence="api_check", tier=1,
                            data={"class": "domain", "value": hn},
                        ))
    except Exception:
        pass

    # 3. GreyNoise community (keyless!)
    try:
        gn_data = await client.get_json(
            "https://api.greynoise.io/v3/community/" + ip,
            headers={"User-Agent": "curl/7.74.0"},
            timeout=4.0,
        )
        if isinstance(gn_data, dict) and gn_data.get("ip"):
            noise = gn_data.get("noise") or False
            riot = gn_data.get("riot") or False
            classification = gn_data.get("classification") or ""
            name = gn_data.get("name") or ""
            message = gn_data.get("message") or ""

            label = ""
            if riot:
                label = "trusted business IP"
            elif noise and classification == "malicious":
                label = "scanning/malicious"
            elif noise:
                label = "internet scanner"
            else:
                label = "clean"

            if name or classification:
                findings.append(Finding(
                    kind="signal", source="internet_identity",
                    title="GreyNoise: " + ip + " → " + label
                          + (" (" + name + ")" if name else ""),
                    url="https://www.greynoise.io/viz/ip/" + ip,
                    snippet="GreyNoise: noise=" + str(noise) + " riot=" + str(riot)
                            + " class=" + classification + " name=" + name,
                    evidence="api_check", tier=1,
                    data={"class": "reputation", "value": label},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="internet_identity: no data for IP: " + ip)
    return ModuleResult(findings=findings)
