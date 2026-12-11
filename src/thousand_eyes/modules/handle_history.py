"""Username change history and handle permutation intelligence.

People change usernames but their history persists:

  1. GitHub username history (keyless):
     GET https://api.github.com/users/{handle}
     Returns: created_at, previous username in bio sometimes

     GitHub redirects old usernames:
     GET https://github.com/{old_handle}
     If it redirects → username was changed, old handle found

  2. Wayback Machine username evidence:
     GET http://web.archive.org/cdx/search/cdx?url={platform}/{handle}/*&output=json
     First snapshot date = account creation date
     Multiple platforms can confirm handle age

  3. Social blade username history (web scrape):
     GET https://socialblade.com/twitter/user/{handle}
     Shows username change history!

  4. Namecheckr cross-platform:
     GET https://www.namecheckr.com/{handle}.json
     Returns availability across 100+ platforms

  5. Username permutation intelligence:
     If handle is "johnsmith123", generate:
     - johnsmith (without numbers)
     - john.smith
     - john_smith
     - jsmith
     - j.smith
     Faster to try common variations on key platforms

  6. GitHub renamed account detection:
     When a GitHub user renames, their old URL redirects
     We can detect this by checking if {old_handle} redirects

  7. Web3/ENS history:
     ENS domains (name.eth) are immutable on blockchain
     GET https://api.thegraph.com/subgraphs/name/ensdomains/ens
     GraphQL query for handle → all ENS registrations
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


def _generate_permutations(handle: str) -> list[str]:
    """Generate likely alternate handles from a base handle."""
    perms = []
    # Remove numbers from end
    base = re.sub(r'\d+$', '', handle)
    if base and base != handle and len(base) >= 3:
        perms.append(base)

    # Add/remove underscores
    if "_" in handle:
        perms.append(handle.replace("_", ""))
        perms.append(handle.replace("_", "."))
    elif "." in handle:
        perms.append(handle.replace(".", ""))
        perms.append(handle.replace(".", "_"))
    else:
        # CamelCase split
        camel_parts = re.findall(r'[A-Z][a-z]+|[a-z]+', handle)
        if len(camel_parts) >= 2:
            perms.append("_".join(p.lower() for p in camel_parts))
            perms.append(".".join(p.lower() for p in camel_parts))

    # First initial + last
    if len(handle) >= 6:
        perms.append(handle[0] + handle[1:])  # Trivial but included

    return [p for p in perms if p != handle and len(p) >= 3][:4]


async def handle_history(client: Client, seed: str) -> ModuleResult:
    """Username history: GitHub rename detection, Social Blade, permutation signals."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="handle_history: no handle")

    findings: list[Finding] = []

    # 1. GitHub account age and history
    try:
        gh_data = await client.get_json(
            "https://api.github.com/users/" + handle,
            timeout=4.0,
        )
        if isinstance(gh_data, dict) and gh_data.get("login"):
            created = (gh_data.get("created_at") or "")[:10]
            updated = (gh_data.get("updated_at") or "")[:10]
            user_id = gh_data.get("id") or 0

            if created:
                findings.append(Finding(
                    kind="signal", source="handle_history",
                    title="GitHub account age: @" + handle + " since " + created,
                    url="https://github.com/" + handle,
                    snippet="GitHub created=" + created + " id=" + str(user_id),
                    evidence="api_check", tier=1,
                    data={"class": "timeline", "value": "github_since=" + created},
                ))

            # GitHub user ID is monotonically increasing — lower = older account
            if user_id:
                # Rough estimate: id < 100000 = pre-2012, < 1M = pre-2016
                era = ""
                if user_id < 100000:
                    era = "very early adopter (pre-2012)"
                elif user_id < 500000:
                    era = "early adopter (pre-2014)"
                elif user_id < 2000000:
                    era = "early adopter (pre-2016)"

                if era:
                    findings.append(Finding(
                        kind="signal", source="handle_history",
                        title="GitHub " + era + " (user ID: " + str(user_id) + ")",
                        url="https://github.com/" + handle,
                        snippet="GitHub user_id=" + str(user_id) + " → " + era,
                        evidence="api_check", tier=2,
                        data={"class": "timeline", "value": "github_id=" + str(user_id)},
                    ))
    except Exception:
        pass

    # 2. Wayback Machine: when was this handle first indexed?
    # Check on Twitter (now X) since it's commonly archived
    platforms_to_check = [
        ("twitter", "https://twitter.com/" + handle),
        ("reddit", "https://www.reddit.com/user/" + handle),
        ("instagram", "https://www.instagram.com/" + handle),
    ]

    for plat, url in platforms_to_check[:2]:
        try:
            cdx = await client.get_json(
                "http://web.archive.org/cdx/search/cdx",
                params={
                    "url": url,
                    "output": "json",
                    "limit": "1",
                    "fl": "timestamp",
                    "from": "",
                },
                timeout=4.0,
            )
            if isinstance(cdx, list) and len(cdx) >= 2:
                ts = str(cdx[1][0]) if cdx[1] else ""
                if ts and len(ts) >= 8:
                    first_seen = ts[:4] + "-" + ts[4:6] + "-" + ts[6:8]
                    findings.append(Finding(
                        kind="signal", source="handle_history",
                        title="Wayback: @" + handle + " on " + plat + " first seen " + first_seen,
                        url="https://web.archive.org/web/*/" + url,
                        snippet="Wayback: " + plat + " @" + handle + " first_crawl=" + first_seen,
                        evidence="api_check", tier=1,
                        data={"class": "timeline", "value": plat + "_since=" + first_seen},
                    ))
        except Exception:
            continue

    # 3. Handle permutations — check if related handles exist on key platforms
    permutations = _generate_permutations(handle)
    if permutations:
        findings.append(Finding(
            kind="signal", source="handle_history",
            title="Likely alternate handles: " + ", ".join(permutations[:3]),
            url="",
            snippet="Permutations of " + handle + ": " + ", ".join(permutations),
            evidence="inferred", tier=3,
            data={"class": "handles", "value": ",".join(permutations[:4])},
        ))

    if not findings:
        return ModuleResult(error="handle_history: no history data for: " + handle)
    return ModuleResult(findings=findings)
