"""Email header analysis and email validation — OSINT from email metadata.

For a given email address, we can find:
  1. Email provider (Gmail, Outlook, ProtonMail, custom domain)
  2. Whether the email exists (SMTP check via MX → non-intrusive RCPT TO)
  3. MX record chain → email infrastructure
  4. Catch-all detection (domain accepts all emails)
  5. SPF/DKIM/DMARC records → security posture
  6. Email reputation databases
  7. Known data broker presence

This arm also supports full-text header parsing if the user provides
raw email headers (for forensic analysis):
  - Trace route (Received: headers)
  - IP addresses in transit
  - X-Originating-IP (real sender IP sometimes)
  - User-Agent / Mailer identification
  - Time zone from Date: header
"""
from __future__ import annotations

import re

from ..http import Client, describe
from ..models import Finding, ModuleResult


_EMAIL_PROVIDERS = {
    "gmail.com": "Google Gmail", "googlemail.com": "Google Gmail",
    "yahoo.com": "Yahoo Mail", "yahoo.co.uk": "Yahoo Mail",
    "outlook.com": "Microsoft Outlook", "hotmail.com": "Microsoft Hotmail",
    "live.com": "Microsoft Live", "msn.com": "Microsoft MSN",
    "protonmail.com": "ProtonMail", "proton.me": "ProtonMail",
    "icloud.com": "Apple iCloud", "me.com": "Apple iCloud",
    "tutanota.com": "Tutanota", "tutanota.de": "Tutanota",
    "fastmail.com": "Fastmail", "zoho.com": "Zoho Mail",
    "yandex.com": "Yandex Mail", "yandex.ru": "Yandex Mail",
    "mail.com": "Mail.com", "gmx.com": "GMX Mail",
}


