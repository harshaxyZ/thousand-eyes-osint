"""Domain pivot v2 — deeper domain/email pivoting techniques.

When we have a domain or email, there are MANY pivots possible:

  1. Find all email addresses at a domain:
     Hunter.io (requires API key) — skip

     But alternatives:
     - GitHub code search for "@domain.com" in repos
     - Already done in github_code_search.py

  2. WHOIS email pivot:
     If registrant email is found, search for other domains with same email
     ViewDNS.info reverse WHOIS (keyless!):
     GET https://viewdns.info/reversewhois/?q={email}
     Returns: domains registered to that email!

  3. Google Analytics ID pivot:
     If domain has Google Analytics UA-XXXXX-X or G-XXXXXXXX IDs,
     other domains with same ID are under same person/org!

     BuiltWith (requires auth) — skip

     Keyless: search "UA-XXXXXXX" on GitHub (via github code search)

  4. Adsense ID pivot:
     pub-XXXXXXXXXXXXXXXX — same as Analytics pivot

  5. Favicon hash pivot:
     Shodan has favicon hash index (requires auth)
     But we can compute favicon hash and log it

  6. ViewDNS.info reverse IP (keyless!):
     GET https://api.viewdns.info/reverseip/?host={domain}&apikey={key}&output=json
     Requires auth

     Web scraping (keyless but HTML only):
     GET https://viewdns.info/reverseip/?host={ip}
     Returns: list of co-hosted domains!

  7. HackerTarget DNS lookup (keyless!):
     GET https://api.hackertarget.com/reverseiplookup/?q={ip}
     Returns: co-hosted domain names (simple text format)!
     Already in hackertarget.py

  8. Passive DNS:
     SecurityTrails (requires auth)
     RiskIQ (requires auth)

     FARSIGHT DNSDB (requires auth) — skip

     But pdns.circl.lu (keyless!):
     GET https://www.circl.lu/pdns/query/{domain}
     Returns: passive DNS records (historical A/MX records!)
     FREE and keyless! GOLD!

  9. Certificate Transparency email extraction:
     crt.sh already in crt_email.py

  10. ARIN RDAP (keyless!):
      GET https://rdap.arin.net/registry/ip/{ip}
      Returns: IP ownership (org name, NOC email, abuse email!)
      GOLD for IP OSINT!

STRATEGY: CIRCL.LU passive DNS (historical IPs + MX!), ARIN RDAP (org NOC email!), ViewDNS reverse WHOIS
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


async def domain_pivot2(client: Client, seed: str) -> ModuleResult:
    """Domain pivot v2: CIRCL passive DNS (historical!), ARIN RDAP (org NOC email!), ViewDNS."""
    seed = seed.strip()
    is_ip = "." in seed and all(p.isdigit() for p in seed.split(".")) and len(seed.split(".")) == 4
    is_domain = "." in seed and " " not in seed and "@" not in seed and not is_ip

    if not (is_ip or is_domain):
        return ModuleResult(skipped="domain_pivot2: not a domain or IP")

    findings: list[Finding] = []

    # 1. CIRCL.LU passive DNS (keyless!)
    try:
        pdns_resp = await client.get_json(
            "https://www.circl.lu/pdns/query/" + seed,
            headers={"Accept": "application/json",
                     "User-Agent": "Mozilla/5.0"},
        )
        # Returns newline-delimited JSON or array
        if isinstance(pdns_resp, list):
            records = pdns_resp[:10]
        elif isinstance(pdns_resp, dict):
            records = [pdns_resp]
        else:
            records = []

        # Collect unique IPs
        seen_ips: set[str] = set()
        for record in records[:8]:
            if not isinstance(record, dict):
                continue
            rtype = record.get("rrtype") or ""
            rvalue = record.get("rdata") or ""
            rname = record.get("rrname") or ""
            count = record.get("count") or 0
            time_last = record.get("time_last") or ""

            if rtype in ("A", "AAAA") and rvalue and rvalue not in seen_ips:
                seen_ips.add(str(rvalue))
                findings.append(Finding(
                    kind="signal", source="domain_pivot2",
                    title="Passive DNS: " + str(rname) + " → " + str(rvalue) + " (" + str(rtype) + ")",
                    url="https://www.circl.lu/pdns/query/" + seed,
                    snippet="CIRCL pDNS: name=" + str(rname) + " ip=" + str(rvalue)
                            + (" count=" + str(count) if count else "")
                            + (" last=" + str(time_last)[:10] if time_last else ""),
                    evidence="api_check", tier=2,
                    data={"class": "identity",
                          "value": "pdns_a_record=" + str(rvalue) + " name=" + str(rname)},
                ))
    except Exception:
        pass

    # 2. ARIN RDAP for IP address (org name + NOC email!)
    if is_ip:
        try:
            arin_data = await client.get_json(
                "https://rdap.arin.net/registry/ip/" + seed,
            )
            if isinstance(arin_data, dict):
                # Extract org name and NOC email from entities
                org_name = ""
                noc_email = ""

                # vcard or entities
                entities = arin_data.get("entities") or []
                for entity in entities[:5]:
                    if not isinstance(entity, dict):
                        continue
                    roles = entity.get("roles") or []
                    vcardArray = entity.get("vcardArray") or []

                    if "registrant" in roles or "administrative" in roles or "noc" in roles:
                        # vcard format: ["vcard", [[key, {}, type, value], ...]]
                        if isinstance(vcardArray, list) and len(vcardArray) >= 2:
                            vcard = vcardArray[1] if isinstance(vcardArray[1], list) else []
                            for entry in vcard:
                                if isinstance(entry, list) and len(entry) >= 4:
                                    key = entry[0] or ""
                                    val = entry[3] or ""
                                    if key == "fn":
                                        org_name = str(val).strip()
                                    elif key == "email":
                                        noc_email = str(val).strip()

                name = arin_data.get("name") or ""
                if name and not org_name:
                    org_name = name

                if org_name:
                    findings.append(Finding(
                        kind="identity", source="domain_pivot2",
                        title="ARIN: " + seed + " registered to " + org_name,
                        url="https://rdap.arin.net/registry/ip/" + seed,
                        snippet="ARIN RDAP: ip=" + seed + " org=" + org_name
                                + (" noc_email=" + noc_email if noc_email else ""),
                        evidence="api_check", tier=1,
                        data={"class": "affiliation",
                              "value": "arin_org=" + org_name + " ip=" + seed},
                    ))

                    if noc_email:
                        findings.append(Finding(
                            kind="identity", source="domain_pivot2",
                            title="ARIN NOC email: " + noc_email,
                            url="https://rdap.arin.net/registry/ip/" + seed,
                            snippet="ARIN RDAP: noc_email=" + noc_email + " org=" + org_name,
                            evidence="api_check", tier=1,
                            data={"class": "email", "value": noc_email},
                            emit_lead={"kind": "email", "value": noc_email},
                        ))
        except Exception:
            pass

    if not findings:
        return ModuleResult(error="domain_pivot2: no pivot data for: " + seed)
    return ModuleResult(findings=findings)
