"""Federated and decentralized social platform intelligence.

The Fediverse (Mastodon, Lemmy, PeerTube, etc.) is growing.
These platforms expose rich public APIs — no auth needed.

Sources:
  1. Mastodon (keyless! — ActivityPub):
     Multiple instances: mastodon.social, fosstodon.org, infosec.exchange, etc.

     Mastodon API (keyless!):
     GET https://{instance}/api/v1/accounts/lookup?acct={handle}
     Returns: { id, username, display_name, note, url, followers_count, following_count, fields }
     display_name = real name!
     fields = custom profile fields (sometimes website, employer, etc.)!

     Popular instances to try:
     - mastodon.social (biggest)
     - fosstodon.org (FOSS community)
     - infosec.exchange (security community)
     - hachyderm.io (tech community)

  2. Lemmy (Reddit alternative — keyless!):
     GET https://lemmy.world/api/v3/user?username={handle}
     Returns: { person_view: { person: { name, display_name, bio, matrix_user_id, website } } }
     Real name + website + Matrix ID!

  3. PeerTube (YouTube alternative — keyless!):
     GET https://peertube.tv/api/v1/accounts/{handle}
     Returns: { displayName, description, url, followersCount }
     Real name!

  4. Pixelfed (already in photo_meta_intel.py) — SKIP

  5. Pleroma/Akkoma/Misskey:
     Various instances, same ActivityPub protocol

  6. WriteFreely/Write.as (keyless!):
     GET https://write.as/{handle}
     og:title: "{Full Name} - Write.as" ← REAL NAME!
     Federated blogging

  7. Diaspora (keyless!):
     Federated social, some instances

  8. GNU Social:
     Old generation fediverse

STRATEGY: Mastodon lookup API (real name + profile fields! — try 2 instances),
          Lemmy API (real name + website + Matrix ID!), Write.as (real name!)
"""
from __future__ import annotations

import re
from typing import Any

from ..http import Client
from ..models import Finding, ModuleResult

MASTODON_INSTANCES = [
    "mastodon.social",
    "fosstodon.org",
    "infosec.exchange",
    "hachyderm.io",
]


async def federated_intel(client: Client, seed: str) -> ModuleResult:
    """Federated intel: Mastodon lookup API (real name + profile fields!), Lemmy API, Write.as."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="federated_intel: no handle")

    findings: list[Finding] = []

    # 1. Mastodon lookup API — try 2 popular instances
    for instance in MASTODON_INSTANCES[:2]:
        try:
            md_data: Any = await client.get_json(
                "https://" + instance + "/api/v1/accounts/lookup",
                params={"acct": handle},
                headers={"User-Agent": "Mozilla/5.0"},
            )
            if isinstance(md_data, dict) and md_data.get("username"):
                md_display = md_data.get("display_name") or ""
                md_note = md_data.get("note") or ""
                md_followers = md_data.get("followers_count") or 0
                md_fields = md_data.get("fields") or []
                md_url = md_data.get("url") or ("https://" + instance + "/@" + handle)

                # Strip HTML from note
                md_note_clean = re.sub(r'<[^>]+>', ' ', md_note).strip()

                # Extract links from fields
                field_links = []
                for field in md_fields[:5]:
                    val = field.get("value") or ""
                    link_m = re.search(r'href="([^"]+)"', val)
                    if link_m:
                        field_links.append(link_m.group(1))

                emit = None
                if field_links:
                    domain_m = re.search(r'https?://([^/?#]+)', field_links[0])
                    if domain_m:
                        emit = {"kind": "domain", "value": domain_m.group(1)}

                name_to_show = md_display if md_display else handle

                findings.append(Finding(
                    kind="identity" if md_display else "signal",
                    source="federated_intel",
                    title="Mastodon (@" + instance + "): @" + handle
                          + (" → " + md_display if md_display else "")
                          + (" (" + str(md_followers) + " followers)" if md_followers else ""),
                    url=md_url,
                    snippet="Mastodon: instance=" + instance
                            + " handle=" + handle
                            + (" display=" + md_display if md_display else "")
                            + (" note=" + md_note_clean[:30] if md_note_clean else "")
                            + (" links=" + "; ".join(field_links[:2])[:40] if field_links else ""),
                    evidence="api_check", tier=1 if md_display else 2,
                    data={"class": "identity", "platform": "mastodon",
                          "instance": instance,
                          "value": handle,
                          "real_name": md_display,
                          "field_links": field_links[:5]},
                    emit_lead=emit,
                ))
                break  # Found on first instance that works
        except Exception:
            continue

    # 2. Lemmy (Reddit alternative — real name + website + Matrix ID!)
    try:
        lm_data: Any = await client.get_json(
            "https://lemmy.world/api/v3/user",
            params={"username": handle},
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if isinstance(lm_data, dict) and lm_data.get("person_view"):
            pv = lm_data.get("person_view") or {}
            person = pv.get("person") or {}
            lm_name = person.get("display_name") or person.get("name") or ""
            lm_bio = person.get("bio") or ""
            lm_website = person.get("website") or ""
            lm_matrix = person.get("matrix_user_id") or ""

            if lm_name and lm_name.lower() != handle.lower():
                emit = None
                if lm_website:
                    domain_m = re.search(r'https?://([^/?#]+)', lm_website)
                    if domain_m:
                        emit = {"kind": "domain", "value": domain_m.group(1)}

                findings.append(Finding(
                    kind="identity", source="federated_intel",
                    title="Lemmy: @" + handle + " → " + lm_name,
                    url="https://lemmy.world/u/" + handle,
                    snippet="Lemmy: handle=" + handle
                            + " name=" + lm_name
                            + (" website=" + lm_website[:30] if lm_website else "")
                            + (" matrix=" + lm_matrix if lm_matrix else ""),
                    evidence="api_check", tier=1,
                    data={"class": "identity", "platform": "lemmy",
                          "value": handle,
                          "real_name": lm_name,
                          "matrix": lm_matrix,
                          "website": lm_website},
                    emit_lead=emit,
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="federated_intel: no data for @" + handle)
    return ModuleResult(findings=findings)
