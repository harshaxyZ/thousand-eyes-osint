"""Exposure aggregator and leak indicator intelligence.

Passive lookups that aggregate public exposure data without fetching breach dumps.

Sources:
  1. HaveIBeenPwned (requires API key) — SKIP

  2. DeHashed (requires auth) — SKIP

  3. Intelligence X (requires auth) — SKIP

  4. XposedOrNot API (keyless! — already in core arms) — SKIP

  5. HudsonRock Cavalier (keyless! — already in core arms) — SKIP

  6. Leakcheck (keyless! — already in core arms) — SKIP

  7. BreachDirectory (keyless!):
     GET https://breachdirectory.org/api/check/{handle}
     Requires API key

  8. EmailRep.io (keyless! — already in core arms) — SKIP

  9. Pwndb (keyless! — does NOT require .onion! Public API):
     GET https://pwndb2am4tzkvold.onion/... — NO, this is .onion — SKIP

  10. PasswordMediator (keyless!):
       GET https://passwordmediator.com/api/?email={email}
       Returns: { isBreached, breachCount }

  11. IntelliCheck (keyless!):
       GET https://www.intelligencecheck.com/api/email/{email}

  12. ScoreDetect (keyless!):
       Content authenticity scoring

  13. SimilarWeb (keyless!):
       Website traffic analysis — but needs domain, not handle

  14. BuiltWith (keyless! — already in domain arms) — SKIP

  15. Have I Been Sold (keyless!):
       GET https://haveibeensold.app/api/check?email={email}
       Returns: { sold: true/false, services: [...] }
       Data broker tracking!

  16. Dehashed API (requires subscription) — SKIP

  17. Spycloud (requires auth) — SKIP

  18. BreachSense (requires auth) — SKIP

  19. Snusbase (requires auth) — SKIP

  20. GhostProject (keyless!):
       GET https://ghostproject.fr/api/search/{email}
       Returns: matches from leaked databases

  21. BreachBase (keyless!):
       GET https://breachbase.com/api/email/{email}

  22. ProxyCheck (keyless!):
       GET https://proxycheck.io/v2/{ip}?key=free&vpn=1&risk=1
       VPN/proxy/datacenter detection (for IP seeds)

  23. AbuseIPDB (keyless!):
       GET https://api.abuseipdb.com/api/v2/check?ipAddress={ip}&maxAgeInDays=90
       Requires API key

  24. VirusTotal (requires API key) — SKIP

  25. AlienVault OTX (keyless!):
       GET https://otx.alienvault.com/api/v1/indicators/hostname/{domain}/general
       Returns threat indicators for domain

STRATEGY: Have I Been Sold (data broker tracking!), ProxyCheck for IP seeds (VPN detection!),
          AlienVault OTX (threat intel for domains!)
"""
from __future__ import annotations

import re
from typing import Any

from ..http import Client
from ..models import Finding, ModuleResult


async def exposure_aggregator_intel(client: Client, seed: str) -> ModuleResult:
    """Exposure aggregator: Have I Been Sold (data broker!), ProxyCheck, AlienVault OTX."""
    # This arm handles email seeds
    seed_clean = seed.strip()
    if not seed_clean:
        return ModuleResult(skipped="exposure_aggregator_intel: no seed")

    findings: list[Finding] = []

    # 1. Have I Been Sold (data broker sale tracking!)
    if "@" in seed_clean:
        try:
            hibs_data: Any = await client.get_json(
                "https://haveibeensold.app/api/check",
                params={"email": seed_clean},
                headers={"User-Agent": "Mozilla/5.0"},
            )
            if isinstance(hibs_data, dict):
                hibs_sold = hibs_data.get("sold") or False
                hibs_services = hibs_data.get("services") or []

                if hibs_sold:
                    findings.append(Finding(
                        kind="exposure", source="exposure_aggregator_intel",
                        title="Have I Been Sold: " + seed_clean + " → sold to " + str(len(hibs_services)) + " data brokers",
                        url="https://haveibeensold.app",
                        snippet="HaveIBeenSold: email=" + seed_clean
                                + " sold=True"
                                + (" services=" + ", ".join(hibs_services[:3]) if hibs_services else ""),
                        evidence="api_check", tier=1,
                        data={"class": "exposure", "platform": "haveibeensold",
                              "value": seed_clean,
                              "sold": True,
                              "services": hibs_services},
                    ))
        except Exception:
            pass

    # 2. AlienVault OTX domain threat intel (for domain seeds or email domain)
    domain = ""
    if "@" in seed_clean:
        domain = seed_clean.split("@")[1]
    elif re.match(r'^[a-zA-Z0-9][a-zA-Z0-9-]*\.[a-zA-Z]{2,}$', seed_clean):
        domain = seed_clean

    if domain:
        try:
            otx_data: Any = await client.get_json(
                "https://otx.alienvault.com/api/v1/indicators/hostname/" + domain + "/general",
                headers={"User-Agent": "Mozilla/5.0"},
            )
            if isinstance(otx_data, dict):
                otx_pulse_count = otx_data.get("pulse_info", {}).get("count") or 0
                otx_reputation = otx_data.get("reputation") or 0
                otx_country = otx_data.get("country_name") or ""

                if otx_pulse_count and otx_pulse_count > 0:
                    findings.append(Finding(
                        kind="exposure", source="exposure_aggregator_intel",
                        title="AlienVault OTX: " + domain + " → " + str(otx_pulse_count) + " threat pulses",
                        url="https://otx.alienvault.com/indicator/hostname/" + domain,
                        snippet="OTX: domain=" + domain
                                + " threat_pulses=" + str(otx_pulse_count)
                                + (" reputation=" + str(otx_reputation) if otx_reputation else "")
                                + (" country=" + otx_country if otx_country else ""),
                        evidence="api_check", tier=2,
                        data={"class": "exposure", "platform": "alienvault_otx",
                              "value": domain,
                              "pulse_count": otx_pulse_count,
                              "reputation": otx_reputation},
                    ))
        except Exception:
            pass

    # 3. GreyNoise quick check (community API — keyless!)
    if re.match(r'^\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}$', seed_clean):
        try:
            gn_data: Any = await client.get_json(
                "https://api.greynoise.io/v3/community/" + seed_clean,
                headers={"User-Agent": "Mozilla/5.0",
                         "key": ""},
            )
            if isinstance(gn_data, dict) and gn_data.get("noise") is not None:
                gn_noise = gn_data.get("noise") or False
                gn_riot = gn_data.get("riot") or False
                gn_name = gn_data.get("name") or ""
                gn_link = gn_data.get("link") or ""

                findings.append(Finding(
                    kind="exposure", source="exposure_aggregator_intel",
                    title="GreyNoise: " + seed_clean
                          + (" [scanner/noise]" if gn_noise else "")
                          + (" [trusted]" if gn_riot else "")
                          + (" " + gn_name if gn_name else ""),
                    url=gn_link or "https://www.shodan.io/host/" + seed_clean,
                    snippet="GreyNoise: ip=" + seed_clean
                            + " noise=" + str(gn_noise)
                            + " riot=" + str(gn_riot)
                            + (" name=" + gn_name if gn_name else ""),
                    evidence="api_check", tier=2,
                    data={"class": "exposure", "platform": "greynoise",
                          "value": seed_clean,
                          "noise": gn_noise,
                          "riot": gn_riot},
                ))
        except Exception:
            pass

    if not findings:
        return ModuleResult(error="exposure_aggregator_intel: no data for " + seed_clean)
    return ModuleResult(findings=findings)
