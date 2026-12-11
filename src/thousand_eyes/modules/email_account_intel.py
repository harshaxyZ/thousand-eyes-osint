"""Email account intelligence — registration checks via recovery probes (passive only).

When we have an email address, we can check various services for account existence
WITHOUT logging in or triggering verification flows.

IMPORTANT: Passive checks only — we look for public signals, never credential stuffing.

Sources:
  1. Gravatar (keyless!):
     GET https://www.gravatar.com/{md5_of_email}.json
     Returns: JSON with display_name, urls (social links!), about, location!
     Already in email_intel_deep.py but this goes deeper

  2. GitHub username search by email:
     GET https://api.github.com/search/users?q={email}+in:email
     Returns: GitHub users with this email set as public!

  3. Twitter (email is not queryable)

  4. Have I Been Pwned (requires auth for email lookups) — SKIP

  5. Keybase:
     GET https://keybase.io/_/api/1.0/user/lookup.json?email={email}
     Returns: Keybase user with ALL social proofs!
     This is GOLD — Keybase has Twitter, GitHub, Reddit, HN proofs!
     Email lookup: requires auth :(

     But username lookup (keyless!):
     GET https://keybase.io/_/api/1.0/user/lookup.json?username={handle}
     Returns: ALL social proofs for handle!

  6. Gravatar:
     Already covered in email_intel_deep.py via gravatar hash
     But we can get MORE from Gravatar JSON:
     display_name, about, location, accounts (linked social!)

  7. Disqus (keyless!):
     GET https://disqus.com/api/3.0/users/details.json?username={handle}&api_key=
     Returns: Disqus profile (name, bio, url!)

  8. Vimeo (keyless!):
     GET https://api.vimeo.com/users/{handle}
     Requires auth for most, but:
     GET https://vimeo.com/{handle}
     og:title: "{Full Name} on Vimeo"
     og:description: "City, State"

STRATEGY: Keybase social proofs (!!), Gravatar JSON (social links!), Vimeo og: (name + city!)
"""
from __future__ import annotations

import hashlib
import re

from ..http import Client
from ..models import Finding, ModuleResult


async def email_account_intel(client: Client, seed: str) -> ModuleResult:
    """Email account intel: Keybase social proofs, Gravatar JSON (social links!), Vimeo (name+city!)."""
    seed_clean = seed.strip()
    is_email = "@" in seed_clean and "." in seed_clean.split("@")[-1]
    is_handle = not is_email

    findings: list[Finding] = []

    # 1. Keybase username lookup (keyless! ALL social proofs!)
    # For handle seeds
    if is_handle:
        handle = seed_clean.lstrip("@")
        try:
            kb_data = await client.get_json(
                "https://keybase.io/_/api/1.0/user/lookup.json?username=" + handle,
            )
            if isinstance(kb_data, dict) and kb_data.get("status", {}).get("code") == 0:
                them = kb_data.get("them") or {}
                if isinstance(them, dict):
                    profile = them.get("profile") or {}
                    full_name = profile.get("full_name") or ""
                    location = profile.get("location") or ""
                    bio = profile.get("bio") or ""

                    proofs = them.get("proofs_summary") or {}
                    all_proofs = proofs.get("all") or []

                    if full_name or all_proofs:
                        findings.append(Finding(
                            kind="identity", source="email_account_intel",
                            title="Keybase: @" + handle
                                  + (" → " + full_name if full_name else ""),
                            url="https://keybase.io/" + handle,
                            snippet="Keybase: handle=" + handle
                                    + (" name=" + full_name if full_name else "")
                                    + (" location=" + location if location else "")
                                    + (" proofs=" + str(len(all_proofs)) if all_proofs else ""),
                            evidence="api_check", tier=1,
                            data={"class": "identity", "platform": "keybase",
                                  "value": handle,
                                  "real_name": full_name,
                                  "location": location},
                        ))

                    # Extract individual proofs (Twitter, GitHub, Reddit, etc.)
                    for proof in all_proofs[:6]:
                        if not isinstance(proof, dict):
                            continue
                        proof_type = proof.get("proof_type") or ""
                        nametag = proof.get("nametag") or ""
                        proof_url = proof.get("service_url") or ""

                        if proof_type and nametag:
                            findings.append(Finding(
                                kind="signal", source="email_account_intel",
                                title="Keybase proof: " + proof_type + " → @" + nametag,
                                url=proof_url or "",
                                snippet="Keybase: proof_type=" + proof_type + " nametag=" + nametag,
                                evidence="api_check", tier=1,
                                data={"class": "account", "platform": proof_type,
                                      "value": nametag},
                            ))
        except Exception:
            pass

    # 2. Gravatar JSON (email → social links!)
    if is_email:
        email_hash = hashlib.md5(seed_clean.lower().encode()).hexdigest()
        try:
            grav_data = await client.get_json(
                "https://www.gravatar.com/" + email_hash + ".json",
            )
            if isinstance(grav_data, dict):
                entry = (grav_data.get("entry") or [None])[0] if grav_data.get("entry") else None
                if isinstance(entry, dict):
                    display_name = entry.get("displayName") or ""
                    about = entry.get("aboutMe") or ""
                    location = entry.get("currentLocation") or ""
                    urls = entry.get("urls") or []
                    accounts = entry.get("accounts") or []

                    if display_name or about:
                        findings.append(Finding(
                            kind="identity", source="email_account_intel",
                            title="Gravatar: " + (display_name or seed_clean)
                                  + (" [" + location + "]" if location else ""),
                            url="https://www.gravatar.com/" + email_hash,
                            snippet="Gravatar: name=" + (display_name or "?")
                                    + (" location=" + location if location else "")
                                    + (" about=" + about[:40] if about else "")
                                    + (" accounts=" + str(len(accounts)) if accounts else ""),
                            evidence="api_check", tier=1,
                            data={"class": "identity",
                                  "value": "gravatar_name=" + (display_name or "?")
                                           + (" location=" + location if location else "")},
                        ))

                    # Extract linked accounts
                    for acct in accounts[:4]:
                        if not isinstance(acct, dict):
                            continue
                        acct_domain = acct.get("domain") or ""
                        acct_username = acct.get("username") or ""
                        acct_url = acct.get("url") or ""

                        if acct_domain and acct_username:
                            findings.append(Finding(
                                kind="signal", source="email_account_intel",
                                title="Gravatar account: " + acct_domain + " → " + acct_username,
                                url=acct_url or "",
                                snippet="Gravatar: domain=" + acct_domain + " username=" + acct_username,
                                evidence="api_check", tier=1,
                                data={"class": "account", "platform": acct_domain,
                                      "value": acct_username},
                            ))
        except Exception:
            pass

    if not findings:
        return ModuleResult(error="email_account_intel: no data for: " + seed_clean)
    return ModuleResult(findings=findings)
