"""IoT and smart device intelligence — passive scanning of internet-facing devices.

NOTE: This module uses PASSIVE lookup services only.
We NEVER probe devices directly. We query public indexes (Shodan free tier, Censys, etc.)

Sources:
  1. Shodan (requires API key for most features) — SKIP free tier

  2. Censys (requires API key) — SKIP

  3. Shodan public host lookup (keyless! — just IP):
     GET https://internetdb.shodan.io/{ip}
     Returns: open_ports, hostnames, cpes (device fingerprints!), tags (vuln tags!), vulns
     Already covered in internet_identity.py via InternetDB

  4. FOFA (Chinese Shodan-like, keyless basic):
     GET https://fofa.info/api/v1/search/all?qbase64={base64_query}&size=5&fields=ip,port,title,host
     Requires auth for most queries

  5. GreyNoise (keyless! — classifies IPs):
     GET https://api.greynoise.io/v3/community/{ip}
     Returns: ip, noise, riot, classification (benign/malicious), name, link, last_seen
     "riot" = part of a Known Benign network (like Google, Cloudflare, etc.)
     "noise" = actively scanning the internet

  6. BinaryEdge (requires API key) — SKIP

  7. ZoomEye (keyless basic!):
     GET https://www.zoomeye.hk/api/host/{ip}
     Returns: host info (requires API key for full)

  8. ThreatFox (abuse intelligence):
     GET https://threatfox-api.abuse.ch/api/v1/
     POST with JSON: {"query": "search_ioc", "search_term": "{ip}"}
     Returns: threat intel on this IP

  9. URLhaus (abuse.ch — malware hosting):
     POST https://urlhaus-api.abuse.ch/v1/host/
     body: host={ip_or_domain}
     Returns: threat status!

  10. AlienVault OTX (keyless!):
       GET https://otx.alienvault.com/api/v1/indicators/IPv4/{ip}/general
       Returns: pulse count, country, ASN, reputation!

  11. MalwareBazaar (file hashes — only useful if we have file samples)

STRATEGY for IP/domain seeds:
  - GreyNoise (is this IP a scanner/bot?), URLhaus (is it hosting malware?),
  - AlienVault OTX (threat reputation!), ThreatFox (is it a C2?)
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


async def iot_intel(client: Client, seed: str) -> ModuleResult:
    """IoT/threat intel: GreyNoise (scanner/bot?), URLhaus (malware hosting?), AlienVault OTX (reputation!)."""
    seed_clean = seed.strip()

    # Determine if this is an IP or domain
    is_ip = bool(re.match(r'^\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}$', seed_clean))
    is_domain = "." in seed_clean and not seed_clean.startswith("http") and not is_ip

    if not is_ip and not is_domain:
        return ModuleResult(skipped="iot_intel: not an IP or domain")

    findings: list[Finding] = []
    target = seed_clean.lower().lstrip("www.")

    # 1. AlienVault OTX (keyless! for basic queries)
    if is_ip or is_domain:
        ioc_type = "IPv4" if is_ip else "domain"
        try:
            otx_data = await client.get_json(
                "https://otx.alienvault.com/api/v1/indicators/" + ioc_type + "/" + target + "/general",
                headers={"User-Agent": "Mozilla/5.0"},
            )
            if isinstance(otx_data, dict) and not otx_data.get("detail"):
                pulse_count = otx_data.get("pulse_info", {}).get("count") or 0
                country = otx_data.get("country_name") or ""
                asn = otx_data.get("asn") or ""
                city = otx_data.get("city") or ""
                reputation = otx_data.get("reputation") or 0

                if pulse_count > 0 or reputation != 0:
                    threat_level = "HIGH" if pulse_count > 5 else ("MEDIUM" if pulse_count > 0 else "LOW")
                    findings.append(Finding(
                        kind="signal", source="iot_intel",
                        title="AlienVault OTX: " + target + " — " + str(pulse_count) + " threat pulses"
                              + (" [MALICIOUS]" if reputation < 0 else ""),
                        url="https://otx.alienvault.com/indicator/" + ioc_type.lower() + "/" + target,
                        snippet="OTX: target=" + target + " pulses=" + str(pulse_count)
                                + (" country=" + country if country else "")
                                + (" asn=" + str(asn) if asn else "")
                                + (" reputation=" + str(reputation) if reputation else ""),
                        evidence="api_check", tier=1 if pulse_count > 0 else 2,
                        data={"class": "news", "value": "otx_pulses=" + str(pulse_count),
                              "threat_level": threat_level},
                    ))
        except Exception:
            pass

    # 2. GreyNoise community API (keyless! — scanner/bot detection)
    if is_ip:
        try:
            gn_data = await client.get_json(
                "https://api.greynoise.io/v3/community/" + target,
                headers={"User-Agent": "Mozilla/5.0",
                         "key": ""},  # Empty key for community tier
            )
            if isinstance(gn_data, dict) and gn_data.get("ip"):
                gn_noise = gn_data.get("noise") or False
                gn_riot = gn_data.get("riot") or False
                gn_name = gn_data.get("name") or ""
                gn_classification = gn_data.get("classification") or ""
                gn_last_seen = gn_data.get("last_seen") or ""

                if gn_noise or gn_riot:
                    label = "SCANNER/BOT" if gn_noise else "KNOWN_SERVICE"
                    if gn_classification:
                        label = gn_classification.upper()
                    findings.append(Finding(
                        kind="signal", source="iot_intel",
                        title="GreyNoise: " + target + " → " + label
                              + (" (" + gn_name + ")" if gn_name else ""),
                        url="https://viz.greynoise.io/ip/" + target,
                        snippet="GreyNoise: ip=" + target
                                + " noise=" + str(gn_noise)
                                + " riot=" + str(gn_riot)
                                + (" name=" + gn_name if gn_name else "")
                                + (" last_seen=" + gn_last_seen[:10] if gn_last_seen else ""),
                        evidence="api_check", tier=2,
                        data={"class": "news", "value": "greynoise=" + label,
                              "noise": gn_noise, "riot": gn_riot},
                    ))
        except Exception:
            pass

    # 3. URLhaus check (abuse.ch — malware hosting! — JSON POST API)
    try:
        urlhaus_resp = await client.post_json(
            "https://urlhaus-api.abuse.ch/v1/host/",
            json_data={"host": target},
        )
        if isinstance(urlhaus_resp, dict):
            query_status = urlhaus_resp.get("query_status") or ""
            urls = urlhaus_resp.get("urls") or []

            if query_status == "is_host":
                # Host found in URLhaus — currently serves/served malware!
                url_count = len(urls)
                findings.append(Finding(
                    kind="exposure", source="iot_intel",
                    title="URLhaus: " + target + " flagged as malware host! (" + str(url_count) + " URLs)",
                    url="https://urlhaus.abuse.ch/host/" + target + "/",
                    snippet="URLhaus: host=" + target + " status=MALWARE_HOST"
                            + " url_count=" + str(url_count),
                    evidence="api_check", tier=1,
                    data={"class": "news", "value": "urlhaus=MALWARE_HOST",
                          "url_count": url_count},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="iot_intel: no threat data for " + target)
    return ModuleResult(findings=findings)
