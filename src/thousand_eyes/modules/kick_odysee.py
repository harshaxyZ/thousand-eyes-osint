"""Kick.com + Odysee/LBRY + Rumble — alternative streaming platforms OSINT.

These platforms attract content creators who left YouTube/Twitch.
  1. Kick.com (rising streaming platform):
     - API: https://kick.com/api/v1/channels/{handle}
     - Returns: JSON with user{name, bio, social_links, agreed_to_terms}
     - social_links is a dict: twitter, instagram, discord, youtube, facebook
     - subscriber_count, followers_count
     - is_banned (interesting signal for controversial accounts)
  2. Odysee/LBRY:
     - API: https://api.na-backend.odysee.com/api/v1/proxy?method=claim_search
     - Returns: channel name, description, website_url, thumbnail
     - Channels often have email in description
  3. Rumble:
     - Scrape: https://rumble.com/c/{handle} → og:title, og:description
     - Subscriber count in HTML
  4. Twitch extended via Twitchtracker/SullyGnome (public analytics):
     - Peak viewers, most played games → timezone hint
"""
from __future__ import annotations

import re

from ..http import Client, describe
from ..models import Finding, ModuleResult


async def kick_odysee(client: Client, seed: str) -> ModuleResult:
    """Kick.com + Odysee + Rumble alternative streaming OSINT."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="kick_odysee: no handle")

    findings: list[Finding] = []

    # 1. Kick.com channel API
    try:
        kick_data = await client.get_json(
            "https://kick.com/api/v1/channels/" + handle,
            headers={
                "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                              "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Safari/537.36",
                "Accept": "application/json",
            },
            timeout=5.0,
        )
        if isinstance(kick_data, dict) and kick_data.get("id"):
            user = kick_data.get("user") or {}
            kick_name = user.get("username") or handle
            bio = kick_data.get("channel_description") or ""
            followers = kick_data.get("followersCount") or 0
            subscribers = kick_data.get("subscriber_badges") or []
            social = kick_data.get("social_links") or {}
            is_banned = kick_data.get("is_banned") or False

            findings.append(Finding(
                kind="account", source="kick_odysee",
                title="Kick.com: @" + kick_name
                      + (" [BANNED]" if is_banned else "")
                      + (" " + str(followers) + " followers" if followers else ""),
                url="https://kick.com/" + handle,
                snippet="Kick channel=" + kick_name + " followers=" + str(followers),
                evidence="profile_page", tier=2,
                data={"class": "account", "platform": "kick"},
            ))

            if bio and len(bio) > 10:
                findings.append(Finding(
                    kind="identity", source="kick_odysee",
                    title="Kick bio: " + bio[:80],
                    url="https://kick.com/" + handle,
                    snippet="Kick bio=" + bio[:200],
                    evidence="profile_page", tier=2,
                    data={"class": "bio", "value": bio[:300]},
                ))
                # Email in bio
                emails = re.findall(
                    r'[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z]{2,}', bio)
                for em in emails[:2]:
                    findings.append(Finding(
                        kind="identity", source="kick_odysee",
                        title="Email on Kick bio: " + em,
                        url="https://kick.com/" + handle,
                        snippet="Email from Kick bio: " + em,
                        evidence="profile_page", tier=1,
                        data={"class": "email", "value": em},
                        emit_lead={"kind": "email", "value": em},
                    ))

            # Social links from Kick
            for platform, key, pkey, url_base in [
                ("Twitter", "twitter", "twitter", "https://twitter.com/"),
                ("Instagram", "instagram", "instagram", "https://instagram.com/"),
                ("Discord", "discord", "discord", "https://discord.gg/"),
                ("YouTube", "youtube", "youtube", "https://youtube.com/"),
                ("Facebook", "facebook", "facebook", "https://facebook.com/"),
            ]:
                link_val = social.get(key) or ""
                if link_val:
                    link_handle = link_val.rstrip("/").split("/")[-1]
                    findings.append(Finding(
                        kind="signal", source="kick_odysee",
                        title="Kick → " + platform + ": " + link_handle,
                        url=url_base + link_handle if not link_val.startswith("http") else link_val,
                        snippet="Kick explicit " + platform + ": " + link_val,
                        evidence="profile_page", tier=1,
                        data={"class": "account", "platform": pkey, "value": link_handle},
                    ))
    except Exception:
        pass

    # 2. Odysee/LBRY channel
    try:
        odysee_data = await client.post_json(
            "https://api.na-backend.odysee.com/api/v1/proxy",
            params={"method": "claim_search"},
            json_body={
                "method": "claim_search",
                "params": {
                    "name": handle, "claim_type": ["channel"],
                    "page_size": 3, "page": 1,
                    "include_purchase_receipt": False,
                },
            },
            headers={"Content-Type": "application/json"},
            timeout=5.0,
        )
        if isinstance(odysee_data, dict):
            items = (odysee_data.get("result") or {}).get("items") or []
            for item in items[:1]:
                value = item.get("value") or {}
                od_title = value.get("title") or item.get("name") or ""
                od_desc = value.get("description") or ""
                od_web = value.get("website_url") or ""

                if od_title:
                    findings.append(Finding(
                        kind="account", source="kick_odysee",
                        title="Odysee: @" + (od_title or handle),
                        url="https://odysee.com/@" + handle,
                        snippet="Odysee channel=" + od_title + " desc=" + od_desc[:60],
                        evidence="profile_page", tier=2,
                        data={"class": "account", "platform": "odysee"},
                    ))
                    if od_web:
                        findings.append(Finding(
                            kind="signal", source="kick_odysee",
                            title="Odysee website: " + od_web[:60],
                            url=od_web,
                            snippet="Odysee website=" + od_web,
                            evidence="profile_page", tier=2,
                            data={"class": "webmention", "value": od_web},
                        ))
    except Exception:
        pass

    # 3. Rumble channel scrape
    try:
        rum_resp = await client.get(
            "https://rumble.com/c/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
            timeout=4.0,
            follow_redirects=True,
        )
        if rum_resp.status_code == 200:
            html = rum_resp.text
            rum_title_m = re.search(r'<meta property="og:title" content="([^"]{3,80})"', html)
            rum_desc_m = re.search(r'<meta property="og:description" content="([^"]{5,300})"', html)
            followers_m = re.search(r'(\d[\d,.]+)\s*Followers', html, re.IGNORECASE)

            if rum_title_m:
                rum_name = rum_title_m.group(1).replace(" on Rumble", "").strip()
                if rum_name and len(rum_name) > 1:
                    findings.append(Finding(
                        kind="account", source="kick_odysee",
                        title="Rumble: " + rum_name
                              + (" " + followers_m.group(1) + " followers" if followers_m else ""),
                        url="https://rumble.com/c/" + handle,
                        snippet="Rumble channel=" + rum_name,
                        evidence="profile_page", tier=2,
                        data={"class": "account", "platform": "rumble"},
                    ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="kick_odysee: not found on Kick, Odysee, or Rumble")
    return ModuleResult(findings=findings)
