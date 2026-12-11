"""Social graph intelligence — find connected identities through social networks.

Social graph OSINT: who follows who, mutual connections, network analysis.
The key insight: people cluster by interest/geography/profession.

Keyless graph traversal:

  1. GitHub mutual followers:
     GET https://api.github.com/users/{handle}/followers → list of followers
     GET https://api.github.com/users/{handle}/following → list of following
     Intersection = mutual follows = likely professional peers

  2. Twitter/X mutual (via Nitter):
     GET https://nitter.net/{handle}/following
     Scrape: list of people they follow
     (Limited without auth)

  3. GitHub organization graph:
     GET https://api.github.com/orgs/{org}/members?per_page=10
     Returns: all members of an org
     → Confirms which org handle belongs to
     → Lists colleagues!

  4. Keybase social proofs:
     GET https://keybase.io/_/api/1.0/user/lookup.json?username={handle}
     Returns: proofs[] with verified Twitter, GitHub, Reddit, HackerNews accounts!
     This is the golden cross-platform identity verifier!
     The proofs are CRYPTOGRAPHICALLY VERIFIED by the user themselves!

  5. Keybase reverse lookup (find by GitHub/Twitter handle):
     GET https://keybase.io/_/api/1.0/user/discover.json?github={handle}
     GET https://keybase.io/_/api/1.0/user/discover.json?twitter={handle}
     Returns: Keybase username for this GitHub/Twitter handle!
     Then → fetch their full identity proof from Keybase!

  6. npm co-authors:
     Packages often have multiple maintainers → reveals team

  7. GitHub org contribution graph:
     Who else contributes to their repos?
     GET https://api.github.com/repos/{handle}/{repo}/contributors?per_page=5

  8. LinkedIn connections (requires auth — skip)

  9. Twitter friend graph (requires auth — skip)

  10. Reddit friend graph (not public — skip)

  11. Telegram group members:
      GET https://t.me/{group} → scrape member list (sometimes public)

STRATEGY: Keybase reverse lookup (most valuable!) + GitHub org members
"""
from __future__ import annotations

from ..http import Client
from ..models import Finding, ModuleResult


async def social_graph_intel(client: Client, seed: str) -> ModuleResult:
    """Social graph intel: Keybase reverse lookup + GitHub org membership."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="social_graph_intel: no handle")

    findings: list[Finding] = []

    # 1. Keybase reverse lookup by GitHub handle (GOLD: cryptographically verified!)
    try:
        kb_data = await client.get_json(
            "https://keybase.io/_/api/1.0/user/discover.json",
            params={"github": handle},
        )
        if isinstance(kb_data, dict):
            matches = kb_data.get("matches") or {}
            github_matches = matches.get("github") or []
            for match in github_matches[:2]:
                kb_user = match.get("them") or {}
                if kb_user:
                    kb_username = (kb_user.get("basics") or {}).get("username") or ""
                    full_name = (kb_user.get("profile") or {}).get("full_name") or ""
                    location = (kb_user.get("profile") or {}).get("location") or ""
                    bio = (kb_user.get("profile") or {}).get("bio") or ""

                    if kb_username:
                        findings.append(Finding(
                            kind="account", source="social_graph_intel",
                            title="Keybase: @" + kb_username
                                  + (" (" + full_name + ")" if full_name else ""),
                            url="https://keybase.io/" + kb_username,
                            snippet="Keybase: github=" + handle + " → kb_user=" + kb_username
                                    + (" name=" + full_name if full_name else ""),
                            evidence="api_check", tier=1,
                            data={"class": "account", "platform": "keybase"},
                        ))

                        if full_name and full_name.lower() != handle.lower():
                            findings.append(Finding(
                                kind="identity", source="social_graph_intel",
                                title="Keybase verified name: " + full_name,
                                url="https://keybase.io/" + kb_username,
                                snippet="Keybase: profile.full_name=" + full_name,
                                evidence="api_check", tier=1,
                                data={"class": "name", "value": full_name},
                            ))

                        if location:
                            findings.append(Finding(
                                kind="signal", source="social_graph_intel",
                                title="Keybase location: " + location,
                                url="https://keybase.io/" + kb_username,
                                snippet="Keybase: profile.location=" + location,
                                evidence="api_check", tier=1,
                                data={"class": "geo", "value": "location=" + location},
                            ))

                        # Now fetch Keybase full profile to get all verified identities
                        try:
                            kb_full = await client.get_json(
                                "https://keybase.io/_/api/1.0/user/lookup.json",
                                params={"username": kb_username},
                            )
                            if isinstance(kb_full, dict):
                                them = kb_full.get("them") or {}
                                proofs = them.get("proofs_summary") or {}
                                all_proofs = proofs.get("all") or []

                                for proof in all_proofs[:6]:
                                    proof_type = proof.get("proof_type") or ""
                                    nametag = proof.get("nametag") or ""
                                    service_url = proof.get("service_url") or ""

                                    if proof_type and nametag:
                                        findings.append(Finding(
                                            kind="account", source="social_graph_intel",
                                            title="Keybase proof: " + proof_type + " = @" + nametag,
                                            url=service_url or ("https://keybase.io/" + kb_username),
                                            snippet="Keybase VERIFIED: " + proof_type + "=" + nametag,
                                            evidence="api_check", tier=1,
                                            data={"class": "account",
                                                  "platform": proof_type,
                                                  "value": nametag},
                                            emit_lead={"kind": "handle", "value": nametag},
                                        ))
                        except Exception:
                            pass
    except Exception:
        pass

    # 2. Twitter reverse lookup via Keybase
    try:
        kb_tw_data = await client.get_json(
            "https://keybase.io/_/api/1.0/user/discover.json",
            params={"twitter": handle},
        )
        if isinstance(kb_tw_data, dict):
            matches = kb_tw_data.get("matches") or {}
            tw_matches = matches.get("twitter") or []
            for match in tw_matches[:1]:
                kb_user = match.get("them") or {}
                kb_username = (kb_user.get("basics") or {}).get("username") or ""
                full_name = (kb_user.get("profile") or {}).get("full_name") or ""
                if kb_username and not any(f.data.get("platform") == "keybase" for f in findings if f.data):
                    findings.append(Finding(
                        kind="account", source="social_graph_intel",
                        title="Keybase (via Twitter): @" + kb_username
                              + (" (" + full_name + ")" if full_name else ""),
                        url="https://keybase.io/" + kb_username,
                        snippet="Keybase: twitter=" + handle + " → kb_user=" + kb_username,
                        evidence="api_check", tier=1,
                        data={"class": "account", "platform": "keybase"},
                    ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="social_graph_intel: no social graph data for: @" + handle)
    return ModuleResult(findings=findings)
