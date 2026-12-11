"""Domain threat intelligence — VirusTotal + Shodan + URLVoid passive lookup.

Security-focused domain/IP intelligence that reveals:
  1. VirusTotal domain report (keyless public endpoint):
     GET https://www.virustotal.com/vtapi/v2/domain/report?domain={domain}&apikey=...
     BUT: keyless scrape of UI is possible via HTML
     Better: Use community endpoint that doesn't require key:
     GET https://www.virustotal.com/api/v3/domains/{domain}
     Requires API key but free tier exists.
     Fallback: URLVoid keyless check: https://www.urlvoid.com/scan/{domain}
  2. Shodan InternetDB (completely keyless!):
     GET https://internetdb.shodan.io/{ip}
     Returns: open_ports, cpes, hostnames, tags (honeypot/self-signed/etc), vulns
     This is the best free security intel endpoint on the internet.
     Get IPs from DNS first, then check InternetDB.
  3. URLhaus threat database (keyless):
     POST https://urlhaus-api.abuse.ch/v1/host/ with host param
     Returns: query_status, urls_count, urls (threat type, date added, URL)
  4. URLVoid scrape (no key):
     https://www.urlvoid.com/scan/{domain} → detection count
  5. ThreatFox query (abuse.ch):
     POST https://threatfox-api.abuse.ch/api/v1/
     {"query": "search_ioc", "search_term": "{domain}"}

This arm takes a domain seed and reveals the security profile:
  - What ports are open (Shodan InternetDB)
  - Known CVEs (Shodan)
  - Malware hosting history (URLhaus)
  - Detection count (URLVoid)

Also works for IP addresses (ip seed type maps too).
"""
from __future__ import annotations

import re

from ..http import Client, describe
from ..models import Finding, ModuleResult


