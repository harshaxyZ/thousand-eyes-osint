"""Deep Instagram OSINT — real bio, real follower count, real linked accounts.

Extracts real structured data from Instagram public profiles.
"""
from __future__ import annotations
import re
import json

from ..http import Client
from ..models import Finding, ModuleResult


async def instagram_deep_intel(client: Client, seed: str) -> ModuleResult:
    """Instagram deep: extract real name, bio, followers, following, linked accounts."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="instagram_deep_intel: no handle")

    findings: list[Finding] = []

    # 1. Instagram public profile page
    try:
        resp = await client.get(
            f"https://www.instagram.com/{handle}/",
            headers={
                "User-Agent": "Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1",
                "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
                "Accept-Language": "en-US,en;q=0.9",
            },
        )
        if resp.status_code == 200:
            html = resp.text

            # Extract real name from og:title
            og_title_m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html, re.IGNORECASE)
            og_title = og_title_m.group(1).strip() if og_title_m else ""

            # Pattern: "Name (@handle) • Instagram photos and videos"
            name_m = re.match(r'^(.+?)\s*\(@', og_title)
            real_name = name_m.group(1).strip() if name_m else ""

            # og:description: "X Followers, Y Following, Z Posts"
            og_desc_m = re.search(r'<meta[^>]+property="og:description"[^>]+content="([^"]+)"', html, re.IGNORECASE)
            og_desc = og_desc_m.group(1).strip() if og_desc_m else ""

            # Extract follower count
            followers_m = re.search(r'([\d,\.]+(?:\s*[KkMm])?)\s+Followers', og_desc, re.IGNORECASE)
            followers = followers_m.group(1) if followers_m else ""

            # Extract post count
            posts_m = re.search(r'([\d,\.]+(?:\s*[KkMm])?)\s+Posts', og_desc, re.IGNORECASE)
            posts = posts_m.group(1) if posts_m else ""

            # Extract bio from description (after the counts)
            bio_m = re.search(r'Posts\s*[-–]\s*(.+)$', og_desc)
            bio = bio_m.group(1).strip() if bio_m else ""

            # Try JSON-LD or shared_data for more
            shared_data_m = re.search(r'window\._sharedData\s*=\s*({.*?});</script>', html, re.DOTALL)
            if shared_data_m:
                try:
                    data = json.loads(shared_data_m.group(1))
                    user = data.get("entry_data", {}).get("ProfilePage", [{}])[0].get("graphql", {}).get("user", {})
                    if user:
                        real_name = real_name or user.get("full_name", "")
                        followers = followers or str(user.get("edge_followed_by", {}).get("count", ""))
                        bio = bio or user.get("biography", "")
                except Exception:
                    pass

            if real_name or followers or posts:
                snippet_parts = []
                if real_name:
                    snippet_parts.append(f"name={real_name}")
                if followers:
                    snippet_parts.append(f"followers={followers}")
                if posts:
                    snippet_parts.append(f"posts={posts}")
                if bio:
                    snippet_parts.append(f"bio={bio[:100]}")

                findings.append(Finding(
                    kind="identity", source="instagram_deep_intel",
                    title=f"Instagram: @{handle}" + (f" → {real_name}" if real_name else " → profile found"),
                    url=f"https://www.instagram.com/{handle}/",
                    snippet="Instagram: " + " | ".join(snippet_parts),
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "instagram",
                          "value": handle, "real_name": real_name,
                          "followers": followers, "posts": posts, "bio": bio},
                ))
    except Exception:
        pass

    # 2. Instagram web API endpoint (mobile JSON)
    try:
        api_resp = await client.get(
            f"https://i.instagram.com/api/v1/users/web_profile_info/?username={handle}",
            headers={
                "User-Agent": "Instagram 269.0.0.18.75 Android",
                "X-IG-App-ID": "936619743392459",
            },
        )
        if api_resp.status_code == 200:
            try:
                data = api_resp.json()
                user = data.get("data", {}).get("user", {})
                if user:
                    real_name = user.get("full_name", "")
                    followers = str(user.get("edge_followed_by", {}).get("count", ""))
                    following = str(user.get("edge_follow", {}).get("count", ""))
                    bio = user.get("biography", "")
                    website = user.get("external_url", "")
                    is_verified = user.get("is_verified", False)
                    is_private = user.get("is_private", False)

                    if real_name and not any(f.data.get("real_name") == real_name for f in findings):
                        findings.append(Finding(
                            kind="identity", source="instagram_deep_intel",
                            title=f"Instagram API: @{handle} → {real_name}",
                            url=f"https://www.instagram.com/{handle}/",
                            snippet=f"Instagram API: name={real_name} followers={followers} following={following} bio={bio[:80]} website={website}" + (" [VERIFIED]" if is_verified else "") + (" [PRIVATE]" if is_private else ""),
                            evidence="page_check", tier=1,
                            data={"class": "identity", "platform": "instagram",
                                  "value": handle, "real_name": real_name,
                                  "followers": followers, "following": following,
                                  "bio": bio, "website": website,
                                  "verified": is_verified, "private": is_private},
                        ))
            except Exception:
                pass
    except Exception:
        pass

    if not findings:
        return ModuleResult(error=f"instagram_deep_intel: no data for @{handle}")
    return ModuleResult(findings=findings)
