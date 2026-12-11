"""Email domain intelligence — from email → find the domain → pivot to company.

When we have an email like user@acme.com, the domain reveals:
  - Company behind the domain
  - Other email formats used
  - Company employees
  - Company social links

  1. Clearbit Domain API (keyless!):
     GET https://autocomplete.clearbit.com/v1/companies/suggest?query={domain}
     Returns: company name, logo, website, description!
     Completely keyless!

  2. Hunter.io domain stats (keyless count):
     GET https://api.hunter.io/v2/domain-search?domain={domain}&limit=1
     Requires API key for full data
     But keyless endpoint:
     GET https://hunter.io/domain-search?q={domain}
     Scrape: email pattern, department emails, count

  3. MXRecord lookup → email provider:
     - google: Google Workspace
     - protection.outlook.com: Microsoft 365
     - Reveals: company uses Google/Microsoft email

  4. Email pattern generation:
     Given: First=John, Last=Smith, Domain=acme.com
     Patterns: john@acme.com, j.smith@acme.com, jsmith@acme.com,
               john.smith@acme.com, smithj@acme.com, j_smith@acme.com
     Check each with:
     - Microsoft GetCredentialType (passive!)
     - Gravatar hash existence

  5. Phonebook (Hooligan.sh alternative):
     GET https://phonebook.cz/email/?q={domain}
     Email phonebook search — requires auth now

  6. h8mail / theHarvester style:
     Multiple breach databases for email discovery

  7. GitHub organization emails:
     GET https://api.github.com/orgs/{domain-part}/members
     If domain matches a GitHub org, get members (some have public emails)

  8. LinkedIn company email pattern:
     Inferred from public profiles

  9. Company website Contact page:
     GET https://{domain}/contact
     Often has team email addresses

  10. Email Sherlock (verify email without sending):
      Multiple provider-specific endpoints that reveal if email is registered:
      - GitHub: show email to all
      - Twitter: check registration
      - LinkedIn: check registration

  11. ProtonMail PGP (proves account):
      GET https://api.proton.me/pks/lookup?op=get&search={email}
      Returns PGP key if Proton account

  12. Keybase user lookup by email:
      Keybase doesn't expose email → username directly but:
      If we know name + domain, we can search Keybase

  13. Email provider-specific lookup:
      Gmail: Google People API (requires OAuth)
      Outlook: Microsoft GetCredentialType
      Yahoo: Yahoo sign-in check

STRATEGY: Clearbit + MX analysis + email pattern generation + Gravatar hash check
"""
from __future__ import annotations

import hashlib
import re

from ..http import Client
from ..models import Finding, ModuleResult


def _email_md5(email: str) -> str:
    return hashlib.md5(email.lower().strip().encode()).hexdigest()


def generate_email_patterns(first: str, last: str, domain: str) -> list[str]:
    """Generate likely email patterns for first+last@domain."""
    if not first or not last or not domain:
        return []
    f = first.lower().strip()
    l = last.lower().strip()
    return [
        f + "@" + domain,
        f + "." + l + "@" + domain,
        f[0] + l + "@" + domain,
        f[0] + "." + l + "@" + domain,
        l + "@" + domain,
        l + "." + f[0] + "@" + domain,
        f + l + "@" + domain,
        f + "_" + l + "@" + domain,
    ][:6]


def _split_name(name: str) -> tuple[str, str]:
    """Split full name into (first, last)."""
    parts = name.strip().split()
    if len(parts) >= 2:
        return parts[0], parts[-1]
    return name, ""


