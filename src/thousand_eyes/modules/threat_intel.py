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


# ---------------------------------------------------------------------------
# 2. AlienVault OTX — dedicated arm for email/domain threat pulse count
# ---------------------------------------------------------------------------

async def alienvault_otx_intel(client: Client, seed: str) -> ModuleResult:
    """AlienVault OTX: JSON pulse count for email or domain threat indicator."""
    s = seed.strip().lower()
    if "@" in s:
        indicator = f"email/{s}"
    else:
        domain = re.sub(r"^https?://", "", s).split("/")[0]
        if "." not in domain:
            return ModuleResult(skipped="alienvault_otx_intel: invalid seed")
        indicator = f"domain/{domain}"
    r = await client.get(
        f"https://otx.alienvault.com/api/v1/indicators/{indicator}/general",
        headers={"User-Agent": "Mozilla/5.0", "Accept": "application/json"},
    )
    if r.status_code != 200:
        return ModuleResult()
    try:
        d = r.json() or {}
    except Exception:
        return ModuleResult()
    pulse_count = (d.get("pulse_info") or {}).get("count") or 0
    reputation = d.get("reputation") or 0
    tags = d.get("tags") or []
    if not pulse_count and reputation == 0:
        return ModuleResult()
    url = f"https://otx.alienvault.com/indicator/{indicator}"
    return ModuleResult(findings=[Finding(
        kind="exposure", source="alienvault_otx_intel",
        title=f"OTX: {s} — {pulse_count} threat pulse(s), reputation={reputation}",
        url=url,
        snippet=f"AlienVault OTX: pulse_count={pulse_count} reputation={reputation}"
                + (f" tags={' '.join(str(t) for t in tags[:3])}" if tags else ""),
        evidence="api_check", tier=1,
        data={"class": "breach", "platform": "alienvault_otx",
              "value": s, "url": url,
              "pulse_count": pulse_count, "reputation": reputation},
    )])


# ---------------------------------------------------------------------------
# 3. AbuseIPDB — abuse confidence score for IPs (web scrape keyless)
# ---------------------------------------------------------------------------

async def abuseipdb_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """AbuseIPDB: scrape abuse confidence score for IP address."""
        s = seed.strip().lower()
        if not re.match(r"^\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}$", s):
            return ModuleResult(skipped="abuseipdb_intel: not an IPv4 address")
        r = await client.get(
            f"https://www.abuseipdb.com/check/{s}",
            headers={"User-Agent": "Mozilla/5.0", "Accept": "text/html"},
        )
        if r.status_code != 200:
            return ModuleResult()
        text = r.text or ""
        match = re.search(r"(\d+)%\s*confidence", text, re.IGNORECASE)
        if not match:
            # Try og:description
            match = re.search(r'confidence.*?(\d+)%', text, re.IGNORECASE)
        if not match:
            return ModuleResult()
        confidence = int(match.group(1))
        if confidence == 0:
            return ModuleResult()
        url = f"https://www.abuseipdb.com/check/{s}"
        tier = 1 if confidence > 50 else 2
        return ModuleResult(findings=[Finding(
            kind="exposure", source="abuseipdb_intel",
            title=f"AbuseIPDB: {s} — {confidence}% abuse confidence",
            url=url,
            snippet=f"AbuseIPDB: IP {s} has {confidence}% abuse confidence score",
            evidence="api_check", tier=tier,
            data={"class": "breach", "platform": "abuseipdb",
                  "value": s, "url": url, "confidence": confidence},
        )])


    # ---------------------------------------------------------------------------
    # 4. PhishTank — domain in phishing database
    # ---------------------------------------------------------------------------
    except Exception:
        return ModuleResult()

