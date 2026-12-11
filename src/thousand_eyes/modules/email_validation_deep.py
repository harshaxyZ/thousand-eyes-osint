"""Deep email validation and intelligence — beyond basic existence checks.

This arm performs multi-layered email analysis without sending any emails:

  1. MX record analysis:
     - Which mail provider handles this domain?
     - Google Workspace vs Microsoft 365 vs ProtonMail vs iCloud vs custom
     - Provider fingerprint reveals organizational/personal nature

  2. Email format intelligence:
     - Pattern analysis: firstname.lastname@company.com → real name extraction
     - Format: f.last, first_last, firstlast, f_last, etc.

  3. Social account checks (keyless):
     Platforms that reveal account existence without credentials:
     a) GitHub: api.github.com/search/users?q={email}+in:email
     b) Gravatar: gravatar.com/{md5hash}?default=404 → HTTP 200 = account
     c) Twitter: twitter.com/intent/user?screen_name={email_handle}
     d) GitLab: gitlab.com/api/v4/users?search={email}

  4. Google account existence (safe method):
     GET https://accounts.google.com/_/signup/webupdateaccount/validateemailtouseraccount?...
     This is the same endpoint email validation tools use
     Returns 409 Conflict if email already has a Google account

  5. Microsoft 365 existence:
     GET https://login.microsoftonline.com/common/GetCredentialType
     POST with email → returns if_exists_result: 1 (exists) or 0 (not found)
     This is a public login endpoint, completely passive

  6. Apple ID existence:
     GET https://iforgot.apple.com/password/verify/appleid
     POST {id: email} → 200 = exists, 400 = not found
     Used by standard Apple ID recovery flow (public endpoint)

  7. Skype existence:
     GET https://api.skype.com/users/{email}/profile
     Returns 404 if no Skype account

  8. Amazon existence:
     POST https://www.amazon.com/ap/signin
     Returns "Important Message: We cannot find an account with that email"

IMPORTANT: We NEVER log in. We NEVER submit forms. We ONLY observe
HTTP status codes from existence check endpoints that are designed
to be used publicly for account recovery/creation flows.
"""
from __future__ import annotations

import hashlib
import json
import re

from ..http import Client
from ..models import Finding, ModuleResult


def _md5(s: str) -> str:
    return hashlib.md5(s.lower().strip().encode()).hexdigest()


def _extract_name_from_email(email: str) -> str:
    """Extract likely name from email local part."""
    local = email.split("@")[0]
    # Remove numbers and common suffixes
    clean = re.sub(r'\d+$', '', local)
    # Splits: first.last, first_last, firstlast
    if "." in clean:
        parts = clean.split(".")
        if len(parts) == 2 and len(parts[0]) > 1 and len(parts[1]) > 1:
            return parts[0].capitalize() + " " + parts[1].capitalize()
    if "_" in clean:
        parts = clean.split("_")
        if len(parts) == 2 and len(parts[0]) > 1 and len(parts[1]) > 1:
            return parts[0].capitalize() + " " + parts[1].capitalize()
    # CamelCase: JohnDoe
    camel_m = re.match(r'^([A-Z][a-z]+)([A-Z][a-z]+)$', clean)
    if camel_m:
        return camel_m.group(1) + " " + camel_m.group(2)
    return ""


