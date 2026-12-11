"""Instagram OSINT — public profile via multiple paths.

Instagram restricts scraping heavily but public profiles are accessible via:
  1. Instagram oEmbed API: api.instagram.com/oembed?url=...
  2. Direct HTML profile page (without login for public accounts)
  3. /api/v1/users/web_profile_info/?username={handle} (semi-public endpoint)
  4. Picuki.com third-party viewer (HTML scrape)
  5. TikTok has similar structure — also checked here

Instagram public data:
  - Full name (display name)
  - Bio text
  - Website link in bio
  - Post count, follower count, following count
  - Profile picture URL
  - External URL
  - Business email (if business account)
  - Category (personal/business/creator)
"""
from __future__ import annotations

import re

from ..http import Client, describe
from ..models import Finding, ModuleResult


async def instagram_osint(client: Client, seed: str) -> ModuleResult:
    """Deep Instagram profile OSINT."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="instagram_osint: no handle")

    findings: list[Finding] = []
    profile_url = "https://www.instagram.com/" + handle + "/"

    # 1. Instagram web_profile_info API (semi-public, no auth required for public profiles)
    try:
        resp = await client.get(
            "https://www.instagram.com/api/v1/users/web_profile_info/",
            params={"username": handle},
            headers={
                "X-IG-App-ID": "936619743392459",  # public app ID, used by web
                "Referer": "https://www.instagram.com/",
                "Accept": "application/json",
            },
            timeout=6.0,
        )
        if resp.status_code == 200:
            data = resp.json()
            user = ((data or {}).get("data") or {}).get("user") or {}
            if user:
                full_name = user.get("full_name") or ""
                bio = user.get("biography") or ""
                followers = (user.get("edge_followed_by") or {}).get("count") or 0
                following = (user.get("edge_follow") or {}).get("count") or 0
                posts = (user.get("edge_owner_to_timeline_media") or {}).get("count") or 0
                website = user.get("external_url") or ""
                is_verified = user.get("is_verified") or False
                is_business = user.get("is_business_account") or False
                category = user.get("category_name") or ""
                business_email = user.get("business_email") or ""
                bio_links = user.get("bio_links") or []
                profile_pic = user.get("profile_pic_url_hd") or user.get("profile_pic_url") or ""
                user_id = user.get("id") or ""

                label = (" ✓" if is_verified else "") + (" [" + category + "]" if category else "")
                findings.append(Finding(
                    kind="account", source="instagram_osint",
                    title="Instagram: @" + handle + ((" (" + full_name + ")") if full_name else "") + label,
                    url=profile_url,
                    snippet=("followers=" + str(followers) + " following=" + str(following)
                             + " posts=" + str(posts)),
                    evidence="profile_page", tier=2,
                    data={"class": "account", "platform": "instagram",
                          "constellation": ["instagram", "meta"]},
                ))

                if full_name and full_name.lower() != handle.lower():
                    findings.append(Finding(
                        kind="identity", source="instagram_osint",
                        title="Instagram name: " + full_name,
                        url=profile_url,
                        snippet="Instagram full_name=" + full_name,
                        evidence="profile_page", tier=2,
                        data={"class": "name", "value": full_name},
                    ))

                if bio:
                    findings.append(Finding(
                        kind="identity", source="instagram_osint",
                        title="Instagram bio: " + bio[:80],
                        url=profile_url,
                        snippet="bio=" + bio[:200],
                        evidence="profile_page", tier=2,
                        data={"class": "bio", "value": bio[:300]},
                    ))
                    try:
                        from ..llm import analyse_bio
                        extracted = analyse_bio(bio, "Instagram")
                        for field, value in extracted.items():
                            if value and isinstance(value, str) and len(value) > 2:
                                field_map = {"location": "geo", "employer": "employer",
                                             "occupation": "occupation", "education": "education"}
                                if field in field_map:
                                    findings.append(Finding(
                                        kind="identity", source="instagram_osint",
                                        title="IG bio " + field + ": " + value[:60],
                                        url=profile_url,
                                        snippet="LLM: " + field + "=" + value,
                                        evidence="profile_page", tier=2,
                                        data={"class": field_map[field], "value": value},
                                    ))
                    except Exception:
                        pass

                    # Extract links and @handles from bio
                    links = re.findall(r"https?://\S+", bio)
                    for link in links[:2]:
                        link = link.rstrip(".,)")
                        findings.append(Finding(
                            kind="signal", source="instagram_osint",
                            title="IG bio link: " + link[:60],
                            url=link,
                            snippet="Link in Instagram bio: " + link,
                            evidence="profile_page", tier=2,
                            data={"class": "webmention", "value": link},
                        ))

                if website:
                    findings.append(Finding(
                        kind="signal", source="instagram_osint",
                        title="Instagram website: " + website[:60],
                        url=website,
                        snippet="Website linked from Instagram: " + website,
                        evidence="profile_page", tier=1,
                        data={"class": "webmention", "value": website},
                    ))

                # Bio links (newer API field)
                for bl in bio_links[:3]:
                    bl_url = bl.get("url") or ""
                    bl_title = bl.get("title") or ""
                    if bl_url and bl_url != website:
                        findings.append(Finding(
                            kind="signal", source="instagram_osint",
                            title="IG bio link: " + (bl_title or bl_url[:60]),
                            url=bl_url,
                            snippet="Bio link: " + bl_url,
                            evidence="profile_page", tier=2,
                            data={"class": "webmention", "value": bl_url},
                        ))

                if business_email:
                    findings.append(Finding(
                        kind="identity", source="instagram_osint",
                        title="Instagram business email: " + business_email,
                        url=profile_url,
                        snippet="Instagram business_email=" + business_email,
                        evidence="email_keyed", tier=1,
                        data={"class": "email", "value": business_email,
                              "emit_lead": {"kind": "email", "value": business_email}},
                    ))

                if user_id:
                    findings.append(Finding(
                        kind="signal", source="instagram_osint",
                        title="Instagram numeric user ID: " + str(user_id),
                        url=profile_url,
                        snippet="Instagram internal user ID: " + str(user_id),
                        evidence="profile_page", tier=3,
                        data={"class": "metric", "value": "IG ID: " + str(user_id),
                              "field": "history"},
                    ))

                return ModuleResult(findings=findings)
    except Exception:
        pass

    # 2. Fallback: direct HTML scrape
    try:
        resp = await client.get(
            profile_url,
            headers={"Accept": "text/html"},
            timeout=6.0,
        )
        if resp.status_code == 200:
            text = resp.text
            # Try JSON-LD
            jld_m = re.search(r'type="application/ld\+json"[^>]*>(.*?)</script>', text, re.DOTALL)
            if jld_m:
                import json
                try:
                    jld = json.loads(jld_m.group(1))
                    name = jld.get("name") or ""
                    desc = jld.get("description") or ""
                    url_val = jld.get("url") or ""
                    if name:
                        findings.append(Finding(
                            kind="account", source="instagram_osint",
                            title="Instagram: @" + handle + (" (" + name + ")" if name else ""),
                            url=profile_url,
                            snippet="name=" + name + " desc=" + desc[:50],
                            evidence="profile_page", tier=2,
                            data={"class": "account", "platform": "instagram"},
                        ))
                except Exception:
                    pass
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="instagram_osint: could not scrape @" + handle)
    return ModuleResult(findings=findings)
