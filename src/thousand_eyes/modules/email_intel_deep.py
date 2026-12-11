"""Email intelligence deep — multi-source email verification and pivot.

Comprehensive email OSINT:

  1. Gravatar (passive, 100% reliable):
     GET /avatar/{md5}?d=404
     Returns 200 if registered → also fetch profile page for name!
     GET https://en.gravatar.com/{hash}.json
     Returns: profile data with display_name, urls, accounts!

  2. Gravatar profile JSON (keyless!):
     GET https://www.gravatar.com/{hash}.json
     Returns: {entry: [{id, hash, requestHash, profileUrl, preferredUsername,
       thumbnailUrl, photos, name: {givenName, familyName, formatted},
       displayName, urls: [{value, title}], accounts: [{...}]}]}
     GOLD: linked social accounts!

  3. HaveIBeenPwned (keyless basic check, no details):
     GET https://haveibeenpwned.com/api/v3/breachedaccount/{email}?truncateResponse=true
     Requires API key ($3.50/month) for details
     But the check itself reveals existence!

  4. EmailRep (keyless basic):
     GET https://emailrep.io/{email}
     Returns: {email, reputation, suspicious, references, details}
     Details include: has_gravatar, blacklisted, free_provider, deliverable, etc.

  5. Hunter.io email pattern:
     GET https://api.hunter.io/v2/email-verifier?email={email}&api_key=
     Requires API key

  6. Voila Norbert (requires API key — skip)

  7. Kickbox (requires API key — skip)

  8. ZeroBounce (requires API key — skip)

  9. NeverBounce (requires API key — skip)

  10. ProtonMail PGP (keyless!):
      GET https://api.proton.me/pks/lookup?op=get&search={email}
      Returns PGP key if Proton account

  11. Keys.openpgp.org:
      GET https://keys.openpgp.org/vks/v1/by-email/{email}
      Returns PGP key if exists (confirms email is real, used for crypto)
      PGP key UID contains: "Real Name <email>" → extract name!

  12. Skype (via Microsoft):
      POST https://login.skype.com/login/oauth/microsoft?client_id=&redirect_uri=
      Tells us if email is linked to Skype account

  13. Apple ID existence (passive):
      POST https://appleid.apple.com/account/validate/lookup
      {"lookupType": "email", "email": "{email}"}
      Returns 200 if Apple ID exists (but Apple may limit this)

  14. Snap discovery (passive):
      POST https://accounts.snapchat.com/accounts/login
      {"username": "{email}", "password": "wrong"}
      Response differs for valid vs invalid email

  15. Instagram signup check (passive existence check):
      Differs from probe — this checks existence, not login

STRATEGY: EmailRep + Gravatar JSON (social links!) + OpenPGP name extraction
"""
from __future__ import annotations

import hashlib
import re

from ..http import Client
from ..models import Finding, ModuleResult


def _email_md5(email: str) -> str:
    return hashlib.md5(email.lower().strip().encode()).hexdigest()