async def phishtank_intel(client: Client, seed: str) -> ModuleResult:
    """PhishTank: check if domain appears in phishing database."""
    s = seed.strip().lower()
    domain = s.split("@")[1] if "@" in s else re.sub(r"^https?://", "", s).split("/")[0]
    if not domain or "." not in domain:
        return ModuleResult(skipped="phishtank_intel: no domain")
    target_url = f"https://{domain}/"
    r = await client.get(
        "https://checkurl.phishtank.com/checkurl/",
        params={"url": target_url, "format": "json"},
        headers={"User-Agent": "phishtank/thousand-eyes", "Accept": "application/json"},
    )
    if r.status_code != 200:
        return ModuleResult()
    try:
        d = r.json() or {}
    except Exception:
        return ModuleResult()
    result = d.get("results") or {}
    in_database = result.get("in_database") or False
    valid = result.get("valid") or False
    if not in_database:
        return ModuleResult()
    phish_url = result.get("phish_detail_page") or f"https://phishtank.org/phish_search.php?valid=y&active=y&Search=Search&searchterm={quote_plus(domain)}"
    return ModuleResult(findings=[Finding(
        kind="exposure", source="phishtank_intel",
        title=f"PhishTank: {domain} listed as phishing site",
        url=phish_url,
        snippet=f"PhishTank: {domain} is in the phishing database (valid={valid})",
        evidence="api_check", tier=1,
        data={"class": "breach", "platform": "phishtank",
              "value": domain, "url": phish_url, "valid": valid},
    )])


# ---------------------------------------------------------------------------
# 5. Google Safe Browsing transparency report
# ---------------------------------------------------------------------------

