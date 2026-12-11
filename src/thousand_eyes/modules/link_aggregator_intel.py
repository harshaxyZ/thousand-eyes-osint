"""Link aggregator intel — bio link pages (Linktree, Carrd, Beacons, etc.)

Bio link aggregators are GOLD for OSINT — they're explicitly designed to list
all of a person's social profiles in one place!

Sources:
  1. Linktree:
     GET https://linktr.ee/{handle}
     og:image: https://ugc.production.linktr.ee/backgrounds/{id}...
     JSON embed in page: window.pageProps has all links!
     Returns: list of all linked accounts (Twitter, Instagram, TikTok, etc.)
     Already partially done in dossier_deep.py — this goes deeper

  2. Carrd.co:
     GET https://{handle}.carrd.co
     Scrape for social links

  3. Beacons.ai:
     GET https://beacons.ai/{handle}
     JSON: window.__NEXT_DATA__ has profile + all links!

  4. Bio.link:
     GET https://bio.link/{handle}
     og:description: has links listed

  5. Linkpop (Shopify):
     GET https://linkpop.com/{handle}

  6. Stan.store:
     GET https://stan.store/{handle}

  7. Campsite.bio:
     GET https://campsite.bio/{handle}

  8. Milkshake:
     GET https://{handle}.milkshake.app

  9. Lnk.bio:
     GET https://lnk.bio/{handle}
     Returns: og: tags with links

  10. Manylink:
      GET https://manylink.co/@{handle}

STRATEGY: Beacons.ai (JSON __NEXT_DATA__!), Linktree deep parse, Carrd.co scrape
"""
from __future__ import annotations

import json
import re

from ..http import Client
from ..models import Finding, ModuleResult


def _extract_links_from_html(html: str) -> list[str]:
    """Extract all external links from HTML."""
    return re.findall(r'href="(https?://[^"]+)"', html)


def _is_social_link(url: str) -> bool:
    """Check if URL is a social media profile link."""
    social_domains = [
        "twitter.com", "instagram.com", "tiktok.com", "youtube.com",
        "facebook.com", "linkedin.com", "github.com", "spotify.com",
        "soundcloud.com", "twitch.tv", "discord.gg", "telegram.me",
        "t.me", "snapchat.com", "pinterest.com", "medium.com",
        "substack.com", "patreon.com", "ko-fi.com", "buymeacoffee.com",
        "paypal.me", "venmo.com", "cash.app",
    ]
    return any(d in url for d in social_domains)


async def link_aggregator_intel(client: Client, seed: str) -> ModuleResult:
    """Link aggregator intel: Beacons.ai JSON, Carrd.co social links."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="link_aggregator_intel: no handle")

    findings: list[Finding] = []
    seen_urls: set[str] = set()

    # 1. Beacons.ai — JSON __NEXT_DATA__ has all links
    try:
        resp = await client.get(
            "https://beacons.ai/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if resp.status_code == 200:
            html = resp.text

            # Extract __NEXT_DATA__
            next_data_m = re.search(r'<script[^>]+id="__NEXT_DATA__"[^>]*>(\{.*?\})</script>', html, re.DOTALL)
            if next_data_m:
                try:
                    next_data = json.loads(next_data_m.group(1))
                    page_props = (next_data.get("props") or {}).get("pageProps") or {}
                    user = page_props.get("user") or {}
                    links = page_props.get("links") or []

                    display_name = user.get("displayName") or user.get("username") or ""
                    bio = user.get("bio") or ""

                    if display_name:
                        findings.append(Finding(
                            kind="identity", source="link_aggregator_intel",
                            title="Beacons.ai: @" + handle + " → " + display_name,
                            url="https://beacons.ai/" + handle,
                            snippet="Beacons.ai: handle=" + handle
                                    + " name=" + display_name
                                    + (" bio=" + bio[:40] if bio else ""),
                            evidence="page_check", tier=1,
                            data={"class": "identity",
                                  "value": "beacons_name=" + display_name},
                        ))

                    for link_item in links[:5]:
                        url = link_item.get("url") or ""
                        title = link_item.get("title") or ""
                        if url and url not in seen_urls and _is_social_link(url):
                            seen_urls.add(url)
                            findings.append(Finding(
                                kind="signal", source="link_aggregator_intel",
                                title="Beacons.ai link: " + (title[:30] or url[:40]),
                                url=url,
                                snippet="Beacons.ai: linked=" + url[:60],
                                evidence="page_check", tier=2,
                                data={"class": "account", "value": url[:60]},
                            ))
                except Exception:
                    pass

            # Fallback: og: tags
            if not findings:
                name_m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html, re.IGNORECASE)
                if name_m and handle.lower() not in name_m.group(1).lower():
                    display_name = name_m.group(1).replace(" | Beacons", "").strip()
                    findings.append(Finding(
                        kind="identity", source="link_aggregator_intel",
                        title="Beacons.ai: " + display_name,
                        url="https://beacons.ai/" + handle,
                        snippet="Beacons.ai: og_title=" + display_name,
                        evidence="page_check", tier=2,
                        data={"class": "identity", "value": "beacons_name=" + display_name},
                    ))
    except Exception:
        pass

    # 2. Carrd.co — often has social links
    try:
        resp2 = await client.get(
            "https://" + handle + ".carrd.co",
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if resp2.status_code == 200:
            html2 = resp2.text
            links = _extract_links_from_html(html2)
            social_links = [l for l in links if _is_social_link(l) and l not in seen_urls]

            if social_links:
                for url in social_links[:4]:
                    seen_urls.add(url)
                    # Identify platform
                    platform = "social"
                    for dom in ["twitter", "instagram", "tiktok", "github", "linkedin",
                                "youtube", "spotify", "soundcloud", "twitch"]:
                        if dom in url:
                            platform = dom
                            break

                    findings.append(Finding(
                        kind="signal", source="link_aggregator_intel",
                        title="Carrd.co link: " + platform + " → " + url[:50],
                        url=url,
                        snippet="Carrd.co: platform=" + platform + " url=" + url[:60],
                        evidence="page_check", tier=2,
                        data={"class": "account", "platform": platform,
                              "value": url[:60]},
                    ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="link_aggregator_intel: no bio-link pages for @" + handle)
    return ModuleResult(findings=findings)
