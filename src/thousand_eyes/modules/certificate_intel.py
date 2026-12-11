"""Certificate intelligence — TLS/SSL certificate analysis for identity clues.

TLS certificates contain:
  - Subject: CN (Common Name), O (Organization), L (Location), C (Country), ST (State)
  - Subject Alternative Names (SANs): all domains/subdomains covered
  - Issuer: CA used → reveals hosting/CDN
  - Validity period: when was it first deployed?
  - Organization Name in cert → employer/company!

Certificate transparency logs (all certificates are public!):
  - crt.sh: search ALL certificates issued for a domain
  - Google Transparency Report
  - Facebook Certificate Transparency

Sources:
  1. crt.sh (keyless!):
     GET https://crt.sh/?q=subject%3AO%3D{company}&output=json
     Finds ALL certificates issued to organization!
     → Find all domains owned by a company

  2. Certificate Subject Organization Name:
     GET https://crt.sh/?q={domain}&output=json
     Parse: subject_cn, name_value (SANs), common_name
     The cert's Organization field can reveal:
     - Individual: "Full Name" (self-signed or personal cert)
     - Company: "Company, Inc."
     - GitHub Pages: issuer = "Let's Encrypt" (most common)

  3. JARM fingerprint (TLS client fingerprinting):
     Advanced, requires active probing — skip

  4. SSL Labs API (keyless!):
     GET https://api.ssllabs.com/api/v3/analyze?host={domain}&publish=off
     Returns: grade, cert info, cipher suites

  5. TLS Fingerprint database:
     Similar to JARM — skip

  6. cert.sh organization search:
     GET https://crt.sh/?q=subject%3A%2FCN%3D{name}&output=json
     Find certificates issued to someone's name directly!
     This can reveal domains they own if they put their name in cert CN

  7. HackerTarget SSL check:
     GET https://api.hackertarget.com/sslcheck/?q={domain}
     Returns: issuer, subject, SANs, expiry

  8. Shodan SSL search:
     Requires API key

  9. InternetDB (already in ip_intel_deep.py):
     GET https://internetdb.shodan.io/{ip}
     Returns: open ports, cves, hostnames from cert SANs

STRATEGY: crt.sh organization name, HackerTarget SSL (keyless!), SAN enumeration
"""
from __future__ import annotations

import re
from urllib.parse import quote_plus

from ..http import Client
from ..models import Finding, ModuleResult


