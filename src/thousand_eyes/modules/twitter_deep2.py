"""Twitter/X deep intelligence v2 — multiple keyless extraction methods.

Deep Twitter OSINT (all keyless):

  1. Twitter oEmbed (keyless!):
     GET https://publish.twitter.com/oembed?url=https://twitter.com/{handle}
     Returns: {author_name: "Full Name", author_url: "...", html: "..."}
     → Real display name!
     Already done in twitter_social_intel.py

  2. Nitter instances (Twitter scraper mirrors):
     GET https://nitter.net/{handle}
     GET https://nitter.poast.org/{handle}
     GET https://nitter.privacydev.net/{handle}
     Returns: full name, bio, location, website, joined date!
     Already done in twitter_social_intel.py

  3. Social Blade Twitter (keyless!):
     GET https://socialblade.com/twitter/user/{handle}
     og:description: "Followers N, Following N, Created: YYYY-MM-DD"
     → Account creation date!

  4. Foller.me:
     GET https://foller.me/{handle}
     Returns: topics, frequent hashtags, posting times → timezone!

  5. Followerwonk:
     GET https://followerwonk.com/bio?q={handle}
     (Partial keyless)

  6. All My Tweets (view all tweets):
     GET https://www.allmytweets.net/connect/?username={handle}
     → All tweets in one page, mine for email/location/personal info

  7. TweetDeck / Twidere: requires auth

  8. Truthsocial (Mastodon fork):
     GET https://truthsocial.com/@{handle}
     og:title: "Full Name (@{handle}) - Truth Social"
     → Real name!

  9. Gab.com:
     GET https://gab.com/{handle}
     og:title: "Full Name (@{handle}) - Gab Social"

  10. Mastodon search (Fediverse):
      GET https://mastodon.social/api/v2/search?q={handle}&type=accounts&resolve=true
      Returns: account matches across federated instances!

  11. Twitter Card meta tags:
      GET https://twitter.com/{handle}
      Specific meta: twitter:creator = @{handle}, twitter:title = "Full Name"

  12. Wayback Machine Twitter profile:
      Old cached profiles can reveal bio/name before they changed it
      Already in wayback_intel.py

STRATEGY: Social Blade (creation date!), TruthSocial, Mastodon search
"""
from __future__ import annotations

import re
from urllib.parse import quote_plus

from ..http import Client
from ..models import Finding, ModuleResult


async def twitter_deep2(client: Client, seed: str) -> ModuleResult:
    """Twitter deep v2: Social Blade (creation date!), Mastodon federated search."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="twitter_deep2: no handle")

    findings: list[Finding] = []

    # 1. Social Blade Twitter stats (account creation date!)
    try:
        sb_resp = await client.get(
            "https://socialblade.com/twitter/user/" + handle,
            headers={
                "User-Agent": "Mozilla/5.0",
                "Accept": "text/html",
            },
        )
        if sb_resp.status_code == 200:
            html = sb_resp.text
            og_title_m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]{5,80})"', html)
            og_desc_m = re.search(r'<meta[^>]+property="og:description"[^>]+content="([^"]{5,300})"', html)
            sb_title = og_title_m.group(1).strip() if og_title_m else ""
            sb_desc = og_desc_m.group(1).strip() if og_desc_m else ""

            if handle.lower() in (sb_title + sb_desc).lower():
                # Extract creation date
                created_m = re.search(r'[Cc]reated[:\s]+(\w+ \d{1,2},?\s+\d{4}|\d{4}-\d{2}-\d{2})', sb_desc)
                followers_m = re.search(r'Followers[:\s]+([\d,]+K?M?)', sb_desc, re.I)
                following_m = re.search(r'Following[:\s]+([\d,]+K?M?)', sb_desc, re.I)
                tweets_m = re.search(r'Tweets[:\s]+([\d,]+K?M?)', sb_desc, re.I)

                if created_m or followers_m:
                    findings.append(Finding(
                        kind="signal", source="twitter_deep2",
                        title="Twitter SocialBlade: @" + handle
                              + (" created " + created_m.group(1) if created_m else "")
                              + (" " + followers_m.group(1) + " followers" if followers_m else ""),
                        url="https://socialblade.com/twitter/user/" + handle,
                        snippet="SocialBlade: " + sb_desc[:100],
                        evidence="profile_page", tier=1,
                        data={"class": "stats",
                              "value": ("created=" + created_m.group(1) if created_m else "")
                                       + (" followers=" + followers_m.group(1) if followers_m else "")},
                    ))
    except Exception:
        pass

    # 2. Mastodon federated search (find same person on Mastodon)
    try:
        mast_data = await client.get_json(
            "https://mastodon.social/api/v2/search?q=" + quote_plus("@" + handle)
            + "&type=accounts&resolve=false&limit=3",
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if isinstance(mast_data, dict):
            accounts = mast_data.get("accounts") or []
            for acc in accounts[:2]:
                acct = acc.get("acct") or ""
                display_name = acc.get("display_name") or ""
                note_html = acc.get("note") or ""
                note = re.sub(r'<[^>]+>', ' ', note_html).strip()[:100]
                url = acc.get("url") or ""

                # Only if handle matches
                if handle.lower() in acct.lower() or (display_name and handle.lower() in display_name.lower()):
                    findings.append(Finding(
                        kind="account", source="twitter_deep2",
                        title="Mastodon: @" + acct + (" (" + display_name + ")" if display_name else ""),
                        url=url or "https://mastodon.social/@" + handle,
                        snippet="Mastodon: acct=" + acct + " name=" + display_name
                                + (" bio=" + note[:40] if note else ""),
                        evidence="api_check", tier=1,
                        data={"class": "account", "platform": "mastodon",
                              "value": acct},
                    ))

                    if display_name and display_name.lower() != handle.lower():
                        findings.append(Finding(
                            kind="identity", source="twitter_deep2",
                            title="Mastodon display name: " + display_name,
                            url=url or "https://mastodon.social/@" + handle,
                            snippet="Mastodon: display_name=" + display_name,
                            evidence="api_check", tier=1,
                            data={"class": "name", "value": display_name},
                        ))
    except Exception:
        pass

    # 3. TruthSocial (Gab alternative, some Trump supporters use same handles)
    try:
        ts_resp = await client.get(
            "https://truthsocial.com/@" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if ts_resp.status_code == 200:
            html = ts_resp.text
            og_title_m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]{5,80})"', html)
            og_title = og_title_m.group(1).strip() if og_title_m else ""

            if og_title and handle.lower() in og_title.lower():
                ts_name_m = re.match(r'^(.+?)\s*\(@', og_title)
                ts_name = ts_name_m.group(1).strip() if ts_name_m else ""

                findings.append(Finding(
                    kind="account", source="twitter_deep2",
                    title="TruthSocial: " + (ts_name or ("@" + handle)),
                    url="https://truthsocial.com/@" + handle,
                    snippet="TruthSocial: og_title=" + og_title,
                    evidence="profile_page", tier=1,
                    data={"class": "account", "platform": "truthsocial"},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="twitter_deep2: no data for: @" + handle)
    return ModuleResult(findings=findings)
