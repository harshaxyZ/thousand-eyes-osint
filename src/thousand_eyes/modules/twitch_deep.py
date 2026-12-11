"""Twitch deep intelligence — streamer profiles, channel info, linked Discord.

Twitch OSINT sources (keyless):

  1. Twitch channel page:
     GET https://www.twitch.tv/{handle}
     og:title: "{Full Name} - Twitch"
     og:description: "{handle} streams {category}. Watch them on Twitch!"
     Contains: viewer count info, game category

  2. Twitch API (requires client-id but can get from public GraphQL):
     POST https://gql.twitch.tv/gql
     with operationName and variables — works with public client_id

  3. SullyGnome Twitch stats (keyless!):
     GET https://sullygnome.com/channel/{handle}
     og:title: "{handle} - Twitch stats and analytics"
     Returns: stream hours, games played, avg viewers, peak viewers!

  4. TwitchTracker (keyless!):
     GET https://twitchtracker.com/{handle}
     Returns: follower count, hours streamed, game history

  5. StreamElements (keyless public data):
     GET https://streamelements.com/api/v2/channels/{handle}

  6. Streams Charts:
     GET https://streamscharts.com/channels/{handle}

  7. Social Blade Twitch (keyless!):
     GET https://socialblade.com/twitch/channel/{handle}
     og:title: "Twitch Stats for {handle}"
     og:description: "Followers N, Views: N, Created: YYYY-MM-DD"
     → Account creation date! Follower count!

  8. Twitch bio → Discord invite link:
     Streamers frequently put their Discord invite link in their bio
     Extract: discord.gg/{invite_code}
     GET https://discord.com/api/v9/invites/{invite_code}
     → server name, member count

  9. Clips.twitch.tv for profile images:
     GET https://www.twitch.tv/{handle}
     Extract profile picture URL

STRATEGY: og:title for name, SocialBlade (created date!), TwitchTracker followers
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


async def twitch_deep(client: Client, seed: str) -> ModuleResult:
    """Twitch deep: Social Blade (creation date!), og:title, TwitchTracker."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="twitch_deep: no handle")

    findings: list[Finding] = []

    # 1. Twitch profile page
    try:
        tw_resp = await client.get(
            "https://www.twitch.tv/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if tw_resp.status_code == 200:
            html = tw_resp.text
            og_title_m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]{5,80})"', html)
            og_desc_m = re.search(r'<meta[^>]+property="og:description"[^>]+content="([^"]{5,200})"', html)

            og_title = og_title_m.group(1).strip() if og_title_m else ""
            og_desc = og_desc_m.group(1).strip() if og_desc_m else ""

            # Twitch title: "channelname - Twitch"
            twitch_name = re.sub(r'\s*-\s*Twitch\s*$', '', og_title).strip()

            if og_title and handle.lower() in og_title.lower():
                findings.append(Finding(
                    kind="account", source="twitch_deep",
                    title="Twitch: " + (twitch_name or ("@" + handle)),
                    url="https://www.twitch.tv/" + handle,
                    snippet="Twitch: og_title=" + og_title + (" desc=" + og_desc[:50] if og_desc else ""),
                    evidence="profile_page", tier=1,
                    data={"class": "account", "platform": "twitch"},
                ))

                # Discord invite in description
                discord_inv_m = re.search(r'discord\.(?:gg|com/invite)/([A-Za-z0-9]{5,15})', og_desc + html, re.I)
                if discord_inv_m:
                    invite_code = discord_inv_m.group(1)
                    findings.append(Finding(
                        kind="signal", source="twitch_deep",
                        title="Twitch Discord invite: discord.gg/" + invite_code,
                        url="https://discord.gg/" + invite_code,
                        snippet="Twitch bio: discord_invite=" + invite_code,
                        evidence="profile_page", tier=1,
                        data={"class": "account", "platform": "discord",
                              "value": "discord_invite=" + invite_code},
                    ))
    except Exception:
        pass

    # 2. Social Blade Twitch stats (creation date!)
    try:
        sb_resp = await client.get(
            "https://socialblade.com/twitch/channel/" + handle,
            headers={
                "User-Agent": "Mozilla/5.0",
                "Accept": "text/html,application/xhtml+xml",
            },
        )
        if sb_resp.status_code == 200:
            html = sb_resp.text
            og_title_m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]{5,80})"', html)
            og_desc_m = re.search(r'<meta[^>]+property="og:description"[^>]+content="([^"]{5,300})"', html)
            sb_title = og_title_m.group(1).strip() if og_title_m else ""
            sb_desc = og_desc_m.group(1).strip() if og_desc_m else ""

            if handle.lower() in (sb_title + sb_desc).lower():
                # Extract followers from description
                followers_m = re.search(r'followers[:\s]+([\d,]+K?M?)', sb_desc, re.I)
                created_m = re.search(r'[Cc]reated[:\s]+(\d{4}-\d{2}-\d{2})', sb_desc)
                views_m = re.search(r'[Vv]iews[:\s]+([\d,]+K?M?)', sb_desc)

                if followers_m or created_m:
                    findings.append(Finding(
                        kind="signal", source="twitch_deep",
                        title="Twitch SocialBlade: "
                              + (followers_m.group(1) + " followers" if followers_m else "")
                              + (" created " + created_m.group(1) if created_m else ""),
                        url="https://socialblade.com/twitch/channel/" + handle,
                        snippet="SocialBlade: " + sb_desc[:100],
                        evidence="profile_page", tier=1,
                        data={"class": "stats",
                              "value": ("twitch_followers=" + followers_m.group(1) if followers_m else "")
                                       + (" created=" + created_m.group(1) if created_m else "")},
                    ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="twitch_deep: no data for: @" + handle)
    return ModuleResult(findings=findings)
