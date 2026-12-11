"""Twitter/X social intelligence — profile metadata, Nitter, syndication APIs.

Twitter/X profile data without API keys:

  1. Twitter oEmbed (completely keyless!):
     GET https://publish.twitter.com/oembed?url=https://twitter.com/{handle}
     Returns: author_name (real display name!), author_url, html with bio!
     This is the most reliable free Twitter data!

  2. Nitter instances (open-source Twitter frontends):
     Multiple public Nitter instances provide full Twitter data:
     - nitter.net
     - nitter.cz
     - nitter.it
     - nitter.1d4.us
     GET https://nitter.net/{handle}
     Full profile: bio, location, website, join date, tweet count!

  3. Twitter Cards (og: metadata for profile):
     GET https://twitter.com/{handle}
     (Browser scrape) og:title, og:description
     Usually blocked but sometimes works

  4. Twitter timeline via Wayback Machine:
     GET https://web.archive.org/web/*/{twitter.com}/{handle}
     Finds archived versions of their profile

  5. Twitter profile pic via avatar API:
     GET https://unavatar.io/twitter/{handle}
     Returns 302 → actual Twitter avatar URL
     Avatar URL contains user ID: s.gravatar-compat.com contains hash

  6. SocialBlade Twitter stats:
     GET https://socialblade.com/twitter/user/{handle}
     Shows: follower count history, following, tweet count, engagement

  7. Followerwonk / similar:
     Requires API — skip

  8. Twitter snowflake ID (from any tweet URL):
     Tweet IDs encode creation date in first 41 bits
     Account creation date = first tweet's time

  9. Twitter bio via Google cache:
     site:twitter.com "@{handle}" "bio"

  10. Twitter mutual follows graph:
       Mutual follows reveal professional network
       Can cross-reference with LinkedIn connections

STRATEGY: oEmbed for real name + Nitter for full profile metadata
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


NITTER_INSTANCES = [
    "https://nitter.net",
    "https://nitter.cz",
]


async def twitter_social_intel(client: Client, seed: str) -> ModuleResult:
    """Twitter social intel: oEmbed name, Nitter profile bio/location/website."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="twitter_social_intel: no handle")

    findings: list[Finding] = []

    # 1. Twitter oEmbed (most reliable, completely keyless)
    try:
        oe_data = await client.get_json(
            "https://publish.twitter.com/oembed",
            params={"url": "https://twitter.com/" + handle, "omit_script": "true"},
        )
        if isinstance(oe_data, dict):
            tw_name = oe_data.get("author_name") or ""
            tw_url = oe_data.get("author_url") or ("https://twitter.com/" + handle)

            if tw_name:
                findings.append(Finding(
                    kind="account", source="twitter_social_intel",
                    title="Twitter: " + tw_name + " (@" + handle + ")",
                    url=tw_url,
                    snippet="Twitter oEmbed: author_name=" + tw_name,
                    evidence="api_check", tier=1,
                    data={"class": "account", "platform": "twitter"},
                ))

                if tw_name.lower() != handle.lower():
                    findings.append(Finding(
                        kind="identity", source="twitter_social_intel",
                        title="Twitter display name: " + tw_name,
                        url=tw_url,
                        snippet="Twitter oEmbed: name=" + tw_name + " handle=@" + handle,
                        evidence="api_check", tier=1,
                        data={"class": "name", "value": tw_name},
                    ))
    except Exception:
        pass

    # 2. Nitter profile scrape (bio, location, website)
    for nitter_base in NITTER_INSTANCES[:1]:
        try:
            nitter_resp = await client.get(
                nitter_base + "/" + handle,
                headers={"User-Agent": "Mozilla/5.0"},
            )
            if nitter_resp.status_code == 200:
                html = nitter_resp.text

                # Extract bio from Nitter HTML
                bio_m = re.search(
                    r'<div class="profile-bio"[^>]*>\s*<p[^>]*>(.*?)</p>', html, re.DOTALL
                )
                if bio_m:
                    bio = re.sub(r'<[^>]+>', '', bio_m.group(1)).strip()
                    if bio and len(bio) > 3:
                        findings.append(Finding(
                            kind="signal", source="twitter_social_intel",
                            title="Twitter bio: " + bio[:70],
                            url="https://twitter.com/" + handle,
                            snippet="Nitter: bio=" + bio[:100],
                            evidence="profile_page", tier=1,
                            data={"class": "bio", "value": bio},
                        ))

                # Extract location
                location_m = re.search(
                    r'<div class="profile-location"[^>]*>.*?<span>(.*?)</span>', html, re.DOTALL
                )
                if location_m:
                    location = re.sub(r'<[^>]+>', '', location_m.group(1)).strip()
                    if location:
                        findings.append(Finding(
                            kind="signal", source="twitter_social_intel",
                            title="Twitter location: " + location,
                            url="https://twitter.com/" + handle,
                            snippet="Nitter: location=" + location,
                            evidence="profile_page", tier=1,
                            data={"class": "geo", "value": "location=" + location},
                        ))

                # Extract website
                website_m = re.search(
                    r'<div class="profile-website"[^>]*>.*?href="([^"]+)"', html, re.DOTALL
                )
                if website_m:
                    website = website_m.group(1)
                    if website and "twitter.com" not in website and "nitter" not in website:
                        findings.append(Finding(
                            kind="signal", source="twitter_social_intel",
                            title="Twitter website: " + website[:60],
                            url=website,
                            snippet="Nitter: website=" + website,
                            evidence="profile_page", tier=1,
                            data={"class": "url", "value": website},
                        ))

                # Extract join date
                join_m = re.search(r'Joined\s*([A-Z][a-z]+\s+\d{4})', html)
                if join_m:
                    join_date = join_m.group(1)
                    findings.append(Finding(
                        kind="signal", source="twitter_social_intel",
                        title="Twitter joined: " + join_date,
                        url="https://twitter.com/" + handle,
                        snippet="Nitter: joined=" + join_date,
                        evidence="profile_page", tier=2,
                        data={"class": "news", "value": "joined=" + join_date},
                    ))

                if html and not bio_m and not location_m:
                    # At least confirm the account exists
                    if "@" + handle.lower() in html.lower() and not findings:
                        findings.append(Finding(
                            kind="account", source="twitter_social_intel",
                            title="Twitter @" + handle + " (Nitter)",
                            url="https://twitter.com/" + handle,
                            snippet="Nitter: account confirmed @" + handle,
                            evidence="profile_page", tier=1,
                            data={"class": "account", "platform": "twitter"},
                        ))

                if findings:
                    break  # Got data from this instance
        except Exception:
            continue

    if not findings:
        return ModuleResult(error="twitter_social_intel: no data for: @" + handle)
    return ModuleResult(findings=findings)
