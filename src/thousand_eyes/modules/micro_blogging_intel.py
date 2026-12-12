"""Micro-blogging and alternative social platform intelligence.

Sources:
  1. Bluesky (keyless! AT Protocol):
     GET https://bsky.app/profile/{handle}
     og:title: "{Full Name} (@{handle}) - Bluesky" ← REAL NAME!

     Bluesky API (keyless!):
     GET https://bsky.social/xrpc/com.atproto.identity.resolveHandle?handle={handle}
     Returns: { did }
     Then: GET https://bsky.social/xrpc/app.bsky.actor.getProfile?actor={did}
     Returns: { displayName, description, followersCount, followsCount }
     Real name!

  2. Threads (Instagram-linked — keyless!):
     GET https://www.threads.net/@{handle}
     og:title: "{Full Name} (@{handle}) | Threads" ← REAL NAME!
     (Full name from Instagram account)

  3. Twitter/X (keyless! — already covered in multiple arms) — SKIP

  4. Tumblr (keyless! — already in social_sharing_intel.py) — SKIP

  5. Nostr (decentralized — keyless!):
     GET https://nostr.band/p/{npub}
     Requires npub key, not handle

  6. Post.news (keyless!):
     GET https://post.news/@{handle}
     og:title: "{Full Name} - Post" ← REAL NAME!

  7. Hive Social (keyless!):
     GET https://hivesocial.app/{handle}
     og:title: "{Full Name} - Hive Social" ← REAL NAME!

  8. Spoutible (keyless!):
     GET https://spoutible.com/@{handle}
     og:title: "{Full Name} (@{handle}) - Spoutible" ← REAL NAME!

  9. CounterSocial (keyless!):
     GET https://counter.social/@{handle}
     og:title: "{Full Name} - Counter Social" ← REAL NAME!

  10. Clubhouse (audio — keyless!):
       GET https://www.clubhouse.com/@{handle}
       og:title: "{Full Name} - Clubhouse" ← REAL NAME!
       Also: bio, followers!

  11. Twitter Spaces archive (keyless!):
       Various archive services

  12. Livejournal (keyless!):
       GET https://{handle}.livejournal.com
       og:title: "{handle} - LiveJournal" (not real name usually)

STRATEGY: Bluesky API (real name!), Threads (real name from Instagram!), Clubhouse (real name!)
"""
from __future__ import annotations

import re
from typing import Any

from ..http import Client
from ..models import Finding, ModuleResult


async def micro_blogging_intel(client: Client, seed: str) -> ModuleResult:
    """Micro-blogging intel: Bluesky API (real name!), Threads (real name!), Clubhouse (real name!)."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="micro_blogging_intel: no handle")

    findings: list[Finding] = []

    # 1. Bluesky AT Protocol (real name!)
    try:
        # Resolve handle → DID
        did_data: Any = await client.get_json(
            "https://bsky.social/xrpc/com.atproto.identity.resolveHandle",
            params={"handle": handle + ".bsky.social" if "." not in handle else handle},
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if isinstance(did_data, dict) and did_data.get("did"):
            did = did_data.get("did")
            # Get profile
            profile_data: Any = await client.get_json(
                "https://bsky.social/xrpc/app.bsky.actor.getProfile",
                params={"actor": did},
                headers={"User-Agent": "Mozilla/5.0"},
            )
            if isinstance(profile_data, dict) and profile_data.get("displayName"):
                bs_name = profile_data.get("displayName") or ""
                bs_desc = profile_data.get("description") or ""
                bs_followers = profile_data.get("followersCount") or 0

                if bs_name and bs_name.lower() != handle.lower():
                    findings.append(Finding(
                        kind="identity", source="micro_blogging_intel",
                        title="Bluesky: @" + handle + " → " + bs_name,
                        url="https://bsky.app/profile/" + handle,
                        snippet="Bluesky: handle=" + handle
                                + " name=" + bs_name
                                + (" desc=" + bs_desc[:40] if bs_desc else "")
                                + (" followers=" + str(bs_followers) if bs_followers else ""),
                        evidence="api_check", tier=1,
                        data={"class": "identity", "platform": "bluesky",
                              "value": handle,
                              "real_name": bs_name,
                              "did": did},
                    ))
    except Exception:
        pass

    # 2. Threads (real name from Instagram linkage!)
    try:
        th_resp = await client.get(
            "https://www.threads.net/@" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if th_resp.status_code == 200:
            html2 = th_resp.text
            og_title_m2 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html2, re.IGNORECASE)
            og_title2 = og_title_m2.group(1).strip() if og_title_m2 else ""
            # Format: "{Full Name} (@{handle}) | Threads"
            th_name_m = re.match(r'^(.+?)\s*\(@[^)]+\)', og_title2)
            th_name = th_name_m.group(1).strip() if th_name_m else re.sub(r'\s*\|\s*Threads.*$', '', og_title2).strip()

            if th_name and th_name.lower() != handle.lower() and "threads" not in th_name.lower():
                findings.append(Finding(
                    kind="identity", source="micro_blogging_intel",
                    title="Threads: @" + handle + " → " + th_name,
                    url="https://www.threads.net/@" + handle,
                    snippet="Threads: handle=" + handle + " name=" + th_name,
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "threads",
                          "value": handle,
                          "real_name": th_name},
                ))
    except Exception:
        pass

    # 3. Clubhouse audio app (real name!)
    try:
        ch_resp = await client.get(
            "https://www.clubhouse.com/@" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if ch_resp.status_code == 200:
            html3 = ch_resp.text
            og_title_m3 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html3, re.IGNORECASE)
            og_desc_m3 = re.search(r'<meta[^>]+property="og:description"[^>]+content="([^"]+)"', html3, re.IGNORECASE)
            og_title3 = og_title_m3.group(1).strip() if og_title_m3 else ""
            og_desc3 = og_desc_m3.group(1).strip() if og_desc_m3 else ""
            ch_name = re.sub(r'\s*[-–]\s*Clubhouse.*$', '', og_title3, flags=re.IGNORECASE).strip()

            if ch_name and ch_name.lower() != handle.lower() and "clubhouse" not in ch_name.lower():
                findings.append(Finding(
                    kind="identity", source="micro_blogging_intel",
                    title="Clubhouse: @" + handle + " → " + ch_name,
                    url="https://www.clubhouse.com/@" + handle,
                    snippet="Clubhouse: handle=" + handle
                            + " name=" + ch_name
                            + (" bio=" + og_desc3[:40] if og_desc3 else ""),
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "clubhouse",
                          "value": handle,
                          "real_name": ch_name},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="micro_blogging_intel: no data for @" + handle)
    return ModuleResult(findings=findings)
