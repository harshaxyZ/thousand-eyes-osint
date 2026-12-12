"""Domain analysis and DNS intelligence arms.

Passive domain/IP analysis using public APIs — WHOIS, cert transparency,
DNS records, and passive DNS.
"""

from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult

_UA = {"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36"}


def _h(seed: str) -> str:
    return seed.split("@")[0].lower() if "@" in seed else seed.lower()


def _is_domain(h: str) -> bool:
    return bool(re.match(r"^[a-z0-9][a-z0-9\-]*(\.[a-z]{2,})+$", h))


async def crtsh_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """crt.sh certificate transparency log search."""
        h = _h(seed)
        query = h if _is_domain(h) else f"%.{h}.%"
        r = await client.get(
            f"https://crt.sh/?q={query}&output=json",
            headers={"Accept": "application/json"}
        )
        if r.status_code != 200:
            return ModuleResult()
        certs = r.json() or []
        if not certs:
            return ModuleResult()
        # Collect unique domains
        domains = set()
        for c in certs[:20]:
            name = c.get("name_value") or ""
            for d in name.split("\n"):
                d = d.strip().lstrip("*.")
                if d and not d.startswith("?"):
                    domains.add(d)
        if not domains:
            return ModuleResult()
        url = f"https://crt.sh/?q={query}"
        snippet = f"crt.sh: {len(certs)} certs found for {h}"
        if domains:
            sample = list(domains)[:3]
            snippet += f" — domains: {', '.join(sample)}"
        return ModuleResult(findings=[Finding(
            kind="account", source="crtsh_intel",
            title=f"crt.sh cert transparency: {h}",
            url=url,
            snippet=snippet,
            evidence="cert_transparency", tier=2,
            data={"class": "domain", "platform": "crtsh", "value": h,
                  "url": url, "domains": list(domains)[:10]},
        )])
    except Exception:
        return ModuleResult()

