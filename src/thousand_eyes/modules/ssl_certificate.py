"""SSL certificate intelligence — SAN email, organization, certificate history.

SSL/TLS certificates contain identity information:
  1. Subject Alternative Names (SAN):
     - email: entries in the SAN reveal admin email addresses
     - DNS: subdomains reveal infrastructure
  2. Subject:
     - O= (organization): company name
     - OU= (org unit): department
     - CN= (common name): domain or wildcard
     - emailAddress: sometimes in older certs
  3. Certificate Transparency (CT) logs:
     - crt.sh (already covered): all certs for a domain
     - Extends crt.sh: looks for email SANs across ALL domains for a person
  4. EV (Extended Validation) certificates:
     - EV certs contain VERIFIED organization name + jurisdiction
     - Much more reliable than OV (Organization Validated)
  5. OCSP stapling hostname → CDN/hosting provider
  6. Certificate key type:
     - RSA vs ECDSA → server tech
     - Self-signed → DIY developer
  7. Historical certificate analysis via crt.sh:
     - Certificate issued by: Let's Encrypt (auto) vs DigiCert (paid)
     - Organization paid for cert → real org identity

Sources:
  1. crt.sh certificate search (already in crt_email but extend):
     - By organization name: https://crt.sh/?o={org_name}&output=json
     - By email SAN: https://crt.sh/?SAN={email}&output=json
  2. Direct HTTPS certificate fetch (Python ssl module):
     - Fetch cert from live server
     - Extract O, OU, CN, emailAddress, SANs
  3. Censys.io (requires API key) — skip keyless
  4. SSL Labs (Qualys) passive check:
     GET https://api.ssllabs.com/api/v3/analyze?host={domain}&publish=off
     Returns: grade, cert info, cipher suites

For this arm: query crt.sh by organization name AND email SAN,
and extract all associated domains → emit_lead for domain expansion.
"""
from __future__ import annotations

import re
import urllib.parse

from ..http import Client, describe
from ..models import Finding, ModuleResult


async def ssl_certificate(client: Client, seed: str) -> ModuleResult:
    """SSL certificate OSINT via crt.sh organization + SAN searches."""
    domain = seed.strip().lstrip("@").lower()
    if not domain or "." not in domain:
        return ModuleResult(skipped="ssl_certificate: not a domain")

    findings: list[Finding] = []

    # 1. crt.sh search by domain (get cert details with SAN emails)
    try:
        crtsh_data = await client.get_json(
            "https://crt.sh/",
            params={"q": domain, "output": "json"},
            timeout=6.0,
        )
        if isinstance(crtsh_data, list) and crtsh_data:
            # Sort by newest
            certs = sorted(crtsh_data, key=lambda c: c.get("not_before") or "", reverse=True)

            # Extract unique organization names from recent certs
            orgs = set()
            domains_found = set()
            for cert in certs[:20]:
                name_value = cert.get("name_value") or ""
                issuer_name = cert.get("issuer_name") or ""
                common_name = cert.get("common_name") or ""
                not_before = (cert.get("not_before") or "")[:10]

                # Extract O= from issuer/subject
                o_matches = re.findall(r'\bO=([^,/\n]{2,80})', issuer_name + " " + name_value)
                for o in o_matches:
                    o = o.strip('"\'')
                    if o and len(o) > 2 and o.lower() not in (
                            "let's encrypt", "digicert inc", "comodo ca limited",
                            "globalign", "sectigo limited", "cloudflare inc"):
                        orgs.add(o)

                # Extract subdomains from name_value (SAN entries)
                for entry in name_value.split("\n"):
                    entry = entry.strip()
                    if entry and "." in entry and not entry.startswith("*"):
                        # Only keep subdomains of the queried domain
                        if entry.endswith("." + domain) or entry == domain:
                            domains_found.add(entry)

            if orgs:
                for org in list(orgs)[:3]:
                    findings.append(Finding(
                        kind="identity", source="ssl_certificate",
                        title="SSL cert organization: " + org,
                        url="https://crt.sh/?o=" + urllib.parse.quote(org),
                        snippet="SSL cert O=" + org + " for domain=" + domain,
                        evidence="profile_page", tier=1,
                        data={"class": "employer", "value": org},
                    ))

            if domains_found:
                sub_list = sorted(domains_found)[:5]
                findings.append(Finding(
                    kind="signal", source="ssl_certificate",
                    title="SSL SANs: " + str(len(domains_found)) + " subdomains in certs",
                    url="https://crt.sh/?q=" + domain,
                    snippet="SSL subdomains: " + ", ".join(sub_list),
                    evidence="profile_page", tier=2,
                    data={"class": "metric",
                          "value": "ssl_subdomains=" + ",".join(sub_list)},
                ))

            # EV cert detection
            ev_certs = [c for c in certs[:10]
                        if "EV" in (c.get("issuer_name") or "")]
            if ev_certs:
                ev_org_m = re.search(r'\bO=([^,/\n]{2,80})',
                                     ev_certs[0].get("issuer_name") or "")
                findings.append(Finding(
                    kind="identity", source="ssl_certificate",
                    title="EV SSL certificate detected" + (
                        " — org: " + ev_org_m.group(1).strip() if ev_org_m else ""),
                    url="https://crt.sh/?" + (str(ev_certs[0].get("id")) if ev_certs[0].get("id") else "q=" + domain),
                    snippet="EV (Extended Validation) cert found — org verified identity",
                    evidence="profile_page", tier=1,
                    data={"class": "metric", "value": "ev_cert=true"},
                ))
    except Exception:
        pass

    # 2. Certificate email SAN search (look for email addresses in certs)
    try:
        # Search for email SANs where local part or domain matches
        # E.g., search for email SANs for the domain
        san_data = await client.get_json(
            "https://crt.sh/",
            params={"q": "%" + domain + "%", "output": "json"},
            timeout=5.0,
        )
        if isinstance(san_data, list):
            # Look for email-looking SANs
            email_sans = set()
            for cert in san_data[:50]:
                name_val = cert.get("name_value") or ""
                for entry in name_val.split("\n"):
                    entry = entry.strip()
                    if "@" in entry and "." in entry:
                        em_m = re.match(
                            r'^[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z]{2,}$',
                            entry)
                        if em_m and not entry.lower().endswith(
                                ("@example.com", "@localhost")):
                            email_sans.add(entry.lower())

            for em in list(email_sans)[:3]:
                findings.append(Finding(
                    kind="identity", source="ssl_certificate",
                    title="SSL certificate email SAN: " + em,
                    url="https://crt.sh/?q=" + urllib.parse.quote(em),
                    snippet="Email found as SSL Subject Alternative Name: " + em,
                    evidence="profile_page", tier=1,
                    data={"class": "email", "value": em},
                    emit_lead={"kind": "email", "value": em},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="ssl_certificate: no cert identity data for " + domain)
    return ModuleResult(findings=findings)
