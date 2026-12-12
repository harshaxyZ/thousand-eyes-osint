"""Identity verification platform intelligence.

Keybase links cryptographic keys to social accounts — a goldmine for OSINT.
When a Keybase account exists, it lists all verified social proofs (Twitter, GitHub, Reddit, etc.)

Sources:
  1. Keybase by username (email prefix) — keyless!:
     GET https://keybase.io/_/api/1.0/user/lookup.json?username={email_prefix}
     Returns: { them: [{ profile, proofs_summary }] }
     proofs_summary.all = list of { proof_type, nametag, service_url }

  2. Keybase by email — keyless!:
     GET https://keybase.io/_/api/1.0/user/lookup.json?email={email}
     Returns same structure

  3. Keybase public profile page (keyless!):
     GET https://keybase.io/{email_prefix}
     og:title: "{Full Name} (@{handle}) | Keybase" ← REAL NAME!

  4. Proton (requires auth for account lookup) — SKIP

STRATEGY: Keybase email lookup → linked accounts (Twitter, GitHub, Reddit, Coinbase, etc.)
          Keybase profile page → real name from og:title
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


async def identity_verification_intel(client: Client, seed: str) -> ModuleResult:
    """Identity verification intel: Keybase email lookup reveals linked social accounts."""
    email = seed.strip().lower()
    if not email or "@" not in email:
        return ModuleResult(skipped="identity_verification_intel: requires email seed")

    findings: list[Finding] = []
    email_prefix = email.split("@")[0]

    # 1. Keybase lookup by email (keyless!)
    try:
        kb_data = await client.get_json(
            "https://keybase.io/_/api/1.0/user/lookup.json",
            params={"email": email},
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if isinstance(kb_data, dict):
            them = kb_data.get("them") or []
            if isinstance(them, list) and them:
                user = them[0]
                kb_username = (user.get("basics") or {}).get("username") or ""
                kb_fullname = ((user.get("profile") or {}).get("full_name") or "").strip()
                proofs = (user.get("proofs_summary") or {}).get("all") or []

                proof_list = []
                for proof in proofs[:10]:
                    ptype = proof.get("proof_type") or ""
                    ntag = proof.get("nametag") or ""
                    surl = proof.get("service_url") or ""
                    if ptype and ntag:
                        proof_list.append(ptype + ":" + ntag)

                if kb_username or kb_fullname:
                    findings.append(Finding(
                        kind="identity", source="identity_verification_intel",
                        title="Keybase: " + email + " → @" + (kb_username or "?")
                              + (" (" + kb_fullname + ")" if kb_fullname else ""),
                        url="https://keybase.io/" + (kb_username or email_prefix),
                        snippet="Keybase email=" + email
                                + " username=" + (kb_username or "?")
                                + (" name=" + kb_fullname if kb_fullname else "")
                                + (" proofs=" + ",".join(proof_list) if proof_list else ""),
                        evidence="api_check", tier=1,
                        data={"class": "identity", "platform": "keybase",
                              "value": email,
                              "username": kb_username,
                              "real_name": kb_fullname,
                              "linked_accounts": proof_list},
                    ))

                    # Emit each linked social proof as a separate finding
                    for proof in proofs[:6]:
                        ptype = proof.get("proof_type") or ""
                        ntag = proof.get("nametag") or ""
                        surl = proof.get("service_url") or ""
                        if ptype in ("twitter", "github", "reddit", "hackernews",
                                     "mastodon", "instagram") and ntag:
                            findings.append(Finding(
                                kind="account", source="identity_verification_intel",
                                title="Keybase proof: " + ptype + " @" + ntag
                                      + " (from " + email + ")",
                                url=surl or "https://keybase.io/" + (kb_username or email_prefix),
                                snippet="Keybase linked " + ptype + " account: " + ntag,
                                evidence="api_check", tier=1,
                                data={"class": "account", "platform": ptype,
                                      "value": ntag,
                                      "source_email": email},
                            ))
    except Exception:
        pass

    # 2. Keybase lookup by username prefix (fallback if email not found)
    if not findings:
        try:
            kb_data2 = await client.get_json(
                "https://keybase.io/_/api/1.0/user/lookup.json",
                params={"username": email_prefix},
                headers={"User-Agent": "Mozilla/5.0"},
            )
            if isinstance(kb_data2, dict):
                them2 = kb_data2.get("them") or []
                if isinstance(them2, list) and them2:
                    user2 = them2[0]
                    kb_username2 = (user2.get("basics") or {}).get("username") or ""
                    kb_fullname2 = ((user2.get("profile") or {}).get("full_name") or "").strip()
                    proofs2 = (user2.get("proofs_summary") or {}).get("all") or []

                    proof_list2 = []
                    for proof in proofs2[:10]:
                        ptype = proof.get("proof_type") or ""
                        ntag = proof.get("nametag") or ""
                        if ptype and ntag:
                            proof_list2.append(ptype + ":" + ntag)

                    if kb_username2:
                        findings.append(Finding(
                            kind="identity", source="identity_verification_intel",
                            title="Keybase: prefix=" + email_prefix + " → @" + kb_username2
                                  + (" (" + kb_fullname2 + ")" if kb_fullname2 else ""),
                            url="https://keybase.io/" + kb_username2,
                            snippet="Keybase prefix=" + email_prefix
                                    + " username=" + kb_username2
                                    + (" name=" + kb_fullname2 if kb_fullname2 else "")
                                    + (" proofs=" + ",".join(proof_list2) if proof_list2 else ""),
                            evidence="api_check", tier=2,
                            data={"class": "identity", "platform": "keybase",
                                  "value": email_prefix,
                                  "username": kb_username2,
                                  "real_name": kb_fullname2,
                                  "linked_accounts": proof_list2},
                        ))
        except Exception:
            pass

    if not findings:
        return ModuleResult(error="identity_verification_intel: no Keybase account for " + email)
    return ModuleResult(findings=findings)