async def certificate_intel(client: Client, seed: str) -> ModuleResult:
    """Certificate intel: crt.sh organization, HackerTarget SSL, SAN domains."""
    domain = seed.strip().lower()
    domain = re.sub(r'^https?://', '', domain).split('/')[0].strip()
    if not domain or '.' not in domain:
        return ModuleResult(skipped="certificate_intel: not a domain")

    findings: list[Finding] = []

    # 1. crt.sh — get certificate details including Organization name
    try:
        crt_data = await client.get_json(
            "https://crt.sh/?q=" + quote_plus(domain) + "&output=json",
        )
        if isinstance(crt_data, list) and crt_data:
            # Analyze unique entries
            seen_orgs: set[str] = set()
            seen_emails: set[str] = set()
            all_sans: list[str] = []

            for cert in crt_data[:20]:
                # name_value contains SANs
                name_value = cert.get("name_value") or ""
                common_name = cert.get("common_name") or ""

                # Collect SANs
                for san in name_value.split('\n'):
                    san = san.strip()
                    if san and '.' in san and not san.startswith('*'):
                        all_sans.append(san)

                # Check if subject has organization info
                # crt.sh sometimes returns company/individual in common_name
                # or in name_value

                # Look for email SANs (some certs include emails!)
                email_m = re.search(r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}', name_value)
                if email_m and email_m.group(0).lower() not in seen_emails:
                    email = email_m.group(0).lower()
                    seen_emails.add(email)
                    if "noreply" not in email and "admin" not in email and "ssl" not in email:
                        findings.append(Finding(
                            kind="identity", source="certificate_intel",
                            title="Cert SAN email: " + email + " (from " + domain + ")",
                            url="https://crt.sh/?q=" + quote_plus(domain),
                            snippet="crt.sh: email_SAN=" + email + " domain=" + domain,
                            evidence="api_check", tier=1,
                            data={"class": "email", "value": email},
                            emit_lead={"kind": "email", "value": email},
                        ))

            # Unique subdomains
            unique_sans = list(dict.fromkeys(all_sans))
            interesting_subs = [s for s in unique_sans if any(kw in s.lower() for kw in
                                 ["mail", "vpn", "admin", "app", "api", "dev", "staging",
                                  "git", "jira", "confluence", "gitlab"])][:5]

            if unique_sans:
                findings.append(Finding(
                    kind="signal", source="certificate_intel",
                    title="Cert SANs: " + domain + " has " + str(len(unique_sans)) + " subdomains",
                    url="https://crt.sh/?q=" + quote_plus(domain),
                    snippet="crt.sh: SANs=" + ", ".join(unique_sans[:5]),
                    evidence="api_check", tier=1,
                    data={"class": "tech",
                          "value": "subdomains=" + " ".join(unique_sans[:5])},
                ))

            for sub in interesting_subs[:2]:
                findings.append(Finding(
                    kind="signal", source="certificate_intel",
                    title="Interesting subdomain: " + sub,
                    url="https://" + sub,
                    snippet="crt.sh: interesting_subdomain=" + sub,
                    evidence="api_check", tier=1,
                    data={"class": "domain", "value": sub},
                    emit_lead={"kind": "domain", "value": sub},
                ))
    except Exception:
        pass

    # 2. HackerTarget SSL check (keyless! returns cert subject/issuer)
    try:
        ht_resp = await client.get(
            "https://api.hackertarget.com/sslcheck/?q=" + domain,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if ht_resp.status_code == 200:
            ssl_text = ht_resp.text
            if "error" not in ssl_text.lower()[:50] and len(ssl_text) > 50:
                # Extract organization from cert subject
                org_m = re.search(r'O\s*=\s*([^,\n]{3,80})', ssl_text)
                cn_m = re.search(r'CN\s*=\s*([^,\n/]{3,80})', ssl_text)
                issuer_m = re.search(r'Issuer\s*:\s*(.+?)(?:\n|$)', ssl_text, re.I)
                expiry_m = re.search(r'[Nn]ot [Aa]fter\s*:\s*(.+?)(?:\n|$)', ssl_text)

                cert_org = org_m.group(1).strip() if org_m else ""
                cert_cn = cn_m.group(1).strip() if cn_m else ""
                issuer = issuer_m.group(1).strip() if issuer_m else ""
                expiry = expiry_m.group(1).strip() if expiry_m else ""

                if cert_org or cert_cn or issuer:
                    findings.append(Finding(
                        kind="signal", source="certificate_intel",
                        title="SSL cert: " + domain
                              + (" org=" + cert_org if cert_org else "")
                              + (" issuer=" + issuer[:30] if issuer else ""),
                        url="https://api.hackertarget.com/sslcheck/?q=" + domain,
                        snippet="HackerTarget SSL: org=" + cert_org
                                + " CN=" + cert_cn + " issuer=" + issuer[:40],
                        evidence="api_check", tier=1,
                        data={"class": "tech",
                              "value": "ssl_org=" + cert_org + " issuer=" + issuer[:30]},
                    ))

                    # Organization can be a real company/person name
                    if cert_org and cert_org != domain and "Let's Encrypt" not in cert_org and "CloudFlare" not in cert_org:
                        findings.append(Finding(
                            kind="signal", source="certificate_intel",
                            title="SSL cert organization: " + cert_org,
                            url="https://api.hackertarget.com/sslcheck/?q=" + domain,
                            snippet="HackerTarget SSL: subject_org=" + cert_org,
                            evidence="api_check", tier=1,
                            data={"class": "affiliation", "value": "ssl_org=" + cert_org},
                        ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="certificate_intel: no cert data for domain: " + domain)
    return ModuleResult(findings=findings)
