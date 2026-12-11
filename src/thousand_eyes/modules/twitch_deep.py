"""Twitch deep OSINT — streamer profile, social links, schedule, bans.

Twitch is a major identity platform for gamers and content creators.
Public API endpoints (all keyless with client-id fallback):
  - api.twitch.tv/helix/users?login={handle} → requires client-id header
  - Fallback: direct HTML scrape of twitch.tv/{handle}
  - twitch.tv/api/users/{handle}/stream — legacy endpoint (sometimes works)

Profile data:
  - Display name (may differ from handle case)
  - Bio / about text
  - Profile image
  - Account creation date
  - Broadcaster type (affiliate/partner/regular)
  - Total views
  - Social links (from About tab: Twitter, YouTube, Instagram, etc.)
  - Panels (HTML blocks below stream — often contain links and contact info)
"""
from __future__ import annotations

import re

from ..http import Client, describe
from ..models import Finding, ModuleResult

# Twitch public client ID (generic, used by web)
_TWITCH_CLIENT_ID = "kimne78kx3ncx6brgo4mv6wki5h1ko"


async def twitch_deep(client: Client, seed: str) -> ModuleResult:
    """Deep Twitch profile OSINT."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="twitch_deep: no handle")

    findings: list[Finding] = []
    profile_url = "https://www.twitch.tv/" + handle

    # 1. Twitch GQL API (keyless with public client ID)
    try:
        gql_query = """
        query UserInfo($login: String!) {
            user(login: $login) {
                id login displayName description createdAt
                broadcastSettings { title }
                profileViewCount
                roles { isAffiliate isPartner }
                channel {
                    socialMedias { name url }
                    panels { kind type content { description imageURL linkURL title } }
                }
                stream { type viewersCount }
            }
        }
        """
        gql_resp = await client.post_json(
            "https://gql.twitch.tv/gql",
            json=[{"operationName": "UserInfo",
                   "variables": {"login": handle},
                   "query": gql_query}],
            headers={"Client-ID": _TWITCH_CLIENT_ID,
                     "Content-Type": "application/json"},
            timeout=6.0,
        )
        gql_data = gql_resp if isinstance(gql_resp, list) else [gql_resp]
        user = ((gql_data[0] or {}).get("data") or {}).get("user") or {} if gql_data else {}

        if user:
            display_name = user.get("displayName") or handle
            description = user.get("description") or ""
            created_at = user.get("createdAt") or ""
            user_id = user.get("id") or ""
            roles = user.get("roles") or {}
            is_affiliate = roles.get("isAffiliate") or False
            is_partner = roles.get("isPartner") or False
            channel = user.get("channel") or {}
            social_medias = channel.get("socialMedias") or []
            panels = channel.get("panels") or []
            stream = user.get("stream") or {}
            live_viewers = (stream.get("viewersCount") or 0) if stream else 0

            role_label = (" [Partner]" if is_partner else " [Affiliate]" if is_affiliate else "")

            findings.append(Finding(
                kind="account", source="twitch_deep",
                title="Twitch: " + display_name + role_label,
                url=profile_url,
                snippet=("id=" + str(user_id) + " created=" + (created_at or "")[:10]),
                evidence="profile_page", tier=2,
                data={"class": "account", "platform": "twitch",
                      "constellation": ["twitch", "amazon"]},
            ))

            if description:
                findings.append(Finding(
                    kind="identity", source="twitch_deep",
                    title="Twitch bio: " + description[:80],
                    url=profile_url,
                    snippet="bio=" + description[:200],
                    evidence="profile_page", tier=2,
                    data={"class": "bio", "value": description[:300]},
                ))
                try:
                    from ..llm import analyse_bio
                    extracted = analyse_bio(description, "Twitch")
                    for field, value in extracted.items():
                        if value and isinstance(value, str) and len(value) > 2:
                            field_map = {"location": "geo", "employer": "employer",
                                         "occupation": "occupation"}
                            if field in field_map:
                                findings.append(Finding(
                                    kind="identity", source="twitch_deep",
                                    title="Twitch bio " + field + ": " + value[:60],
                                    url=profile_url,
                                    snippet="LLM: " + field + "=" + value,
                                    evidence="profile_page", tier=2,
                                    data={"class": field_map[field], "value": value},
                                ))
                except Exception:
                    pass

            if created_at:
                findings.append(Finding(
                    kind="signal", source="twitch_deep",
                    title="Twitch created: " + created_at[:10],
                    url=profile_url,
                    snippet="Twitch account created: " + created_at[:10],
                    evidence="profile_page", tier=3,
                    data={"class": "metric", "value": "Twitch joined: " + created_at[:10],
                          "field": "history"},
                ))

            # Social media links (huge pivot)
            for sm in social_medias[:10]:
                sm_name = sm.get("name") or ""
                sm_url = sm.get("url") or ""
                if sm_url:
                    findings.append(Finding(
                        kind="signal", source="twitch_deep",
                        title="Twitch social: " + sm_name + " → " + sm_url[:50],
                        url=sm_url,
                        snippet="Social link from Twitch profile: " + sm_name + " " + sm_url,
                        evidence="profile_page", tier=1,
                        data={"class": "webmention", "value": sm_url},
                    ))

            # Panels (often contain Discord links, emails, etc.)
            for panel in panels[:10]:
                content = panel.get("content") or {}
                panel_desc = content.get("description") or ""
                panel_url = content.get("linkURL") or ""
                panel_title = content.get("title") or ""

                if panel_url and panel_url.startswith("http"):
                    findings.append(Finding(
                        kind="signal", source="twitch_deep",
                        title="Twitch panel: " + (panel_title or panel_url[:50]),
                        url=panel_url,
                        snippet="Panel link: " + (panel_title or "") + " → " + panel_url[:60],
                        evidence="profile_page", tier=2,
                        data={"class": "webmention", "value": panel_url},
                    ))

                # Extract Discord invite, email, etc. from panel description
                if panel_desc:
                    discord_m = re.search(r"discord\.gg/([A-Za-z0-9]+)", panel_desc)
                    if discord_m:
                        findings.append(Finding(
                            kind="signal", source="twitch_deep",
                            title="Twitch → Discord: discord.gg/" + discord_m.group(1),
                            url="https://discord.gg/" + discord_m.group(1),
                            snippet="Discord invite in Twitch panel: " + discord_m.group(0),
                            evidence="profile_page", tier=2,
                            data={"class": "account", "platform": "discord",
                                  "value": discord_m.group(1)},
                        ))
                    emails = re.findall(r"[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}", panel_desc)
                    for email in emails[:1]:
                        findings.append(Finding(
                            kind="identity", source="twitch_deep",
                            title="Twitch panel email: " + email,
                            url=profile_url,
                            snippet="Email in Twitch panel: " + email,
                            evidence="profile_page", tier=1,
                            data={"class": "email", "value": email,
                                  "emit_lead": {"kind": "email", "value": email}},
                        ))

    except Exception as exc:
        return ModuleResult(error="twitch_deep: " + describe(exc))

    if not findings:
        return ModuleResult(error="twitch_deep: no data found for @" + handle)
    return ModuleResult(findings=findings)
