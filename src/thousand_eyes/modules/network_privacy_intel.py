"""Network privacy and VPN/proxy detection arms.

Checks whether IPs are associated with VPNs, proxies, Tor exit nodes,
and cloud hosting — strictly passive public API lookups.
"""

from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult

_UA = {"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36"}


def _is_ip(seed: str) -> bool:
    return bool(re.match(r"^\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}$", seed))


def _h(seed: str) -> str:
    return seed.split("@")[0].lower() if "@" in seed else seed.lower()


async def ipapi_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """ip-api.com geolocation and ASN lookup (free, no key)."""
        h = _h(seed)
        if not _is_ip(h):
            return ModuleResult(skipped="ipapi_intel: not an IP address")
        r = await client.get(
            f"http://ip-api.com/json/{h}?fields=status,message,country,regionName,city,zip,lat,lon,timezone,isp,org,as,proxy,hosting,query",
            headers={"Accept": "application/json"}
        )
        if r.status_code != 200:
            return ModuleResult()
        d = r.json() or {}
        if d.get("status") != "success":
            return ModuleResult()
        country = d.get("country") or ""
        city = d.get("city") or ""
        isp = d.get("isp") or ""
        org = d.get("org") or ""
        is_proxy = d.get("proxy", False)
        is_hosting = d.get("hosting", False)
        asn = d.get("as") or ""
        url = f"https://ip-api.com/#{h}"
        snippet = f"IP: {h}"
        if city and country:
            snippet += f" — {city}, {country}"
        if isp:
            snippet += f" / {isp}"
        if is_proxy:
            snippet += " ⚠ proxy/VPN detected"
        if is_hosting:
            snippet += " (hosting/datacenter)"
        if asn:
            snippet += f" [{asn[:30]}]"
        return ModuleResult(findings=[Finding(
            kind="account", source="ipapi_intel",
            title=f"IP geoloc: {h}",
            url=url,
            snippet=snippet,
            evidence="passive_dns", tier=1,
            data={"class": "ip", "platform": "ip_api", "value": h,
                  "url": url, "country": country, "city": city,
                  "isp": isp, "is_proxy": is_proxy, "is_hosting": is_hosting},
        )])
    except Exception:
        return ModuleResult()

async def proxycheck_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """ProxyCheck.io VPN/proxy/Tor detection (free tier)."""
        h = _h(seed)
        if not _is_ip(h):
            return ModuleResult(skipped="proxycheck_intel: not an IP")
        r = await client.get(
            f"https://proxycheck.io/v2/{h}?vpn=1&asn=1&risk=1",
            headers={"Accept": "application/json"}
        )
        if r.status_code != 200:
            return ModuleResult()
        d = r.json() or {}
        data = d.get(h) or {}
        if not data:
            return ModuleResult()
        vpn = data.get("vpn") or "no"
        proxy = data.get("proxy") or "no"
        risk = data.get("risk") or 0
        provider = data.get("provider") or data.get("organisation") or ""
        country = data.get("country") or ""
        url = f"https://proxycheck.io/v2/{h}"
        snippet = f"ProxyCheck: {h}"
        if vpn == "yes":
            snippet += " ⚠ VPN confirmed"
        elif proxy == "yes":
            snippet += " ⚠ proxy confirmed"
        else:
            snippet += " clean"
        if risk:
            snippet += f" (risk={risk}%)"
        if provider:
            snippet += f" — {provider}"
        if country:
            snippet += f" / {country}"
        return ModuleResult(findings=[Finding(
            kind="account", source="proxycheck_intel",
            title=f"ProxyCheck: {h}",
            url=url,
            snippet=snippet,
            evidence="passive_dns", tier=1,
            data={"class": "ip", "platform": "proxycheck", "value": h,
                  "url": url, "vpn": vpn, "risk": risk},
        )])
    except Exception:
        return ModuleResult()

