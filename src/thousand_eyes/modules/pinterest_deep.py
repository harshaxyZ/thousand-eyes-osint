"""Pinterest deep OSINT — full profile, boards, website link, location.

Pinterest profiles can reveal:
  - Full name (display name)
  - Website URL (linked from profile — huge pivot)
  - Location
  - Bio
  - Profile creation age (inferred from profile ID)
  - Number of boards and pins
  - Following/followers

Approaches:
  1. Pinterest oEmbed API: pinterest.com/oembed.json?url=...
  2. Direct HTML scrape of pinterest.com/{handle}
  3. JSON-LD extraction from profile page
  4. pinterest.com/resource/UserResource/get/?data={...} (semi-public API)
"""
from __future__ import annotations

import re
import urllib.parse

from ..http import Client, describe
from ..models import Finding, ModuleResult


async def pinterest_deep(client: Client, seed: str) -> ModuleResult:
    """Deep Pinterest profile OSINT."""
    seed = seed.strip()

    # Handle URL seeds (pinterest.com/username/ or pin URLs)
    if "pinterest.com" in seed:
        # Extract username from URL
        m = re.search(r"pinterest\.[a-z]+/([^/?#]+)", seed)
        if m:
            handle = m.group(1).lstrip("@")
        else:
            return ModuleResult(skipped="pinterest_deep: could not extract handle from URL")
    else:
        handle = seed.lstrip("@")

    if not handle or handle in ("pin", "search", "explore", "board"):
        return ModuleResult(skipped="pinterest_deep: invalid handle")

    findings: list[Finding] = []
    profile_url = "https://www.pinterest.com/" + handle + "/"

    # 1. Pinterest API resource endpoint (semi-public)
    try:
        api_params = urllib.parse.quote('{"options":{"username":"' + handle + '"},"context":{}}')
        resp = await client.get(
            "https://www.pinterest.com/resource/UserResource/get/",
            params={"source_url": "/" + handle + "/", "data": api_params},
            headers={
                "X-Requested-With": "XMLHttpRequest",
                "Accept": "application/json",
            },
            timeout=6.0,
        )
        if resp.status_code == 200:
            import json
            data = resp.json()
            user = ((data.get("resource_response") or {}).get("data") or {})
            if user:
                full_name = user.get("full_name") or ""
                bio = user.get("about") or ""
                website = user.get("website_url") or ""
                location = user.get("location") or ""
                followers = user.get("follower_count") or 0
                following = user.get("following_count") or 0
                board_count = user.get("board_count") or 0
                pin_count = user.get("pin_count") or 0
                user_id = user.get("id") or ""
                is_verified = user.get("verified_identity") or {}
                verified_names = list((is_verified or {}).keys()) if isinstance(is_verified, dict) else []

                verified_label = " [verified: " + ", ".join(verified_names[:2]) + "]" if verified_names else ""

                findings.append(Finding(
                    kind="account", source="pinterest_deep",
                    title="Pinterest: " + (full_name or handle) + verified_label,
                    url=profile_url,
                    snippet=("followers=" + str(followers) + " boards=" + str(board_count)
                             + " pins=" + str(pin_count)),
                    evidence="profile_page", tier=2,
                    data={"class": "account", "platform": "pinterest",
                          "constellation": ["pinterest"]},
                ))

                if full_name and full_name.lower() != handle.lower():
                    findings.append(Finding(
                        kind="identity", source="pinterest_deep",
                        title="Pinterest name: " + full_name,
                        url=profile_url,
                        snippet="Pinterest full_name=" + full_name,
                        evidence="profile_page", tier=2,
                        data={"class": "name", "value": full_name},
                    ))

                if bio:
                    findings.append(Finding(
                        kind="identity", source="pinterest_deep",
                        title="Pinterest bio: " + bio[:80],
                        url=profile_url,
                        snippet="bio=" + bio[:200],
                        evidence="profile_page", tier=2,
                        data={"class": "bio", "value": bio[:300]},
                    ))
                    try:
                        from ..llm import analyse_bio
                        extracted = analyse_bio(bio, "Pinterest")
                        for field, value in extracted.items():
                            if value and isinstance(value, str) and len(value) > 2:
                                field_map = {"location": "geo", "employer": "employer",
                                             "occupation": "occupation"}
                                if field in field_map:
                                    findings.append(Finding(
                                        kind="identity", source="pinterest_deep",
                                        title="Pinterest bio " + field + ": " + value[:60],
                                        url=profile_url,
                                        snippet="LLM: " + field + "=" + value,
                                        evidence="profile_page", tier=2,
                                        data={"class": field_map[field], "value": value},
                                    ))
                    except Exception:
                        pass

                if website:
                    findings.append(Finding(
                        kind="signal", source="pinterest_deep",
                        title="Pinterest website: " + website[:60],
                        url=website,
                        snippet="Website linked from Pinterest: " + website,
                        evidence="profile_page", tier=1,
                        data={"class": "webmention", "value": website},
                    ))

                if location:
                    findings.append(Finding(
                        kind="identity", source="pinterest_deep",
                        title="Pinterest location: " + location,
                        url=profile_url,
                        snippet="Pinterest location=" + location,
                        evidence="profile_page", tier=2,
                        data={"class": "geo", "value": location},
                    ))

                return ModuleResult(findings=findings)
    except Exception:
        pass

    # 2. HTML fallback
    try:
        resp = await client.get(
            profile_url,
            headers={"Accept-Language": "en-US,en;q=0.9"},
            timeout=6.0,
            follow_redirects=True,
        )
        if resp.status_code == 200:
            text = resp.text
            # Try JSON-LD
            jld_m = re.search(r'type="application/ld\+json"[^>]*>(.*?)</script>', text, re.DOTALL)
            if jld_m:
                import json
                try:
                    jld = json.loads(jld_m.group(1))
                    if isinstance(jld, list):
                        jld = jld[0]
                    name = jld.get("name") or ""
                    desc = jld.get("description") or ""
                    if name:
                        findings.append(Finding(
                            kind="account", source="pinterest_deep",
                            title="Pinterest: " + name,
                            url=profile_url,
                            snippet="name=" + name + " desc=" + desc[:50],
                            evidence="profile_page", tier=2,
                            data={"class": "account", "platform": "pinterest"},
                        ))
                except Exception:
                    pass

            # OG meta
            og_m = re.search(r'property="og:title"[^>]*content="([^"]+)"', text)
            if og_m and not findings:
                og_name = og_m.group(1).replace(" on Pinterest", "").strip()
                findings.append(Finding(
                    kind="account", source="pinterest_deep",
                    title="Pinterest: " + og_name,
                    url=profile_url,
                    snippet="Pinterest profile found via OG tags",
                    evidence="profile_page", tier=2,
                    data={"class": "account", "platform": "pinterest"},
                ))
    except Exception as exc:
        if not findings:
            return ModuleResult(error="pinterest_deep: " + describe(exc))

    if not findings:
        return ModuleResult(error="pinterest_deep: no data found for @" + handle)
    return ModuleResult(findings=findings)
