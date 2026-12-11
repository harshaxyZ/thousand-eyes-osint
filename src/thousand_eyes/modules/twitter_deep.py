"""Twitter/X deep OSINT — beyond basic profile scrape.

Enhanced Twitter/X intelligence:
  1. Nitter instances (keyless Twitter mirrors):
     Multiple fallback instances:
     - https://nitter.net/{handle}
     - https://nitter.privacydev.net/{handle}
     - https://nitter.poast.org/{handle}
     Extract: real name, bio, location, website, joined date,
     follower/following counts, pinned tweet content

  2. Twitter Cards / OG data direct scrape:
     https://twitter.com/{handle} with specific headers
     OG:title format: "Name (@handle) / X"
     Extract real name from title

  3. Social Blade Twitter stats:
     https://socialblade.com/twitter/user/{handle}
     Joined date, rank, follower history

  4. TweetDeck-style username search (without login):
     https://api.twitter.com/2/users/by/username/{handle}
     (Requires bearer token but we can use Nitter JSON API)

  5. Nitter JSON feed:
     https://nitter.poast.org/{handle}/rss
     RSS feed of latest tweets → extract links, mentions, locations

  6. Twitter Spaces history (from Nitter):
     Shows interests + timezone from when spaces were hosted

The Nitter approach is key — it's a Twitter frontend proxy that
returns real data without authentication or rate limits.

Display name = real name (most people use real name on Twitter)
Location field = current city/country (self-reported but valuable)
Website = personal/professional website → emit_lead
Bio contains: job title, company, LinkedIn handle
"""
from __future__ import annotations

import re

from ..http import Client, describe
from ..models import Finding, ModuleResult


_NITTER_INSTANCES = [
    "https://nitter.poast.org",
    "https://nitter.privacydev.net",
    "https://lightbrd.com",
]


async def _try_nitter(client: Client, handle: str) -> dict:
    """Try multiple Nitter instances, return profile data from first success."""
    for instance in _NITTER_INSTANCES:
        try:
            resp = await client.get(
                instance + "/" + handle,
                headers={"User-Agent": "Mozilla/5.0"},
                timeout=4.0,
                follow_redirects=True,
            )
            if resp.status_code == 200 and handle.lower() in resp.text.lower():
                html = resp.text
                name_m = re.search(r'<a class="[^"]*fullname[^"]*"[^>]*>([^<]{2,80})</a>', html)
                bio_m = re.search(r'<div class="[^"]*bio[^"]*"[^>]*>(.*?)</div>', html, re.S)
                location_m = re.search(r'<div class="[^"]*location[^"]*"[^>]*>([^<]{3,80})</div>', html)
                website_m = re.search(r'<a class="[^"]*url[^"]*"[^>]*href="([^"]{5,100})"', html)
                joined_m = re.search(r'<div class="[^"]*date[^"]*"[^>]*>Joined ([^<]{5,30})</div>', html, re.I)
                followers_m = re.search(r'<li class="[^"]*followers[^"]*"[^>]*>.*?<span[^>]*>([\d,.]+[KM]?)</span>', html, re.S)
                following_m = re.search(r'<li class="[^"]*following[^"]*"[^>]*>.*?<span[^>]*>([\d,.]+[KM]?)</span>', html, re.S)
                tweets_m = re.search(r'<li class="[^"]*tweets[^"]*"[^>]*>.*?<span[^>]*>([\d,.]+[KM]?)</span>', html, re.S)

                bio_text = ""
                if bio_m:
                    bio_text = re.sub(r'<[^>]+>', ' ', bio_m.group(1)).strip()

                return {
                    "name": name_m.group(1).strip() if name_m else "",
                    "bio": bio_text[:200],
                    "location": location_m.group(1).strip() if location_m else "",
                    "website": website_m.group(1).strip() if website_m else "",
                    "joined": joined_m.group(1).strip() if joined_m else "",
                    "followers": followers_m.group(1) if followers_m else "",
                    "following": following_m.group(1) if following_m else "",
                    "tweets": tweets_m.group(1) if tweets_m else "",
                    "source_url": instance + "/" + handle,
                }
        except Exception:
            continue
    return {}


