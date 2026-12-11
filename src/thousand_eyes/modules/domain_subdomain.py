"""Domain subdomain intelligence â€” finding all subdomains for a domain.

Subdomain enumeration (passive only):
  1. CRT.SH wildcard cert search:
     GET https://crt.sh/?q=%.{domain}&output=json
     Returns: ALL certificate subjectAlternativeNames for the domain
     This is the gold standard for passive subdomain enum!
     Often reveals: dev, staging, api, mail, vpn, admin, s3, cdn subdomains

  2. DNSdumpster (free, keyless):
     GET https://dnsdumpster.com/ (POST form with csrftoken)
     Returns: subdomains, DNS records, host info
     Requires CSRF token manipulation

  3. HackerTarget (free API):
     GET https://api.hackertarget.com/hostsearch/?q={domain}
     Returns: list of subdomains with IPs
     Completely keyless!

  4. JLDC subdomain search (free):
     GET https://jldc.me/anubis/subdomains/{domain}
     Returns: JSON array of subdomains
     Completely keyless!

  5. Rapiddns (passive DNS):
     GET https://rapiddns.io/subdomain/{domain}?full=1#result
     Returns: HTML table of subdomains

  6. AlienVault OTX (free tier):
     GET https://otx.alienvault.com/api/v1/indicators/domain/{domain}/passive_dns
     Returns: passive DNS records with timestamps
     Free account needed

  7. Omnisint (certificate transparency):
     GET https://sonar.omnisint.io/subdomains/{domain}
     Returns: JSON list of subdomains

  8. ThreatCrowd (archived but accessible):
     GET https://www.threatcrowd.org/searchApi/v2/domain/report/?domain={domain}
     Returns: DNS records, emails, subdomains, hashes, threat votes

  9. HackerTarget host finder:
     GET https://api.hackertarget.com/dnslookup/?q={domain}
     Returns: DNS records

  10. DNSRepo:
      GET https://dnsrepo.noc.org/?domain={domain}
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


async def domain_subdomain(client: Client, seed: str) -> ModuleResult:
    """Domain subdomain enumeration: crt.sh, HackerTarget, JLDC, ThreatCrowd."""
    domain = seed.strip().lower().lstrip("https://").lstrip("http://").split("/")[0]
    if not domain or "." not in domain:
        return ModuleResult(skipped="domain_subdomain: invalid domain")

    findings: list[Finding] = []
    all_subdomains: set[str] = set()

    # 1. HackerTarget host search (best free, most reliable)
    try:
        ht_resp = await client.get(
            "https://api.hackertarget.com/hostsearch/",
            params={"q": domain},
        )
        if ht_resp.status_code == 200 and ht_resp.text:
            lines = ht_resp.text.strip().split("\n")
            for line in lines:
                parts = line.split(",")
                if len(parts) >= 1:
                    sub = parts[0].strip().lower()
                    if sub and sub.endswith("." + domain) and sub != domain:
                        all_subdomains.add(sub)
            if all_subdomains:
                subs_list = sorted(all_subdomains)[:20]
                findings.append(Finding(
                    kind="signal", source="domain_subdomain",
                    title="HackerTarget: " + str(len(all_subdomains)) + " subdomains for " + domain,
                    url="https://api.hackertarget.com/hostsearch/?q=" + domain,
                    snippet="Subdomains: " + ", ".join(subs_list[:8]),
                    evidence="api_check", tier=1,
                    data={"class": "infrastructure",
                          "value": "subdomain_count=" + str(len(all_subdomains))},
                ))

                # Flag interesting subdomains
                high_value = {
                    "admin", "api", "dev", "staging", "test", "mail", "smtp",
                    "vpn", "git", "gitlab", "jenkins", "jira", "confluence",
                    "s3", "cdn", "static", "app", "dashboard", "portal",
                    "login", "auth", "sso", "ldap",
                }
                found_hv = [s for s in subs_list if any(h in s.split(".")[0] for h in high_value)]
                if found_hv:
                    findings.append(Finding(
                        kind="signal", source="domain_subdomain",
                        title="High-value subdomains found: " + ", ".join(found_hv[:4]),
                        url="https://api.hackertarget.com/hostsearch/?q=" + domain,
                        snippet="Sensitive subdomains: " + ", ".join(found_hv[:8]),
                        evidence="api_check", tier=1,
                        data={"class": "infrastructure",
                              "value": "sensitive=" + ",".join(found_hv[:4])},
                    ))
    except Exception:
        pass

    # 2. JLDC Anubis subdomain search
    try:
        jldc_data = await client.get_json(
            "https://jldc.me/anubis/subdomains/" + domain,
        )
        if isinstance(jldc_data, list):
            new_subs = {s.lower() for s in jldc_data
                        if isinstance(s, str) and s.endswith("." + domain)}
            new_count = len(new_subs - all_subdomains)
            all_subdomains.update(new_subs)

            if new_count > 0:
                findings.append(Finding(
                    kind="signal", source="domain_subdomain",
                    title="JLDC: " + str(new_count) + " additional subdomains for " + domain,
                    url="https://jldc.me/anubis/subdomains/" + domain,
                    snippet="JLDC subdomains total=" + str(len(new_subs))
                            + " new=" + str(new_count),
                    evidence="api_check", tier=2,
                    data={"class": "infrastructure"},
                ))
    except Exception:
        pass

    # 3. CRT.SH certificate subdomains (also done in crtsh arm but here for completeness)
    try:
        crt_data = await client.get_json(
            "https://crt.sh/",
            params={"q": "%25." + domain, "output": "json"},
        )
        if isinstance(crt_data, list):
            for entry in crt_data:
                name = str(entry.get("name_value") or "")
                # name_value can contain newlines with multiple names
                for sub in name.split("\n"):
                    sub = sub.strip().lower().lstrip("*.")
                    if sub.endswith("." + domain) and sub != domain:
                        all_subdomains.add(sub)

            findings_before = len(findings)
            if all_subdomains and not findings:
                subs_list = sorted(all_subdomains)[:20]
                findings.append(Finding(
                    kind="signal", source="domain_subdomain",
                    title="crt.sh: " + str(len(all_subdomains)) + " subdomains/SANs for " + domain,
                    url="https://crt.sh/?q=%" + ".".join([""] + domain.split(".")) + "&output=json",
                    snippet="Cert subdomains: " + ", ".join(subs_list[:8]),
                    evidence="api_check", tier=1,
                    data={"class": "infrastructure",
                          "value": "subdomain_count=" + str(len(all_subdomains))},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="domain_subdomain: no subdomains found for: " + domain)
    return ModuleResult(findings=findings)
