"""Threat intelligence — passive checks against public threat feeds.

Passive threat intelligence (no dark web, completely public):

  1. AbuseIPDB (keyless basic!):
     GET https://api.abuseipdb.com/api/v2/check?ipAddress={ip}
     Key required for full data, but basic check works keyless?
     Actually requires key — skip

  2. AbuseFix / AbuseIPDB public list:
     GET https://www.abuseipdb.com/check/{ip}
     og:title: "Report {ip} - AbuseIPDB"
     og:description: "Abuse confidence score N%"
     → Confidence score for malicious IP! Keyless via web scraping

  3. ThreatFox (abuse.ch, keyless!):
     POST https://threatfox-api.abuse.ch/api/v1/
     {"query": "search_ioc", "search_term": "{email/domain/ip}"}
     Returns: threat actor, malware family, type!

  4. MalwareBazaar (abuse.ch, keyless!):
     POST https://mb-api.abuse.ch/api/v1/
     {"query": "search_tag", "tag": "{handle}"}

  5. URLhaus (abuse.ch, keyless!):
     POST https://urlhaus-api.abuse.ch/v1/url/
     {"url": "https://{domain}"}
     Returns: threat status!

  6. PhishTank (keyless!):
     GET https://checkurl.phishtank.com/checkurl/
     POST: url={domain}
     Returns: in_database, phish_detail_page

  7. Google Safe Browsing (keyless basic):
     GET https://transparencyreport.google.com/safe-browsing/search?url={domain}
     (Requires auth for API)

  8. VirusTotal URL scan (keyless basic):
     GET https://www.virustotal.com/gui/domain/{domain}
     API: GET https://www.virustotal.com/api/v3/domains/{domain}
     Requires API key

  9. AlienVault OTX (keyless basic!):
     GET https://otx.alienvault.com/api/v1/indicators/domain/{domain}/general
     Returns: pulse_count, reputation, tags!
     GET https://otx.alienvault.com/api/v1/indicators/email/{email}/general
     Returns: pulse_count (how many threat reports mention this email!)

  10. Malwares.com:
      Reputation database

  11. IBM X-Force Exchange (keyless basic!):
      GET https://exchange.xforce.ibmcloud.com/api/url/{domain}
      Returns: score, categories!
      (Need to check if truly keyless)

  12. Pulsedive (keyless 30/min!):
      GET https://pulsedive.com/api/info.php?indicator={domain}&pretty=1
      Returns: risk, type, attributes!

STRATEGY: OTX (email threat pulse count!), URLhaus status, ThreatFox IOC, Pulsedive risk
"""
from __future__ import annotations

import re
from urllib.parse import quote_plus

from ..http import Client
from ..models import Finding, ModuleResult


async def threat_intel(client: Client, seed: str) -> ModuleResult:
    """Threat intel: OTX indicators (threat pulse count!), URLhaus, Pulsedive risk."""
    seed = seed.strip().lower()

    # Determine if this is an email, domain, or IP
    seed_type = "domain"
    if "@" in seed:
        seed_type = "email"
        domain = seed.split("@")[1]
    elif re.match(r'^\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}$', seed):
        seed_type = "ip"
        domain = seed
    else:
        domain = re.sub(r'^https?://', '', seed).split('/')[0].strip()

    if not domain or '.' not in domain:
        return ModuleResult(skipped="threat_intel: invalid seed")

    findings: list[Finding] = []

    # 1. AlienVault OTX — keyless! pulse count is a threat signal
    try:
        otx_indicator = "email/" + seed if seed_type == "email" else "domain/" + domain
        otx_data = await client.get_json(
            "https://otx.alienvault.com/api/v1/indicators/" + otx_indicator + "/general",
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if isinstance(otx_data, dict):
            pulse_count = otx_data.get("pulse_info", {}).get("count") or 0
            reputation = otx_data.get("reputation") or 0
            tags = otx_data.get("tags") or []

            if pulse_count > 0 or reputation != 0:
                threat_level = "HIGH" if pulse_count > 5 or reputation < -1 else "LOW"
                findings.append(Finding(
                    kind="exposure", source="threat_intel",
                    title="OTX threat: " + (seed if seed_type == "email" else domain)
                          + " [" + str(pulse_count) + " pulses, reputation=" + str(reputation) + "]",
                    url="https://otx.alienvault.com/indicator/" + otx_indicator,
                    snippet="OTX: pulse_count=" + str(pulse_count)
                            + " reputation=" + str(reputation)
                            + (" tags=" + " ".join(str(t) for t in tags[:3]) if tags else ""),
                    evidence="api_check", tier=1,
                    data={"class": "breach",
                          "value": "otx_pulses=" + str(pulse_count)
                                   + " reputation=" + str(reputation)
                                   + " threat=" + threat_level},
                ))
            elif otx_data.get("validation"):
                # Domain was validated — no known threats
                findings.append(Finding(
                    kind="signal", source="threat_intel",
                    title="OTX: " + domain + " — no known threats",
                    url="https://otx.alienvault.com/indicator/domain/" + domain,
                    snippet="OTX: pulse_count=0 reputation=0 (clean)",
                    evidence="api_check", tier=2,
                    data={"class": "tech", "value": "otx_clean=true"},
                ))
    except Exception:
        pass

    # 2. URLhaus — check if domain/URL appears in malware distribution list
    if seed_type in ("domain", "url"):
        try:
            urlhaus_data = await client.post_json(
                "https://urlhaus-api.abuse.ch/v1/host/",
                json_data={"host": domain},
                headers={"Content-Type": "application/json"},
            )
            if isinstance(urlhaus_data, dict):
                query_status = urlhaus_data.get("query_status") or ""
                urls_count = len(urlhaus_data.get("urls") or [])

                if query_status == "is_host":
                    findings.append(Finding(
                        kind="exposure", source="threat_intel",
                        title="URLhaus: " + domain + " is a known malware host ("
                              + str(urls_count) + " malicious URLs)",
                        url="https://urlhaus.abuse.ch/host/" + domain,
                        snippet="URLhaus: host=" + domain + " malicious_urls=" + str(urls_count),
                        evidence="api_check", tier=1,
                        data={"class": "breach",
                              "value": "urlhaus_malware_host=true urls=" + str(urls_count)},
                    ))
                elif query_status == "no_results":
                    pass  # Clean, no finding needed
        except Exception:
            pass

    # 3. ThreatFox — IOC search
    try:
        tf_data = await client.post_json(
            "https://threatfox-api.abuse.ch/api/v1/",
            json_data={"query": "search_ioc", "search_term": domain},
            headers={"Content-Type": "application/json"},
        )
        if isinstance(tf_data, dict) and tf_data.get("data"):
            iocs = tf_data.get("data") or []
            if iocs:
                malware_names = list({i.get("malware") or "" for i in iocs[:3] if i.get("malware")})
                threat_types = list({i.get("threat_type") or "" for i in iocs[:3]})
                findings.append(Finding(
                    kind="exposure", source="threat_intel",
                    title="ThreatFox: " + domain + " in " + str(len(iocs)) + " IOC(s)",
                    url="https://threatfox.abuse.ch/browse.php?search=ioc%3A" + quote_plus(domain),
                    snippet="ThreatFox: malware=" + " ".join(malware_names[:2])
                            + " type=" + " ".join(threat_types[:2]),
                    evidence="api_check", tier=1,
                    data={"class": "breach",
                          "value": "threatfox_ioc=true malware=" + " ".join(malware_names[:2])},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="threat_intel: no threat data for: " + seed)
    return ModuleResult(findings=findings)
