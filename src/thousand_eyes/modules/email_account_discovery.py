"""Email-to-account discovery — find registered accounts via API existence checks.

Uses publicly-accessible API endpoints that reveal account existence without login.
All checks are passive — no form submission, no credential probe.
"""
from __future__ import annotations
import hashlib
import re

from ..http import Client
from ..models import Finding, ModuleResult


async def email_account_discovery(client: Client, seed: str) -> ModuleResult:
    """Find registered accounts for an email via public API existence checks."""
    email = seed.strip().lower()
    if "@" not in email:
        return ModuleResult(skipped="email_account_discovery: not an email")

    findings: list[Finding] = []
    md5_hash = hashlib.md5(email.encode()).hexdigest()

    # 1. Gravatar linked accounts — THE BEST SOURCE
    try:
        resp = await client.get(
            f"https://en.gravatar.com/{md5_hash}.json",
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if resp.status_code == 200:
            data = resp.json()
            entries = data.get("entry", [])
            if entries:
                entry = entries[0]
                # Count linked accounts
                urls = entry.get("urls", [])
                real_name = (entry.get("name", {}) or {}).get("formatted", "") or entry.get("displayName", "")
                for url_obj in urls[:8]:
                    url_val = url_obj.get("value", "")
                    if url_val.startswith("http"):
                        findings.append(Finding(
                            kind="account", source="email_account_discovery",
                            title=f"ACCOUNT FOUND: {url_val}",
                            url=url_val,
                            snippet=f"Email {email} linked account: {url_val}",
                            evidence="email_keyed", tier=1,
                            data={"class": "account", "url": url_val},
                            emit_lead={"kind": "url", "value": url_val},
                        ))
    except Exception:
        pass

    # 2. Microsoft account namespace check
    try:
        ms_resp = await client.post_json(
            "https://login.microsoftonline.com/common/GetCredentialType",
            json_data={"username": email, "isOtherIdpSupported": True,
                       "checkPhones": False, "isRemoteNGCSupported": True,
                       "isCookieBannerShown": False, "isFidoSupported": True,
                       "originalRequest": "", "flowToken": ""},
            headers={"Content-Type": "application/json", "User-Agent": "Mozilla/5.0"},
        )
        if ms_resp.status_code == 200:
            ms_data = ms_resp.json()
            if_exists = ms_data.get("IfExistsResult", -1)
            is_federated = ms_data.get("EstsProperties", {}).get("UserTenantBranding", {}) or {}
            namespace_type = ms_data.get("NameSpaceType", "")

            if if_exists == 0:
                findings.append(Finding(
                    kind="account", source="email_account_discovery",
                    title=f"Microsoft: {email} — ACCOUNT EXISTS",
                    url=f"https://login.microsoftonline.com/common/oauth2/authorize",
                    snippet=f"Microsoft account found for {email} (namespace={namespace_type})",
                    evidence="email_keyed", tier=1,
                    data={"class": "account", "platform": "microsoft",
                          "namespace_type": namespace_type, "federated": bool(is_federated)},
                ))
            elif namespace_type in ("Federated", "Managed"):
                findings.append(Finding(
                    kind="account", source="email_account_discovery",
                    title=f"Microsoft 365: {email} — {namespace_type} domain",
                    url=f"https://login.microsoftonline.com/",
                    snippet=f"Microsoft 365 {namespace_type} account for {email}",
                    evidence="email_keyed", tier=1,
                    data={"class": "account", "platform": "microsoft365",
                          "namespace_type": namespace_type},
                ))
    except Exception:
        pass

    # 3. Spotify existence check
    try:
        sp_resp = await client.get(
            f"https://spclient.wg.spotify.com/signup/public/v1/account?validate=1&email={email}",
            headers={"User-Agent": "Mozilla/5.0", "App-Platform": "WebPlayer"},
        )
        if sp_resp.status_code == 200:
            sp_data = sp_resp.json()
            if sp_data.get("status") == 20:  # 20 = email already in use
                findings.append(Finding(
                    kind="account", source="email_account_discovery",
                    title=f"Spotify: {email} — ACCOUNT EXISTS",
                    url="https://www.spotify.com/",
                    snippet=f"Spotify account registered to {email}",
                    evidence="email_keyed", tier=1,
                    data={"class": "account", "platform": "spotify"},
                ))
    except Exception:
        pass

    # 4. GitHub email → username pivot
    try:
        gh_resp = await client.get(
            f"https://api.github.com/search/users?q={email}+in:email",
            headers={"User-Agent": "thousand-eyes-osint", "Accept": "application/vnd.github+json"},
        )
        if gh_resp.status_code == 200:
            gh_data = gh_resp.json()
            items = gh_data.get("items", [])
            for item in items[:3]:
                login = item.get("login", "")
                html_url = item.get("html_url", "")
                if login:
                    findings.append(Finding(
                        kind="account", source="email_account_discovery",
                        title=f"GitHub: {email} → @{login}",
                        url=html_url,
                        snippet=f"GitHub username {login} linked to email {email}",
                        evidence="email_keyed", tier=1,
                        data={"class": "account", "platform": "github",
                              "value": login, "url": html_url},
                        emit_lead={"kind": "handle", "value": login},
                    ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error=f"email_account_discovery: no accounts found for {email}")
    return ModuleResult(findings=findings)
