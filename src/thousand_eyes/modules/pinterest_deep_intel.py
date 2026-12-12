"""Pinterest deep intelligence — extract full profile data from Pinterest.

Pinterest shows real name, bio, follower/following counts via og: tags and
their internal JSON data embedded in <script> tags.
"""
from __future__ import annotations
import re
import json

from ..http import Client
from ..models import Finding, ModuleResult


def _extract_pinterest_data(html: str) -> dict:
    """Extract Pinterest profile data from embedded JSON."""
    result = {}
    # Pinterest embeds data in a <script id="__PWS_INITIAL_PROPS__"> or
    # a <script> tag with window.__INITIAL_STATE__
    for pattern in [
        r'<script id="__PWS_INITIAL_PROPS__"[^>]*>(\{.*?\})</script>',
        r'window\.__INITIAL_STATE__\s*=\s*(\{.*?\});',
        r'"user":\s*\{[^}]*"full_name"\s*:\s*"([^"]+)"',
    ]:
        m = re.search(pattern, html, re.DOTALL)
        if m:
            if 'full_name' in pattern:
                result["full_name"] = m.group(1)
            else:
                try:
                    data = json.loads(m.group(1))
                    # Navigate into nested structure for user data
                    user = (data.get("initialReduxState", {})
                           .get("users", {})
                           .get("entities", {}))
                    if user:
                        for uid, udata in list(user.items())[:1]:
                            result["full_name"] = udata.get("full_name", "")
                            result["follower_count"] = udata.get("follower_count", 0)
                            result["following_count"] = udata.get("following_count", 0)
                            result["pin_count"] = udata.get("pin_count", 0)
                            result["bio"] = udata.get("about", "")
                            result["website"] = udata.get("website_url", "")
                        break
                except Exception:
                    pass
    return result


async def pinterest_deep_intel(client: Client, seed: str) -> ModuleResult:
    """Pinterest: handle → real name + follower count + boards + bio."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="pinterest_deep_intel: no handle")

    findings: list[Finding] = []
    url = f"https://www.pinterest.com/{handle}/"

    try:
        resp = await client.get(
            url,
            headers={
                "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                              "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Safari/537.36",
                "Accept-Language": "en-US,en;q=0.9",
            },
        )
        if resp.status_code == 404:
            return ModuleResult(error=f"pinterest_deep_intel: @{handle} not found")
        if resp.status_code == 200:
            html = resp.text

            # Method 1: og:title — "Name on Pinterest"
            og_title_m = re.search(
                r'<meta[^>]+property=["\']og:title["\'][^>]+content=["\']([^"\']+)["\']',
                html, re.IGNORECASE)
            if not og_title_m:
                og_title_m = re.search(
                    r'<meta[^>]+content=["\']([^"\']+)["\'][^>]+property=["\']og:title["\']',
                    html, re.IGNORECASE)

            og_desc_m = re.search(
                r'<meta[^>]+property=["\']og:description["\'][^>]+content=["\']([^"\']+)["\']',
                html, re.IGNORECASE)

            real_name = ""
            bio = ""

            if og_title_m:
                raw = og_title_m.group(1).strip()
                # "Name | Pinterest" or "Name on Pinterest"
                raw = re.sub(r'\s*[\|]\s*Pinterest.*$', '', raw, flags=re.IGNORECASE)
                raw = re.sub(r'\s+on\s+Pinterest.*$', '', raw, flags=re.IGNORECASE)
                raw = raw.strip()
                if raw and raw.lower() != handle.lower():
                    real_name = raw

            if og_desc_m:
                bio = og_desc_m.group(1).strip()[:100]

            # Method 2: embedded JSON (more detailed)
            pdata = _extract_pinterest_data(html)
            if pdata.get("full_name"):
                real_name = real_name or pdata["full_name"]

            # Method 3: JSON-LD schema
            jsonld_m = re.search(r'<script[^>]+type=["\']application/ld\+json["\'][^>]*>(.*?)</script>',
                                  html, re.DOTALL | re.IGNORECASE)
            if jsonld_m:
                try:
                    ld = json.loads(jsonld_m.group(1))
                    if isinstance(ld, dict):
                        real_name = real_name or ld.get("name", "")
                        bio = bio or ld.get("description", "")[:100]
                except Exception:
                    pass

            if real_name:
                snippet_parts = [f"name={real_name}"]
                if pdata.get("follower_count"):
                    snippet_parts.append(f"followers={pdata['follower_count']}")
                if pdata.get("pin_count"):
                    snippet_parts.append(f"pins={pdata['pin_count']}")
                if bio and len(bio) > 5:
                    snippet_parts.append(f"bio={bio[:60]}")

                findings.append(Finding(
                    kind="identity", source="pinterest_deep_intel",
                    title=f"Pinterest: @{handle} → {real_name}",
                    url=url,
                    snippet="Pinterest: " + " | ".join(snippet_parts),
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "pinterest",
                          "value": handle, "real_name": real_name,
                          "follower_count": pdata.get("follower_count", 0),
                          "pin_count": pdata.get("pin_count", 0),
                          "bio": bio,
                          "website": pdata.get("website", "")},
                ))

                # Emit website as domain lead
                if pdata.get("website"):
                    findings.append(Finding(
                        kind="signal", source="pinterest_deep_intel",
                        title=f"Pinterest website link: {pdata['website']}",
                        url=pdata["website"],
                        snippet=f"Pinterest @{handle} links to {pdata['website']}",
                        evidence="page_check", tier=2,
                        data={"class": "webmention", "value": pdata["website"]},
                        emit_lead={"kind": "url", "value": pdata["website"]},
                    ))
            elif resp.status_code == 200:
                # Account exists but no name found
                findings.append(Finding(
                    kind="account", source="pinterest_deep_intel",
                    title=f"Pinterest: @{handle} — account exists",
                    url=url,
                    snippet=f"Pinterest account @{handle} exists (profile is set to private or no display name)",
                    evidence="page_check", tier=2,
                    data={"class": "account", "platform": "pinterest", "value": handle},
                ))
    except Exception:
        pass

    # Pinterest API v3 (no auth required for public)
    if not findings:
        try:
            api_resp = await client.get(
                f"https://www.pinterest.com/resource/UserResource/get/?source_url=/{handle}/&data=%7B%22options%22%3A%7B%22username%22%3A%22{handle}%22%7D%7D",
                headers={"User-Agent": "Mozilla/5.0", "X-Requested-With": "XMLHttpRequest"},
            )
            if api_resp.status_code == 200:
                api_data = api_resp.json()
                user_data = (api_data.get("resource_response", {})
                            .get("data", {}))
                if user_data:
                    real_name = user_data.get("full_name", "")
                    follower_count = user_data.get("follower_count", 0)
                    if real_name:
                        findings.append(Finding(
                            kind="identity", source="pinterest_deep_intel",
                            title=f"Pinterest API: @{handle} → {real_name}",
                            url=url,
                            snippet=f"Pinterest: handle={handle} name={real_name} followers={follower_count}",
                            evidence="page_check", tier=1,
                            data={"class": "identity", "platform": "pinterest",
                                  "value": handle, "real_name": real_name,
                                  "follower_count": follower_count},
                        ))
        except Exception:
            pass

    if not findings:
        return ModuleResult(error=f"pinterest_deep_intel: no data for @{handle}")
    return ModuleResult(findings=findings)