async def google_safe_browsing_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Google Safe Browsing: check transparency report for domain safety."""
        s = seed.strip().lower()
        domain = s.split("@")[1] if "@" in s else re.sub(r"^https?://", "", s).split("/")[0]
        if not domain or "." not in domain:
            return ModuleResult(skipped="google_safe_browsing_intel: no domain")
        r = await client.get(
            f"https://transparencyreport.google.com/safe-browsing/search?url={quote_plus(domain)}&hl=en",
            headers={"User-Agent": "Mozilla/5.0", "Accept": "text/html"},
        )
        if r.status_code != 200:
            return ModuleResult()
        text = r.text or ""
        # Page shows "No unsafe content found" or danger indicators
        if "unsafe" in text.lower() or "dangerous" in text.lower() or "malware" in text.lower() or "phishing" in text.lower():
            url = f"https://transparencyreport.google.com/safe-browsing/search?url={quote_plus(domain)}"
            return ModuleResult(findings=[Finding(
                kind="exposure", source="google_safe_browsing_intel",
                title=f"Google Safe Browsing: {domain} flagged as unsafe",
                url=url,
                snippet=f"Google Safe Browsing transparency report flags {domain} as potentially unsafe",
                evidence="api_check", tier=1,
                data={"class": "breach", "platform": "google_safe_browsing",
                      "value": domain, "url": url},
            )])
        return ModuleResult()


    # ---------------------------------------------------------------------------
    # 6. VirusTotal file hash / domain lookup (public, keyless basic)
    # ---------------------------------------------------------------------------
    except Exception:
        return ModuleResult()

async def virustotal_hash_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """VirusTotal: check domain reputation via public web endpoint."""
        s = seed.strip().lower()
        domain = s.split("@")[1] if "@" in s else re.sub(r"^https?://", "", s).split("/")[0]
        if not domain or "." not in domain:
            return ModuleResult(skipped="virustotal_hash_intel: no domain")
        r = await client.get(
            f"https://www.virustotal.com/gui/domain/{domain}",
            headers={"User-Agent": "Mozilla/5.0", "Accept": "text/html"},
        )
        if r.status_code != 200:
            return ModuleResult()
        text = r.text or ""
        # Look for detection count signals in page metadata
        match = re.search(r'(\d+)\s*/\s*(\d+)\s*security vendors', text, re.IGNORECASE)
        if not match:
            match = re.search(r'"positives"\s*:\s*(\d+)', text)
        if not match:
            return ModuleResult()
        positives = int(match.group(1))
        if positives == 0:
            return ModuleResult()
        url = f"https://www.virustotal.com/gui/domain/{domain}"
        return ModuleResult(findings=[Finding(
            kind="exposure", source="virustotal_hash_intel",
            title=f"VirusTotal: {domain} — {positives} detection(s)",
            url=url,
            snippet=f"VirusTotal: {positives} security vendors flagged {domain}",
            evidence="api_check", tier=1,
            data={"class": "breach", "platform": "virustotal",
                  "value": domain, "url": url, "positives": positives},
        )])


    # ---------------------------------------------------------------------------
    # 7. ThreatCrowd — email and domain lookup
    # ---------------------------------------------------------------------------
    except Exception:
        return ModuleResult()

async def threatcrowd_intel(client: Client, seed: str) -> ModuleResult:
    """ThreatCrowd: JSON threat intelligence for email or domain."""
    s = seed.strip().lower()
    if "@" in s:
        url_api = f"https://www.threatcrowd.org/searchApi/v2/email/report/?email={quote_plus(s)}"
        indicator = s
    else:
        domain = re.sub(r"^https?://", "", s).split("/")[0]
        if "." not in domain:
            return ModuleResult(skipped="threatcrowd_intel: invalid seed")
        url_api = f"https://www.threatcrowd.org/searchApi/v2/domain/report/?domain={domain}"
        indicator = domain
    r = await client.get(url_api, headers={"User-Agent": "Mozilla/5.0", "Accept": "application/json"})
    if r.status_code != 200:
        return ModuleResult()
    try:
        d = r.json() or {}
    except Exception:
        return ModuleResult()
    response_code = str(d.get("response_code") or "0")
    if response_code == "0":
        return ModuleResult()
    # Extract useful intel
    domains = d.get("domains") or []
    emails = d.get("emails") or []
    hashes = d.get("hashes") or []
    votes = d.get("votes") or 0
    if not domains and not emails and not hashes and not votes:
        return ModuleResult()
    url = f"https://www.threatcrowd.org/email.php?email={quote_plus(indicator)}" if "@" in s else f"https://www.threatcrowd.org/domain.php?domain={indicator}"
    snippet_parts = []
    if domains:
        snippet_parts.append(f"related_domains={len(domains)}")
    if emails:
        snippet_parts.append(f"related_emails={len(emails)}")
    if hashes:
        snippet_parts.append(f"malware_hashes={len(hashes)}")
    if votes:
        snippet_parts.append(f"votes={votes}")
    return ModuleResult(findings=[Finding(
        kind="exposure", source="threatcrowd_intel",
        title=f"ThreatCrowd: {indicator} — threat intelligence found",
        url=url,
        snippet=f"ThreatCrowd: {' '.join(snippet_parts)}",
        evidence="api_check", tier=1,
        data={"class": "breach", "platform": "threatcrowd",
              "value": indicator, "url": url},
    )])


# ---------------------------------------------------------------------------
# 8. Censys.io — IP/domain host search
# ---------------------------------------------------------------------------

async def censys_intel(client: Client, seed: str) -> ModuleResult:
    """Censys.io: host search for IP or domain infrastructure intel."""
    s = seed.strip().lower()
    if "@" in s:
        query = s.split("@")[1]
    else:
        query = re.sub(r"^https?://", "", s).split("/")[0]
    if not query or "." not in query:
        return ModuleResult(skipped="censys_intel: no domain/IP")
    r = await client.get(
        f"https://search.censys.io/api/v2/hosts/search?q={quote_plus(query)}&per_page=1",
        headers={"User-Agent": "Mozilla/5.0", "Accept": "application/json"},
    )
    if r.status_code != 200:
        return ModuleResult()
    try:
        d = r.json() or {}
    except Exception:
        return ModuleResult()
    result = d.get("result") or {}
    total = result.get("total") or d.get("total") or 0
    if not total:
        return ModuleResult()
    url = f"https://search.censys.io/search?resource=hosts&q={quote_plus(query)}"
    return ModuleResult(findings=[Finding(
        kind="exposure", source="censys_intel",
        title=f"Censys: {query} — {total} host(s) exposed",
        url=url,
        snippet=f"Censys.io: {total} hosts matching {query} with open ports/services",
        evidence="api_check", tier=2,
        data={"class": "breach", "platform": "censys",
              "value": query, "url": url, "total": total},
    )])


# ---------------------------------------------------------------------------
# 9. IPinfo.io — JSON carrier + country for IPs
# ---------------------------------------------------------------------------

async def ipinfo_intel(client: Client, seed: str) -> ModuleResult:
    """IPinfo.io: JSON carrier, ISP, country for IP addresses."""
    s = seed.strip()
    if not re.match(r"^\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}$", s):
        return ModuleResult(skipped="ipinfo_intel: not an IPv4 address")
    r = await client.get(
        f"https://ipinfo.io/{s}/json",
        headers={"User-Agent": "Mozilla/5.0", "Accept": "application/json"},
    )
    if r.status_code != 200:
        return ModuleResult()
    try:
        d = r.json() or {}
    except Exception:
        return ModuleResult()
    org = d.get("org") or d.get("company", {}).get("name") or ""
    country = d.get("country") or ""
    city = d.get("city") or ""
    hostname = d.get("hostname") or ""
    if not org and not country:
        return ModuleResult()
    url = f"https://ipinfo.io/{s}"
    snippet_parts = [f"org={org}"] if org else []
    if country:
        snippet_parts.append(f"country={country}")
    if city:
        snippet_parts.append(f"city={city}")
    if hostname:
        snippet_parts.append(f"hostname={hostname}")
    return ModuleResult(findings=[Finding(
        kind="signal", source="ipinfo_intel",
        title=f"IPinfo: {s} — {org or country}",
        url=url,
        snippet="IPinfo.io: " + " ".join(snippet_parts),
        evidence="api_check", tier=2,
        data={"class": "tech", "platform": "ipinfo",
              "value": s, "url": url, "org": org, "country": country},
    )])


# ---------------------------------------------------------------------------
# 10. MaxMind GeoIP — IP geolocation via demo page
# ---------------------------------------------------------------------------

async def maxmind_intel(client: Client, seed: str) -> ModuleResult:
    """MaxMind GeoIP: IP geolocation check via public demo endpoint."""
    s = seed.strip()
    if not re.match(r"^\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}$", s):
        return ModuleResult(skipped="maxmind_intel: not an IPv4 address")
    r = await client.get(
        f"https://www.maxmind.com/en/geoip-demo",
        params={"ip": s},
        headers={"User-Agent": "Mozilla/5.0", "Accept": "application/json"},
    )
    if r.status_code != 200:
        return ModuleResult()
    try:
        d = r.json() or {}
    except Exception:
        text = r.text or ""
        # Fallback: parse HTML for country/city
        country_match = re.search(r'"country_name"\s*:\s*"([^"]+)"', text)
        city_match = re.search(r'"city"\s*:\s*"([^"]+)"', text)
        if not country_match:
            return ModuleResult()
        d = {"country": country_match.group(1),
             "city": city_match.group(1) if city_match else ""}
    country = d.get("country") or d.get("country_name") or d.get("traits", {}).get("country_name") or ""
    city = d.get("city") or d.get("city_name") or ""
    isp = d.get("isp") or d.get("organization") or d.get("traits", {}).get("isp") or ""
    if not country and not isp:
        return ModuleResult()
    url = f"https://www.maxmind.com/en/geoip-demo?ip={s}"
    parts = []
    if country:
        parts.append(f"country={country}")
    if city:
        parts.append(f"city={city}")
    if isp:
        parts.append(f"isp={isp}")
    return ModuleResult(findings=[Finding(
        kind="signal", source="maxmind_intel",
        title=f"MaxMind GeoIP: {s} — {country}" + (f", {city}" if city else ""),
        url=url,
        snippet="MaxMind GeoIP: " + " ".join(parts),
        evidence="api_check", tier=2,
        data={"class": "tech", "platform": "maxmind",
              "value": s, "url": url, "country": country, "city": city, "isp": isp},
    )])


# ---------------------------------------------------------------------------
# 11. IPQualityScore — fraud/proxy/VPN scoring for IPs
# ---------------------------------------------------------------------------

async def ipqualityscore_intel(client: Client, seed: str) -> ModuleResult:
    """IPQualityScore: fraud, proxy, VPN, bot score for IP addresses."""
    s = seed.strip()
    if not re.match(r"^\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}$", s):
        return ModuleResult(skipped="ipqualityscore_intel: not an IPv4 address")
    r = await client.get(
        f"https://www.ipqualityscore.com/api/json/ip/IPQS_PLACEHOLDER/{s}",
        headers={"User-Agent": "Mozilla/5.0", "Accept": "application/json"},
    )
    if r.status_code != 200:
        return ModuleResult()
    try:
        d = r.json() or {}
    except Exception:
        return ModuleResult()
    success = d.get("success") or False
    fraud_score = d.get("fraud_score") or 0
    proxy = d.get("proxy") or False
    vpn = d.get("vpn") or False
    bot = d.get("bot_status") or False
    if not success or (fraud_score == 0 and not proxy and not vpn and not bot):
        return ModuleResult()
    url = f"https://www.ipqualityscore.com/free-ip-lookup-proxy-vpn-test/lookup/{s}"
    flags = []
    if proxy:
        flags.append("proxy")
    if vpn:
        flags.append("vpn")
    if bot:
        flags.append("bot")
    tier = 1 if fraud_score > 75 else 2
    return ModuleResult(findings=[Finding(
        kind="exposure", source="ipqualityscore_intel",
        title=f"IPQS: {s} — fraud_score={fraud_score}" + (f" [{','.join(flags)}]" if flags else ""),
        url=url,
        snippet=f"IPQualityScore: fraud={fraud_score} proxy={proxy} vpn={vpn} bot={bot}",
        evidence="api_check", tier=tier,
        data={"class": "breach", "platform": "ipqualityscore",
              "value": s, "url": url, "fraud_score": fraud_score},
    )])


# ---------------------------------------------------------------------------
# 11. FraudLabs Pro — IP fraud screening
# ---------------------------------------------------------------------------

async def fraud_labs_intel(client: Client, seed: str) -> ModuleResult:
    """FraudLabs Pro: demo IP fraud screening."""
    s = seed.strip()
    if not re.match(r"^\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}$", s):
        return ModuleResult(skipped="fraud_labs_intel: not an IPv4 address")
    r = await client.get(
        f"https://api.fraudlabspro.com/v3/order/screen?ip={s}&key=demo",
        headers={"User-Agent": "Mozilla/5.0", "Accept": "application/json"},
    )
    if r.status_code != 200:
        return ModuleResult()
    try:
        d = r.json() or {}
    except Exception:
        return ModuleResult()
    ip_data = d.get("ip_geolocation") or d.get("ip") or {}
    fraud_risk = d.get("fraud_score") or d.get("ip_fraud_score") or ip_data.get("fraud_score") or 0
    is_proxy = ip_data.get("is_proxy") or False
    is_vpn = ip_data.get("is_vpn") or False
    country = ip_data.get("country_code") or ""
    if not fraud_risk and not is_proxy and not is_vpn:
        return ModuleResult()
    url = f"https://www.fraudlabspro.com/resources/ip-geolocation/{s}"
    return ModuleResult(findings=[Finding(
        kind="signal", source="fraud_labs_intel",
        title=f"FraudLabs: {s} — fraud_score={fraud_risk}" + (f" [{country}]" if country else ""),
        url=url,
        snippet=f"FraudLabs Pro: fraud_score={fraud_risk} proxy={is_proxy} vpn={is_vpn} country={country}",
        evidence="api_check", tier=2,
        data={"class": "tech", "platform": "fraud_labs",
              "value": s, "url": url, "fraud_score": fraud_risk, "country": country},
    )])


# ---------------------------------------------------------------------------
# 12. APIVoid IP reputation
# ---------------------------------------------------------------------------

async def apivoid_intel(client: Client, seed: str) -> ModuleResult:
    """APIVoid: IP reputation check via demo endpoint."""
    s = seed.strip()
    if not re.match(r"^\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}$", s):
        return ModuleResult(skipped="apivoid_intel: not an IPv4 address")
    r = await client.get(
        f"https://endpoint.apivoid.com/iprep/v1/pay-as-you-go/?key=demo&ip={s}",
        headers={"User-Agent": "Mozilla/5.0", "Accept": "application/json"},
    )
    if r.status_code != 200:
        return ModuleResult()
    try:
        d = r.json() or {}
    except Exception:
        return ModuleResult()
    data = d.get("data") or {}
    report = data.get("report") or {}
    blacklists = report.get("blacklists") or {}
    detections = blacklists.get("detections") or 0
    engines_count = blacklists.get("engines_count") or 0
    is_blacklisted = report.get("blacklisted") or False
    if not detections and not is_blacklisted:
        return ModuleResult()
    url = f"https://www.apivoid.com/api/iprep/?ip={s}"
    return ModuleResult(findings=[Finding(
        kind="exposure", source="apivoid_intel",
        title=f"APIVoid: {s} — {detections}/{engines_count} blacklists",
        url=url,
        snippet=f"APIVoid: {detections} blacklist detections out of {engines_count} engines for {s}",
        evidence="api_check", tier=1 if detections > 2 else 2,
        data={"class": "breach", "platform": "apivoid",
              "value": s, "url": url, "detections": detections},
    )])


# ---------------------------------------------------------------------------
# 13. Blocklist.de — SSH/spam/brute-force reports
# ---------------------------------------------------------------------------

async def blocklist_de_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Blocklist.de: check IP for SSH/spam/brute-force abuse reports."""
        s = seed.strip()
        if not re.match(r"^\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}$", s):
            return ModuleResult(skipped="blocklist_de_intel: not an IPv4 address")
        r = await client.get(
            f"https://api.blocklist.de/api.php?ip={s}",
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if r.status_code != 200:
            return ModuleResult()
        text = (r.text or "").strip()
        # Response: "attacks: N" or "listed" / "not listed"
        if not text or "0" == text or "not listed" in text.lower():
            return ModuleResult()
        match = re.search(r"attacks[:\s]+(\d+)", text, re.IGNORECASE)
        count = int(match.group(1)) if match else 1
        if count == 0:
            return ModuleResult()
        url = f"https://www.blocklist.de/en/search.html?ip={s}&action=search"
        return ModuleResult(findings=[Finding(
            kind="exposure", source="blocklist_de_intel",
            title=f"Blocklist.de: {s} — {count} attack report(s)",
            url=url,
            snippet=f"Blocklist.de: {count} SSH/spam/brute-force reports for {s}",
            evidence="api_check", tier=1,
            data={"class": "breach", "platform": "blocklist_de",
                  "value": s, "url": url, "attacks": count},
        )])


    # ---------------------------------------------------------------------------
    # 14. Spamhaus ZEN DNSBL check
    # ---------------------------------------------------------------------------
    except Exception:
        return ModuleResult()

async def spamhaus_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Spamhaus: ZEN DNSBL check for IP via DNS TXT lookup."""
        s = seed.strip()
        if not re.match(r"^\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}$", s):
            return ModuleResult(skipped="spamhaus_intel: not an IPv4 address")
        # Reverse the IP octets for DNSBL query
        parts = s.split(".")
        reversed_ip = ".".join(reversed(parts))
        dnsbl_query = f"{reversed_ip}.zen.spamhaus.org"
        # Use Spamhaus lookup API (web-based)
        r = await client.get(
            f"https://check.spamhaus.org/listed/?searchterm={s}",
            headers={"User-Agent": "Mozilla/5.0", "Accept": "text/html"},
        )
        if r.status_code != 200:
            return ModuleResult()
        text = r.text or ""
        if "listed" not in text.lower() or "not listed" in text.lower():
            return ModuleResult()
        # Identify which lists
        lists_found = []
        for lst in ["SBL", "XBL", "PBL", "DBL", "ZEN"]:
            if lst in text:
                lists_found.append(lst)
        url = f"https://check.spamhaus.org/listed/?searchterm={s}"
        return ModuleResult(findings=[Finding(
            kind="exposure", source="spamhaus_intel",
            title=f"Spamhaus: {s} listed in {', '.join(lists_found) or 'DNSBL'}",
            url=url,
            snippet=f"Spamhaus ZEN: {s} is listed in spam/abuse blacklists: {', '.join(lists_found) or 'unknown'}",
            evidence="api_check", tier=1,
            data={"class": "breach", "platform": "spamhaus",
                  "value": s, "url": url, "lists": lists_found},
        )])


    # ---------------------------------------------------------------------------
    # 15. MXToolBox blacklist check
    # ---------------------------------------------------------------------------
    except Exception:
        return ModuleResult()

async def mxtoolbox_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """MXToolBox: DNS blacklist check for IP or domain."""
        s = seed.strip().lower()
        if "@" in s:
            target = s.split("@")[1]
        elif re.match(r"^\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}$", s):
            target = s
        else:
            target = re.sub(r"^https?://", "", s).split("/")[0]
        if not target or ("." not in target):
            return ModuleResult(skipped="mxtoolbox_intel: no valid target")
        r = await client.get(
            f"https://mxtoolbox.com/SuperTool.aspx?action=blacklist%3A{quote_plus(target)}&run=toolpage",
            headers={"User-Agent": "Mozilla/5.0", "Accept": "text/html"},
        )
        if r.status_code != 200:
            return ModuleResult()
        text = r.text or ""
        # Count blacklist hits
        match_listed = re.findall(r'(?:LISTED|blacklisted|fail)', text, re.IGNORECASE)
        count = len(match_listed)
        if count == 0:
            return ModuleResult()
        url = f"https://mxtoolbox.com/SuperTool.aspx?action=blacklist%3A{quote_plus(target)}"
        return ModuleResult(findings=[Finding(
            kind="exposure", source="mxtoolbox_intel",
            title=f"MXToolBox: {target} — {count} blacklist listing(s)",
            url=url,
            snippet=f"MXToolBox DNS blacklist: {count} listings for {target}",
            evidence="api_check", tier=1 if count > 2 else 2,
            data={"class": "breach", "platform": "mxtoolbox",
                  "value": target, "url": url, "listings": count},
        )])
    except Exception:
        return ModuleResult()

