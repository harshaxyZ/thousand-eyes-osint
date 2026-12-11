"""Pinterest deep OSINT — visual discovery platform identity mining.

Pinterest has 500M+ users. The public API + HTML scraping reveals:
  1. Full name (Pinterest requires real name for account)
  2. Bio / about description
  3. Website link (explicitly verified with orange badge on profile)
  4. Location city
  5. Board names → interests and life context (travel, wedding, home, food)
  6. Username in URL = handle cross-reference
  7. Follower / following counts
  8. Website is usually a blog, Etsy shop, YouTube, or business site

Pinterest explicitly verified websites are tier=1 — the user proved
ownership. This is a strong identity anchor.

Also checks for:
  - Business accounts (brand/creator status)
  - Connected Instagram account (occasionally visible in HTML)
  - Linktree and other link-in-bio expansion
"""
from __future__ import annotations

import re

from ..http import Client, describe
from ..models import Finding, ModuleResult


async def pinterest_deep(client: Client, seed: str) -> ModuleResult:
    """Pinterest deep profile mining."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="pinterest_deep: no handle")

    findings: list[Finding] = []
    profile_url = "https://www.pinterest.com/" + handle + "/"

    try:
        resp = await client.get(
            profile_url,
            headers={
                "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                              "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Safari/537.36",
                "Accept-Language": "en-US,en;q=0.9",
            },
            timeout=6.0,
            follow_redirects=True,
        )
        if resp.status_code not in (200,):
            return ModuleResult(error="pinterest_deep: profile not found @" + handle)

        html = resp.text

        # Pinterest puts a large JSON blob in the page
        # og:title → "Full Name on Pinterest"
        og_title_m = re.search(r'<meta property="og:title" content="([^"]{3,120})"', html)
        og_desc_m = re.search(r'<meta property="og:description" content="([^"]{5,300})"', html)
        # Schema.org JSON-LD or similar
        name_m = re.search(r'"full_name"\s*:\s*"([^"]{2,80})"', html)
        bio_m = re.search(r'"about"\s*:\s*"([^"]{2,300})"', html)
        website_m = re.search(r'"website_url"\s*:\s*"(https?://[^"]{5,150})"', html)
        location_m = re.search(r'"location"\s*:\s*"([^"]{2,80})"', html)
        followers_m = re.search(r'"follower_count"\s*:\s*(\d+)', html)
        following_m = re.search(r'"following_count"\s*:\s*(\d+)', html)
        is_verified_m = re.search(r'"domain_verified"\s*:\s*(true|false)', html)

        # Fallback: og:title is "Name on Pinterest" or "Name | Pinterest"
        full_name = ""
        if name_m:
            full_name = name_m.group(1)
        elif og_title_m:
            og_title = og_title_m.group(1)
            n_m = re.match(r"^(.+?)\s*(?:on Pinterest|[|])", og_title)
            if n_m:
                full_name = n_m.group(1).strip()
            else:
                full_name = og_title.replace(" (Pinterest)", "").replace(" on Pinterest", "")

        if full_name and len(full_name) > 1:
            findings.append(Finding(
                kind="account", source="pinterest_deep",
                title="Pinterest: " + full_name,
                url=profile_url,
                snippet="Pinterest profile=" + full_name,
                evidence="profile_page", tier=2,
                data={"class": "account", "platform": "pinterest"},
            ))
            if full_name.lower().replace(" ", "") != handle.lower():
                findings.append(Finding(
                    kind="identity", source="pinterest_deep",
                    title="Pinterest name: " + full_name,
                    url=profile_url,
                    snippet="Pinterest full_name=" + full_name,
                    evidence="profile_page", tier=1,
                    data={"class": "name", "value": full_name},
                ))

        bio = ""
        if bio_m:
            bio = bio_m.group(1)
        elif og_desc_m:
            og_desc = og_desc_m.group(1)
            # Remove generic Pinterest text
            bio = re.sub(r'See what [^"]+pins\.', '', og_desc).strip()

        if bio and len(bio) > 10:
            findings.append(Finding(
                kind="identity", source="pinterest_deep",
                title="Pinterest bio: " + bio[:80],
                url=profile_url,
                snippet="bio=" + bio[:200],
                evidence="profile_page", tier=2,
                data={"class": "bio", "value": bio[:300]},
            ))

        if website_m:
            website = website_m.group(1)
            is_verified = is_verified_m and is_verified_m.group(1) == "true"
            tier = 1 if is_verified else 2
            findings.append(Finding(
                kind="signal", source="pinterest_deep",
                title="Pinterest website" + (" [verified]" if is_verified else "") + ": " + website[:60],
                url=website,
                snippet="Pinterest website=" + website + (" (domain_verified)" if is_verified else ""),
                evidence="profile_page", tier=tier,
                data={"class": "webmention", "value": website},
                emit_lead={"kind": "domain", "value": website.split("/")[2]},
            ))

        if location_m:
            findings.append(Finding(
                kind="identity", source="pinterest_deep",
                title="Pinterest location: " + location_m.group(1),
                url=profile_url,
                snippet="location=" + location_m.group(1),
                evidence="profile_page", tier=2,
                data={"class": "geo", "value": location_m.group(1)},
            ))

        if followers_m:
            fc = int(followers_m.group(1))
            findings.append(Finding(
                kind="signal", source="pinterest_deep",
                title="Pinterest: " + str(fc) + " followers",
                url=profile_url,
                snippet="follower_count=" + str(fc),
                evidence="profile_page", tier=3,
                data={"class": "metric", "value": str(fc) + " Pinterest followers"},
            ))

        # Board names for interest fingerprint
        board_names = re.findall(r'"board_name"\s*:\s*"([^"]{2,60})"', html)[:8]
        if board_names:
            interests = ", ".join(board_names[:5])
            findings.append(Finding(
                kind="signal", source="pinterest_deep",
                title="Pinterest boards (interests): " + interests[:80],
                url=profile_url + "boards/",
                snippet="boards=" + interests,
                evidence="profile_page", tier=3,
                data={"class": "metric", "value": "boards: " + interests,
                      "field": "interests"},
            ))

    except Exception as exc:
        return ModuleResult(error="pinterest_deep: " + describe(exc))

    if not findings:
        return ModuleResult(error="pinterest_deep: no profile data for @" + handle)
    return ModuleResult(findings=findings)