async def tor_exit_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Check if IP is a Tor exit node (dan.me.uk/torlist)."""
        h = _h(seed)
        if not _is_ip(h):
            return ModuleResult(skipped="tor_exit_intel: not an IP")
        r = await client.get(
            f"https://check.torproject.org/torbulkexitlist",
            headers=_UA
        )
        if r.status_code != 200 or len(r.text) < 100:
            return ModuleResult()
        # Check if IP is in Tor exit list
        if h in r.text:
            url = f"https://metrics.torproject.org/rs.html#search/{h}"
            return ModuleResult(findings=[Finding(
                kind="breach", source="tor_exit_intel",
                title=f"Tor exit node: {h}",
                url=url,
                snippet=f"⚠ {h} is an active Tor exit node",
                evidence="passive_dns", tier=1,
                data={"class": "ip", "platform": "tor_project", "value": h,
                      "url": url, "is_tor": True},
            )])
        return ModuleResult()
    except Exception:
        return ModuleResult()

async def cloudflare_radar_intel(client: Client, seed: str) -> ModuleResult:
    """Cloudflare Radar ASN intelligence (public API)."""
    h = _h(seed)
    if _is_ip(h):
        # Look up ASN for this IP
        r = await client.get(
            f"https://radar.cloudflare.com/api/v0/entities/ip?ip={h}",
            headers={"Accept": "application/json"}
        )
        if r.status_code != 200:
            return ModuleResult()
        d = r.json() or {}
        result = d.get("result") or {}
        asn = result.get("asn") or {}
        asn_num = asn.get("asn") or ""
        asn_name = asn.get("name") or ""
        country = result.get("country") or ""
        url = f"https://radar.cloudflare.com/traffic/as{asn_num}" if asn_num else f"https://radar.cloudflare.com"
        snippet = f"Cloudflare Radar: {h}"
        if asn_name:
            snippet += f" — ASN {asn_num} ({asn_name})"
        if country:
            snippet += f" / {country}"
        return ModuleResult(findings=[Finding(
            kind="account", source="cloudflare_radar_intel",
            title=f"CF Radar: {h}",
            url=url,
            snippet=snippet,
            evidence="passive_dns", tier=2,
            data={"class": "ip", "platform": "cloudflare_radar", "value": h,
                  "url": url, "asn": str(asn_num)},
        )])
    elif re.match(r"^AS\d+$", h, re.I):
        asn_num = re.sub(r"^AS", "", h, flags=re.I)
        url = f"https://radar.cloudflare.com/traffic/as{asn_num}"
        r = await client.get(
            f"https://radar.cloudflare.com/api/v0/entities/asns/{asn_num}",
            headers={"Accept": "application/json"}
        )
        if r.status_code != 200:
            return ModuleResult()
        d = r.json() or {}
        asn_data = (d.get("result") or {}).get("asn") or {}
        name = asn_data.get("name") or h
        country = asn_data.get("country") or ""
        website = asn_data.get("website") or ""
        snippet = f"CF Radar ASN {asn_num}: {name}"
        if country:
            snippet += f" / {country}"
        return ModuleResult(findings=[Finding(
            kind="account", source="cloudflare_radar_intel",
            title=f"CF Radar ASN: {h}",
            url=url,
            snippet=snippet,
            evidence="passive_dns", tier=2,
            data={"class": "ip", "platform": "cloudflare_radar", "value": h,
                  "url": url, "display_name": name},
        )])
    return ModuleResult(skipped="cloudflare_radar_intel: not IP or ASN")

async def greynoise_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """GreyNoise IP context (community API, keyless)."""
        h = _h(seed)
        if not _is_ip(h):
            return ModuleResult(skipped="greynoise_intel: not an IP")
        r = await client.get(
            f"https://api.greynoise.io/v3/community/{h}",
            headers={"Accept": "application/json",
                     "key": "community"}
        )
        if r.status_code != 200:
            return ModuleResult()
        d = r.json() or {}
        noise = d.get("noise", False)
        riot = d.get("riot", False)
        classification = d.get("classification") or ""
        name = d.get("name") or ""
        url = d.get("link") or f"https://viz.greynoise.io/ip/{h}"
        snippet = f"GreyNoise: {h}"
        if riot:
            snippet += " (benign business service)"
        elif noise:
            snippet += f" ⚠ internet scanner"
            if classification:
                snippet += f" ({classification})"
        else:
            snippet += " not observed"
        if name:
            snippet += f" — {name}"
        return ModuleResult(findings=[Finding(
            kind="account", source="greynoise_intel",
            title=f"GreyNoise: {h}",
            url=url,
            snippet=snippet,
            evidence="passive_dns", tier=1,
            data={"class": "ip", "platform": "greynoise", "value": h,
                  "url": url, "noise": noise, "riot": riot},
        )])
    except Exception:
        return ModuleResult()

async def ipwhois_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """ipwhois.io IP intelligence (free, no key required)."""
        h = _h(seed)
        if not _is_ip(h):
            return ModuleResult(skipped="ipwhois_intel: not an IP")
        r = await client.get(
            f"https://ipwhois.app/json/{h}",
            headers={"Accept": "application/json"}
        )
        if r.status_code != 200:
            return ModuleResult()
        d = r.json() or {}
        if not d.get("success", True):
            return ModuleResult()
        country = d.get("country") or ""
        region = d.get("region") or ""
        city = d.get("city") or ""
        isp = d.get("isp") or ""
        org = d.get("org") or ""
        asn = d.get("asn") or ""
        url = f"https://ipwhois.app/json/{h}"
        snippet = f"IPWhois: {h}"
        if city and country:
            snippet += f" — {city}, {country}"
        if isp:
            snippet += f" / {isp}"
        if asn:
            snippet += f" [{asn}]"
        return ModuleResult(findings=[Finding(
            kind="account", source="ipwhois_intel",
            title=f"IPWhois: {h}",
            url=url,
            snippet=snippet,
            evidence="passive_dns", tier=2,
            data={"class": "ip", "platform": "ipwhois", "value": h,
                  "url": url, "country": country, "isp": isp},
        )])
    except Exception:
        return ModuleResult()

