"""Product Hunt profile OSINT.

  1. GET https://www.producthunt.com/@{handle}
     og:title: "{Name} - Product Hunt"
     og:description: tagline, number of products made
  2. GET https://www.producthunt.com/stories/{handle}
     Stories / blog posts from the user
  3. GET https://api.producthunt.com/v1/users/{handle}
     Unofficial keyless endpoint (may work)
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


async def producthunt_intel(client: Client, seed: str) -> ModuleResult:
    """Product Hunt profile scraper — founder presence + product launch history."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="producthunt_intel: empty handle")

    findings: list[Finding] = []
    headers = {
        "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                      "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Safari/537.36",
        "Accept-Language": "en-US,en;q=0.9",
    }

    def extract_og(html: str, prop: str) -> str:
        m = re.search(
            r'<meta[^>]+property=["\']og:' + prop + r'["\'][^>]+content=["\']([^"\']{1,500})["\']',
            html,
        )
        if not m:
            m = re.search(
                r'<meta[^>]+content=["\']([^"\']{1,500})["\'][^>]+property=["\']og:' + prop + r'["\']',
                html,
            )
        return m.group(1).strip() if m else ""

    # 1. Product Hunt profile page
    ph_url = "https://www.producthunt.com/@" + handle
    try:
        resp = await client.get(ph_url, headers=headers, follow_redirects=True)
        if resp.status_code == 200:
            html = resp.text
            og_title = extract_og(html, "title")
            og_desc = extract_og(html, "description")

            # Title: "Name - Product Hunt" or "Name (@handle) | Product Hunt"
            if og_title and ("product hunt" in og_title.lower() or " - " in og_title):
                name = re.sub(r'\s*[-|]\s*Product Hunt.*$', '', og_title, flags=re.I).strip()
                name = re.split(r'\(@', name)[0].strip()
                if name and len(name) > 1:
                    findings.append(Finding(
                        kind="account", source="producthunt_intel",
                        title="Product Hunt profile: " + name,
                        url=ph_url,
                        snippet="og:title: " + og_title,
                        evidence="profile_page", tier=2,
                        data={"class": "real_name", "value": name},
                    ))

            if og_desc and len(og_desc) > 5:
                # Extract product count
                prod_m = re.search(r'(\d+)\s+products?\s+made', og_desc, re.I)
                if prod_m:
                    findings.append(Finding(
                        kind="signal", source="producthunt_intel",
                        title="Products launched: " + prod_m.group(0),
                        url=ph_url,
                        snippet=og_desc[:200],
                        evidence="profile_page", tier=2,
                        data={"class": "metric", "value": prod_m.group(0)},
                    ))
                else:
                    findings.append(Finding(
                        kind="signal", source="producthunt_intel",
                        title="Product Hunt bio: " + og_desc[:60],
                        url=ph_url,
                        snippet=og_desc[:200],
                        evidence="profile_page", tier=3,
                        data={"class": "bio", "value": og_desc[:200]},
                    ))

            # Website link from bio
            website_m = re.search(r'"website"\s*:\s*"(https?://[^"]{5,100})"', html)
            if website_m:
                findings.append(Finding(
                    kind="signal", source="producthunt_intel",
                    title="Product Hunt website: " + website_m.group(1),
                    url=website_m.group(1),
                    snippet="Website linked on Product Hunt profile",
                    evidence="bio_link", tier=2,
                    data={"class": "url", "value": website_m.group(1)},
                ))

            # Twitter link from bio
            twitter_m = re.search(r'"twitterUsername"\s*:\s*"([^"]{2,50})"', html)
            if twitter_m:
                tw_handle = twitter_m.group(1)
                findings.append(Finding(
                    kind="signal", source="producthunt_intel",
                    title="Twitter: @" + tw_handle,
                    url="https://twitter.com/" + tw_handle,
                    snippet="Twitter linked on Product Hunt profile",
                    evidence="bio_link", tier=2,
                    data={"class": "account", "platform": "twitter", "value": tw_handle},
                    emit_lead={"kind": "handle", "value": tw_handle},
                ))
    except Exception:
        pass

    # 2. Product Hunt stories/blog
    stories_url = "https://www.producthunt.com/stories/" + handle
    try:
        resp = await client.get(stories_url, headers=headers, follow_redirects=True)
        if resp.status_code == 200:
            html = resp.text
            # Count story posts
            post_count = len(re.findall(r'class="[^"]*story[^"]*"', html))
            if post_count > 0:
                findings.append(Finding(
                    kind="signal", source="producthunt_intel",
                    title="Product Hunt stories by: " + handle,
                    url=stories_url,
                    snippet="Found ~" + str(post_count) + " story indicators on Product Hunt",
                    evidence="handle_only", tier=3,
                    data={"class": "metric", "value": str(post_count) + " stories"},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="producthunt_intel: no profile found for: " + handle)
    return ModuleResult(findings=findings)
