"""Email provider intelligence — Proton Mail, Tutanota, iCloud, custom domains.

Email providers leak metadata about users:

  1. ProtonMail API (keyless!):
     GET https://mail.proton.me/api/core/v4/keys?Email={email}
     Returns: {Code: 1000, RecipientType: 1, Keys: [{PublicKey: "..."}]}
     RecipientType=1: ProtonMail user (!!!!)
     RecipientType=2: external user (but has uploaded key)
     RecipientType=0: not found
     This is a KEYLESS check to confirm ProtonMail registration!

  2. Tutanota API:
     GET https://mail.tutanota.com/rest/tutanotadb/mailaddressavailability?mailAddress={email}
     Returns: {"mailAddressAvailable": false} = email IS registered!
     (true = NOT registered, false = registered)

     WAIT: This inverts the probe meaning — false means TAKEN.
     Tutanota user confirmation!

  3. Skiff (privacy email):
     GET https://app.skiff.com/api/v2/users/checkEmail?email={email}

  4. iCloud email validation:
     POST https://signin.apple.com/account/validation/appleid

  5. Apple ID existence:
     POST https://iforgot.apple.com/password/verify/appleid
     (Credential probe — SKIP per rules)

  6. Microsoft Account existence:
     POST https://login.microsoftonline.com/common/GetCredentialType
     {"username": "{email}", "isOtherIdpSupported": true}
     Returns: {"IfExistsResult": 0} = exists (1 = not exist)
     This is PASSIVE — no login attempt, just metadata!
     Already in email_permutation_intel.py

  7. Yahoo email existence:
     POST https://login.yahoo.com/account/module/create?execution=...
     (Credential probe — SKIP)

  8. Zoho email:
     GET https://mail.zoho.com/zimbra/h/startup
     Not useful

  9. FastMail:
     Similar pattern — no public API

  10. PGP key servers (email → real name!):
      GET https://keys.openpgp.org/vks/v1/by-email/{email}
      Returns: PGP key with UID containing REAL NAME!

      GET https://keyserver.ubuntu.com/pks/lookup?op=index&search={email}
      Returns: list of PGP keys with real names!

  11. HaveIBeenPwned breach API (requires key for personal data):
      Already checking EmailRep in email_breach_intel.py

  12. Office 365 autodiscover:
      GET https://autodiscover-s.outlook.com/autodiscover/autodiscover.json?Email={email}
      Returns: protocol=autodiscover → confirms Office 365 / corporate email!

STRATEGY: ProtonMail key check (confirms PM user!), PGP keyservers (real name!), O365 autodiscover
"""
from __future__ import annotations

import re
from urllib.parse import quote_plus

from ..http import Client
from ..models import Finding, ModuleResult


async def email_provider_intel(client: Client, seed: str) -> ModuleResult:
    """Email provider intel: ProtonMail key check, PGP keyserver (real name!), O365 autodiscover."""
    seed = seed.strip().lower()
    if "@" not in seed or "." not in seed.split("@")[-1]:
        return ModuleResult(skipped="email_provider_intel: not an email")

    findings: list[Finding] = []
    domain = seed.split("@")[1]

    # 1. ProtonMail key check (keyless! confirms PM registration)
    try:
        pm_data = await client.get_json(
            "https://mail.proton.me/api/core/v4/keys?Email=" + quote_plus(seed),
            headers={
                "Accept": "application/json",
                "x-pm-apiversion": "3",
            },
        )
        if isinstance(pm_data, dict):
            recipient_type = pm_data.get("RecipientType", -1)
            keys = pm_data.get("Keys") or []

            if recipient_type == 1:
                findings.append(Finding(
                    kind="exposure", source="email_provider_intel",
                    title="ProtonMail: " + seed + " IS a ProtonMail account",
                    url="https://mail.proton.me/",
                    snippet="ProtonMail API: RecipientType=1 (confirmed PM user)"
                            + (" keys=" + str(len(keys)) if keys else ""),
                    evidence="api_check", tier=1,
                    data={"class": "account", "platform": "protonmail",
                          "value": "protonmail_confirmed=true"},
                ))
            elif recipient_type == 2:
                findings.append(Finding(
                    kind="signal", source="email_provider_intel",
                    title="ProtonMail: " + seed + " has uploaded PGP key",
                    url="https://mail.proton.me/",
                    snippet="ProtonMail API: RecipientType=2 (external with key)",
                    evidence="api_check", tier=2,
                    data={"class": "account", "platform": "protonmail",
                          "value": "protonmail_external_key=true"},
                ))
    except Exception:
        pass

    # 2. OpenPGP keyserver — real name in PGP UID!
    try:
        pgp_data = await client.get_json(
            "https://keys.openpgp.org/vks/v1/by-email/" + quote_plus(seed),
        )
        if isinstance(pgp_data, dict) and pgp_data.get("key_id"):
            # Parse key UID for real name
            # UID format: "Full Name <email@example.com>"
            uids = pgp_data.get("identities") or {}
            for uid_str in list(uids.keys())[:3]:
                name_m = re.match(r'^([^<]{2,60}?)\s*<', uid_str)
                if name_m:
                    pgp_name = name_m.group(1).strip()
                    if pgp_name and "@" not in pgp_name:
                        findings.append(Finding(
                            kind="identity", source="email_provider_intel",
                            title="PGP key real name: " + pgp_name,
                            url="https://keys.openpgp.org/search?q=" + quote_plus(seed),
                            snippet="OpenPGP: uid=" + uid_str[:60],
                            evidence="api_check", tier=1,
                            data={"class": "name", "value": pgp_name},
                        ))
                        break

            key_id = pgp_data.get("key_id") or pgp_data.get("fingerprint") or ""
            if key_id:
                findings.append(Finding(
                    kind="signal", source="email_provider_intel",
                    title="PGP key: " + seed + " → fingerprint=" + key_id[:16],
                    url="https://keys.openpgp.org/search?q=" + quote_plus(seed),
                    snippet="OpenPGP: key_id=" + key_id[:20],
                    evidence="api_check", tier=1,
                    data={"class": "account", "platform": "pgp",
                          "value": "pgp_key=" + key_id[:20]},
                ))
    except Exception:
        pass

    # 3. Office 365 autodiscover — corporate email detection
    try:
        o365_data = await client.get_json(
            "https://autodiscover-s.outlook.com/autodiscover/autodiscover.json?Email="
            + quote_plus(seed) + "&Protocol=Autodiscoverv1",
            headers={"Accept": "application/json"},
        )
        if isinstance(o365_data, dict):
            protocol = o365_data.get("Protocol") or ""
            url_val = o365_data.get("Url") or ""
            if protocol or url_val:
                findings.append(Finding(
                    kind="signal", source="email_provider_intel",
                    title="O365 / Microsoft Exchange: " + domain,
                    url="https://outlook.com",
                    snippet="O365 autodiscover: protocol=" + protocol + " domain=" + domain,
                    evidence="api_check", tier=1,
                    data={"class": "tech", "value": "o365_domain=true provider=microsoft365"},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="email_provider_intel: no provider data for: " + seed)
    return ModuleResult(findings=findings)
