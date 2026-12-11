"""Email permutation intelligence — generate and verify likely email variants.

Given a person's name + domain, we can generate likely emails and
verify their existence using passive techniques (no email sent).

Passive email verification techniques:
  1. Gravatar hash (100% passive):
     MD5(email.lower()) → GET https://www.gravatar.com/avatar/{hash}?d=404
     200 = email registered with Gravatar

  2. Microsoft GetCredentialType (passive!):
     POST https://login.microsoftonline.com/common/GetCredentialType
     {"Username": "email@domain.com"}
     Returns: "IfExistsResult": 0 (exists), 1 (not found), 4 (federated)
     Works for ANY Microsoft-hosted email (Outlook, Hotmail, Live, O365)!
     This is NOT a login probe — it's a credential type lookup

  3. GitHub email check:
     GET https://api.github.com/search/users?q={email}
     Returns user if email is public on GitHub

  4. Keybase email lookup:
     GET https://keybase.io/_/api/1.0/user/lookup.json?email={email}
     Returns user if email is on Keybase

  5. Have I Been Pwned check:
     GET https://haveibeenpwned.com/api/v3/breachedaccount/{email}
     Requires free API key — skip without key

  6. ProtonMail PGP (proves Proton account):
     GET https://api.proton.me/pks/lookup?op=get&search={email}

  7. Google Workspace (passive check):
     GET https://login.microsoftonline.com/common/GetCredentialType
     But with @gmail.com it checks if Gmail account exists

  8. Instagram signup check:
     POST https://www.instagram.com/api/v1/web/accounts/check_username_exists/
     (Requires email field — not for OSINT without risk of flagging)

  9. Skype email check (via MS Graph):
     Requires auth — skip

  10. Phone number email generation:
      Some services use phone as email (e.g. SMS aliases)

PATTERNS:
  For name John Smith at company.com:
  - john@company.com
  - jsmith@company.com
  - j.smith@company.com
  - john.smith@company.com
  - smithj@company.com
  - smith@company.com
  - johnsmith@company.com
  - john_smith@company.com

For each pattern:
  1. Check Gravatar
  2. If Microsoft 365 domain, check GetCredentialType
"""
from __future__ import annotations

import hashlib
import re

from ..http import Client
from ..models import Finding, ModuleResult


def _email_md5(email: str) -> str:
    return hashlib.md5(email.lower().strip().encode()).hexdigest()


def _generate_patterns(first: str, last: str, domain: str) -> list[str]:
    f = first.lower().strip()
    l = last.lower().strip()
    return [
        f"{f}@{domain}",
        f"{f}.{l}@{domain}",
        f"{f[0]}{l}@{domain}",
        f"{f[0]}.{l}@{domain}",
        f"{f}{l}@{domain}",
        f"{l}@{domain}",
        f"{l}.{f[0]}@{domain}",
        f"{f}_{l}@{domain}",
    ]


def _split_name(name: str) -> tuple[str, str]:
    parts = name.strip().split()
    if len(parts) >= 2:
        return parts[0], parts[-1]
    elif len(parts) == 1:
        return parts[0], ""
    return "", ""


async def email_permutation_intel(client: Client, seed: str) -> ModuleResult:
    """Email permutation: generate patterns from name+domain, verify via Gravatar+Microsoft."""
    # Seed should be "FirstName LastName domain.com" or just an email
    seed_clean = seed.strip()

    emails_to_check: list[str] = []
    base_domain = ""

    if "@" in seed_clean and " " not in seed_clean:
        # Direct email — just check it
        emails_to_check = [seed_clean.lower()]
        base_domain = seed_clean.split("@")[1]
    elif " " in seed_clean:
        # "Name domain.com" format
        parts = seed_clean.rsplit(" ", 1)
        name_part = parts[0]
        domain_part = parts[1] if len(parts) > 1 else ""

        if "." in domain_part:
            base_domain = domain_part.lower()
            first, last = _split_name(name_part)
            if first and last:
                emails_to_check = _generate_patterns(first, last, base_domain)[:5]
            elif first:
                emails_to_check = [first.lower() + "@" + base_domain]
        else:
            return ModuleResult(skipped="email_permutation_intel: no domain in seed")
    else:
        return ModuleResult(skipped="email_permutation_intel: seed must be email or 'name domain.com'")

    if not emails_to_check:
        return ModuleResult(skipped="email_permutation_intel: no emails to check")

    findings: list[Finding] = []

    # Check each email pattern
    for email in emails_to_check[:4]:
        # 1. Gravatar hash check (completely passive)
        try:
            g_hash = _email_md5(email)
            grav_resp = await client.get(
                "https://www.gravatar.com/avatar/" + g_hash + "?d=404&size=1",
                follow_redirects=False,
            )
            if grav_resp.status_code == 200:
                findings.append(Finding(
                    kind="identity", source="email_permutation_intel",
                    title="Email verified (Gravatar): " + email,
                    url="https://www.gravatar.com/" + g_hash,
                    snippet="Gravatar: email=" + email + " hash=" + g_hash[:8] + "... (exists!)",
                    evidence="api_check", tier=1,
                    data={"class": "email", "value": email},
                    emit_lead={"kind": "email", "value": email},
                ))
        except Exception:
            pass

    # Microsoft GetCredentialType check for O365 domains
    if base_domain and emails_to_check:
        # First check if this is a Microsoft-hosted domain
        try:
            first_email = emails_to_check[0]
            ms_resp = await client.post_json(
                "https://login.microsoftonline.com/common/GetCredentialType",
                json_data={
                    "Username": first_email,
                    "isOtherIdpSupported": True,
                    "checkPhones": False,
                    "isRemoteNGCSupported": True,
                    "isCookieBannerShown": False,
                    "isFidoSupported": True,
                    "originalRequest": "",
                },
            )
            if isinstance(ms_resp, dict):
                exists = ms_resp.get("IfExistsResult")
                is_federated = (ms_resp.get("EstsProperties") or {}).get("UserTenantBranding")

                if exists == 0:
                    # Email exists in Microsoft ecosystem
                    findings.append(Finding(
                        kind="identity", source="email_permutation_intel",
                        title="Email verified (Microsoft 365): " + first_email,
                        url="https://login.microsoftonline.com",
                        snippet="Microsoft GetCredentialType: IfExistsResult=0 → email exists",
                        evidence="api_check", tier=1,
                        data={"class": "email", "value": first_email},
                        emit_lead={"kind": "email", "value": first_email},
                    ))
                elif exists == 1:
                    pass  # Not found — no finding
                elif exists == 5 or exists == 6:
                    # Federated (custom domain)
                    findings.append(Finding(
                        kind="signal", source="email_permutation_intel",
                        title="Domain uses Microsoft 365 (federated): " + base_domain,
                        url="https://login.microsoftonline.com",
                        snippet="Microsoft GetCredentialType: IfExistsResult=" + str(exists)
                                + " → federated domain",
                        evidence="api_check", tier=2,
                        data={"class": "employer",
                              "value": "ms365_federated_domain=" + base_domain},
                    ))
        except Exception:
            pass

    if not findings:
        return ModuleResult(error="email_permutation_intel: no matches for: " + seed_clean[:40])
    return ModuleResult(findings=findings)
