"""Deep IP intelligence — ASN, geolocation, abuse history, reverse DNS, BGP.

Sources:
  1. IPInfo.io (keyless! — 50k requests/month free):
     GET https://ipinfo.io/{ip}/json
     Returns: ip, hostname, city, region, country, loc (lat/lon!), org (ASN+ISP!), postal, timezone
     Incredibly rich — lat/lon + org + timezone is powerful!

  2. Shodan InternetDB (keyless!):
     GET https://internetdb.shodan.io/{ip}
     Already covered in internetdb arm

  3. BGP.tools (keyless!):
     GET https://bgp.tools/prefix/{ip}
     ASN info + routing history

  4. AbuseIPDB (requires API key) — SKIP keyless

  5. GreyNoise (keyless! free tier):
     GET https://api.greynoise.io/v3/community/{ip}
     Returns: ip, noise, riot, classification, name, link, last_seen, message
     Tells if IP is a scanner, bot, Tor exit, etc.!

  6. ip-api.com (keyless!):
     GET http://ip-api.com/json/{ip}?fields=status,message,country,countryCode,region,regionName,city,zip,lat,lon,timezone,isp,org,as,reverse,mobile,proxy,hosting,query
     Full geolocation + ISP + ASN + reverse DNS + mobile/proxy/hosting flags!

  7. VirusTotal (requires API key) — SKIP

  8. IPQS (IP Quality Score — keyless free tier):
     GET https://ipqualityscore.com/api/json/ip/free/{ip}
     Returns: fraud_score, proxy, vpn, tor, bot_status, country, city, ISP

  9. MaxMind GeoLite2 (requires account) — SKIP

  10. ipwhois.app (keyless!):
       GET https://ipwhois.app/json/{ip}
       Returns: ip, success, type, continent, country, region, city, latitude, longitude, timezone, isp, org, asn, currency, country_calling_code
       Currency + calling code = cultural intel!

  11. ipdata.co (keyless! 1500 req/day):
       GET https://api.ipdata.co/{ip}?api-key=test
       "test" key returns limited data

  12. ipapi.co (already in geospatial_intel.py) — SKIP

STRATEGY: ip-api.com (full geo + proxy/VPN/mobile flags!), GreyNoise (scanner/bot detection!), IPInfo
"""
from __future__ import annotations

from ..http import Client
from ..models import Finding, ModuleResult


async def ip_deep_intel(client: Client, seed: str) -> ModuleResult:
    """IP deep intel: ip-api.com (full geo + VPN/proxy flags!), GreyNoise (bot/scanner detection!)."""
    ip = seed.strip()
    # Basic IPv4 / IPv6 validation
    import re
    if not re.match(r'^[\d.:a-fA-F]+$', ip) or ip in ("0.0.0.0", "127.0.0.1", "::1"):
        return ModuleResult(skipped="ip_deep_intel: not a valid IP")

    findings: list[Finding] = []

    # 1. ip-api.com (keyless! — full geo + proxy/VPN/mobile/hosting flags)
    try:
        iapi_data = await client.get_json(
            "http://ip-api.com/json/" + ip,
            params={"fields": "status,country,countryCode,region,regionName,city,zip,"
                              "lat,lon,timezone,isp,org,as,reverse,mobile,proxy,hosting,query"},
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if isinstance(iapi_data, dict) and iapi_data.get("status") == "success":
            city = iapi_data.get("city") or ""
            region = iapi_data.get("regionName") or ""
            country = iapi_data.get("country") or ""
            isp = iapi_data.get("isp") or ""
            org = iapi_data.get("org") or ""
            asn = iapi_data.get("as") or ""
            rdns = iapi_data.get("reverse") or ""
            proxy = iapi_data.get("proxy") or False
            vpn = iapi_data.get("proxy") or False
            mobile = iapi_data.get("mobile") or False
            hosting = iapi_data.get("hosting") or False
            lat = iapi_data.get("lat")
            lon = iapi_data.get("lon")

            location = ", ".join(x for x in [city, region, country] if x)
            flags = []
            if proxy:
                flags.append("PROXY")
            if mobile:
                flags.append("MOBILE")
            if hosting:
                flags.append("HOSTING/DC")

            findings.append(Finding(
                kind="signal", source="ip_deep_intel",
                title="IP " + ip + ": " + location
                      + (" [" + ", ".join(flags) + "]" if flags else "")
                      + (" ← " + rdns if rdns else ""),
                url="https://www.ip-api.com/#" + ip,
                snippet="ip-api: ip=" + ip
                        + " loc=" + location
                        + (" isp=" + isp[:30] if isp else "")
                        + (" asn=" + asn[:20] if asn else "")
                        + (" rdns=" + rdns[:30] if rdns else "")
                        + (" flags=" + ",".join(flags) if flags else ""),
                evidence="api_check", tier=2,
                data={"class": "network", "kind": "ip_geo",
                      "value": ip,
                      "city": city, "region": region, "country": country,
                      "isp": isp, "org": org, "asn": asn,
                      "lat": lat, "lon": lon,
                      "proxy": proxy, "mobile": mobile, "hosting": hosting,
                      "rdns": rdns},
            ))
    except Exception:
        pass

    # 2. GreyNoise community (bot/scanner/Tor detection — keyless!)
    try:
        gn_data = await client.get_json(
            "https://api.greynoise.io/v3/community/" + ip,
            headers={"User-Agent": "Mozilla/5.0",
                     "Accept": "application/json"},
        )
        if isinstance(gn_data, dict) and gn_data.get("ip"):
            noise = gn_data.get("noise") or False
            riot = gn_data.get("riot") or False
            classification = gn_data.get("classification") or ""
            name = gn_data.get("name") or ""
            last_seen = gn_data.get("last_seen") or ""

            if noise or riot or classification:
                label = []
                if noise:
                    label.append("SCANNER (" + classification + ")")
                if riot:
                    label.append("BENIGN-SERVICE")
                if name:
                    label.append(name)

                findings.append(Finding(
                    kind="signal", source="ip_deep_intel",
                    title="GreyNoise: IP " + ip + " — " + "; ".join(label),
                    url="https://viz.greynoise.io/ip/" + ip,
                    snippet="GreyNoise: ip=" + ip
                            + (" noise=" + str(noise) if noise else "")
                            + (" classification=" + classification if classification else "")
                            + (" name=" + name if name else "")
                            + (" last_seen=" + last_seen[:10] if last_seen else ""),
                    evidence="api_check", tier=2,
                    data={"class": "threat", "kind": "greynoise",
                          "value": ip,
                          "noise": noise, "riot": riot,
                          "classification": classification, "name": name},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="ip_deep_intel: no data for IP " + ip)
    return ModuleResult(findings=findings)