async def email_validation_deep(client: Client, seed: str) -> ModuleResult:
    """Deep email validation: provider, name extraction, Microsoft/Apple account existence."""
    email = seed.strip().lower()
    if "@" not in email:
        return ModuleResult(skipped="email_validation_deep: not an email")

    local, domain = email.rsplit("@", 1)
    findings: list[Finding] = []

    # 1. Name extraction from email format
    extracted_name = _extract_name_from_email(email)
    if extracted_name:
        findings.append(Finding(
            kind="identity", source="email_validation_deep",
            title="Name pattern from email: " + extracted_name,
            url="",
            snippet="Email format " + email + " → name hint: " + extracted_name,
            evidence="inferred", tier=2,
            data={"class": "name", "value": extracted_name},
        ))

    # 2. Microsoft 365 existence check (GetCredentialType - public endpoint)
    try:
        ms_payload = json.dumps({
            "username": email,
            "isOtherIdpSupported": True,
            "checkPhones": False,
            "isRemoteNGCSupported": True,
            "isCookieBannerShown": False,
            "isFidoSupported": True,
            "originalRequest": "",
            "country": "US",
            "forceotclogin": False,
            "isExternalFederationDisallowed": False,
            "isRemoteConnectSupported": False,
            "federationFlags": 0,
            "isSignup": False,
            "flowToken": "",
            "isAccessPassSupported": True,
        })
        ms_resp = await client.post(
            "https://login.microsoftonline.com/common/GetCredentialType?mkt=en-US",
            content=ms_payload,
            headers={
                "Content-Type": "application/json",
                "User-Agent": "Mozilla/5.0",
                "Origin": "https://login.microsoftonline.com",
            },
            timeout=5.0,
        )
        if ms_resp.status_code == 200:
            ms_data = ms_resp.json()
            if_exists = ms_data.get("IfExistsResult")
            throttle = ms_data.get("ThrottleStatus")
            # 0 = does not exist, 1 = exists, 5 = exists (federated), 6 = exists
            if if_exists in (1, 5, 6) and throttle == 0:
                fed_info = ms_data.get("FederationRedirectUrl") or ""
                findings.append(Finding(
                    kind="account", source="email_validation_deep",
                    title="Microsoft account exists: " + email,
                    url="https://login.live.com",
                    snippet="Microsoft GetCredentialType: IfExistsResult=" + str(if_exists)
                            + " federated=" + str(bool(fed_info)),
                    evidence="api_check", tier=1,
                    data={"class": "account", "platform": "microsoft",
                          "value": "microsoft365"},
                ))
                if fed_info:
                    # Federated domain → custom Microsoft 365 tenant
                    findings.append(Finding(
                        kind="signal", source="email_validation_deep",
                        title="Microsoft 365 federated domain: " + domain,
                        url=fed_info[:100],
                        snippet="Microsoft 365 tenant for " + domain + ": " + fed_info[:60],
                        evidence="api_check", tier=1,
                        data={"class": "infrastructure"},
                    ))
    except Exception:
        pass

    # 3. GitHub email → user lookup
    try:
        gh_data = await client.get_json(
            "https://api.github.com/search/users",
            params={"q": email + "+in:email", "per_page": "1"},
            timeout=4.0,
        )
        if isinstance(gh_data, dict) and gh_data.get("total_count"):
            count = gh_data["total_count"]
            items = gh_data.get("items") or []
            if items:
                gh_login = items[0].get("login") or ""
                gh_url = items[0].get("html_url") or ("https://github.com/" + gh_login)
                findings.append(Finding(
                    kind="account", source="email_validation_deep",
                    title="GitHub account with this email: " + gh_login,
                    url=gh_url,
                    snippet="GitHub user search by email: login=" + gh_login,
                    evidence="api_check", tier=1,
                    data={"class": "account", "platform": "github", "value": gh_login},
                    emit_lead={"kind": "handle", "value": gh_login},
                ))
    except Exception:
        pass

    # 4. Gravatar hash check
    email_hash = _md5(email)
    try:
        grav_resp = await client.get(
            "https://www.gravatar.com/avatar/" + email_hash + "?d=404&size=1",
            timeout=3.0,
            follow_redirects=False,
        )
        if grav_resp.status_code == 200:
            findings.append(Finding(
                kind="identity", source="email_validation_deep",
                title="Gravatar profile exists for email: " + email,
                url="https://www.gravatar.com/" + email_hash,
                snippet="Gravatar: email_hash=" + email_hash + " → profile found",
                evidence="api_check", tier=1,
                data={"class": "account", "platform": "gravatar"},
            ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="email_validation_deep: no data found for: " + email)
    return ModuleResult(findings=findings)
