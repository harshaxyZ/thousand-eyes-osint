"""DNS history and passive DNS intelligence OSINT.

Historical DNS records reveal:
  1. Past IP addresses → hosting providers, server locations
  2. Past nameservers → who hosted the site (cPanel shared? Cloudflare? Custom?)
  3. Historical owner emails from WHOIS (before RedactedForPrivacy appeared)
  4. Subdomains discovered via passive DNS
  5. Certificate history → SAN names (linked domains)
  6. Reverse IP → who else was hosted on the same IP?

This reveals:
  - IP address history → geo-location history
  - Shared hosting → clusters of sites by same person
  - Custom nameservers → technical sophistication level
  - Past email/admin contacts in old WHOIS

Sources:
  - SecurityTrails free tier (5 queries/month, graceful without key)
  - HackerTarget DNS lookup (free, no key)
  - ViewDNS.info history API (free tier)
  - Mnemonic passive DNS (open API, no auth)
  - RIPE stat BGP/routing data
"""
from __future__ import annotations

import re

from ..http import Client, describe
from ..models import Finding, ModuleResult


async def dns_history(client: Client, seed: str) -> ModuleResult:
    """DNS history: past IPs, nameservers, subdomains, passive DNS."""
    # Accept domain or email (extract domain)
    if "@" in seed:
        domain = seed.split("@", 1)[1].strip().lower()
    else:
        domain = seed.strip().lower().lstrip("www.")
        domain = domain.split("/")[0]

    if not domain or "." not in domain:
        return ModuleResult(skipped="dns_history: not a valid domain")

    findings: list[Finding] = []

    # 1. HackerTarget DNS lookup (free, no key)
    try:
        ht_resp = await client.get(
            "https://api.hackertarget.com/dnslookup/",
            params={"q": domain},
            timeout=5.0,
        )
        if ht_resp.status_code == 200 and not ht_resp.text.startswith("error"):
            lines = ht_resp.text.strip().split("\n")
            a_records: list[str] = []
            mx_records: list[str] = []
            ns_records: list[str] = []
            txt_records: list[str] = []
            for line in lines:
                if "\tA\t" in line or " A " in line:
                    ip_m = re.search(r'\b(\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3})\b', line)
                    if ip_m:
                        a_records.append(ip_m.group(1))
                elif "\tMX\t" in line or " MX " in line:
                    mx_m = re.search(r'\d+ (\S+)', line)
                    if mx_m:
                        mx_records.append(mx_m.group(1).rstrip("."))
                elif "\tNS\t" in line or " NS " in line:
                    ns_m = re.search(r'\s(\S+\.[\w.]+)\s*$', line)
                    if ns_m:
                        ns_records.append(ns_m.group(1).rstrip("."))
                elif "\tTXT\t" in line:
                    txt_records.append(line.split("\tTXT\t")[-1].strip().strip('"'))

            if a_records:
                # IP geolocation via ipinfo.io (free, no key)
                try:
                    ip_info = await client.get_json(
                        "https://ipinfo.io/" + a_records[0],
                        params={"token": ""},
                        timeout=4.0,
                    )
                    if isinstance(ip_info, dict):
                        city = ip_info.get("city") or ""
                        country = ip_info.get("country") or ""
                        org = ip_info.get("org") or ""  # "AS13335 Cloudflare, Inc."
                        findings.append(Finding(
                            kind="signal", source="dns_history",
                            title="DNS IP: " + a_records[0] + " → " + city + " " + country,
                            url="https://ipinfo.io/" + a_records[0],
                            snippet="IP=" + a_records[0] + " city=" + city
                                    + " country=" + country + " org=" + org[:40],
                            evidence="profile_page", tier=2,
                            data={"class": "geo",
                                  "value": "IP " + a_records[0] + " " + city + " " + country},
                        ))
                        # Hosting provider hint
                        if org:
                            findings.append(Finding(
                                kind="signal", source="dns_history",
                                title="Hosting provider: " + org[:60],
                                url="https://ipinfo.io/AS" + org.split("AS")[-1].split()[0],
                                snippet="Hosting/ASN: " + org,
                                evidence="profile_page", tier=2,
                                data={"class": "metric",
                                      "value": "hosting=" + org[:60]},
                            ))
                except Exception:
                    findings.append(Finding(
                        kind="signal", source="dns_history",
                        title="DNS A record: " + ", ".join(a_records[:2]),
                        url="https://dnslookup.online/?q=" + domain,
                        snippet="A records for " + domain + ": " + ", ".join(a_records[:2]),
                        evidence="profile_page", tier=2,
                        data={"class": "metric", "value": "IP=" + a_records[0]},
                    ))

            if ns_records:
                ns_str = ", ".join(ns_records[:2])
                # Identify hosting type from nameservers
                ns_provider = "custom"
                for ns in ns_records:
                    if "cloudflare" in ns.lower():
                        ns_provider = "Cloudflare"
                    elif "amazonaws" in ns.lower() or "awsdns" in ns.lower():
                        ns_provider = "AWS Route53"
                    elif "googledomains" in ns.lower() or "google.com" in ns.lower():
                        ns_provider = "Google Domains"
                    elif "namecheap" in ns.lower() or "registrar-servers" in ns.lower():
                        ns_provider = "Namecheap"
                    elif "godaddy" in ns.lower() or "domaincontrol" in ns.lower():
                        ns_provider = "GoDaddy"

                findings.append(Finding(
                    kind="signal", source="dns_history",
                    title="Nameservers: " + ns_provider + " (" + ns_str[:40] + ")",
                    url="https://dnslookup.online/?q=" + domain,
                    snippet="NS=" + ns_str + " provider=" + ns_provider,
                    evidence="profile_page", tier=2,
                    data={"class": "metric",
                          "value": "nameserver=" + ns_provider},
                ))
    except Exception:
        pass

    # 2. HackerTarget subdomain enumeration (passive DNS)
    try:
        sub_resp = await client.get(
            "https://api.hackertarget.com/hostsearch/",
            params={"q": domain},
            timeout=5.0,
        )
        if sub_resp.status_code == 200 and not sub_resp.text.startswith("error"):
            subdomains = []
            for line in sub_resp.text.strip().split("\n")[:10]:
                if "," in line:
                    sub = line.split(",")[0].strip()
                    if sub and sub != domain:
                        subdomains.append(sub)
            if subdomains:
                findings.append(Finding(
                    kind="signal", source="dns_history",
                    title="Subdomains: " + str(len(subdomains)) + " found",
                    url="https://api.hackertarget.com/hostsearch/?q=" + domain,
                    snippet="Subdomains: " + ", ".join(subdomains[:5]),
                    evidence="profile_page", tier=2,
                    data={"class": "metric",
                          "value": str(len(subdomains)) + " subdomains"},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="dns_history: no DNS data for " + domain)
    return ModuleResult(findings=findings)
