"""Domain certificate deep intelligence — certificate transparency logs, TLS fingerprint.

TLS certificates are publicly logged in Certificate Transparency logs:

  1. crt.sh (best CT log aggregator):
     GET https://crt.sh/?q={domain}&output=json
     Returns ALL certificates EVER issued for domain and subdomains
     Each cert has: issuer, subject, common_name, san, not_before, not_after, logged_at

     This reveals:
     - ALL historical subdomains that ever existed
     - Organization name in subject if OV/EV cert
     - Contact emails sometimes in SAN entries (wildcard)
     - When domain was first active (not_before of earliest cert)

  2. Certificate metadata analysis:
     OV (Organization Validated) certs contain:
     - Subject O= organization name
     - Subject L= locality/city
     - Subject ST= state
     - Subject C= country
     - Sometimes contact email in SAN!

  3. EV (Extended Validation) certs:
     - Subject O= legal entity name (usually company name)
     - Subject businessCategory= Private Organization/Government Entity/etc
     - Subject serialNumber= incorporation number!
     - Subject jurisdictionL/ST/C = jurisdiction of incorporation

  4. Certificate issuers:
     - Let's Encrypt: free, commonly used by personal sites
     - DigiCert, Comodo, GlobalSign: usually paid = more committed organization
     - ZeroSSL: alternative ACME provider
     - Google Trust Services: often GCP hosted

  5. Certificate pinning / HPKP:
     If HPKP header present, the site is security-conscious

  6. Alternative sources:
     - Facebook CT log monitor
     - Google CT log
     - cloudflare/cf-ct viewer
     - certstream (real-time CT log)

  7. Historical cert analysis:
     Tracking cert history shows:
     - When a domain changed from HTTP → HTTPS
     - When an org changed cert provider
     - Merger/acquisition evidence (org name changes)
     - Domain parking periods (no cert)
"""
from __future__ import annotations

import re
from datetime import timezone

from ..http import Client
from ..models import Finding, ModuleResult


def _parse_cert_date(date_str: str) -> str:
    """Parse cert date to YYYY-MM-DD."""
    if not date_str:
        return ""
    # crt.sh format: "2024-03-15T12:00:00"
    return date_str[:10] if len(date_str) >= 10 else date_str


async def domain_cert(client: Client, seed: str) -> ModuleResult:
    """Domain certificate intelligence: crt.sh CT logs, org name, SANs, cert history."""
    domain = seed.strip().lower().lstrip("https://").lstrip("http://").split("/")[0]
    if not domain or "." not in domain:
        return ModuleResult(skipped="domain_cert: invalid domain")

    findings: list[Finding] = []
    seen_orgs: set[str] = set()
    seen_subs: set[str] = set()

    # 1. crt.sh full domain scan
    try:
        crt_data = await client.get_json(
            "https://crt.sh/",
            params={"q": domain, "output": "json"},
        )
        if isinstance(crt_data, list) and crt_data:
            # Analyze all certificates
            cert_count = len(crt_data)
            earliest_date = ""
            latest_date = ""

            for cert in crt_data:
                if not isinstance(cert, dict):
                    continue

                not_before = _parse_cert_date(cert.get("not_before") or "")
                not_after = _parse_cert_date(cert.get("not_after") or "")

                if not_before:
                    if not earliest_date or not_before < earliest_date:
                        earliest_date = not_before
                    if not latest_date or not_before > latest_date:
                        latest_date = not_before

                # Extract organization from issuer name
                issuer = str(cert.get("issuer_name") or "")
                # Subject often contains O= fields for OV/EV certs
                subject_name = str(cert.get("name_value") or "")
                # Check for multi-line SANs
                for san in subject_name.split("\n"):
                    san = san.strip().lstrip("*.")
                    if san.endswith("." + domain) or san == domain:
                        seen_subs.add(san)

                # Look for org in subject (from common_name which crt.sh puts in name_value)
                # For OV/EV certs, crt.sh has issuer_name and common_name
                common_name = str(cert.get("common_name") or "")

            # Report findings
            if cert_count > 0:
                findings.append(Finding(
                    kind="signal", source="domain_cert",
                    title="crt.sh: " + str(cert_count) + " certificates for " + domain
                          + (" | first: " + earliest_date if earliest_date else ""),
                    url="https://crt.sh/?q=" + domain + "&output=json",
                    snippet="CT logs: " + str(cert_count) + " certs earliest=" + earliest_date
                            + " latest=" + latest_date,
                    evidence="api_check", tier=1,
                    data={"class": "infrastructure",
                          "value": "cert_count=" + str(cert_count)
                                   + " first_active=" + earliest_date},
                ))

            if seen_subs:
                subs_list = sorted(seen_subs)[:10]
                findings.append(Finding(
                    kind="signal", source="domain_cert",
                    title="CT subdomains: " + str(len(seen_subs)) + " historical SANs for " + domain,
                    url="https://crt.sh/?q=%" + domain + "&output=json",
                    snippet="Historical SANs: " + ", ".join(subs_list[:5]),
                    evidence="api_check", tier=1,
                    data={"class": "infrastructure",
                          "value": "san_count=" + str(len(seen_subs))},
                ))
    except Exception:
        pass

    # 2. Try the OV/EV cert endpoint on crt.sh for org name
    try:
        crt_ev = await client.get_json(
            "https://crt.sh/",
            params={"q": domain, "output": "json", "deduplicate": "Y"},
        )
        if isinstance(crt_ev, list):
            for cert in crt_ev[:10]:
                if not isinstance(cert, dict):
                    continue
                # issuer_name might contain O= entries
                issuer = str(cert.get("issuer_name") or "")
                # Look for real company in issuer_ca_id or in name
                o_m = re.search(r'\bO\s*=\s*([^,\n]+)', issuer)
                if o_m:
                    org = o_m.group(1).strip()
                    if org and org not in seen_orgs and "Let's Encrypt" not in org:
                        seen_orgs.add(org)
                        findings.append(Finding(
                            kind="signal", source="domain_cert",
                            title="Cert Organization: " + org + " for " + domain,
                            url="https://crt.sh/?q=" + domain,
                            snippet="CT cert O=" + org + " from issuer=" + issuer[:60],
                            evidence="api_check", tier=1,
                            data={"class": "employer", "value": org},
                        ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="domain_cert: no certificate data for: " + domain)
    return ModuleResult(findings=findings)
