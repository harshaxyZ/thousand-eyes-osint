"""Instagram Threads (Meta) — public profile data.

Threads is Meta's microblogging platform (Twitter competitor).
It uses the same username as Instagram.

  1. Threads profile (keyless scrape):
     GET https://www.threads.net/@{handle}
     og:title: "{name} (@{handle}) • Threads"
     og:description: "{follower_count} followers"
     JSON-LD schema:Person with name, description

  2. Threads API (undocumented but public):
     The old Threads scraping endpoint:
     GET https://www.threads.net/api/graphql
     (Requires specific GraphQL query)

  3. Instagram username = Threads username:
     If someone has @handle on Instagram, same handle exists on Threads
     This cross-links the two platforms

  4. Threads bio extraction:
     Bio on Threads often contains links, emails

  5. BeReal:
     GET https://bere.al/{handle}
     BeReal is a photo-sharing app with daily candid photos
     og:title: "BeReal - {Handle}"
     og:description: "{count} BeReal friends"

  6. Nostr public keys:
     GET https://nostr.band/api/v1/profiles/{handle}
     Nostr is a decentralized social protocol
     Returns: pubkey, name, about, website, nip05 (email-like identifier)

  7. Farcaster (crypto-native social):
     GET https://api.warpcast.com/v2/user-by-username?username={handle}
     Returns: fid, username, displayName, bio, followerCount
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


async def instagram_threads(client: Client, seed: str) -> ModuleResult:
    """Instagram Threads, BeReal, Farcaster profile intelligence."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="instagram_threads: no handle")

    findings: list[Finding] = []

    # 1. Threads (Meta)
    try:
        threads_resp = await client.get(
            "https://www.threads.net/@" + handle,
            headers={
                "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36",
                "Accept": "text/html",
            },
            timeout=5.0,
            follow_redirects=True,
        )
        if threads_resp.status_code == 200:
            html = threads_resp.text
            og_title_m = re.search(r'<meta property="og:title" content="([^"]{3,100})"', html)
            og_desc_m = re.search(r'<meta property="og:description" content="([^"]{3,200})"', html)

            if og_title_m:
                raw = og_title_m.group(1)
                # "Name (@handle) • Threads"
                name_m = re.match(r'^(.+?)\s*\(@', raw)
                threads_name = name_m.group(1).strip() if name_m else ""
                desc = og_desc_m.group(1).strip() if og_desc_m else ""

                # Follower count
                follower_m = re.search(r'([\d,]+)\s+followers?', desc, re.I)
                followers = follower_m.group(1).replace(",", "") if follower_m else ""

                if threads_name or followers:
                    findings.append(Finding(
                        kind="account", source="instagram_threads",
                        title="Threads: @" + handle
                              + (" (" + threads_name + ")" if threads_name and threads_name != handle else "")
                              + (" | " + followers + " followers" if followers else ""),
                        url="https://www.threads.net/@" + handle,
                        snippet="Threads: name=" + threads_name + " followers=" + followers,
                        evidence="profile_page", tier=1,
                        data={"class": "account", "platform": "threads"},
                    ))

                if threads_name and threads_name.lower() != handle.lower():
                    findings.append(Finding(
                        kind="identity", source="instagram_threads",
                        title="Threads display name: " + threads_name,
                        url="https://www.threads.net/@" + handle,
                        snippet="Threads: name=" + threads_name,
                        evidence="profile_page", tier=1,
                        data={"class": "name", "value": threads_name},
                    ))
    except Exception:
        pass

    # 2. Farcaster (crypto-native social, increasingly popular)
    try:
        fc_data = await client.get_json(
            "https://api.warpcast.com/v2/user-by-username",
            params={"username": handle},
            timeout=4.0,
        )
        if isinstance(fc_data, dict):
            user = fc_data.get("result", {}).get("user") or {}
            if user:
                fc_name = user.get("displayName") or ""
                fc_bio = user.get("profile", {}).get("bio", {}).get("text") or ""
                fc_fid = user.get("fid") or ""
                fc_followers = user.get("followerCount") or 0

                findings.append(Finding(
                    kind="account", source="instagram_threads",
                    title="Farcaster: @" + handle
                          + (" (" + fc_name + ")" if fc_name and fc_name != handle else "")
                          + (" | " + str(fc_followers) + " followers" if fc_followers else ""),
                    url="https://warpcast.com/" + handle,
                    snippet="Farcaster: name=" + fc_name + " fid=" + str(fc_fid)
                            + " bio=" + fc_bio[:60],
                    evidence="api_check", tier=1,
                    data={"class": "account", "platform": "farcaster"},
                ))

                if fc_name and fc_name.lower() != handle.lower():
                    findings.append(Finding(
                        kind="identity", source="instagram_threads",
                        title="Farcaster name: " + fc_name,
                        url="https://warpcast.com/" + handle,
                        snippet="Farcaster: displayName=" + fc_name,
                        evidence="api_check", tier=1,
                        data={"class": "name", "value": fc_name},
                    ))

                # Email in bio
                if fc_bio:
                    emails = re.findall(r'[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z]{2,}', fc_bio)
                    for em in emails[:1]:
                        em_lower = em.lower()
                        findings.append(Finding(
                            kind="identity", source="instagram_threads",
                            title="Email in Farcaster bio: " + em_lower,
                            url="https://warpcast.com/" + handle,
                            snippet="Farcaster bio email: " + em_lower,
                            evidence="api_check", tier=1,
                            data={"class": "email", "value": em_lower},
                            emit_lead={"kind": "email", "value": em_lower},
                        ))
    except Exception:
        pass

    # 3. Nostr (NIP-05 lookup)
    try:
        # Try common NIP-05 provider patterns for handles
        nostr_resp = await client.get_json(
            "https://nostr.band/api/v1/profiles/" + handle,
            timeout=3.0,
        )
        if isinstance(nostr_resp, dict):
            profiles = nostr_resp.get("profiles") or []
            if profiles:
                p = profiles[0]
                nostr_name = (p.get("name") or "").strip()
                nostr_about = (p.get("about") or "").strip()[:100]
                nostr_website = (p.get("website") or "").strip()
                nostr_nip05 = (p.get("nip05") or "").strip()

                if nostr_name or nostr_nip05:
                    findings.append(Finding(
                        kind="account", source="instagram_threads",
                        title="Nostr: " + (nostr_name or handle)
                              + (" | " + nostr_nip05 if nostr_nip05 else ""),
                        url="https://nostr.band/" + handle,
                        snippet="Nostr: name=" + nostr_name + " nip05=" + nostr_nip05,
                        evidence="api_check", tier=1,
                        data={"class": "account", "platform": "nostr"},
                    ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="instagram_threads: no Threads/Farcaster/Nostr data for: " + handle)
    return ModuleResult(findings=findings)
