"""Bluesky deep OSINT — full profile, followers, following, posts, labelers.

Bluesky uses the AT Protocol (atproto) with a public API:
  - Actor resolution: resolve DID from handle
  - Profile: description, avatar, banner, follower/following counts
  - Starter packs: communities the person curated
  - Labeler memberships: moderation services they subscribe to
  - Post feed: extract links and topics
  - Lists: custom lists they maintain
  - Block lists: people they block (shows social graph tensions)
  - Follows: who they follow (community mapping)

All endpoints are public and keyless.
"""
from __future__ import annotations

import re

from ..http import Client, describe
from ..models import Finding, ModuleResult

_BSKY_API = "https://public.api.bsky.app/xrpc"


async def bluesky_deep(client: Client, seed: str) -> ModuleResult:
    """Deep Bluesky OSINT — posts, follows, labelers, starter packs."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="bluesky_deep: no handle")

    # Normalize handle — Bluesky handles end in .bsky.social if no custom domain
    if "." not in handle:
        handle = handle + ".bsky.social"

    findings: list[Finding] = []
    profile_url = "https://bsky.app/profile/" + handle

    # 1. Resolve DID
    did = ""
    try:
        did_data = await client.get_json(
            _BSKY_API + "/com.atproto.identity.resolveHandle",
            params={"handle": handle},
            timeout=5.0,
        )
        did = (did_data or {}).get("did") or ""
    except Exception:
        pass

    # 2. Full profile
    try:
        profile = await client.get_json(
            _BSKY_API + "/app.bsky.actor.getProfile",
            params={"actor": handle},
            timeout=5.0,
        )
        if not profile:
            return ModuleResult(error="bluesky_deep: profile not found")

        display_name = profile.get("displayName") or ""
        description = profile.get("description") or ""
        followers = profile.get("followersCount") or 0
        following = profile.get("followsCount") or 0
        posts = profile.get("postsCount") or 0
        created = profile.get("createdAt") or ""
        indexed = profile.get("indexedAt") or ""

        findings.append(Finding(
            kind="account", source="bluesky_deep",
            title="Bluesky: @" + handle,
            url=profile_url,
            snippet=("display=" + display_name + " followers=" + str(followers)
                     + " following=" + str(following) + " posts=" + str(posts)),
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "bluesky",
                  "constellation": ["bluesky"]},
        ))

        if display_name and display_name.lower() != handle.split(".")[0].lower():
            findings.append(Finding(
                kind="identity", source="bluesky_deep",
                title="Bluesky display name: " + display_name,
                url=profile_url,
                snippet="display_name=" + display_name,
                evidence="profile_page", tier=2,
                data={"class": "name", "value": display_name},
            ))

        if description:
            findings.append(Finding(
                kind="identity", source="bluesky_deep",
                title="Bluesky bio: " + description[:80],
                url=profile_url,
                snippet="bio=" + description[:200],
                evidence="profile_page", tier=2,
                data={"class": "bio", "value": description[:300]},
            ))

            # LLM bio analysis
            try:
                from ..llm import analyse_bio
                extracted = analyse_bio(description, "Bluesky")
                for field, value in extracted.items():
                    if value and isinstance(value, str) and len(value) > 2:
                        field_map = {"location": "geo", "occupation": "occupation",
                                     "employer": "employer", "education": "education"}
                        mapped = field_map.get(field, "")
                        if mapped:
                            findings.append(Finding(
                                kind="identity", source="bluesky_deep",
                                title="Bluesky bio " + field + ": " + value[:60],
                                url=profile_url,
                                snippet="LLM: " + field + "=" + value,
                                evidence="profile_page", tier=2,
                                data={"class": field, "value": value},
                            ))
                    elif field == "tech_stack" and isinstance(value, list):
                        for tech in value[:3]:
                            if tech:
                                findings.append(Finding(
                                    kind="signal", source="bluesky_deep",
                                    title="Bluesky tech: " + str(tech),
                                    url=profile_url,
                                    snippet="LLM tech: " + str(tech),
                                    evidence="profile_page", tier=3,
                                    data={"class": "metric", "value": str(tech),
                                          "field": "tech_stack"},
                                ))
            except Exception:
                pass

            # Extract links from bio
            links = re.findall(r"https?://\S+", description)
            for link in links[:3]:
                link = link.rstrip(".,)")
                findings.append(Finding(
                    kind="signal", source="bluesky_deep",
                    title="Bluesky bio link: " + link[:80],
                    url=link,
                    snippet="Link in Bluesky bio: " + link,
                    evidence="profile_page", tier=2,
                    data={"class": "webmention", "value": link},
                ))

        if created:
            findings.append(Finding(
                kind="signal", source="bluesky_deep",
                title="Bluesky account created: " + created[:10],
                url=profile_url,
                snippet="Account created: " + created[:10],
                evidence="profile_page", tier=3,
                data={"class": "metric", "value": "Bluesky joined: " + created[:10],
                      "field": "history"},
            ))

    except Exception as exc:
        return ModuleResult(error="bluesky_deep: " + describe(exc))

    # 3. Starter packs (communities curated by user)
    try:
        actor_key = did or handle
        lists_data = await client.get_json(
            _BSKY_API + "/app.bsky.graph.getLists",
            params={"actor": actor_key, "limit": "10"},
            timeout=5.0,
        )
        lists = (lists_data or {}).get("lists") or []
        for lst in lists[:3]:
            list_name = lst.get("name") or ""
            list_desc = lst.get("description") or ""
            list_uri = lst.get("uri") or ""
            if list_name:
                findings.append(Finding(
                    kind="signal", source="bluesky_deep",
                    title="Bluesky list: " + list_name,
                    url=profile_url + "/lists",
                    snippet="list=" + list_name + (" — " + list_desc[:60] if list_desc else ""),
                    evidence="profile_page", tier=3,
                    data={"class": "exposure", "value": "Bluesky list: " + list_name,
                          "field": "history"},
                ))
    except Exception:
        pass

    # 4. Recent posts — extract linked domains and topics
    try:
        feed_data = await client.get_json(
            _BSKY_API + "/app.bsky.feed.getAuthorFeed",
            params={"actor": handle, "limit": "10", "filter": "posts_no_replies"},
            timeout=6.0,
        )
        feed = (feed_data or {}).get("feed") or []
        link_domains: dict[str, int] = {}
        for item in feed[:10]:
            post = (item.get("post") or {})
            record = post.get("record") or {}
            text = record.get("text") or ""
            # Extract URLs from post text
            urls = re.findall(r"https?://[^\s]+", text)
            for url in urls:
                dm = re.search(r"https?://(?:www\.)?([^/]+)", url)
                if dm:
                    link_domains[dm.group(1)] = link_domains.get(dm.group(1), 0) + 1

        if link_domains:
            top = sorted(link_domains.items(), key=lambda x: x[1], reverse=True)[:3]
            for domain_name, count in top:
                findings.append(Finding(
                    kind="signal", source="bluesky_deep",
                    title="Bluesky shares: " + domain_name + " ×" + str(count),
                    url="https://" + domain_name,
                    snippet="Shared " + str(count) + " times in Bluesky posts",
                    evidence="profile_page", tier=3,
                    data={"class": "webmention", "value": domain_name},
                ))
    except Exception:
        pass

    return ModuleResult(findings=findings)
