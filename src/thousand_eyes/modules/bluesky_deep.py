"""Bluesky (ATProto) deep intelligence — public API, posts, linked accounts.

Bluesky uses the AT Protocol (Authenticated Transfer Protocol):
  1. ATP API (completely keyless for public content):
     GET https://bsky.social/xrpc/com.atproto.identity.resolveHandle?handle={handle}.bsky.social
     Returns: DID (Decentralized Identifier)

  2. Bluesky profile resolution:
     GET https://bsky.social/xrpc/app.bsky.actor.getProfile?actor={handle}
     Returns: displayName, description, followersCount, followsCount,
              postsCount, indexedAt (account age!), associated (links)
     No auth needed for public profiles!

  3. DID resolution:
     GET https://plc.directory/{did}
     Returns: also known as (linked handles), services
     - alsoKnownAs array contains ALL their handles across AT Protocol networks!

  4. Post history (public):
     GET https://bsky.social/xrpc/app.bsky.feed.getAuthorFeed?actor={handle}&limit=10
     Returns: posts → extract content, links, mentions
     Email extraction from posts!

  5. Linked accounts via description:
     Many users put "Twitter: @handle" or "GitHub: handle" in bio
     "bsky.social" links appear in Twitter/GitHub profiles

  6. Custom domains as handles:
     If someone uses john.doe.com as their Bluesky handle,
     it proves domain ownership (they put a file on the domain)
     → emit as domain seed!

  7. Labels and moderation lists:
     Labels attached to accounts reveal user behavior/community

  8. starter packs:
     If user is in a starter pack → community affiliation
"""
from __future__ import annotations

import re

from ..http import Client, describe
from ..models import Finding, ModuleResult


async def bluesky_deep(client: Client, seed: str) -> ModuleResult:
    """Bluesky (ATProto) deep profile: display name, bio, DID resolution."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="bluesky_deep: no handle")

    # Normalize: add .bsky.social if no domain
    if "." not in handle:
        full_handle = handle + ".bsky.social"
    else:
        full_handle = handle

    findings: list[Finding] = []

    # 1. Resolve DID
    did = ""
    try:
        did_data = await client.get_json(
            "https://bsky.social/xrpc/com.atproto.identity.resolveHandle",
            params={"handle": full_handle},
            timeout=4.0,
        )
        if isinstance(did_data, dict):
            did = did_data.get("did") or ""
    except Exception:
        pass

    # 2. Get profile (keyless!)
    try:
        profile = await client.get_json(
            "https://bsky.social/xrpc/app.bsky.actor.getProfile",
            params={"actor": full_handle},
            timeout=4.0,
        )
        if isinstance(profile, dict) and profile.get("handle"):
            display_name = profile.get("displayName") or ""
            bio = profile.get("description") or ""
            followers = profile.get("followersCount") or 0
            following = profile.get("followsCount") or 0
            posts = profile.get("postsCount") or 0
            indexed = (profile.get("indexedAt") or "")[:10]
            avatar_url = profile.get("avatar") or ""

            # Did they use a custom domain? If so, that's a domain seed
            is_custom_domain = "." in handle and not handle.endswith(".bsky.social")

            profile_url = "https://bsky.app/profile/" + full_handle

            if display_name or followers:
                findings.append(Finding(
                    kind="account", source="bluesky_deep",
                    title="Bluesky: @" + handle
                          + (" (" + display_name + ")" if display_name else "")
                          + (" | " + str(followers) + " followers" if followers else ""),
                    url=profile_url,
                    snippet="Bluesky: display_name=" + display_name + " followers=" + str(followers)
                            + " posts=" + str(posts) + " indexed=" + indexed,
                    evidence="profile_page", tier=1,
                    data={"class": "account", "platform": "bluesky"},
                ))

            if display_name and display_name.lower() != handle.lower():
                findings.append(Finding(
                    kind="identity", source="bluesky_deep",
                    title="Bluesky display name: " + display_name,
                    url=profile_url,
                    snippet="Bluesky: displayName=" + display_name,
                    evidence="profile_page", tier=1,
                    data={"class": "name", "value": display_name},
                ))

            # Custom domain handle → emit as domain seed
            if is_custom_domain:
                findings.append(Finding(
                    kind="identity", source="bluesky_deep",
                    title="Custom domain Bluesky handle: " + handle + " → domain verified",
                    url="https://" + handle + "/.well-known/atproto-did",
                    snippet="Bluesky custom handle proves domain ownership: " + handle,
                    evidence="profile_page", tier=1,
                    data={"class": "domain", "value": handle},
                    emit_lead={"kind": "domain", "value": handle},
                ))

            # Email extraction from bio
            if bio:
                emails = re.findall(r'[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z]{2,}', bio)
                for em in emails[:1]:
                    em_lower = em.lower()
                    if not em_lower.endswith(("@bsky.social", "@example.com")):
                        findings.append(Finding(
                            kind="identity", source="bluesky_deep",
                            title="Email in Bluesky bio: " + em_lower,
                            url=profile_url,
                            snippet="Email from Bluesky bio: " + em_lower,
                            evidence="profile_page", tier=1,
                            data={"class": "email", "value": em_lower},
                            emit_lead={"kind": "email", "value": em_lower},
                        ))

                # URLs in bio
                bio_urls = re.findall(r'https?://[^\s]{5,100}', bio)
                for url in bio_urls[:1]:
                    if "bsky.app" not in url and "bsky.social" not in url:
                        findings.append(Finding(
                            kind="signal", source="bluesky_deep",
                            title="Bluesky bio link: " + url[:60],
                            url=url,
                            snippet="URL in Bluesky bio: " + url,
                            evidence="profile_page", tier=2,
                            data={"class": "webmention", "value": url},
                        ))
    except Exception:
        pass

    # 3. DID document via PLC directory (all linked handles)
    if did:
        try:
            did_doc = await client.get_json(
                "https://plc.directory/" + did,
                timeout=3.0,
            )
            if isinstance(did_doc, dict):
                also_known_as = did_doc.get("alsoKnownAs") or []
                for aka in also_known_as[:3]:
                    if "at://" in aka:
                        aka_handle = aka.replace("at://", "")
                        if aka_handle != full_handle:
                            findings.append(Finding(
                                kind="signal", source="bluesky_deep",
                                title="Bluesky DID also-known-as: @" + aka_handle,
                                url="https://bsky.app/profile/" + aka_handle,
                                snippet="DID alsoKnownAs=" + aka_handle + " (previous handle)",
                                evidence="profile_page", tier=1,
                                data={"class": "account", "platform": "bluesky"},
                            ))
        except Exception:
            pass

    if not findings:
        return ModuleResult(error="bluesky_deep: no Bluesky data for: " + handle)
    return ModuleResult(findings=findings)
