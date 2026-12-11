"""Certificate Transparency email extraction — crt.sh SAN email addresses.

SSL/TLS certificates are logged in public Certificate Transparency (CT) logs.
When a company or individual gets a certificate, the Subject Alternative Names
(SANs) may contain email addresses — especially for S/MIME certificates used
for email signing.

This arm queries crt.sh for certificates that contain the email or domain
and extracts any SAN email addresses.

Also:
  - For domain seeds: find all subdomains (certificate inventory)
  - For email seeds: find the company's cert → subdomains → more attack surface
  - Wildcard certs reveal the full scope of a company's infrastructure
"""
from __future__ import annotations

import re
from collections import Counter

from ..http import Client, describe
from ..models import Finding, ModuleResult

_CRT = "https://crt.sh"


async def crt_email(client: Client, seed: str) -> ModuleResult:
    """Extract emails and subdomains from CT logs."""
    seed = seed.strip().lower()
    is_email = "@" in seed
    findings: list[Finding] = []

    if is_email:
        # Search for certificates issued for this email (S/MIME)
        query = seed
    else:
        # Domain — find all subdomains and cert inventory
        # Strip leading www. or wildcard
        query = seed.lstrip("*.").lstrip("www.")

    # 1. crt.sh JSON API
    try:
        resp_data = await client.get_json(
            _CRT + "/?q=" + query + "&output=json",
            timeout=10.0,
        )
        entries = resp_data or []
        if not isinstance(entries, list):
            entries = []

        emails_found: Counter = Counter()
        subdomains_found: Counter = Counter()
        issuers: Counter = Counter()
        seen_ids: set[int] = set()

        for entry in entries[:100]:  # limit to 100 certs
            cert_id = entry.get("id") or 0
            if cert_id in seen_ids:
                continue
            seen_ids.add(cert_id)

            common_name = entry.get("common_name") or ""
            name_value = entry.get("name_value") or ""
            issuer_name = entry.get("issuer_name") or ""
            not_before = entry.get("not_before") or ""

            # Extract email SANs
            for name in [common_name] + name_value.split("\n"):
                name = name.strip()
                if "@" in name and "." in name:
                    # It's an email SAN
                    em = name.lower()
                    if em != seed:  # don't echo the query back
                        emails_found[em] += 1
                elif name and not name.startswith("*"):
                    # It's a hostname/subdomain
                    if query in name or (is_email and query.split("@")[1] in name):
                        subdomains_found[name] += 1

            # Track issuers
            if issuer_name:
                ca_m = re.search(r"O=([^,]+)", issuer_name)
                if ca_m:
                    issuers[ca_m.group(1).strip()] += 1

        # Emit emails
        for email, count in emails_found.most_common(5):
            findings.append(Finding(
                kind="identity", source="crt_email",
                title="CT log email SAN: " + email,
                url=_CRT + "/?q=" + email,
                snippet="Found " + str(count) + " certs with email SAN: " + email,
                evidence="email_keyed" if is_email else "profile_page",
                tier=1,
                data={"class": "email", "value": email,
                      "emit_lead": {"kind": "email", "value": email}},
            ))

        # Emit notable subdomains (not main domain)
        interesting = [(sd, c) for sd, c in subdomains_found.most_common(20)
                       if not sd.startswith("www.") and "." + query in sd]
        for subdomain, count in interesting[:8]:
            findings.append(Finding(
                kind="signal", source="crt_email",
                title="CT subdomain: " + subdomain,
                url=_CRT + "/?q=" + subdomain,
                snippet="Subdomain in CT logs: " + subdomain,
                evidence="profile_page", tier=3,
                data={"class": "domain", "value": subdomain, "field": "tech_stack"},
            ))

        # Total cert count
        if len(seen_ids) > 0:
            findings.append(Finding(
                kind="signal", source="crt_email",
                title="CT certs for " + query + ": " + str(len(seen_ids)),
                url=_CRT + "/?q=" + query,
                snippet=str(len(seen_ids)) + " certificates found in CT logs",
                evidence="profile_page", tier=3,
                data={"class": "metric", "value": str(len(seen_ids)) + " certs",
                      "field": "tech_stack"},
            ))

    except Exception as exc:
        return ModuleResult(error="crt_email: " + describe(exc))

    if not findings:
        return ModuleResult(error="crt_email: no CT log entries for " + seed[:40])
    return ModuleResult(findings=findings)