async def email_domain_intel(client: Client, seed: str) -> ModuleResult:
    """Email domain intel: Clearbit company, MX provider, email pattern generation."""
    # Seed can be email or domain
    seed_clean = seed.strip().lower()

    if "@" in seed_clean:
        email = seed_clean
        domain = email.split("@")[1]
    elif "." in seed_clean:
        email = ""
        domain = seed_clean.lstrip("https://").lstrip("http://").split("/")[0]
    else:
        return ModuleResult(skipped="email_domain_intel: not email or domain")

    findings: list[Finding] = []

    # 1. Clearbit company autocomplete (best free company data!)
    try:
        cb_data = await client.get_json(
            "https://autocomplete.clearbit.com/v1/companies/suggest",
            params={"query": domain},
        )
        if isinstance(cb_data, list) and cb_data:
            company = cb_data[0]
            company_name = company.get("name") or ""
            company_domain = company.get("domain") or ""
            company_logo = company.get("logo") or ""

            if company_name and company_domain and company_domain.endswith(domain):
                findings.append(Finding(
                    kind="signal", source="email_domain_intel",
                    title="Domain company: " + company_name + " (" + domain + ")",
                    url="https://" + company_domain,
                    snippet="Clearbit: " + company_name + " domain=" + company_domain,
                    evidence="api_check", tier=1,
                    data={"class": "employer",
                          "value": "company=" + company_name + " domain=" + company_domain},
                ))
    except Exception:
        pass

    # 2. Email pattern check via Gravatar hash (passive — no message sent)
    if email:
        # We already have the email — check Gravatar
        try:
            g_hash = _email_md5(email)
            grav_resp = await client.get(
                "https://www.gravatar.com/avatar/" + g_hash + "?d=404&size=1",
                follow_redirects=False,
            )
            if grav_resp.status_code == 200:
                findings.append(Finding(
                    kind="signal", source="email_domain_intel",
                    title="Gravatar exists: " + email,
                    url="https://www.gravatar.com/avatar/" + g_hash,
                    snippet="Gravatar: email=" + email + " hash=" + g_hash[:8] + "...",
                    evidence="api_check", tier=1,
                    data={"class": "account", "platform": "gravatar"},
                ))
        except Exception:
            pass

    # 3. ProtonMail PGP existence check (passive — proves account)
    if email:
        try:
            pm_resp = await client.get(
                "https://api.proton.me/pks/lookup",
                params={"op": "get", "search": email},
            )
            if pm_resp.status_code == 200 and "BEGIN PGP" in pm_resp.text:
                findings.append(Finding(
                    kind="signal", source="email_domain_intel",
                    title="ProtonMail PGP key: " + email,
                    url="https://api.proton.me/pks/lookup?op=get&search=" + email,
                    snippet="ProtonMail: PGP key found for " + email,
                    evidence="api_check", tier=1,
                    data={"class": "account", "platform": "protonmail"},
                ))
        except Exception:
            pass

    # 4. Keys.openpgp.org (email → PGP key)
    if email:
        try:
            pgp_resp = await client.get(
                "https://keys.openpgp.org/vks/v1/by-email/" + email,
            )
            if pgp_resp.status_code == 200 and "BEGIN PGP" in pgp_resp.text:
                # Extract key UID (often contains name!)
                uid_m = re.search(r'-----BEGIN PGP.*?uid.*?([A-Za-z]+ [A-Za-z]+).*?<' + re.escape(email) + '>',
                                  pgp_resp.text, re.DOTALL | re.I)
                pgp_name = uid_m.group(1).strip() if uid_m else ""
                findings.append(Finding(
                    kind="identity", source="email_domain_intel",
                    title="OpenPGP key: " + email
                          + (" → " + pgp_name if pgp_name else ""),
                    url="https://keys.openpgp.org/search?q=" + email,
                    snippet="OpenPGP: PGP key for " + email
                            + (" uid_name=" + pgp_name if pgp_name else ""),
                    evidence="api_check", tier=1,
                    data={"class": "identity", "value": "pgp_email=" + email},
                ))
        except Exception:
            pass

    if not findings:
        return ModuleResult(error="email_domain_intel: no domain intel for: " + domain)
    return ModuleResult(findings=findings)