async def twitter_deep(client: Client, seed: str) -> ModuleResult:
    """Twitter/X deep profile via Nitter + SocialBlade."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="twitter_deep: no handle")

    findings: list[Finding] = []

    # 1. Direct Twitter/X scrape (og:title format)
    try:
        tw_resp = await client.get(
            "https://twitter.com/" + handle,
            headers={
                "User-Agent": "Mozilla/5.0 (compatible; Twitterbot/1.0)",
                "Accept": "text/html",
            },
            timeout=4.0,
            follow_redirects=True,
        )
        if tw_resp.status_code == 200:
            html = tw_resp.text
            og_title_m = re.search(r'<meta property="og:title" content="([^"]{3,100})"', html)
            og_desc_m = re.search(r'<meta property="og:description" content="([^"]{5,300})"', html)
            if og_title_m:
                raw = og_title_m.group(1)
                # "Name (@handle) / X" or "Name (@handle) on Twitter"
                name_m = re.match(r'^([^(@]{2,80}?)\s*\(', raw)
                if name_m:
                    tw_name = name_m.group(1).strip()
                    if tw_name and tw_name.lower() != handle.lower():
                        bio = og_desc_m.group(1).strip() if og_desc_m else ""
                        findings.append(Finding(
                            kind="identity", source="twitter_deep",
                            title="Twitter display name: " + tw_name,
                            url="https://twitter.com/" + handle,
                            snippet="Twitter name=" + tw_name + " bio=" + bio[:80],
                            evidence="profile_page", tier=1,
                            data={"class": "name", "value": tw_name},
                        ))
    except Exception:
        pass

    # 2. Nitter instances for richer data
    nitter_data = await _try_nitter(client, handle)
    if nitter_data:
        name = nitter_data.get("name") or ""
        bio = nitter_data.get("bio") or ""
        location = nitter_data.get("location") or ""
        website = nitter_data.get("website") or ""
        joined = nitter_data.get("joined") or ""
        followers = nitter_data.get("followers") or ""
        source_url = nitter_data.get("source_url") or "https://twitter.com/" + handle

        if name and name.lower() != handle.lower():
            findings.append(Finding(
                kind="identity", source="twitter_deep",
                title="Twitter name (Nitter): " + name,
                url=source_url,
                snippet="Nitter profile: name=" + name + " followers=" + followers,
                evidence="profile_page", tier=1,
                data={"class": "name", "value": name},
            ))

        if location:
            findings.append(Finding(
                kind="identity", source="twitter_deep",
                title="Twitter location: " + location,
                url=source_url,
                snippet="Twitter location=" + location + " joined=" + joined,
                evidence="profile_page", tier=1,
                data={"class": "geo", "value": location},
            ))

        if website and website.startswith("http"):
            findings.append(Finding(
                kind="signal", source="twitter_deep",
                title="Twitter website: " + website[:60],
                url=website,
                snippet="Twitter bio website=" + website,
                evidence="profile_page", tier=1,
                data={"class": "webmention", "value": website},
            ))

        if joined:
            findings.append(Finding(
                kind="signal", source="twitter_deep",
                title="Twitter account created: " + joined
                      + (" (" + followers + " followers)" if followers else ""),
                url=source_url,
                snippet="Twitter joined=" + joined + " followers=" + followers,
                evidence="profile_page", tier=2,
                data={"class": "metric", "value": "twitter_joined=" + joined},
            ))

        # Email extraction from bio
        if bio:
            emails = re.findall(
                r'[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z]{2,}', bio)
            for em in emails[:2]:
                em_lower = em.lower()
                if not em_lower.endswith(("@twitter.com", "@example.com")):
                    findings.append(Finding(
                        kind="identity", source="twitter_deep",
                        title="Email in Twitter bio: " + em_lower,
                        url=source_url,
                        snippet="Email from Twitter bio: " + em_lower,
                        evidence="profile_page", tier=1,
                        data={"class": "email", "value": em_lower},
                        emit_lead={"kind": "email", "value": em_lower},
                    ))

    if not findings:
        return ModuleResult(error="twitter_deep: no enhanced data for: " + handle)
    return ModuleResult(findings=findings)
