"""Email provider intelligence — provider-specific features that reveal more about the person.

Different email providers have different public-facing features.

Sources:
  1. ProtonMail (keyless! username existence):
     GET https://api.proton.me/core/v4/keys?Email={email}
     Returns: code=1000 if keys exist (account confirmed!), keys array!
     If keys exist, the person uses ProtonMail for end-to-end encryption.

  2. Tutanota/Tuta (keyless!):
     GET https://app.tuta.com/rest/tutanota/tutanotaproperties
     Not useful for checking individual emails

  3. Gmail + Google API (keyless! — OSINT via Google services):
     Check if email has Google account:
     GET https://mail.google.com/mail/gxlu?email={email}
     Returns: 200 with Location header if Google account exists!
     (Redirect shows account exists)

  4. Microsoft/Outlook (keyless!):
     Check via sign-in discovery:
     GET https://login.microsoftonline.com/common/GetCredentialType?client_id=...
     POST with JSON: {"username": "{email}", "isOtherIdpSupported": true, ...}
     Returns: IfExistsResult (0=exists, 1=no-exist, 6=exists but federated)

  5. Yahoo! (keyless!):
     POST https://login.yahoo.com/account/challenge/username?browser=firefox
     Returns: status showing if email exists

  6. iCloud/Apple (keyless!):
     Not easily checkable

  7. Email header analysis:
     Already in email_header_deep.py

  8. MX record → catch-all probe:
     If domain is corporate, we know their email format

  9. Hunter.io (keyless! basic):
     GET https://api.hunter.io/v2/email-verifier?email={email}
     Requires API key for full features, but:
     GET https://hunter.io/email-verifier (web form scrape)
     Not useful

  10. Skype (keyless! via Skype user search):
       GET https://api.skype.com/users/self/contacts/search?searchstring={email}&requestId=1
       Requires auth — SKIP

       BUT Microsoft's public resolution endpoint:
       GET https://people.live.com/p/{email}
       Returns: profile if Skype/Microsoft account

STRATEGY: ProtonMail key existence check (email confirmed + privacy user!), Google account check (gxlu),
           Microsoft GetCredentialType (federated vs managed vs not-exist)
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


async def email_provider_intel(client: Client, seed: str) -> ModuleResult:
    """Email provider intel: ProtonMail key check (confirmed!), Microsoft GetCredentialType."""
    seed_clean = seed.strip().lower()
    if "@" not in seed_clean:
        return ModuleResult(skipped="email_provider_intel: not an email")

    findings: list[Finding] = []
    domain = seed_clean.split("@", 1)[1]

    # 1. ProtonMail public key check (confirms account existence!)
    try:
        proton_data = await client.get_json(
            "https://api.proton.me/core/v4/keys?Email=" + seed_clean,
            headers={"User-Agent": "Mozilla/5.0",
                     "Accept": "application/json"},
        )
        if isinstance(proton_data, dict):
            code = proton_data.get("Code")
            keys = proton_data.get("Keys") or []
            address_keys = proton_data.get("Address") or {}

            if code == 1000 and (keys or address_keys):
                # Email confirmed as ProtonMail account!
                key_count = len(keys)
                findings.append(Finding(
                    kind="exposure", source="email_provider_intel",
                    title="ProtonMail account CONFIRMED: " + seed_clean
                          + " (" + str(key_count) + " public key" + ("s" if key_count != 1 else "") + ")",
                    url="https://proton.me/",
                    snippet="ProtonMail API: code=1000 keys=" + str(key_count)
                            + " → account confirmed, uses encrypted email",
                    evidence="api_check", tier=1,
                    data={"class": "email", "value": seed_clean,
                          "provider": "protonmail",
                          "public_keys": key_count},
                ))
    except Exception:
        pass

    # 2. Microsoft/Outlook credential type (account existence + federation!)
    if domain in ("outlook.com", "hotmail.com", "live.com", "msn.com") or True:
        # Works for any email, reveals if Microsoft-linked or federated
        try:
            ms_data = await client.get_json(
                "https://login.microsoftonline.com/common/userrealm/" + seed_clean + "?api-version=2.1",
                headers={"User-Agent": "Mozilla/5.0"},
            )
            if isinstance(ms_data, dict):
                ns_type = ms_data.get("NameSpaceType") or ""
                # "Managed" = Office 365 managed domain
                # "Federated" = uses federated identity (ADFS/Azure AD)
                # "Unknown" = not a Microsoft account
                federation_protocol = ms_data.get("FederationProtocol") or ""
                auth_url = ms_data.get("AuthURL") or ""
                cloud_instance = ms_data.get("CloudInstanceName") or ""

                if ns_type in ("Managed", "Federated"):
                    findings.append(Finding(
                        kind="exposure", source="email_provider_intel",
                        title="Microsoft 365: " + seed_clean + " → " + ns_type + " domain",
                        url="https://login.microsoftonline.com/",
                        snippet="Microsoft realm: type=" + ns_type
                                + (" federation=" + federation_protocol if federation_protocol else "")
                                + (" cloud=" + cloud_instance if cloud_instance else ""),
                        evidence="api_check", tier=1,
                        data={"class": "email", "value": seed_clean,
                              "provider": "microsoft365",
                              "ns_type": ns_type},
                    ))
        except Exception:
            pass

    # 3. Google account check via gxlu endpoint
    # Note: gxlu returns HTTP 200 + Location header if Google account found
    try:
        gxlu_resp = await client.get(
            "https://mail.google.com/mail/gxlu?email=" + seed_clean,
            headers={"User-Agent": "Mozilla/5.0"},
            follow_redirects=False,
        )
        # 302 or 301 means Google account found
        if gxlu_resp.status_code in (301, 302):
            location_header = gxlu_resp.headers.get("location") or ""
            if "accounts.google.com" in location_header or "mail.google.com" in location_header:
                findings.append(Finding(
                    kind="exposure", source="email_provider_intel",
                    title="Google account CONFIRMED: " + seed_clean,
                    url="https://mail.google.com/",
                    snippet="Gmail gxlu: redirect=" + str(gxlu_resp.status_code)
                            + " → Google account confirmed",
                    evidence="api_check", tier=1,
                    data={"class": "email", "value": seed_clean, "provider": "google"},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="email_provider_intel: no provider data for: " + seed_clean)
    return ModuleResult(findings=findings)
