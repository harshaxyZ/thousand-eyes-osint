"""Domain pivot — from domain find all associated identities and infrastructure.

When we have a domain (e.g. acme.com), we can find:

  1. WHOIS registration data (keyless!):
     Registrant name, email, org, phone (often privacy-protected but sometimes real)
     GET https://api.hackertarget.com/whois/?q={domain}

  2. DNS records (all types):
     A: IP address → host lookup
     MX: email provider (Google/Microsoft/self-hosted)
     TXT: SPF, DKIM, DMARC, ownership verification tokens
     GET https://api.hackertarget.com/dnslookup/?q={domain}

  3. HTTP headers:
     Server: reveals web stack (nginx/Apache/IIS/Cloudflare)
     X-Powered-By: reveals tech (PHP/Express/ASP.NET)

  4. Certificate Transparency logs (keyless!):
     All subdomains that ever had SSL certs!
     GET https://crt.sh/?q=%.{domain}&output=json
     Returns: registered subdomains, certificate issuers, san fields

  5. Reverse IP lookup:
     GET https://api.hackertarget.com/reverseiplookup/?q={domain}
     Returns: all domains hosted on same IP

  6. BuiltWith / Wappalyzer (tech stack detection):
     GET https://api.builtwith.com/free1/api.json?KEY=free&LOOKUP={domain}
     Technology stack detection (requires free API key)

  7. BGP/AS info:
     GET https://api.hackertarget.com/aslookup/?q={domain}
     Returns: AS number, organization, ISP

  8. Shodan for domain (requires API key — skip for keyless)

  9. Pastebin mentions:
     GET https://www.google.com/search?q=site:pastebin.com+"{domain}"

  10. GitHub mentions:
      GET https://api.github.com/search/repositories?q={domain}
      repos with this domain in readme/description

  11. Wayback Machine (founding date, old employees/emails):
      GET https://archive.org/wayback/available?url={domain}
      Get founding-era website content

  12. LinkedIn company:
      GET https://www.linkedin.com/company/{company-slug}/
      og:description: "followers, type (Privately Held), size (11-50 employees), industry"

  13. Crunchbase (keyless basic):
      GET https://www.crunchbase.com/organization/{company}
      og:description: funding, founders, employees

  14. Email harvesting from domain:
      pattern: info@domain.com, contact@domain.com, admin@domain.com
      Check existence via Gravatar/ProtonMail PGP

STRATEGY: DNS → cert.sh subdomains → WHOIS → Wayback first date
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


async def domain_pivot(client: Client, seed: str) -> ModuleResult:
    """Domain pivot: DNS MX analysis, cert.sh subdomains, WHOIS registrant."""
    domain = seed.strip().lower().lstrip("https://").lstrip("http://").split("/")[0]
    if not domain or "." not in domain:
        return ModuleResult(skipped="domain_pivot: not a domain: " + seed)

    findings: list[Finding] = []

    # 1. HackerTarget DNS lookup (MX reveals email provider)
    try:
        dns_data = await client.get(
            "https://api.hackertarget.com/dnslookup/",
            params={"q": domain},
        )
        if dns_data.status_code == 200 and "error" not in dns_data.text.lower()[:20]:
            dns_text = dns_data.text

            # MX records
            mx_lines = re.findall(r'MX\s+\d+\s+(.+)', dns_text)
            if mx_lines:
                mx_host = mx_lines[0].strip().lower()
                if "google" in mx_host or "googlemail" in mx_host:
                    email_provider = "Google Workspace"
                elif "outlook" in mx_host or "microsoft" in mx_host or "protection" in mx_host:
                    email_provider = "Microsoft 365"
                elif "zoho" in mx_host:
                    email_provider = "Zoho Mail"
                elif "protonmail" in mx_host or "proton" in mx_host:
                    email_provider = "ProtonMail"
                elif "fastmail" in mx_host:
                    email_provider = "FastMail"
                elif "mailgun" in mx_host:
                    email_provider = "Mailgun"
                elif "sendgrid" in mx_host:
                    email_provider = "SendGrid"
                elif domain.split(".")[0] in mx_host:
                    email_provider = "Self-hosted"
                else:
                    email_provider = mx_host[:40]

                findings.append(Finding(
                    kind="signal", source="domain_pivot",
                    title="Email provider: " + email_provider + " (" + domain + ")",
                    url="https://" + domain,
                    snippet="DNS MX: " + mx_host[:60] + " → " + email_provider,
                    evidence="api_check", tier=1,
                    data={"class": "employer",
                          "value": "email_provider=" + email_provider},
                ))

            # SPF/TXT records for org discovery
            txt_m = re.findall(r'TXT\s+"([^"]{5,200})"', dns_text)
            for txt in txt_m[:3]:
                # Google verification proves ownership
                if "google-site-verification" in txt:
                    findings.append(Finding(
                        kind="signal", source="domain_pivot",
                        title="Domain verified with Google Search Console",
                        url="https://" + domain,
                        snippet="DNS TXT: google verification=" + txt[:50],
                        evidence="api_check", tier=2,
                        data={"class": "news", "value": "google_verified=true"},
                    ))
    except Exception:
        pass

    # 2. Certificate Transparency — find all subdomains
    try:
        crt_data = await client.get_json(
            "https://crt.sh/",
            params={"q": "%25." + domain, "output": "json"},
        )
        if isinstance(crt_data, list) and crt_data:
            subdomains: set[str] = set()
            for cert in crt_data[:30]:
                name_value = cert.get("name_value") or cert.get("common_name") or ""
                # May be multiline with \n
                for name in name_value.split("\n"):
                    name = name.strip().lower()
                    if name and name.endswith("." + domain) and "*" not in name:
                        sub = name.replace("." + domain, "")
                        if sub not in ("www", "mail", "smtp", "pop", "imap", "ftp"):
                            subdomains.add(sub)

            if subdomains:
                sub_list = sorted(subdomains)[:8]
                findings.append(Finding(
                    kind="signal", source="domain_pivot",
                    title="Subdomains: " + ", ".join(sub_list[:4])
                          + ("..." if len(sub_list) > 4 else ""),
                    url="https://crt.sh/?q=%25." + domain,
                    snippet="crt.sh: subdomains=" + ", ".join(sub_list[:6]),
                    evidence="api_check", tier=2,
                    data={"class": "news",
                          "value": "subdomains=" + " ".join(sub_list[:8])},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="domain_pivot: no data for: " + domain)
    return ModuleResult(findings=findings)
