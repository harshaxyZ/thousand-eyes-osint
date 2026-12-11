"""Email DNS intelligence — DMARC/DKIM/SPF analysis plus email validation.

Email infrastructure tells us a LOT about a person/organization:
  1. SPF record → authorized mail servers → cloud provider (GSuite? O365? self-hosted?)
  2. DMARC record → email security posture
  3. MX records → mail provider
  4. DKIM public keys (via _domainkey TXT records)

Sources:
  1. HackerTarget DNS lookup (keyless!):
     GET https://api.hackertarget.com/dnslookup/?q={domain}
     Returns: DNS records including TXT (SPF, DMARC!)

  2. MXToolbox-style DNS lookups (keyless!):
     GET https://cloudflare-dns.com/dns-query?name=_dmarc.{domain}&type=TXT&ct=application/dns-json
     Returns: DMARC policy!

     GET https://cloudflare-dns.com/dns-query?name={domain}&type=TXT&ct=application/dns-json
     Returns: SPF record!

     GET https://cloudflare-dns.com/dns-query?name={domain}&type=MX&ct=application/dns-json
     Returns: MX records → mail provider!

What we extract:
  - SPF "include:" domains → email provider (Google, Microsoft, etc.)
  - MX record hostnames → mail provider
  - DMARC "rua=" → reporting email address!!!! (org's security contact email!)
  - DMARC "fo=" → failure reporting options

The DMARC rua= email is incredibly useful:
  - It's where DMARC aggregate reports are sent
  - Often a unique email like dmarc-reports@company.com
  - Reveals the company's internal email addressing scheme!
  - Sometimes a third-party service (dmarcian, postmark, etc.)
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


def _extract_dmarc_rua(txt: str) -> str:
    """Extract rua= email from DMARC record."""
    m = re.search(r'rua=mailto:([^\s;,]+)', txt, re.IGNORECASE)
    return m.group(1).strip() if m else ""


def _extract_spf_includes(txt: str) -> list[str]:
    """Extract include: domains from SPF record."""
    return re.findall(r'include:([^\s]+)', txt, re.IGNORECASE)


def _mx_to_provider(mx_host: str) -> str:
    """Map MX hostname to email provider name."""
    h = mx_host.lower()
    if "google" in h or "gmail" in h or "aspmx" in h:
        return "Google Workspace (Gmail)"
    if "outlook" in h or "hotmail" in h or "microsoft" in h or "protection.outlook" in h:
        return "Microsoft 365 (Outlook)"
    if "protonmail" in h or "proton" in h:
        return "ProtonMail"
    if "fastmail" in h:
        return "Fastmail"
    if "zoho" in h:
        return "Zoho Mail"
    if "mailgun" in h:
        return "Mailgun"
    if "sendgrid" in h:
        return "SendGrid"
    if "amazonses" in h or "amazonaws" in h:
        return "Amazon SES"
    return mx_host


async def email_dns_intel(client: Client, seed: str) -> ModuleResult:
    """Email DNS intel: DMARC rua (reporting email!), SPF provider, MX host."""
    # Works on domain OR email
    seed = seed.strip()
    if "@" in seed:
        domain = seed.split("@")[-1]
    elif "." in seed and " " not in seed:
        domain = seed
    else:
        return ModuleResult(skipped="email_dns_intel: not a domain or email")

    findings: list[Finding] = []

    # 1. DMARC record via Cloudflare DNS-over-HTTPS
    try:
        dmarc_resp = await client.get_json(
            "https://cloudflare-dns.com/dns-query?name=_dmarc." + domain + "&type=TXT",
            headers={"Accept": "application/dns-json"},
        )
        if isinstance(dmarc_resp, dict):
            answers = dmarc_resp.get("Answer") or []
            for ans in answers:
                txt = ans.get("data") or ""
                if "DMARC1" in txt or "dmarc" in txt.lower():
                    rua = _extract_dmarc_rua(txt)
                    policy_m = re.search(r'p=([^;]+)', txt, re.IGNORECASE)
                    policy = policy_m.group(1).strip() if policy_m else "none"

                    if rua:
                        findings.append(Finding(
                            kind="identity", source="email_dns_intel",
                            title="DMARC reporting email: " + rua + " (domain: " + domain + ")",
                            url="https://mxtoolbox.com/SuperTool.aspx?action=dmarc:" + domain,
                            snippet="DMARC: rua=" + rua + " policy=" + policy,
                            evidence="api_check", tier=1,
                            data={"class": "email", "value": rua},
                            emit_lead={"kind": "email", "value": rua},
                        ))
                    else:
                        findings.append(Finding(
                            kind="signal", source="email_dns_intel",
                            title="DMARC policy: p=" + policy + " (" + domain + ")",
                            url="https://mxtoolbox.com/SuperTool.aspx?action=dmarc:" + domain,
                            snippet="DMARC: policy=" + policy + " txt=" + txt[:60],
                            evidence="api_check", tier=2,
                            data={"class": "news",
                                  "value": "dmarc_policy=" + policy + " domain=" + domain},
                        ))
    except Exception:
        pass

    # 2. SPF record via Cloudflare DNS
    try:
        spf_resp = await client.get_json(
            "https://cloudflare-dns.com/dns-query?name=" + domain + "&type=TXT",
            headers={"Accept": "application/dns-json"},
        )
        if isinstance(spf_resp, dict):
            answers = spf_resp.get("Answer") or []
            for ans in answers:
                txt = ans.get("data") or ""
                if "v=spf1" in txt.lower():
                    includes = _extract_spf_includes(txt)
                    if includes:
                        providers = []
                        for inc in includes[:3]:
                            if "google" in inc:
                                providers.append("Google")
                            elif "microsoft" in inc or "office365" in inc:
                                providers.append("Microsoft 365")
                            elif "amazonses" in inc:
                                providers.append("Amazon SES")
                            elif "sendgrid" in inc:
                                providers.append("SendGrid")
                            elif "mailgun" in inc:
                                providers.append("Mailgun")
                            else:
                                providers.append(inc.split(".")[-2] if "." in inc else inc)

                        if providers:
                            findings.append(Finding(
                                kind="signal", source="email_dns_intel",
                                title="SPF email provider(s): " + ", ".join(providers) + " (" + domain + ")",
                                url="https://mxtoolbox.com/SuperTool.aspx?action=spf:" + domain,
                                snippet="SPF: includes=" + ",".join(includes[:3]) + " providers=" + ",".join(providers),
                                evidence="api_check", tier=2,
                                data={"class": "affiliation",
                                      "value": "spf_providers=" + ",".join(providers) + " domain=" + domain},
                            ))
    except Exception:
        pass

    # 3. MX record
    try:
        mx_resp = await client.get_json(
            "https://cloudflare-dns.com/dns-query?name=" + domain + "&type=MX",
            headers={"Accept": "application/dns-json"},
        )
        if isinstance(mx_resp, dict):
            answers = mx_resp.get("Answer") or []
            mx_hosts = []
            for ans in answers:
                mx_data = ans.get("data") or ""
                # Format: "10 mail.example.com."
                parts = mx_data.strip().rstrip(".").split()
                if len(parts) >= 2:
                    mx_hosts.append(parts[-1])

            if mx_hosts:
                provider = _mx_to_provider(mx_hosts[0])
                findings.append(Finding(
                    kind="signal", source="email_dns_intel",
                    title="Mail provider: " + provider + " (" + domain + ")",
                    url="https://mxtoolbox.com/SuperTool.aspx?action=mx:" + domain,
                    snippet="MX: provider=" + provider + " mx=" + mx_hosts[0],
                    evidence="api_check", tier=2,
                    data={"class": "affiliation",
                          "value": "mail_provider=" + provider + " domain=" + domain},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="email_dns_intel: no DNS intel for domain: " + domain)
    return ModuleResult(findings=findings)
