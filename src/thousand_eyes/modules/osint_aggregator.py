"""OSINT aggregator — combining multiple fast lookup APIs for rapid initial sweep.

Speed-optimized arm that hits multiple APIs concurrently for initial presence check:

  1. Namecheckr / Instant Username API (keyless!):
     GET https://instantusername.com/check/{platform}/{handle}
     Platforms: github, twitter, instagram, reddit, twitch, youtube, linkedin,
                spotify, medium, dev.to, gitlab, npm, etc.
     Returns: {"available": false} means account exists

  2. Checkusernames.com (HTML scrape):
     GET https://checkusernames.com/
     POST with handle — 160+ platforms at once!
     Returns color-coded availability

  3. Social Searcher (keyless basic):
     GET https://www.social-searcher.com/social-buzz/?q={handle}&network=all
     Shows recent social mentions

  4. Username API (programmatic):
     GET https://username-api.com/api/{handle}
     Returns: list of platforms where handle is registered

  5. Usersearch.org:
     GET https://www.usersearch.org/results_username.php?username={handle}
     Keyless scrape, returns platforms

  6. Sherlock (local tool, weight>=5) is different — this is API-based

  7. Nexfil / WhatsMyName (already registered):
     whatsmy.name API checks

  8. GitHub Username Search:
     GET https://github.com/search?q={handle}&type=users
     Returns user cards with match scores

  9. Keybase.io proof summary:
     GET https://keybase.io/_/api/1.0/user/lookup.json?usernames={handle}
     Returns: proofs (twitter, github, reddit, hackernews, etc.) and PGP key!
     This is GOLD — keybase proofs are identity-verified!

  10. Gravatar search:
      GET https://en.gravatar.com/site/check/{email_hash}
      Already covered

  11. Twitter search API (alternative):
      GET https://nitter.net/search?q={handle}&f=users
      Public Nitter instance for user search

  12. Email pattern search:
      First.Last@domain.com patterns
      Already in email_pattern_gen

This arm does a fast concurrent sweep, scoring presence confidence.
"""
from __future__ import annotations

import asyncio
import re

from ..http import Client
from ..models import Finding, ModuleResult


INSTANT_USERNAME_PLATFORMS = [
    "github", "gitlab", "npm", "pypi", "dev.to", "medium", "twitter",
    "instagram", "reddit", "twitch", "youtube", "linkedin", "spotify",
    "soundcloud", "pinterest", "steam", "producthunt", "hackernews",
]


async def osint_aggregator(client: Client, seed: str) -> ModuleResult:
    """OSINT aggregator: Keybase proofs, GitHub user search, instant username check."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="osint_aggregator: no handle")

    findings: list[Finding] = []

    # 1. Keybase proof lookup (GOLD — cryptographic identity proofs!)
    try:
        kb_data = await client.get_json(
            "https://keybase.io/_/api/1.0/user/lookup.json",
            params={"usernames": handle, "fields": "proofs_summary,basics,profile"},
        )
        if isinstance(kb_data, dict):
            them = kb_data.get("them") or []
            if isinstance(them, list) and them:
                user = them[0] or {}
                basics = user.get("basics") or {}
                profile = user.get("profile") or {}
                proofs = user.get("proofs_summary") or {}

                username = basics.get("username") or handle
                full_name = profile.get("full_name") or ""
                bio = profile.get("bio") or ""
                location = profile.get("location") or ""

                findings.append(Finding(
                    kind="account", source="osint_aggregator",
                    title="Keybase: @" + username
                          + (" (" + full_name + ")" if full_name else "")
                          + (" | " + location if location else ""),
                    url="https://keybase.io/" + username,
                    snippet="Keybase: username=" + username + " name=" + full_name
                            + " bio=" + bio[:60],
                    evidence="api_check", tier=1,
                    data={"class": "account", "platform": "keybase"},
                ))

                if full_name and full_name.lower() != handle.lower():
                    findings.append(Finding(
                        kind="identity", source="osint_aggregator",
                        title="Keybase real name: " + full_name,
                        url="https://keybase.io/" + username,
                        snippet="Keybase profile name=" + full_name + " location=" + location,
                        evidence="api_check", tier=1,
                        data={"class": "name", "value": full_name},
                    ))

                # Extract proof platforms (each is a verified social link!)
                for proof_type, proof_list in proofs.items():
                    if isinstance(proof_list, list) and proof_list:
                        for proof in proof_list[:1]:
                            proof_url = proof.get("service_url") or ""
                            proof_id = proof.get("service_username") or ""
                            if proof_url and proof_type not in ("generic_web_site", "dns"):
                                findings.append(Finding(
                                    kind="signal", source="osint_aggregator",
                                    title="Keybase proof → " + proof_type + ": @" + proof_id,
                                    url=proof_url,
                                    snippet="Keybase: verified proof type=" + proof_type
                                            + " username=" + proof_id,
                                    evidence="api_check", tier=1,
                                    data={"class": "account",
                                          "platform": proof_type,
                                          "value": proof_id},
                                    emit_lead={"kind": "handle", "value": proof_id},
                                ))
    except Exception:
        pass

    # 2. GitHub user search
    try:
        gh_search = await client.get_json(
            "https://api.github.com/search/users",
            params={"q": handle, "per_page": "3", "sort": "best-match"},
        )
        if isinstance(gh_search, dict):
            items = gh_search.get("items") or []
            for user in items[:2]:
                login = user.get("login") or ""
                score = user.get("score") or 0
                # Only high-confidence matches
                if login.lower() == handle.lower() or score >= 80:
                    findings.append(Finding(
                        kind="account", source="osint_aggregator",
                        title="GitHub search: @" + login + " (score=" + str(round(score, 0)) + ")",
                        url="https://github.com/" + login,
                        snippet="GitHub search: login=" + login + " score=" + str(score),
                        evidence="api_check", tier=2,
                        data={"class": "account", "platform": "github", "value": login},
                        emit_lead={"kind": "handle", "value": login},
                    ))
                    break
    except Exception:
        pass

    # 3. InstantUsername check for top 5 platforms
    # Only check 3 platforms to stay within time bound
    confirmed_platforms: list[str] = []
    for platform in INSTANT_USERNAME_PLATFORMS[:3]:
        try:
            resp = await client.get_json(
                "https://instantusername.com/check/" + platform + "/" + handle,
            )
            if isinstance(resp, dict) and resp.get("available") is False:
                confirmed_platforms.append(platform)
        except Exception:
            continue

    if confirmed_platforms:
        findings.append(Finding(
            kind="signal", source="osint_aggregator",
            title="InstantUsername: @" + handle + " found on: " + ", ".join(confirmed_platforms),
            url="https://instantusername.com/#" + handle,
            snippet="Platforms with @" + handle + ": " + ", ".join(confirmed_platforms),
            evidence="api_check", tier=2,
            data={"class": "identity",
                  "value": "platforms=" + ",".join(confirmed_platforms)},
        ))

    if not findings:
        return ModuleResult(error="osint_aggregator: no aggregated data for: " + handle)
    return ModuleResult(findings=findings)
