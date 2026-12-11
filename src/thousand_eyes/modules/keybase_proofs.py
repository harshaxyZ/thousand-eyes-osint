"""Keybase cryptographic identity proofs — extended profile.

Keybase allows users to cryptographically prove ownership of multiple accounts.
These proofs are publicly verifiable and extremely reliable evidence:
  - Twitter/X proof: they own that Twitter account
  - GitHub proof: they own that GitHub account
  - Reddit proof: they own that Reddit account
  - Hacker News proof: they own that HN account
  - Domain proof: they own that domain
  - Website proof: they own that website

API: keybase.io/_/api/1.0/user/lookup.json?username={handle}

This is HIGH VALUE because:
  1. These are cryptographically signed proofs, not guesses
  2. Linking multiple accounts definitively
  3. PGP key fingerprint → email (from key metadata)
  4. Bitcoin/Zcash/Stellar addresses (financial identity)
"""
from __future__ import annotations

from ..http import Client, describe
from ..models import Finding, ModuleResult


async def keybase_proofs(client: Client, seed: str) -> ModuleResult:
    """Fetch Keybase cryptographic identity proofs."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="keybase_proofs: no handle")

    findings: list[Finding] = []
    profile_url = "https://keybase.io/" + handle

    try:
        kb_data = await client.get_json(
            "https://keybase.io/_/api/1.0/user/lookup.json",
            params={"username": handle, "fields": "proofs_summary,profile,basics,cryptocurrency_addresses,public_keys"},
            timeout=5.0,
        )
        if not kb_data or kb_data.get("status", {}).get("code") != 0:
            return ModuleResult(error="keybase_proofs: user not found on Keybase")

        them = kb_data.get("them") or {}
        if isinstance(them, list):
            them = them[0] if them else {}

        profile = them.get("profile") or {}
        basics = them.get("basics") or {}
        proofs = them.get("proofs_summary") or {}
        crypto = them.get("cryptocurrency_addresses") or {}

        full_name = profile.get("full_name") or ""
        bio = profile.get("bio") or ""
        location = profile.get("location") or ""
        website = profile.get("website") or ""
        username = basics.get("username") or handle
        uid = basics.get("uid") or ""

        findings.append(Finding(
            kind="account", source="keybase_proofs",
            title="Keybase: " + username + ((" (" + full_name + ")") if full_name else ""),
            url=profile_url,
            snippet=("name=" + full_name + " location=" + location),
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "keybase",
                  "constellation": ["keybase"]},
        ))

        if full_name and full_name.lower() != handle.lower():
            findings.append(Finding(
                kind="identity", source="keybase_proofs",
                title="Keybase real name: " + full_name,
                url=profile_url,
                snippet="Keybase full_name=" + full_name,
                evidence="profile_page", tier=1,
                data={"class": "name", "value": full_name},
            ))

        if bio:
            findings.append(Finding(
                kind="identity", source="keybase_proofs",
                title="Keybase bio: " + bio[:80],
                url=profile_url,
                snippet="bio=" + bio[:200],
                evidence="profile_page", tier=2,
                data={"class": "bio", "value": bio[:300]},
            ))

        if location:
            findings.append(Finding(
                kind="identity", source="keybase_proofs",
                title="Keybase location: " + location,
                url=profile_url,
                snippet="Keybase location=" + location,
                evidence="profile_page", tier=1,
                data={"class": "geo", "value": location},
            ))

        if website:
            findings.append(Finding(
                kind="signal", source="keybase_proofs",
                title="Keybase website: " + website[:60],
                url=website,
                snippet="Website from Keybase: " + website,
                evidence="profile_page", tier=1,
                data={"class": "webmention", "value": website},
            ))

        # Cryptographic proofs — the main value
        all_proofs = []
        for proof_type, proof_list in proofs.items():
            if isinstance(proof_list, list):
                all_proofs.extend([(proof_type, p) for p in proof_list])

        for proof_type, proof in all_proofs[:10]:
            proof_state = proof.get("proof_state") or 0  # 1=ok
            proof_id = proof.get("service_url") or proof.get("proof_url") or ""
            proof_username = proof.get("nametag") or proof.get("remote_username") or ""

            if proof_state == 1 and proof_username:  # only verified proofs
                findings.append(Finding(
                    kind="signal", source="keybase_proofs",
                    title="Keybase ✓ " + proof_type + ": " + proof_username,
                    url=proof_id or profile_url,
                    snippet="Cryptographic proof: " + proof_type + " = " + proof_username,
                    evidence="profile_page", tier=1,
                    data={"class": "account", "platform": proof_type,
                          "value": proof_username},
                ))

        # Cryptocurrency addresses (financial identity)
        for coin, addrs in crypto.items():
            if isinstance(addrs, list) and addrs:
                addr = addrs[0].get("address") or ""
                if addr:
                    findings.append(Finding(
                        kind="signal", source="keybase_proofs",
                        title="Keybase " + coin + " address: " + addr[:20] + "...",
                        url="https://keybase.io/" + handle + "#" + coin,
                        snippet="Cryptocurrency: " + coin + " = " + addr,
                        evidence="profile_page", tier=2,
                        data={"class": "metric", "value": coin + ": " + addr,
                              "field": "history"},
                    ))

    except Exception as exc:
        return ModuleResult(error="keybase_proofs: " + describe(exc))

    if not findings:
        return ModuleResult(error="keybase_proofs: no data found for @" + handle)
    return ModuleResult(findings=findings)
