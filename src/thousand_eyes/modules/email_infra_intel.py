"""Email infrastructure intelligence — MX records, SPF/DKIM/DMARC, email server fingerprint.

For domain seeds: enumerate email security posture and infrastructure.
For email seeds: validate delivery, provider fingerprint, catch-all detection.

Sources:
  1. MX record lookup (via DNS-over-HTTPS — keyless!):
     GET https://dns.google/resolve?name={domain}&type=MX
     Returns: MX records → identifies email provider (Google, Microsoft, ProtonMail, etc.)

  2. SPF record (TXT record):
     GET https://dns.google/resolve?name={domain}&type=TXT
     Returns: SPF record → allowed mail senders
     Leaks: include:_spf.google.com (Google), include:spf.protection.outlook.com (Microsoft), etc.

  3. DMARC record:
     GET https://dns.google/resolve?name=_dmarc.{domain}&type=TXT
     Returns: DMARC policy → p=none/quarantine/reject
     Leaks: rua/ruf (reporting email addresses!) — REAL email

  4. BIMI record (Brand Indicators for Message Identification):
     GET https://dns.google/resolve?name=default._bimi.{domain}&type=TXT
     Leaks: logo URL → confirms brand ownership

  5. Email verification service (keyless!):
     Passive check only (no SMTP probing)

  6. Have I Been Pwned API:
     GET https://haveibeenpwned.com/api/v3/breachedaccount/{email}
     Requires API key — SKIP keyless

  7. EmailHippo (keyless basic check):
     GET https://tools.emailhippo.com/email/check/{email}
     Returns: format validation only without key

  8. MXToolbox (keyless!):
     GET https://api.mxtoolbox.com/api/v1/lookup/mx/{domain}
     Requires key — SKIP

  9. Mail-tester public check:
     Not useful without sending email

  10. Cloudflare DNS (alternative DNS-over-HTTPS):
       GET https://cloudflare-dns.com/dns-query?name={domain}&type=MX
       Same as Google DNS but via Cloudflare

STRATEGY: DNS-over-HTTPS (MX + TXT + DMARC) — all keyless, 3 requests total
"""
from __future__ import annotations

import re
from typing import Any

from ..http import Client
from ..models import Finding, ModuleResult

EMAIL_PROVIDER_MAP = {
    "google.com": "Google Workspace",
    "googlemail.com": "Gmail",
    "aspmx.l.google.com": "Google Workspace",
    "outlook.com": "Microsoft 365",
    "protection.outlook.com": "Microsoft 365",
    "mail.protection.outlook.com": "Microsoft 365",
    "protonmail.ch": "ProtonMail",
    "mailgun.org": "Mailgun",
    "sendgrid.net": "SendGrid",
    "mailchimp.com": "Mailchimp",
    "amazonses.com": "Amazon SES",
    "mimecast.com": "Mimecast",
    "barracudanetworks.com": "Barracuda",
    "pphosted.com": "Proofpoint",
    "zoho.com": "Zoho Mail",
    "fastmail.com": "Fastmail",
    "icloud.com": "iCloud Mail",
    "yandex.net": "Yandex Mail",
}


def _identify_provider(mx_records: list[str]) -> str:
    for record in mx_records:
        for suffix, name in EMAIL_PROVIDER_MAP.items():
            if suffix in record.lower():
                return name
    return ""


