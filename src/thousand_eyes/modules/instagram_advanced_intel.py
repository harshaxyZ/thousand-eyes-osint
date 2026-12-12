"""Instagram advanced intelligence — multiple extraction methods for real data."""
from __future__ import annotations
import re
import json

from ..http import Client
from ..models import Finding, ModuleResult


async def instagram_advanced_intel(client: Client, seed: str) -> ModuleResult:
    """Instagram: handle → real name + bio + followers + links via 3 methods."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="instagram_advanced_intel: no handle")

    findings: list[Finding] = []
    profile_url = f"https://www.instagram.com/{handle}/"

    # Method 1: Mobile API (most reliable for public data)
    try:
        api_resp = await client.get(
            f"https://i.instagram.com/api/v1/users/web_profile_info/?username={handle}",
            headers={
                "User-Agent": "Instagram 155.0.0.37.107",
                "X-IG-App-ID": "936619743392459",
            },
        )
        if api_resp.status_code == 200:
            data = api_resp.json()
            user = data.get("data", {}).get("user", {})
            if user:
                full_name = user.get("full_name", "")
                bio = user.get("biography", "")[:100]
                followers = user.get("edge_followed_by", {}).get("count", 0)
                following = user.get("edge_follow", {}).get("count", 0)
                is_verified = user.get("is_verified", False)
                is_private = user.get("is_private", False)
                external_url = user.get("external_url", "")
                profile_pic = user.get("profile_pic_url_hd", "")
                post_count = user.get("edge_owner_to_timeline_media", {}).get("count", 0)

                if full_name:
                    snippet_parts = [f"name={full_name}",
                                     f"followers={followers:,}",
                                     f"following={following:,}"]
                    if is_verified:
                        snippet_parts.append("VERIFIED")
                    if bio:
                        snippet_parts.append(f"bio={bio[:60]}")

                    # Account finding — routes to "social" section (section 7)
                    findings.append(Finding(
                        kind="account", source="instagram_advanced_intel",
                        title=f"Instagram: @{handle} → {full_name}" +
                              (" ✓VERIFIED" if is_verified else ""),
                        url=profile_url,
                        snippet="Instagram: " + " | ".join(snippet_parts),
                        evidence="page_check", tier=1,
                        data={"class": "account", "platform": "instagram",
                              "value": handle, "real_name": full_name,
                              "display_name": full_name,
                              "followers": followers, "following": following,
                              "is_verified": is_verified, "bio": bio,
                              "post_count": post_count},
                    ))
                    # Name finding — email-keyed discovery surfaces the real name
                    findings.append(Finding(
                        kind="identity", source="instagram_advanced_intel",
                        title=f"Instagram name: {full_name}",
                        url=profile_url,
                        snippet=f"Instagram @{handle} real name: {full_name}",
                        evidence="page_check", tier=1,
                        data={"class": "name", "platform": "instagram", "value": full_name},
                    ))

                    if external_url:
                        findings.append(Finding(
                            kind="signal", source="instagram_advanced_intel",
                            title=f"Instagram bio link: {external_url[:60]}",
                            url=external_url,
                            snippet=f"Instagram @{handle} links to: {external_url}",
                            evidence="page_check", tier=1,
                            data={"class": "webmention", "value": external_url},
                            emit_lead={"kind": "url", "value": external_url},
                        ))

                    # Extract email from bio
                    emails = re.findall(r'[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z]{2,}', bio)
                    for em in emails[:2]:
                        findings.append(Finding(
                            kind="identity", source="instagram_advanced_intel",
                            title=f"Instagram bio email: {em.lower()}",
                            url=profile_url,
                            snippet=f"Email found in Instagram bio of @{handle}: {em}",
                            evidence="page_check", tier=1,
                            data={"class": "email", "value": em.lower()},
                            emit_lead={"kind": "email", "value": em.lower()},
                        ))

                    return ModuleResult(findings=findings)
    except Exception:
        pass

    # Method 2: og:title from main profile page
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
            return ModuleResult(error=f"instagram_advanced_intel: @{handle} not found")
        if resp.status_code == 200:
            html = resp.text

            # Instagram og:title: "Name (@handle) • Instagram photos and videos"
            og_title_m = re.search(
                r'<meta[^>]+property=["\']og:title["\'][^>]+content=["\']([^"\']+)["\']',
                html, re.IGNORECASE) or re.search(
                r'<meta[^>]+content=["\']([^"\']+)["\'][^>]+property=["\']og:title["\']',
                html, re.IGNORECASE)
            og_desc_m = re.search(
                r'<meta[^>]+property=["\']og:description["\'][^>]+content=["\']([^"\']+)["\']',
                html, re.IGNORECASE) or re.search(
                r'<meta[^>]+content=["\']([^"\']+)["\'][^>]+property=["\']og:description["\']',
                html, re.IGNORECASE)

            real_name = ""
            if og_title_m:
                raw = og_title_m.group(1).strip()
                # "Name (@handle) • Instagram photos and videos"
                name_m = re.match(r'^(.+?)\s+\(@[^)]+\)', raw)
                if name_m:
                    real_name = name_m.group(1).strip()
                else:
                    # Fallback: strip "• Instagram..."
                    raw = re.sub(r'\s*[•·]\s*Instagram.*$', '', raw, flags=re.IGNORECASE).strip()
                    if raw and raw.lower() != handle.lower():
                        real_name = raw

            bio = ""
            followers = 0
            if og_desc_m:
                desc = og_desc_m.group(1)
                # "X Followers, Y Following, Z Posts"
                fol_m = re.search(r'([\d,]+)\s+Followers', desc, re.IGNORECASE)
                if fol_m:
                    followers = int(fol_m.group(1).replace(",", ""))
                bio = re.sub(r'\d[\d,]*\s+(?:Followers|Following|Posts)[^.]*\.?\s*', '', desc).strip()

            if real_name:
                findings.append(Finding(
                    kind="account", source="instagram_advanced_intel",
                    title=f"Instagram: @{handle} → {real_name}",
                    url=profile_url,
                    snippet=f"Instagram: handle={handle} name={real_name}" +
                            (f" followers={followers:,}" if followers else "") +
                            (f" bio={bio[:60]}" if bio else ""),
                    evidence="page_check", tier=1,
                    data={"class": "account", "platform": "instagram",
                          "value": handle, "real_name": real_name,
                          "display_name": real_name, "followers": followers},
                ))
                findings.append(Finding(
                    kind="identity", source="instagram_advanced_intel",
                    title=f"Instagram name: {real_name}",
                    url=profile_url,
                    snippet=f"Instagram @{handle} real name: {real_name}",
                    evidence="page_check", tier=1,
                    data={"class": "name", "platform": "instagram", "value": real_name},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error=f"instagram_advanced_intel: no data for @{handle}")
    return ModuleResult(findings=findings)