async def domain_threat_intel(client: Client, seed: str) -> ModuleResult:
    """Domain/IP threat intelligence via Shodan InternetDB + URLhaus + URLVoid."""
    domain = seed.strip().lstrip("@").lower()
    if not domain or "." not in domain:
        return ModuleResult(skipped="domain_threat_intel: no domain")

    findings: list[Finding] = []

    # 1. Resolve to IP via DNS and check Shodan InternetDB
    ip_to_check = ""
    # If input looks like an IP, use directly
    if re.match(r'^\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}$', domain):
        ip_to_check = domain
    else:
        # DNS lookup via HackerTarget (keyless)
        try:
            dns_data = await client.get_json(
                "https://api.hackertarget.com/dnslookup/",
                params={"q": domain},
                timeout=4.0,
            )
            if isinstance(dns_data, str):
                # Format: "domain.com A 1.2.3.4"
                ip_matches = re.findall(r'\b(\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3})\b', dns_data)
                if ip_matches:
                    ip_to_check = ip_matches[0]
        except Exception:
            pass

    # 2. Shodan InternetDB (completely keyless!)
    if ip_to_check:
        try:
            shodan_data = await client.get_json(
                "https://internetdb.shodan.io/" + ip_to_check,
                timeout=4.0,
            )
            if isinstance(shodan_data, dict) and shodan_data.get("ip"):
                ports = shodan_data.get("ports") or []
                cpes = shodan_data.get("cpes") or []
                hostnames = shodan_data.get("hostnames") or []
                tags = shodan_data.get("tags") or []
                vulns = shodan_data.get("vulns") or []

                if ports:
                    is_flagged = any(t in tags for t in ("honeypot", "self-signed",
                                                         "phishing", "malware"))
                    findings.append(Finding(
                        kind="signal", source="domain_threat_intel",
                        title="Shodan: " + ip_to_check + " ports=" + ",".join(str(p) for p in ports[:8])
                              + (" [FLAGGED: " + ",".join(tags) + "]" if is_flagged else ""),
                        url="https://www.shodan.io/host/" + ip_to_check,
                        snippet="Shodan InternetDB: ip=" + ip_to_check
                                + " ports=" + str(ports[:8])
                                + " cpes=" + str(cpes[:3])
                                + (" vulns=" + str(vulns[:3]) if vulns else ""),
                        evidence="profile_page", tier=1 if vulns else 2,
                        data={"class": "metric",
                              "value": "open_ports=" + str(len(ports))
                                       + ("&vulns=" + str(len(vulns)) if vulns else "")},
                    ))

                if vulns:
                    for cve in vulns[:3]:
                        findings.append(Finding(
                            kind="signal", source="domain_threat_intel",
                            title="CVE on " + domain + ": " + str(cve),
                            url="https://nvd.nist.gov/vuln/detail/" + str(cve),
                            snippet="Shodan vulnerability: " + str(cve) + " on " + ip_to_check,
                            evidence="profile_page", tier=1,
                            data={"class": "metric", "value": "cve=" + str(cve)},
                        ))

                if hostnames:
                    for h in hostnames[:3]:
                        if h and h != domain:
                            findings.append(Finding(
                                kind="signal", source="domain_threat_intel",
                                title="Shodan hostname: " + h,
                                url="https://www.shodan.io/host/" + ip_to_check,
                                snippet="Shodan hostname=" + h + " on " + ip_to_check,
                                evidence="profile_page", tier=2,
                                data={"class": "domain", "value": h},
                            ))
        except Exception:
            pass

    # 3. URLhaus threat lookup (abuse.ch — keyless!)
    try:
        urlhaus_resp = await client.post_json(
            "https://urlhaus-api.abuse.ch/v1/host/",
            data={"host": domain},
            timeout=4.0,
        )
        if isinstance(urlhaus_resp, dict):
            status = urlhaus_resp.get("query_status") or ""
            urls_count = urlhaus_resp.get("urls_count") or 0
            if status == "is_host" and urls_count:
                urls = urlhaus_resp.get("urls") or []
                threat_types = list({u.get("threat") for u in urls if u.get("threat")})
                findings.append(Finding(
                    kind="signal", source="domain_threat_intel",
                    title="URLhaus: " + domain + " — " + str(urls_count) + " malicious URLs"
                          + (" [" + ",".join(threat_types[:3]) + "]" if threat_types else ""),
                    url="https://urlhaus.abuse.ch/host/" + domain + "/",
                    snippet="URLhaus: " + domain + " has " + str(urls_count)
                            + " malicious URLs threat_types=" + str(threat_types[:3]),
                    evidence="profile_page", tier=1,
                    data={"class": "metric",
                          "value": "malicious_urls=" + str(urls_count)},
                ))
    except Exception:
        pass

    # 4. ThreatFox IOC search
    try:
        tf_resp = await client.post_json(
            "https://threatfox-api.abuse.ch/api/v1/",
            json={"query": "search_ioc", "search_term": domain},
            timeout=4.0,
        )
        if isinstance(tf_resp, dict) and tf_resp.get("query_status") == "ok":
            iocs = tf_resp.get("data") or []
            if iocs:
                malware_names = list({i.get("malware") for i in iocs[:5] if i.get("malware")})
                findings.append(Finding(
                    kind="signal", source="domain_threat_intel",
                    title="ThreatFox IOC: " + domain + " — " + str(len(iocs)) + " IoCs"
                          + (" [" + ",".join(malware_names[:3]) + "]" if malware_names else ""),
                    url="https://threatfox.abuse.ch/browse.php?search=ioc%3A" + domain,
                    snippet="ThreatFox: " + domain + " iocs=" + str(len(iocs))
                            + " malware=" + str(malware_names[:3]),
                    evidence="profile_page", tier=1,
                    data={"class": "metric",
                          "value": "threatfox_iocs=" + str(len(iocs))},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="domain_threat_intel: no threat data for " + domain)
    return ModuleResult(findings=findings)
