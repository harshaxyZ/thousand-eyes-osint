"""IP geolocation deep — multiple providers, ASN, reverse DNS, threat intel.

IP addresses reveal:
  - ISP / hosting provider (is this a residential IP or a VPS?)
  - Country, region, city (approximate)
  - ASN (Autonomous System Number): who owns the IP block
  - Reverse DNS (PTR record): often reveals hostname/domain
  - Threat intel: Tor exit node, known proxy, datacenter

Sources (all keyless):
  1. ip-api.com (keyless, 45 req/min):
     GET http://ip-api.com/json/{ip}?fields=status,message,country,regionName,
         city,zip,lat,lon,timezone,isp,org,as,reverse,mobile,proxy,hosting,query
  2. ipinfo.io (keyless basic):
     GET https://ipinfo.io/{ip}/json
  3. ipwhois.io (keyless):
     GET https://ipwhois.io/json/{ip}
  4. AbuseIPDB community check:
     GET https://www.abuseipdb.com/check/{ip} (scrape; API needs key)
  5. Shodan InternetDB (already in domain_threat_intel but also works for direct IPs)
     GET https://internetdb.shodan.io/{ip}
  6. BGP.tools host lookup:
     GET https://bgp.tools/prefix/{ip}
  7. RIPE NCC Whois API:
     GET https://stat.ripe.net/data/whois/data.json?resource={ip}
     Returns: abuse contact, org, country

IP context changes everything:
  - Datacenter IP → server/hosting → website/domain pivot
  - Residential IP → person's home ISP → geo intel
  - Mobile IP → carrier + rough location
  - Tor exit → anonymous browsing (but still tells you they use Tor)
"""
from __future__ import annotations

import re

from ..http import Client, describe
from ..models import Finding, ModuleResult


async def ip_geolocation(client: Client, seed: str) -> ModuleResult:
    """Deep IP geolocation + ASN + threat intel."""
    ip = seed.strip()
    # Validate IP format
    if not re.match(r'^\d{1,3}(\.\d{1,3}){3}$', ip):
        return ModuleResult(skipped="ip_geolocation: not an IPv4 address: " + ip[:30])

    findings: list[Finding] = []

    # 1. ip-api.com (rich keyless data, includes ISP/mobile/proxy flags)
    try:
        ipapi_data = await client.get_json(
            "http://ip-api.com/json/" + ip,
            params={
                "fields": "status,country,regionName,city,zip,lat,lon,timezone,isp,org,as,reverse,mobile,proxy,hosting"
            },
            timeout=4.0,
        )
        if isinstance(ipapi_data, dict) and ipapi_data.get("status") == "success":
            country = ipapi_data.get("country") or ""
            region = ipapi_data.get("regionName") or ""
            city = ipapi_data.get("city") or ""
            isp = ipapi_data.get("isp") or ""
            org = ipapi_data.get("org") or ""
            asn = ipapi_data.get("as") or ""
            rdns = ipapi_data.get("reverse") or ""
            tz = ipapi_data.get("timezone") or ""
            is_mobile = bool(ipapi_data.get("mobile"))
            is_proxy = bool(ipapi_data.get("proxy"))
            is_hosting = bool(ipapi_data.get("hosting"))

            location = ", ".join(filter(None, [city, region, country]))
            ip_type = ("mobile" if is_mobile else
                       "proxy/VPN" if is_proxy else
                       "datacenter/hosting" if is_hosting else
                       "residential")

            findings.append(Finding(
                kind="identity", source="ip_geolocation",
                title="IP " + ip + ": " + location + " [" + ip_type + "]"
                      + (" " + isp if isp else ""),
                url="https://www.ip-adress.com/ip-address/" + ip,
                snippet="ip-api: " + ip + " country=" + country + " city=" + city
                        + " isp=" + isp + " org=" + org + " type=" + ip_type
                        + " tz=" + tz,
                evidence="profile_page", tier=1,
                data={"class": "geo",
                      "value": ip + "=" + location + " ISP=" + isp + " type=" + ip_type},
            ))

            if location:
                findings.append(Finding(
                    kind="identity", source="ip_geolocation",
                    title="IP geo: " + location,
                    url="https://www.ip-adress.com/ip-address/" + ip,
                    snippet="IP " + ip + " geolocates to " + location + " tz=" + tz,
                    evidence="profile_page", tier=1,
                    data={"class": "geo", "value": location},
                ))

            if asn:
                findings.append(Finding(
                    kind="signal", source="ip_geolocation",
                    title="ASN: " + asn[:60],
                    url="https://bgp.tools/asn/" + re.sub(r'[^0-9]', '', asn.split()[0]),
                    snippet="IP " + ip + " ASN=" + asn + " org=" + org,
                    evidence="profile_page", tier=2,
                    data={"class": "metric", "value": "asn=" + asn},
                ))

            if rdns and rdns != ip:
                findings.append(Finding(
                    kind="signal", source="ip_geolocation",
                    title="Reverse DNS: " + rdns,
                    url="https://dnschecker.org/#PTR/" + ip.split(".")[::-1].__class__(
                        reversed(ip.split(".")))[-1] if "." in ip else ip,
                    snippet="PTR record: " + ip + " → " + rdns,
                    evidence="profile_page", tier=2,
                    data={"class": "domain", "value": rdns},
                ))
    except Exception:
        pass

    # 2. RIPE stat for European IPs (abuse contact, org info)
    try:
        ripe_data = await client.get_json(
            "https://stat.ripe.net/data/whois/data.json",
            params={"resource": ip},
            timeout=4.0,
        )
        if isinstance(ripe_data, dict) and ripe_data.get("status") == "ok":
            records = (ripe_data.get("data") or {}).get("records") or []
            for record_group in records[:2]:
                for entry in (record_group if isinstance(record_group, list) else []):
                    key = (entry.get("key") or "").lower()
                    value = (entry.get("value") or "").strip()
                    if key == "abuse-mailbox" and "@" in value:
                        findings.append(Finding(
                            kind="signal", source="ip_geolocation",
                            title="RIPE abuse contact: " + value,
                            url="https://stat.ripe.net/resource/" + ip,
                            snippet="RIPE NCC abuse-mailbox=" + value + " for " + ip,
                            evidence="profile_page", tier=2,
                            data={"class": "metric", "value": "abuse_contact=" + value},
                        ))
                        break
    except Exception:
        pass

    # 3. Shodan InternetDB (open ports + CVEs for this IP)
    try:
        shodan_data = await client.get_json(
            "https://internetdb.shodan.io/" + ip,
            timeout=3.0,
        )
        if isinstance(shodan_data, dict) and shodan_data.get("ip"):
            ports = shodan_data.get("ports") or []
            vulns = shodan_data.get("vulns") or []
            hostnames = shodan_data.get("hostnames") or []
            if ports:
                findings.append(Finding(
                    kind="signal", source="ip_geolocation",
                    title="Shodan: " + ip + " open ports=" + ",".join(str(p) for p in ports[:6])
                          + (" CVEs=" + str(len(vulns)) if vulns else ""),
                    url="https://www.shodan.io/host/" + ip,
                    snippet="Shodan InternetDB: ports=" + str(ports[:6]) + " vulns=" + str(vulns[:3]),
                    evidence="profile_page", tier=2 if not vulns else 1,
                    data={"class": "metric",
                          "value": "open_ports=" + str(len(ports))
                                   + ("&cves=" + str(len(vulns)) if vulns else "")},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="ip_geolocation: no data for IP: " + ip)
    return ModuleResult(findings=findings)