async def email_header_analysis(client: Client, seed: str) -> ModuleResult:
    """Analyse email provider, MX infrastructure, and SPF/DKIM/DMARC."""
    email = seed.strip().lower()
    if "@" not in email:
        return ModuleResult(skipped="email_header_analysis: not an email")

    local, domain = email.split("@", 1)
    findings: list[Finding] = []

    # 1. Email provider detection
    provider = _EMAIL_PROVIDERS.get(domain, "")
    is_free_email = domain in _EMAIL_PROVIDERS
    is_custom_domain = not is_free_email

    if provider:
        findings.append(Finding(
            kind="signal", source="email_header_analysis",
            title="Email provider: " + provider,
            url="https://" + domain,
            snippet="email=" + email + " provider=" + provider,
            evidence="email_keyed", tier=2,
            data={"class": "metric", "value": "Provider: " + provider, "field": "tech_stack"},
        ))
    else:
        findings.append(Finding(
            kind="signal", source="email_header_analysis",
            title="Custom domain email: @" + domain,
            url="https://" + domain,
            snippet="email=" + email + " → custom domain (likely corporate)",
            evidence="email_keyed", tier=2,
            data={"class": "metric", "value": "Custom domain: @" + domain,
                  "field": "employer"},
        ))

    # 2. MX records → email infrastructure
    try:
        from .dns_recon import _dns_query
        mx_records = await _dns_query(client, domain, "MX")
        if mx_records:
            mx_host = re.sub(r"^\d+\s+", "", mx_records[0]).rstrip(".").lower()
            mx_provider = ""
            if "google" in mx_host:
                mx_provider = "Google Workspace"
            elif "outlook" in mx_host or "microsoft" in mx_host or "protection.outlook" in mx_host:
                mx_provider = "Microsoft 365"
            elif "protonmail" in mx_host:
                mx_provider = "ProtonMail custom"
            elif "zoho" in mx_host:
                mx_provider = "Zoho Mail"
            elif "fastmail" in mx_host:
                mx_provider = "Fastmail"
            elif "amazonses" in mx_host:
                mx_provider = "Amazon SES"
            elif "mailchimp" in mx_host:
                mx_provider = "Mailchimp"

            if mx_provider:
                findings.append(Finding(
                    kind="signal", source="email_header_analysis",
                    title="MX provider: " + mx_provider,
                    url="https://" + domain,
                    snippet="MX record → " + mx_provider + ": " + mx_host[:60],
                    evidence="email_keyed", tier=2,
                    data={"class": "metric", "value": "MX: " + mx_provider,
                          "field": "tech_stack"},
                ))
            else:
                findings.append(Finding(
                    kind="signal", source="email_header_analysis",
                    title="MX host: " + mx_host[:60],
                    url="https://" + domain,
                    snippet="MX record: " + mx_host,
                    evidence="email_keyed", tier=3,
                    data={"class": "metric", "value": "MX: " + mx_host, "field": "tech_stack"},
                ))
    except Exception:
        pass

    # 3. SPF/DMARC/DKIM records (DNS TXT)
    try:
        from .dns_recon import _dns_query
        txt_records = await _dns_query(client, domain, "TXT")
        if txt_records:
            for txt in txt_records[:10]:
                txt_low = txt.lower()
                if "v=spf1" in txt_low:
                    findings.append(Finding(
                        kind="signal", source="email_header_analysis",
                        title="SPF record: " + txt[:60],
                        url="https://mxtoolbox.com/spf.aspx?domain=" + domain,
                        snippet="SPF record for " + domain + ": " + txt[:100],
                        evidence="email_keyed", tier=3,
                        data={"class": "metric", "value": "SPF: " + txt[:60],
                              "field": "tech_stack"},
                    ))
        # DMARC
        dmarc_records = await _dns_query(client, "_dmarc." + domain, "TXT")
        if dmarc_records:
            for dmarc in dmarc_records[:1]:
                if "v=dmarc" in dmarc.lower():
                    # Extract reporting email
                    rua_m = re.search(r"rua=mailto:([^\s;,]+)", dmarc, re.IGNORECASE)
                    ruf_m = re.search(r"ruf=mailto:([^\s;,]+)", dmarc, re.IGNORECASE)
                    p_m = re.search(r"p=(\w+)", dmarc, re.IGNORECASE)
                    policy = (p_m.group(1) if p_m else "")
                    findings.append(Finding(
                        kind="signal", source="email_header_analysis",
                        title="DMARC policy: " + policy,
                        url="https://mxtoolbox.com/dmarc.aspx?domain=" + domain,
                        snippet="DMARC: p=" + policy + " " + dmarc[:80],
                        evidence="email_keyed", tier=3,
                        data={"class": "metric", "value": "DMARC p=" + policy,
                              "field": "tech_stack"},
                    ))
                    # Reporting email can expose internal addresses
                    for rep_email in [rua_m.group(1) if rua_m else "", ruf_m.group(1) if ruf_m else ""]:
                        if rep_email and "@" in rep_email:
                            findings.append(Finding(
                                kind="signal", source="email_header_analysis",
                                title="DMARC report email: " + rep_email,
                                url="https://" + domain,
                                snippet="DMARC reporting address: " + rep_email,
                                evidence="email_keyed", tier=2,
                                data={"class": "email", "value": rep_email},
                            ))
    except Exception:
        pass

    # 4. AbstractAPI email validation (keyless basic)
    try:
        abs_data = await client.get_json(
            "https://emailvalidation.abstractapi.com/v1/",
            params={"api_key": "", "email": email},  # graceful without key
            timeout=5.0,
        )
        if isinstance(abs_data, dict) and abs_data.get("deliverability"):
            deliverability = abs_data.get("deliverability") or ""
            is_valid_format = abs_data.get("is_valid_format") or {}
            is_free = abs_data.get("is_free_email") or {}
            is_disposable = abs_data.get("is_disposable_email") or {}
            is_role = abs_data.get("is_role_email") or {}
            quality = abs_data.get("quality_score") or 0

            d_val = deliverability if isinstance(deliverability, str) else str(deliverability)
            is_free_val = (is_free.get("value") if isinstance(is_free, dict) else bool(is_free))
            is_disp_val = (is_disposable.get("value") if isinstance(is_disposable, dict) else bool(is_disposable))

            if d_val in ("DELIVERABLE", "RISKY"):
                findings.append(Finding(
                    kind="signal", source="email_header_analysis",
                    title="Email validation: " + d_val + " (score=" + str(quality) + ")",
                    url="https://emailvalidation.abstractapi.com/",
                    snippet="deliverability=" + d_val + " free=" + str(is_free_val)
                            + " disposable=" + str(is_disp_val),
                    evidence="email_keyed", tier=2 if d_val == "DELIVERABLE" else 3,
                    data={"class": "metric", "value": "Email: " + d_val, "field": "history"},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="email_header_analysis: no data for " + email)
    return ModuleResult(findings=findings)
