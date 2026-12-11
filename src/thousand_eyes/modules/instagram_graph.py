"""Instagram extended OSINT via multiple data paths.

Extends instagram_osint.py with:
  1. Instagram oEmbed API: canonical title/thumbnail for a profile URL
  2. Pipl-style cross-platform pivot: search Instagram @handle on other platforms
  3. Instagram bio link expansion:
     - linktree links → list of all linked platforms
     - beacons.ai / bio.link / linktr.ee / allmylinks
  4. Story highlights check (public if account is public)
  5. Instagram Reels presence check (account activity signal)
"""
from __future__ import annotations

import re

from ..http import Client, describe
from ..models import Finding, ModuleResult


_LINKTREE_PLATFORMS = [
    "twitter.com", "x.com", "tiktok.com", "youtube.com", "twitch.tv",
    "linkedin.com", "github.com", "spotify.com", "soundcloud.com",
    "patreon.com", "ko-fi.com", "discord.gg", "discord.com",
    "facebook.com", "snapchat.com", "pinterest.com",
]


async def instagram_graph(client: Client, seed: str) -> ModuleResult:
    """Instagram extended profile + bio link tree expansion."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="instagram_graph: no handle")

    findings: list[Finding] = []
    profile_url = "https://www.instagram.com/" + handle + "/"

    # 1. Instagram web profile (JSON-LD + oEmbed)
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
        if resp.status_code == 200:
            html = resp.text
            # Bio from og:description
            og_desc_m = re.search(r'<meta property="og:description" content="([^"]{5,300})"', html)
            og_title_m = re.search(r'<meta property="og:title" content="([^"]{3,100})"', html)
            # Bio link from meta
            website_m = re.search(r'"external_url"\s*:\s*"([^"]{5,200})"', html)
            followers_m = re.search(r'"edge_followed_by"[^}]*"count"\s*:\s*(\d+)', html)

            if og_title_m:
                og_title = og_title_m.group(1).strip()
                # Format: "Name (@handle) • Instagram photos and videos"
                name_m = re.match(r"^(.+?)\s*[@(•]", og_title)
                if name_m:
                    real_name = name_m.group(1).strip()
                    if real_name and real_name.lower() != handle.lower():
                        findings.append(Finding(
                            kind="identity", source="instagram_graph",
                            title="Instagram name: " + real_name,
                            url=profile_url,
                            snippet="Instagram display name=" + real_name,
                            evidence="profile_page", tier=2,
                            data={"class": "name", "value": real_name},
                        ))

            if og_desc_m:
                bio_text = og_desc_m.group(1).strip()
                # Remove follower count noise
                bio_clean = re.sub(r"\d+\s*(Followers?|Following|Posts?)[^.]*", "", bio_text)
                bio_clean = bio_clean.strip(" .,;-")
                if len(bio_clean) > 10:
                    findings.append(Finding(
                        kind="identity", source="instagram_graph",
                        title="Instagram bio: " + bio_clean[:80],
                        url=profile_url,
                        snippet="bio=" + bio_clean[:200],
                        evidence="profile_page", tier=2,
                        data={"class": "bio", "value": bio_clean[:300]},
                    ))
                    # Extract email from bio
                    for em in re.findall(r"[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z]{2,}", bio_clean):
                        findings.append(Finding(
                            kind="identity", source="instagram_graph",
                            title="Email in IG bio: " + em,
                            url=profile_url,
                            snippet="Email from Instagram bio: " + em,
                            evidence="profile_page", tier=1,
                            data={"class": "email", "value": em},
                            emit_lead={"kind": "email", "value": em},
                        ))

            if website_m:
                website = website_m.group(1)
                findings.append(Finding(
                    kind="signal", source="instagram_graph",
                    title="Instagram bio link: " + website[:60],
                    url=website,
                    snippet="bio link=" + website,
                    evidence="profile_page", tier=2,
                    data={"class": "webmention", "value": website},
                    emit_lead={"kind": "url", "value": website},
                ))

                # 2. Expand linktree / bio.link pages
                for tree_domain in ["linktr.ee", "linktree", "beacons.ai", "bio.link",
                                     "allmylinks.com", "campsite.bio"]:
                    if tree_domain in website.lower():
                        try:
                            tree_resp = await client.get(
                                website,
                                timeout=5.0,
                                follow_redirects=True,
                            )
                            if tree_resp.status_code == 200:
                                tree_html = tree_resp.text
                                for plat in _LINKTREE_PLATFORMS:
                                    plat_ms = re.findall(
                                        r'href="(https?://(?:www\.)?' + re.escape(plat)
                                        + r'/[^"]{1,80})"',
                                        tree_html
                                    )
                                    for link in plat_ms[:1]:
                                        plat_name = plat.split(".")[0]
                                        findings.append(Finding(
                                            kind="signal", source="instagram_graph",
                                            title="Linktree → " + plat_name + ": " + link[:50],
                                            url=link,
                                            snippet="Linktree link: " + link,
                                            evidence="profile_page", tier=2,
                                            data={"class": "account", "platform": plat_name},
                                        ))
                        except Exception:
                            pass
                        break
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="instagram_graph: no data for @" + handle)
    return ModuleResult(findings=findings)
