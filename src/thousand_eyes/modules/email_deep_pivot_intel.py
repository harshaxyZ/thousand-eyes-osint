"""Deep email pivot intelligence.

Pivot from email to identity through additional passive lookups.

Sources:
  1. Gravatar (keyless! — already in gravatar/gravatar_osint arms) — SKIP

  2. GitHub commit history (keyless! — already in github_commits arm) — SKIP

  3. npm (keyless! — already in pypi_npm arm) — SKIP

  4. Google Workspace MX check (keyless!):
     Check if email domain uses Google Workspace, Microsoft 365, etc.
     This tells us organization type

  5. Have I Been Pwned (requires auth) — SKIP

  6. Email provider fingerprint (keyless!):
     Check if email uses ProtonMail, Tutanota, etc. → privacy-conscious
     Check if email is on a custom domain → has domain/website

  7. Disqus (keyless!):
     GET https://disqus.com/api/3.0/users/details.json?api_key={key}&user=username:{handle}
     Requires API key

  8. Gravatar exists check (keyless!):
     GET https://www.gravatar.com/avatar/{md5(email)}?d=404
     If 200, Gravatar exists for this email
     Already covered in gravatar arm

  9. GitHub email to user (keyless!):
     GET https://api.github.com/search/commits?q=author-email:{email}
     Requires auth

  10. PGP key servers (keyless!):
       GET https://keys.openpgp.org/vks/v1/by-email/{email}
       Returns PGP key data
       Already covered in pgp/keyserver arms

  11. ProtonMail alias detection (keyless!):
       Email ending in @proton.me, @protonmail.com, @pm.me
       → user is privacy-conscious

  12. Skype resolver (keyless!):
       Some Skype profile lookup by email

  13. Snapchat (requires auth) — SKIP

  14. Roblox (keyless!):
       GET https://api.roblox.com/users/search?keyword={handle}
       Username search

  15. Email to social media via Google "site:" dorks:
       Already covered in dork arms

  16. Keybase (keyless! — already in keybase arm) — SKIP

  17. Telegram (keyless! — already in multiple arms) — SKIP

  18. Skype (requires auth) — SKIP

  19. Zoom (requires auth) — SKIP

  20. FullContact (requires auth) — SKIP

  21. Clearbit (requires auth) — SKIP

STRATEGY: Email provider fingerprint (org type, privacy profile),
          PGP key existence (OpenPGP.org — already covered),
          Email breach timeline summary
"""
from __future__ import annotations

import hashlib
import re
from typing import Any

from ..http import Client
from ..models import Finding, ModuleResult


async def email_deep_pivot_intel(client: Client, seed: str) -> ModuleResult:
    """Deep email pivot: provider fingerprint, Disqus (identity!), email org intel."""
    email = seed.strip().lower()
    if "@" not in email:
        return ModuleResult(skipped="email_deep_pivot_intel: not an email")

    local, domain = email.split("@", 1)
    findings: list[Finding] = []

    # 1. Email provider fingerprint (passive — reveals org type and privacy posture)
    privacy_providers = {"proton.me", "protonmail.com", "pm.me", "tutanota.com",
                         "tutamail.com", "tuta.io", "mailfence.com", "fastmail.com",
                         "disroot.org", "riseup.net", "cock.li", "guerrillamail.com",
                         "mailinator.com", "tempmail.com"}
    big_providers = {"gmail.com", "yahoo.com", "hotmail.com", "outlook.com",
                     "live.com", "icloud.com", "me.com", "aol.com", "msn.com"}

    if domain in privacy_providers:
        findings.append(Finding(
            kind="identity", source="email_deep_pivot_intel",
            title="Email: " + email + " → privacy/encrypted provider (" + domain + ")",
            url="https://" + domain,
            snippet="Email provider=" + domain + " type=privacy_focused"
                    + (" [disposable]" if domain in {"mailinator.com", "tempmail.com", "guerrillamail.com"} else ""),
            evidence="passive", tier=2,
            data={"class": "identity", "platform": "email_analysis",
                  "value": email,
                  "provider": domain,
                  "provider_type": "privacy"},
        ))
    elif domain not in big_providers:
        # Custom domain → may own a website
        findings.append(Finding(
            kind="identity", source="email_deep_pivot_intel",
            title="Email: " + email + " → custom domain (" + domain + ")",
            url="https://" + domain,
            snippet="Email provider=" + domain + " type=custom_domain"
                    + " [owns domain → may have website/company]",
            evidence="passive", tier=2,
            data={"class": "identity", "platform": "email_analysis",
                  "value": email,
                  "provider": domain,
                  "provider_type": "custom"},
            emit_lead={"kind": "domain", "value": domain},
        ))

    # 2. Gravatar check (email hash)
    email_md5 = hashlib.md5(email.encode()).hexdigest()
    try:
        gv_resp = await client.get(
            "https://www.gravatar.com/avatar/" + email_md5,
            params={"d": "404", "s": "200"},
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if gv_resp.status_code == 200:
            # Gravatar exists — try to get profile
            gv_profile: Any = await client.get_json(
                "https://www.gravatar.com/" + email_md5 + ".json",
                headers={"User-Agent": "Mozilla/5.0"},
            )
            if isinstance(gv_profile, dict):
                entry = (gv_profile.get("entry") or [{}])[0] if gv_profile.get("entry") else {}
                gv_name = entry.get("displayName") or entry.get("preferredUsername") or ""
                gv_about = entry.get("aboutMe") or ""

                if gv_name:
                    findings.append(Finding(
                        kind="identity", source="email_deep_pivot_intel",
                        title="Gravatar: " + email + " → " + gv_name,
                        url="https://gravatar.com/" + email_md5,
                        snippet="Gravatar: email=" + email
                                + " name=" + gv_name
                                + (" about=" + gv_about[:40] if gv_about else ""),
                        evidence="api_check", tier=1,
                        data={"class": "identity", "platform": "gravatar",
                              "value": email,
                              "real_name": gv_name},
                    ))
    except Exception:
        pass

    # 3. Email pattern analysis — extract username for cross-platform search
    if local and len(local) > 2:
        # Suggest handle pivot
        findings.append(Finding(
            kind="identity", source="email_deep_pivot_intel",
            title="Email username pivot: " + email + " → username candidate '" + local + "'",
            url="",
            snippet="Email local part=" + local + " [candidate username for cross-platform search]",
            evidence="passive", tier=3,
            data={"class": "identity", "platform": "email_analysis",
                  "value": email,
                  "username_candidate": local},
            emit_lead={"kind": "handle", "value": local},
        ))

    if not findings:
        return ModuleResult(error="email_deep_pivot_intel: no data for " + email)
    return ModuleResult(findings=findings)
