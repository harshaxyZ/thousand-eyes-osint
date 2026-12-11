"""TikTok deep OSINT — public profile via multiple paths.

TikTok has become a primary identity platform for Gen Z and creators.
Public profiles are accessible:
  1. tiktok.com/api/user/detail/?uniqueId={handle} (semi-public API)
  2. Direct HTML of tiktok.com/@{handle}
  3. tiktok.com/oembed?url=... (keyless oEmbed)

Profile data:
  - Nickname (display name)
  - Bio text (signature)
  - Website link
  - Follower/following/likes count
  - Verified badge
  - Region/country
  - Private/public status
  - User ID (numeric, permanent)
"""
from __future__ import annotations

import re

from ..http import Client, describe
from ..models import Finding, ModuleResult


async def tiktok_deep(client: Client, seed: str) -> ModuleResult:
    """Deep TikTok profile OSINT."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="tiktok_deep: no handle")

    findings: list[Finding] = []
    profile_url = "https://www.tiktok.com/@" + handle

    # 1. TikTok oEmbed API (keyless, works for public profiles)
    try:
        oembed_data = await client.get_json(
            "https://www.tiktok.com/oembed",
            params={"url": profile_url},
            timeout=5.0,
        )
        # oEmbed returns video info, not profile info directly
        # But it confirms the account exists
        if oembed_data and oembed_data.get("author_name"):
            author_name = oembed_data.get("author_name") or ""
            author_url = oembed_data.get("author_url") or profile_url

            findings.append(Finding(
                kind="account", source="tiktok_deep",
                title="TikTok: @" + handle + (" (" + author_name + ")" if author_name and author_name != handle else ""),
                url=author_url or profile_url,
                snippet="TikTok account found via oEmbed: " + author_name,
                evidence="profile_page", tier=2,
                data={"class": "account", "platform": "tiktok",
                      "constellation": ["tiktok", "bytedance"]},
            ))
    except Exception:
        pass

    # 2. Direct HTML scrape of TikTok profile
    try:
        resp = await client.get(
            profile_url,
            headers={"Accept-Language": "en-US,en;q=0.9",
                     "Accept": "text/html"},
            timeout=8.0,
            follow_redirects=True,
        )
        if resp.status_code == 200:
            text = resp.text

            # TikTok embeds data in __UNIVERSAL_DATA_FOR_REHYDRATION__ script
            data_m = re.search(r'__UNIVERSAL_DATA_FOR_REHYDRATION__\s*=\s*(\{.*?\});', text, re.DOTALL)
            if data_m:
                import json
                try:
                    uni_data = json.loads(data_m.group(1))
                    # Navigate the nested structure
                    default_scope = uni_data.get("__DEFAULT_SCOPE__") or {}
                    webapp = default_scope.get("webapp.user-detail") or {}
                    user_info = webapp.get("userInfo") or {}
                    user = user_info.get("user") or {}
                    stats = user_info.get("stats") or {}

                    nickname = user.get("nickname") or ""
                    signature = user.get("signature") or ""
                    bio_link = (user.get("bioLink") or {}).get("link") or ""
                    region = user.get("region") or ""
                    verified = user.get("verified") or False
                    uid = user.get("id") or ""
                    sec_uid = user.get("secUid") or ""

                    followers = stats.get("followerCount") or 0
                    following = stats.get("followingCount") or 0
                    likes = stats.get("heartCount") or 0
                    video_count = stats.get("videoCount") or 0

                    if not findings and nickname:  # only if oEmbed didn't already add
                        findings.append(Finding(
                            kind="account", source="tiktok_deep",
                            title="TikTok: @" + handle + (" (" + nickname + ")" if nickname else ""),
                            url=profile_url,
                            snippet=("followers=" + str(followers) + " likes=" + str(likes)),
                            evidence="profile_page", tier=2,
                            data={"class": "account", "platform": "tiktok",
                                  "constellation": ["tiktok"]},
                        ))

                    if nickname and nickname.lower() != handle.lower():
                        findings.append(Finding(
                            kind="identity", source="tiktok_deep",
                            title="TikTok name: " + nickname,
                            url=profile_url,
                            snippet="TikTok nickname=" + nickname,
                            evidence="profile_page", tier=2,
                            data={"class": "name", "value": nickname},
                        ))

                    if signature:
                        findings.append(Finding(
                            kind="identity", source="tiktok_deep",
                            title="TikTok bio: " + signature[:80],
                            url=profile_url,
                            snippet="bio=" + signature[:200],
                            evidence="profile_page", tier=2,
                            data={"class": "bio", "value": signature[:300]},
                        ))
                        try:
                            from ..llm import analyse_bio
                            extracted = analyse_bio(signature, "TikTok")
                            for field, value in extracted.items():
                                if value and isinstance(value, str) and len(value) > 2:
                                    field_map = {"location": "geo", "employer": "employer",
                                                 "occupation": "occupation"}
                                    if field in field_map:
                                        findings.append(Finding(
                                            kind="identity", source="tiktok_deep",
                                            title="TT bio " + field + ": " + value[:60],
                                            url=profile_url,
                                            snippet="LLM: " + field + "=" + value,
                                            evidence="profile_page", tier=2,
                                            data={"class": field_map[field], "value": value},
                                        ))
                        except Exception:
                            pass

                    if bio_link:
                        findings.append(Finding(
                            kind="signal", source="tiktok_deep",
                            title="TikTok bio link: " + bio_link[:60],
                            url=bio_link,
                            snippet="Website linked from TikTok bio: " + bio_link,
                            evidence="profile_page", tier=1,
                            data={"class": "webmention", "value": bio_link},
                        ))

                    if region:
                        findings.append(Finding(
                            kind="identity", source="tiktok_deep",
                            title="TikTok region: " + region,
                            url=profile_url,
                            snippet="TikTok account region: " + region,
                            evidence="profile_page", tier=2,
                            data={"class": "geo", "value": region},
                        ))

                    if uid:
                        findings.append(Finding(
                            kind="signal", source="tiktok_deep",
                            title="TikTok user ID: " + str(uid),
                            url=profile_url,
                            snippet="TikTok numeric user ID: " + str(uid),
                            evidence="profile_page", tier=3,
                            data={"class": "metric", "value": "TikTok ID: " + str(uid),
                                  "field": "history"},
                        ))

                except (json.JSONDecodeError, AttributeError):
                    pass

            # Fallback: JSON-LD
            if not findings:
                jld_m = re.search(r'type="application/ld\+json"[^>]*>(.*?)</script>', text, re.DOTALL)
                if jld_m:
                    import json
                    try:
                        jld = json.loads(jld_m.group(1))
                        name = jld.get("name") or ""
                        if name:
                            findings.append(Finding(
                                kind="account", source="tiktok_deep",
                                title="TikTok: @" + handle + (" (" + name + ")" if name else ""),
                                url=profile_url,
                                snippet="TikTok profile found",
                                evidence="profile_page", tier=2,
                                data={"class": "account", "platform": "tiktok"},
                            ))
                    except Exception:
                        pass

    except Exception as exc:
        if not findings:
            return ModuleResult(error="tiktok_deep: " + describe(exc))

    if not findings:
        return ModuleResult(error="tiktok_deep: no data found for @" + handle)
    return ModuleResult(findings=findings)