async def shodan_host_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Shodan.io host information for IP addresses."""
        h = _h(seed)
        # Only try for IP addresses
        if not re.match(r"^\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}$", h):
            return ModuleResult(skipped="shodan_host_intel: not an IP address")
        url = f"https://www.shodan.io/host/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        # Extract port count
        port_m = re.search(r"(\d+)\s+open\s+ports?", r.text, re.I)
        org_m = re.search(r'"org"\s*:\s*"([^"]+)"', r.text)
        org = org_m.group(1) if org_m else ""
        snippet = f"Shodan host: {h}"
        if port_m:
            snippet += f" — {port_m.group(1)} open ports"
        if org:
            snippet += f" ({org})"
        return ModuleResult(findings=[Finding(
            kind="account", source="shodan_host_intel",
            title=f"Shodan host: {h}",
            url=url,
            snippet=snippet,
            evidence="passive_dns", tier=2,
            data={"class": "domain", "platform": "shodan_host", "value": h,
                  "url": url},
        )])
    except Exception:
        return ModuleResult()

async def virustotal_domain_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """VirusTotal domain reputation (public summary page)."""
        h = _h(seed)
        if not _is_domain(h):
            return ModuleResult(skipped="virustotal_domain_intel: not a domain")
        url = f"https://www.virustotal.com/gui/domain/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        # Look for detection count
        detect_m = re.search(r'"stats"\s*:\s*\{[^}]*"malicious"\s*:\s*(\d+)', r.text)
        snippet = f"VirusTotal domain: {h}"
        if detect_m:
            malicious = int(detect_m.group(1))
            if malicious > 0:
                snippet += f" — {malicious} malicious detections"
            else:
                snippet += " — 0 malicious detections (clean)"
        return ModuleResult(findings=[Finding(
            kind="account", source="virustotal_domain_intel",
            title=f"VirusTotal: {h}",
            url=url,
            snippet=snippet,
            evidence="passive_dns", tier=2,
            data={"class": "domain", "platform": "virustotal", "value": h,
                  "url": url},
        )])
    except Exception:
        return ModuleResult()

async def urlscan_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """urlscan.io website scan history (public search API)."""
        h = _h(seed)
        query = h if _is_domain(h) else f"page.domain:{h}"
        r = await client.get(
            f"https://urlscan.io/api/v1/search/?q={query}&size=5",
            headers={"Accept": "application/json"}
        )
        if r.status_code != 200:
            return ModuleResult()
        d = r.json() or {}
        results = d.get("results", [])
        if not results:
            return ModuleResult()
        total = d.get("total", len(results))
        latest = results[0]
        latest_url = latest.get("result") or f"https://urlscan.io/search/#{h}"
        latest_domain = latest.get("page", {}).get("domain") or h
        snippet = f"urlscan.io: {total} scans of {latest_domain}"
        return ModuleResult(findings=[Finding(
            kind="account", source="urlscan_intel",
            title=f"urlscan.io: {h}",
            url=latest_url,
            snippet=snippet,
            evidence="passive_dns", tier=2,
            data={"class": "domain", "platform": "urlscan", "value": h,
                  "url": latest_url},
        )])
    except Exception:
        return ModuleResult()

async def bgpview_intel(client: Client, seed: str) -> ModuleResult:
    """BGPView ASN and IP prefix intelligence."""
    h = _h(seed)
    # Try as IP or ASN
    if re.match(r"^AS\d+$", h, re.I):
        asn = re.sub(r"^AS", "", h, flags=re.I)
        r = await client.get(
            f"https://api.bgpview.io/asn/{asn}",
            headers={"Accept": "application/json"}
        )
        if r.status_code != 200:
            return ModuleResult()
        d = r.json() or {}
        data = d.get("data") or {}
        name = data.get("name") or h
        description = data.get("description_short") or ""
        url = f"https://bgpview.io/asn/{asn}"
        snippet = f"BGP ASN {asn}: {name}"
        if description:
            snippet += f" — {description[:60]}"
        return ModuleResult(findings=[Finding(
            kind="account", source="bgpview_intel",
            title=f"BGPView ASN: {h}",
            url=url,
            snippet=snippet,
            evidence="passive_dns", tier=2,
            data={"class": "domain", "platform": "bgpview", "value": h,
                  "url": url, "display_name": name},
        )])
    elif re.match(r"^\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}$", h):
        r = await client.get(
            f"https://api.bgpview.io/ip/{h}",
            headers={"Accept": "application/json"}
        )
        if r.status_code != 200:
            return ModuleResult()
        d = r.json() or {}
        data = d.get("data") or {}
        prefixes = data.get("prefixes", [])
        if not prefixes:
            return ModuleResult()
        prefix = prefixes[0]
        asn_name = prefix.get("asn", {}).get("name") or ""
        url = f"https://bgpview.io/ip/{h}"
        snippet = f"BGPView IP: {h}"
        if asn_name:
            snippet += f" — {asn_name}"
        return ModuleResult(findings=[Finding(
            kind="account", source="bgpview_intel",
            title=f"BGPView IP: {h}",
            url=url,
            snippet=snippet,
            evidence="passive_dns", tier=2,
            data={"class": "domain", "platform": "bgpview", "value": h,
                  "url": url},
        )])
    return ModuleResult(skipped="bgpview_intel: not an ASN or IP")

async def who_is_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """who.is WHOIS and domain registration lookup."""
        h = _h(seed)
        if not _is_domain(h):
            return ModuleResult(skipped="who_is_intel: not a domain")
        url = f"https://who.is/whois/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        # Extract registrant name
        reg_m = re.search(r'Registrant Name[:\s]+([A-Z][A-Za-z\s]{3,50})', r.text)
        email_m = re.search(r'Registrant Email[:\s]+([a-z0-9._%+\-]+@[a-z0-9.\-]+\.[a-z]{2,})', r.text, re.I)
        registrar_m = re.search(r'Registrar[:\s]+([A-Z][A-Za-z\s,\.]+)', r.text)
        snippet = f"WHOIS {h}"
        if reg_m:
            snippet += f" — Registrant: {reg_m.group(1).strip()}"
        if registrar_m:
            snippet += f" (via {registrar_m.group(1).strip()[:30]})"
        findings = [Finding(
            kind="account", source="who_is_intel",
            title=f"WHOIS: {h}",
            url=url,
            snippet=snippet,
            evidence="whois", tier=1,
            data={"class": "domain", "platform": "whois", "value": h, "url": url},
        )]
        # If we found a registrant email, emit as a lead
        if email_m:
            from ..models import Finding as F2
            findings.append(F2(
                kind="identity", source="who_is_intel",
                title=f"WHOIS registrant email: {email_m.group(1)}",
                url=url,
                snippet=f"Registrant email from WHOIS of {h}",
                evidence="whois", tier=1,
                emit_lead=("email", email_m.group(1)),
                data={"class": "email", "value": email_m.group(1)},
            ))
        return ModuleResult(findings=findings)
    except Exception:
        return ModuleResult()

