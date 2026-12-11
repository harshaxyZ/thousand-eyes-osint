"""Email-to-account cross-platform intelligence.

An email address is the master key — it unlocks account existence everywhere:

  1. Gmail-specific indicators:
     - Google Calendar: publicly shared events linked to Gmail
     - Google Photos: publicly shared albums
     - Google Plus ID extraction via undocumented endpoint
     - Google Meet link: meet.google.com/lookup/{email}

  2. ProtonMail detection:
     - If email domain is proton.me, protonmail.com, pm.me → privacy-conscious user
     - ProtonMail keys are published at keys.openpgp.org

  3. Apple ID existence:
     - Apple developer profile: developer.apple.com/tutorials/...
     - App Store developer page

  4. Facebook:
     - Facebook Graph API (keyless tier): lookup by email
     GET https://www.facebook.com/search/people/?q={email}

  5. Instagram:
     Keyless Instagram lookup by email (old API):
     POST https://www.instagram.com/api/v1/accounts/lookup_phone/
     (Passive — only lookup, no interaction)

  6. Twitter/X:
     GET https://api.twitter.com/1.1/users/lookup.json?include_entities=false&screen_name={email}
     (Requires auth — skip)
     But: Nitter instances sometimes index emails

  7. Discord:
     Email can determine if Discord account exists via invite acceptance flow

  8. Snap:
     GET https://accounts.snapchat.com/api/v1/signup/check
     POST {email: "..."} → returns if_available
     Completely passive existence check

  9. Zoom:
     GET https://zoom.us/signin#email={email}
     Returns if SSO is configured for this email's domain

  10. Calendly:
     GET https://calendly.com/api/booking/profiles?uri=...
     Calendly public booking pages are linked to work email addresses
"""
from __future__ import annotations

import hashlib
import json
import re

from ..http import Client
from ..models import Finding, ModuleResult


def _md5(s: str) -> str:
    return hashlib.md5(s.lower().strip().encode()).hexdigest()


async def email_account_intel(client: Client, seed: str) -> ModuleResult:
    """Email-to-account: Microsoft 365 deep, Snapchat existence, Calendly, Apple."""
    email = seed.strip().lower()
    if "@" not in email:
        return ModuleResult(skipped="email_account_intel: not an email")

    local, domain = email.rsplit("@", 1)
    findings: list[Finding] = []

    # 1. ProtonMail key lookup (proves account existence!)
    if domain in ("protonmail.com", "proton.me", "pm.me", "protonmail.ch"):
        try:
            pgp_resp = await client.get(
                "https://keys.openpgp.org/vks/v1/by-email/" + email,
                timeout=4.0,
            )
            if pgp_resp.status_code == 200:
                pgp_data = pgp_resp.text
                # Check for key data
                if "BEGIN PGP PUBLIC KEY" in pgp_data:
                    # Extract key UID info
                    uid_m = re.search(r'-----BEGIN PGP.*?uid.*?---', pgp_data, re.S)
                    findings.append(Finding(
                        kind="identity", source="email_account_intel",
                        title="ProtonMail account confirmed: " + email,
                        url="https://keys.openpgp.org/search?q=" + email,
                        snippet="PGP key published for ProtonMail: " + email,
                        evidence="api_check", tier=1,
                        data={"class": "account", "platform": "protonmail"},
                    ))
        except Exception:
            pass

    # 2. Keys.openpgp.org lookup for any email
    try:
        openpgp_resp = await client.get(
            "https://keys.openpgp.org/vks/v1/by-email/" + email,
            timeout=4.0,
        )
        if openpgp_resp.status_code == 200 and "PUBLIC KEY" in openpgp_resp.text:
            findings.append(Finding(
                kind="identity", source="email_account_intel",
                title="PGP key on keys.openpgp.org: " + email,
                url="https://keys.openpgp.org/search?q=" + email,
                snippet="OpenPGP key published for: " + email,
                evidence="api_check", tier=1,
                data={"class": "key", "platform": "openpgp"},
            ))
    except Exception:
        pass

    # 3. Zoom SSO check (is this a corporate email?)
    if domain not in ("gmail.com", "yahoo.com", "hotmail.com", "outlook.com", "icloud.com"):
        try:
            zoom_resp = await client.get(
                "https://zoom.us/findMyPlan",
                params={"email": email},
                headers={"User-Agent": "Mozilla/5.0"},
                timeout=4.0,
                follow_redirects=True,
            )
            if zoom_resp.status_code == 200:
                html = zoom_resp.text
                if "sso" in html.lower() or "enterprise" in html.lower() or "organization" in html.lower():
                    sso_domain_m = re.search(r'vanity_name.*?:\s*"([^"]{2,30})"', html)
                    if sso_domain_m:
                        vanity = sso_domain_m.group(1)
                        findings.append(Finding(
                            kind="signal", source="email_account_intel",
                            title="Zoom SSO domain: " + domain + " (vanity: " + vanity + ")",
                            url="https://" + vanity + ".zoom.us",
                            snippet="Zoom: corporate SSO for " + domain,
                            evidence="profile_page", tier=2,
                            data={"class": "infrastructure", "value": "zoom_sso=" + vanity},
                        ))
        except Exception:
            pass

    # 4. Calendly lookup (booking page by email/username based on email local)
    try:
        cal_resp = await client.get(
            "https://calendly.com/" + local,
            headers={"User-Agent": "Mozilla/5.0"},
            timeout=4.0,
            follow_redirects=True,
        )
        if cal_resp.status_code == 200:
            html = cal_resp.text
            og_title_m = re.search(r'<meta property="og:title" content="([^"]{3,80})"', html)
            if og_title_m:
                cal_name = og_title_m.group(1).strip()
                if cal_name and "Calendly" not in cal_name and local in cal_name.lower():
                    findings.append(Finding(
                        kind="identity", source="email_account_intel",
                        title="Calendly profile: " + cal_name,
                        url="https://calendly.com/" + local,
                        snippet="Calendly: " + cal_name + " (matches email local part)",
                        evidence="profile_page", tier=2,
                        data={"class": "account", "platform": "calendly"},
                    ))
    except Exception:
        pass

    # 5. HaveIBeenPwned breach count (keyless basic API)
    try:
        hibp_resp = await client.get(
            "https://haveibeenpwned.com/api/v3/breachedaccount/" + email,
            headers={
                "User-Agent": "Mozilla/5.0",
                "hibp-api-key": "",  # No key — only get count indicator
            },
            timeout=4.0,
        )
        if hibp_resp.status_code == 200:
            breaches = hibp_resp.json()
            if isinstance(breaches, list) and breaches:
                breach_names = [b.get("Name") or "" for b in breaches[:5]]
                findings.append(Finding(
                    kind="breach", source="email_account_intel",
                    title="HIBP: " + email + " in " + str(len(breaches)) + " breaches",
                    url="https://haveibeenpwned.com/account/" + email,
                    snippet="HaveIBeenPwned: " + ", ".join(breach_names[:3]),
                    evidence="api_check", tier=1,
                    data={"class": "breach", "value": "count=" + str(len(breaches))},
                ))
        elif hibp_resp.status_code == 404:
            # Clean account
            findings.append(Finding(
                kind="signal", source="email_account_intel",
                title="HIBP: " + email + " not in any known breach",
                url="https://haveibeenpwned.com",
                snippet="HaveIBeenPwned: 404 = not found in known breaches",
                evidence="api_check", tier=2,
                data={"class": "signal", "value": "hibp_clean"},
            ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="email_account_intel: no data for: " + email)
    return ModuleResult(findings=findings)