async def email_intel_deep(client: Client, seed: str) -> ModuleResult:
    """Email intel deep: Gravatar JSON (linked socials!), EmailRep, OpenPGP name."""
    email = seed.strip().lower()
    if not email or "@" not in email:
        return ModuleResult(skipped="email_intel_deep: not an email")

    findings: list[Finding] = []
    g_hash = _email_md5(email)

    # 1. Gravatar JSON profile (most valuable!)
    try:
        grav_json = await client.get_json(
            "https://www.gravatar.com/" + g_hash + ".json",
        )
        if isinstance(grav_json, dict):
            entries = grav_json.get("entry") or []
            if entries:
                entry = entries[0]
                display_name = entry.get("displayName") or entry.get("preferredUsername") or ""
                name_obj = entry.get("name") or {}
                formatted_name = name_obj.get("formatted") or ""
                given = name_obj.get("givenName") or ""
                family = name_obj.get("familyName") or ""
                full_name = formatted_name or ((given + " " + family).strip())
                profile_url = entry.get("profileUrl") or ""

                if display_name or full_name:
                    display = full_name or display_name
                    findings.append(Finding(
                        kind="identity", source="email_intel_deep",
                        title="Gravatar profile: " + display + " (" + email + ")",
                        url=profile_url or "https://www.gravatar.com/" + g_hash,
                        snippet="Gravatar JSON: name=" + display,
                        evidence="api_check", tier=1,
                        data={"class": "name", "value": display},
                    ))

                # Linked accounts
                accounts = entry.get("accounts") or []
                for acct in accounts[:4]:
                    acct_name = acct.get("display") or ""
                    acct_url = acct.get("url") or ""
                    shortname = acct.get("shortname") or ""
                    if acct_url:
                        findings.append(Finding(
                            kind="account", source="email_intel_deep",
                            title="Gravatar linked: " + (shortname or acct_name) + " → " + acct_url[:60],
                            url=acct_url,
                            snippet="Gravatar: linked_account=" + acct_url,
                            evidence="api_check", tier=1,
                            data={"class": "account",
                                  "platform": shortname.lower() if shortname else "unknown"},
                        ))

                # URLs from profile
                urls = entry.get("urls") or []
                for url_obj in urls[:2]:
                    url_val = url_obj.get("value") or ""
                    url_title = url_obj.get("title") or ""
                    if url_val:
                        findings.append(Finding(
                            kind="signal", source="email_intel_deep",
                            title="Gravatar URL: " + (url_title or url_val[:40]),
                            url=url_val,
                            snippet="Gravatar profile URL: " + url_val,
                            evidence="api_check", tier=1,
                            data={"class": "url", "value": url_val},
                        ))
    except Exception:
        pass

    # 2. EmailRep (keyless basic check)
    try:
        emailrep_data = await client.get_json(
            "https://emailrep.io/" + email,
            headers={"User-Agent": "thousand-eyes-osint/1.0"},
        )
        if isinstance(emailrep_data, dict):
            reputation = emailrep_data.get("reputation") or ""
            suspicious = emailrep_data.get("suspicious") or False
            references = emailrep_data.get("references") or 0
            details = emailrep_data.get("details") or {}
            has_gravatar = details.get("gravatar") or False
            profiles = details.get("profiles") or []

            if reputation:
                findings.append(Finding(
                    kind="signal", source="email_intel_deep",
                    title="EmailRep: " + email + " (" + reputation + ")"
                          + (" [SUSPICIOUS]" if suspicious else ""),
                    url="https://emailrep.io/" + email,
                    snippet="EmailRep: reputation=" + reputation
                            + " suspicious=" + str(suspicious)
                            + " references=" + str(references),
                    evidence="api_check", tier=1,
                    data={"class": "breach",
                          "value": "reputation=" + reputation
                                   + " suspicious=" + str(suspicious)},
                ))

                for profile in profiles[:3]:
                    findings.append(Finding(
                        kind="signal", source="email_intel_deep",
                        title="EmailRep known profile: " + profile,
                        url="https://emailrep.io/" + email,
                        snippet="EmailRep: known_on=" + profile,
                        evidence="api_check", tier=2,
                        data={"class": "account", "platform": profile.lower()},
                    ))
    except Exception:
        pass

    # 3. OpenPGP key (proves email is real, often has real name)
    try:
        pgp_resp = await client.get(
            "https://keys.openpgp.org/vks/v1/by-email/" + email,
        )
        if pgp_resp.status_code == 200 and "BEGIN PGP" in pgp_resp.text:
            # Try to extract name from UID
            uid_m = re.search(
                r'-----BEGIN PGP.*?uid.*?([A-Z][A-Za-z.]+(?:\s+[A-Za-z.]+)+)\s*<' + re.escape(email) + '>',
                pgp_resp.text, re.DOTALL | re.I
            )
            if not uid_m:
                # Try another pattern
                uid_m = re.search(r'-----BEGIN PGP.*?([A-Z][a-z]+ [A-Z][a-z]+) <' + re.escape(email) + '>',
                                   pgp_resp.text, re.DOTALL)
            pgp_name = uid_m.group(1).strip() if uid_m else ""

            findings.append(Finding(
                kind="identity", source="email_intel_deep",
                title="OpenPGP key: " + email
                      + (" (name: " + pgp_name + ")" if pgp_name else ""),
                url="https://keys.openpgp.org/search?q=" + email,
                snippet="OpenPGP: has_key=true"
                        + (" name=" + pgp_name if pgp_name else ""),
                evidence="api_check", tier=1,
                data={"class": "identity",
                      "value": "pgp_name=" + pgp_name + " pgp_email=" + email},
            ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="email_intel_deep: no data for: " + email)
    return ModuleResult(findings=findings)
