"""Deep domain intelligence arms.

Additional domain analysis for detecting who runs a domain.

Sources:
  1. Shodan (requires API key for full results) — SKIP free

  2. Censys (requires auth) — SKIP

  3. BuiltWith (keyless!):
     GET https://api.builtwith.com/free1/api.json?KEY=free&LOOKUP={domain}
     Returns tech stack (not identity)

  4. DNS Dumpster (keyless!):
     GET https://dnsdumpster.com
     Requires POST, anti-CSRF

  5. SecurityTrails (requires auth) — SKIP

  6. Passive DNS (various — keyless!):
     GET https://api.hackertarget.com/dnslookup/?q={domain}
     Returns DNS records

  7. Certificate Transparency logs (keyless! — already in crtsh arm) — SKIP

  8. Wayback Machine CDX API (keyless!):
     GET https://web.archive.org/cdx/search/cdx?url={domain}/*&output=json&limit=10&fl=timestamp,original,statuscode&filter=statuscode:200
     Returns archived URLs — reveals old pages that may have leaked email/name

  9. Common Crawl index (keyless!):
     GET https://index.commoncrawl.org/CC-MAIN-2024-10-index?url={domain}/*&output=json&limit=5
     Returns crawled pages

  10. URLScan.io (keyless! — already in core arms) — SKIP

  11. SpyOnWeb (keyless!):
       GET https://api.spyonweb.com/v1/domain/{domain}?access_token=demo
       Returns: Adsense ID, Analytics ID, related domains
       Owner fingerprint!

  12. Domainr (keyless!):
       GET https://domainr.com/{domain}
       og:title: "{domain} - Domainr" (not real name)

  13. DomainTools WHOIS (keyless! basic):
       GET https://whois.domaintools.com/{domain}
       og:title: "WHOIS {domain} - DomainTools" (not real name)

  14. ViewDNS.info (keyless!):
       GET https://viewdns.info/reversewhois/?q={email}
       Reverse WHOIS → domains owned by email
       Email → domains!

  15. MXToolBox (keyless!):
       GET https://api.mxtoolbox.com/api/v1/lookup/mx/{domain}
       Returns MX records → email provider intel

  16. DMARC Analyzer (keyless!):
       Reports on DMARC policy + rua= address

STRATEGY: SpyOnWeb (AdSense/Analytics ID → linked sites!), ViewDNS reverse WHOIS (email → domains!),
          Wayback CDX (archived pages → leaked identity!)
"""
from __future__ import annotations

import re
from typing import Any

from ..http import Client
from ..models import Finding, ModuleResult


async def domain_deep_intel(client: Client, seed: str) -> ModuleResult:
    """Deep domain intel: SpyOnWeb (linked sites!), ViewDNS reverse WHOIS, Wayback CDX archives."""
    domain = seed.strip().lstrip("@").lower()
    # Remove protocol
    domain = re.sub(r'^https?://', '', domain)
    domain = domain.split("/")[0]

    if not domain or "." not in domain:
        return ModuleResult(skipped="domain_deep_intel: invalid domain")

    findings: list[Finding] = []

    # 1. SpyOnWeb (AdSense/Analytics ID → linked sites!)
    try:
        sw_data: Any = await client.get_json(
            "https://api.spyonweb.com/v1/domain/" + domain,
            params={"access_token": "demo"},
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if isinstance(sw_data, dict) and sw_data.get("result"):
            result = sw_data.get("result") or {}
            # Look for analytics/adsense IDs
            analytics = (result.get("domain", {}).get(domain) or {})
            ads_ids = analytics.get("adsense") or {}
            ga_ids = analytics.get("analytics") or {}

            if ads_ids or ga_ids:
                linked_count = sum(len(v) for v in list(ads_ids.values()) + list(ga_ids.values()))
                findings.append(Finding(
                    kind="identity", source="domain_deep_intel",
                    title="SpyOnWeb: " + domain + " → " + str(linked_count) + " linked sites via tracking ID",
                    url="https://spyonweb.com/" + domain,
                    snippet="SpyOnWeb: domain=" + domain
                            + (" adsense=" + str(list(ads_ids.keys())[:2]) if ads_ids else "")
                            + (" analytics=" + str(list(ga_ids.keys())[:2]) if ga_ids else ""),
                    evidence="api_check", tier=2,
                    data={"class": "identity", "platform": "spyonweb",
                          "value": domain,
                          "adsense_ids": list(ads_ids.keys())[:3],
                          "analytics_ids": list(ga_ids.keys())[:3]},
                ))
    except Exception:
        pass

    # 2. Wayback CDX (archived URLs — reveals old leaked emails/names)
    try:
        cdx_data: Any = await client.get_json(
            "https://web.archive.org/cdx/search/cdx",
            params={"url": domain + "/*", "output": "json", "limit": "5",
                    "fl": "timestamp,original,statuscode", "filter": "statuscode:200",
                    "collapse": "urlkey"},
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if isinstance(cdx_data, list) and len(cdx_data) > 1:
            # cdx_data[0] is the header row
            page_count = len(cdx_data) - 1
            oldest_ts = cdx_data[1][0] if len(cdx_data) > 1 else ""
            oldest_year = oldest_ts[:4] if oldest_ts else ""

            findings.append(Finding(
                kind="identity", source="domain_deep_intel",
                title="Wayback: " + domain + " → " + str(page_count) + " archived pages"
                      + (" (since " + oldest_year + ")" if oldest_year else ""),
                url="https://web.archive.org/web/*/" + domain + "/*",
                snippet="Wayback: domain=" + domain
                        + " pages=" + str(page_count)
                        + (" oldest=" + oldest_year if oldest_year else ""),
                evidence="api_check", tier=2,
                data={"class": "identity", "platform": "wayback",
                      "value": domain,
                      "page_count": page_count,
                      "oldest_year": oldest_year},
            ))
    except Exception:
        pass

    # 3. ViewDNS reverse WHOIS (email → domains owned!)
    # This arm handles domain seeds; for email seeds, the email_infra_intel arm covers this
    try:
        vd_resp = await client.get(
            "https://viewdns.info/iphistory/",
            params={"domain": domain},
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if vd_resp.status_code == 200:
            html3 = vd_resp.text
            # Extract IP history table entries
            ip_m = re.findall(r'(\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3})', html3)
            unique_ips = list(dict.fromkeys(ip_m))[:5]

            if unique_ips:
                findings.append(Finding(
                    kind="identity", source="domain_deep_intel",
                    title="ViewDNS: " + domain + " IP history → " + ", ".join(unique_ips[:3]),
                    url="https://viewdns.info/iphistory/?domain=" + domain,
                    snippet="ViewDNS: domain=" + domain
                            + " historical_ips=" + ", ".join(unique_ips[:5]),
                    evidence="page_check", tier=2,
                    data={"class": "identity", "platform": "viewdns",
                          "value": domain,
                          "historical_ips": unique_ips},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="domain_deep_intel: no data for " + domain)
    return ModuleResult(findings=findings)