async def email_infra_intel(client: Client, seed: str) -> ModuleResult:
    """Email infra intel: MX/SPF/DMARC DNS records → provider fingerprint, DMARC rua leaks email."""
    domain = seed.strip().lower()
    # Accept domain or email seed
    if "@" in domain:
        domain = domain.split("@", 1)[1]
    if not domain or "." not in domain:
        return ModuleResult(skipped="email_infra_intel: not a domain seed")

    findings: list[Finding] = []
    DOH = "https://dns.google/resolve"

    # 1. MX records → email provider fingerprint
    try:
        mx_data: Any = await client.get_json(
            DOH, params={"name": domain, "type": "MX"},
            headers={"Accept": "application/dns-json"},
        )
        if isinstance(mx_data, dict) and mx_data.get("Answer"):
            mx_values = [a.get("data", "") for a in mx_data["Answer"] if isinstance(a, dict)]
            provider = _identify_provider(mx_values)
            mx_str = "; ".join(mx_values[:3])

            findings.append(Finding(
                kind="signal", source="email_infra_intel",
                title="MX records for " + domain
                      + (" → " + provider if provider else ""),
                url="https://mxtoolbox.com/SuperTool.aspx?action=mx%3A" + domain,
                snippet="MX: " + mx_str[:80]
                        + (" provider=" + provider if provider else ""),
                evidence="api_check", tier=2,
                data={"class": "infra", "kind": "mx",
                      "domain": domain,
                      "provider": provider,
                      "mx_records": mx_values[:5]},
            ))
    except Exception:
        pass

    # 2. TXT records → SPF (leaks allowed senders)
    try:
        txt_data: Any = await client.get_json(
            DOH, params={"name": domain, "type": "TXT"},
            headers={"Accept": "application/dns-json"},
        )
        if isinstance(txt_data, dict) and txt_data.get("Answer"):
            for ans in txt_data["Answer"]:
                if not isinstance(ans, dict):
                    continue
                val = ans.get("data", "")
                if "v=spf1" in val.lower():
                    # Extract include/redirect directives
                    includes = re.findall(r'include:(\S+)', val)
                    spf_providers = [_identify_provider([inc]) for inc in includes if _identify_provider([inc])]

                    findings.append(Finding(
                        kind="signal", source="email_infra_intel",
                        title="SPF record for " + domain
                              + (" → " + ", ".join(set(spf_providers)) if spf_providers else ""),
                        url="https://mxtoolbox.com/spf.aspx?domain=" + domain,
                        snippet="SPF: " + val[:100],
                        evidence="api_check", tier=2,
                        data={"class": "infra", "kind": "spf",
                              "domain": domain,
                              "spf": val[:200],
                              "includes": includes},
                    ))
                    break
    except Exception:
        pass

    # 3. DMARC record → may contain rua= reporting email (GOLD!)
    try:
        dmarc_data: Any = await client.get_json(
            DOH, params={"name": "_dmarc." + domain, "type": "TXT"},
            headers={"Accept": "application/dns-json"},
        )
        if isinstance(dmarc_data, dict) and dmarc_data.get("Answer"):
            for ans in dmarc_data["Answer"]:
                if not isinstance(ans, dict):
                    continue
                val = ans.get("data", "")
                if "v=dmarc1" in val.lower():
                    rua_m = re.search(r'rua=mailto:([^;,\s"]+)', val, re.IGNORECASE)
                    ruf_m = re.search(r'ruf=mailto:([^;,\s"]+)', val, re.IGNORECASE)
                    policy_m = re.search(r'\bp=(\w+)', val, re.IGNORECASE)
                    rua_email = rua_m.group(1).strip() if rua_m else ""
                    policy = policy_m.group(1).lower() if policy_m else "none"

                    emit = None
                    if rua_email and "@" in rua_email:
                        emit = {"kind": "email", "value": rua_email}

                    findings.append(Finding(
                        kind="identity" if rua_email else "signal",
                        source="email_infra_intel",
                        title="DMARC for " + domain
                              + " (p=" + policy + ")"
                              + (" rua=" + rua_email if rua_email else ""),
                        url="https://mxtoolbox.com/dmarc.aspx?domain=" + domain,
                        snippet="DMARC: " + val[:100]
                                + (" rua=" + rua_email if rua_email else ""),
                        evidence="api_check", tier=1 if rua_email else 2,
                        data={"class": "infra", "kind": "dmarc",
                              "domain": domain,
                              "policy": policy,
                              "rua_email": rua_email},
                        emit_lead=emit,
                    ))
                    break
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="email_infra_intel: no DNS data for " + domain)
    return ModuleResult(findings=findings)
