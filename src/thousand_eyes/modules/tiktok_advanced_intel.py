"""TikTok advanced intelligence — real name + bio + followers."""
from __future__ import annotations
import re
import json

from ..http import Client
from ..models import Finding, ModuleResult


async def tiktok_advanced_intel(client: Client, seed: str) -> ModuleResult:
    """TikTok: handle → real name + follower count + bio via API + og:title."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="tiktok_advanced_intel: no handle")

    findings: list[Finding] = []
    profile_url = f"https://www.tiktok.com/@{handle}"

    # Method 1: TikTok oEmbed API (keyless, returns real name)
    try:
        oembed = await client.get(
            f"https://www.tiktok.com/oembed?url=https://www.tiktok.com/@{handle}",
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if oembed.status_code == 200:
            data = oembed.json()
            author_name = data.get("author_name", "")
            author_url = data.get("author_url", "")
            if author_name and author_name.lower() != handle.lower():
                findings.append(Finding(
                    kind="identity", source="tiktok_advanced_intel",
                    title=f"TikTok: @{handle} → {author_name}",
                    url=author_url or profile_url,
                    snippet=f"TikTok oEmbed: handle={handle} display_name={author_name}",
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "tiktok",
                          "value": handle, "real_name": author_name},
                ))
                return ModuleResult(findings=findings)
    except Exception:
        pass

    # Method 2: Profile page og:title
    try:
        resp = await client.get(
            profile_url,
            headers={
                "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                              "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Safari/537.36",
                "Accept-Language": "en-US,en;q=0.9",
            },
        )
        if resp.status_code == 404:
            return ModuleResult(error=f"tiktok_advanced_intel: @{handle} not found")
        if resp.status_code == 200:
            html = resp.text

            # TikTok og:title: "Name (@handle) | TikTok"
            og_title_m = re.search(
                r'<meta[^>]+property=["\']og:title["\'][^>]+content=["\']([^"\']+)["\']',
                html, re.IGNORECASE)

            real_name = ""
            if og_title_m:
                raw = og_title_m.group(1).strip()
                # "Name (@handle) | TikTok"
                name_m = re.match(r'^(.+?)\s+\(@[^)]+\)', raw)
                if name_m:
                    real_name = name_m.group(1).strip()
                else:
                    raw = re.sub(r'\s*[\|]\s*TikTok.*$', '', raw, flags=re.IGNORECASE).strip()
                    if raw and raw.lower() != handle.lower() and raw != "@" + handle:
                        real_name = raw

            # Also try JSON-LD or Next.js __NEXT_DATA__
            nextdata_m = re.search(r'<script[^>]+id="__NEXT_DATA__"[^>]*>(.*?)</script>',
                                   html, re.DOTALL)
            if nextdata_m:
                try:
                    nd = json.loads(nextdata_m.group(1))
                    user_info = (nd.get("props", {})
                                .get("pageProps", {})
                                .get("userInfo", {})
                                .get("user", {}))
                    if user_info:
                        real_name = real_name or user_info.get("nickname", "")
                        bio = user_info.get("signature", "")[:100]
                        follower_count = user_info.get("followerCount", 0)
                        if real_name:
                            findings.append(Finding(
                                kind="identity", source="tiktok_advanced_intel",
                                title=f"TikTok: @{handle} → {real_name}",
                                url=profile_url,
                                snippet=f"TikTok: handle={handle} name={real_name} followers={follower_count:,}" +
                                        (f" bio={bio[:50]}" if bio else ""),
                                evidence="page_check", tier=1,
                                data={"class": "identity", "platform": "tiktok",
                                      "value": handle, "real_name": real_name,
                                      "followers": follower_count, "bio": bio},
                            ))
                            return ModuleResult(findings=findings)
                except Exception:
                    pass

            if real_name:
                findings.append(Finding(
                    kind="identity", source="tiktok_advanced_intel",
                    title=f"TikTok: @{handle} → {real_name}",
                    url=profile_url,
                    snippet=f"TikTok: handle={handle} name={real_name}",
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "tiktok",
                          "value": handle, "real_name": real_name},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error=f"tiktok_advanced_intel: no data for @{handle}")
    return ModuleResult(findings=findings)
