"""Reddit deep v2 — trophy cabinet, subreddit history, top posts.

Reddit has a JSON API that's keyless!

  1. Reddit user profile JSON:
     GET https://www.reddit.com/user/{handle}/about.json
     Returns:
     - name, id (permanent!)
     - created_utc → account creation date!
     - comment_karma, link_karma
     - is_gold, is_mod, has_verified_email
     - subreddit (profile subreddit):
       - display_name_prefixed
       - public_description → bio!
       - banner_img, icon_img

  2. Reddit user trophies JSON:
     GET https://www.reddit.com/user/{handle}/trophies.json
     Returns: list of trophies
     Trophy names reveal activity:
     - "Reddit Premium", "Reddit Gold", "Gilding" → premium user
     - "{Year} Veteran" → joined that year!
     - "Inciteful Comment", etc.
     - "Verified Email"
     - "Beta Tester", "Moderator", etc.

  3. Reddit user posts (last 25):
     GET https://www.reddit.com/user/{handle}/submitted.json?limit=5
     Returns: posts with subreddits → interests!

  4. Reddit user comments:
     GET https://www.reddit.com/user/{handle}/comments.json?limit=5
     Returns: comments with subreddits → communities!
"""
from __future__ import annotations

import re
import time

from ..http import Client
from ..models import Finding, ModuleResult


async def reddit_deep2(client: Client, seed: str) -> ModuleResult:
    """Reddit deep v2: account creation date, trophies (year joined!), top subreddits."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="reddit_deep2: no handle")

    findings: list[Finding] = []

    # 1. Reddit user about.json
    try:
        about = await client.get_json(
            "https://www.reddit.com/user/" + handle + "/about.json",
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if isinstance(about, dict):
            data = about.get("data") or {}
            if data:
                created_utc = data.get("created_utc") or 0
                reddit_id = data.get("id") or ""
                comment_karma = data.get("comment_karma") or 0
                link_karma = data.get("link_karma") or 0
                is_mod = data.get("is_mod") or False
                subreddit = data.get("subreddit") or {}
                bio = subreddit.get("public_description") or "" if isinstance(subreddit, dict) else ""
                bio = bio.strip()

                # Format creation date
                created_str = ""
                if created_utc:
                    import datetime
                    dt = datetime.datetime.fromtimestamp(float(created_utc), tz=datetime.timezone.utc)
                    created_str = dt.strftime("%Y-%m-%d")

                title = "Reddit: u/" + handle
                if created_str:
                    title += " (joined " + created_str + ")"
                title += " [karma=" + str(comment_karma + link_karma) + "]"

                findings.append(Finding(
                    kind="account", source="reddit_deep2",
                    title=title,
                    url="https://www.reddit.com/user/" + handle,
                    snippet="Reddit: handle=" + handle
                            + (" created=" + created_str if created_str else "")
                            + " karma=" + str(comment_karma + link_karma)
                            + (" reddit_id=" + reddit_id if reddit_id else "")
                            + (" mod=yes" if is_mod else ""),
                    evidence="api_check", tier=1,
                    data={"class": "account", "platform": "reddit",
                          "value": handle,
                          "created": created_str,
                          "reddit_id": reddit_id},
                ))

                if bio:
                    findings.append(Finding(
                        kind="signal", source="reddit_deep2",
                        title="Reddit bio: " + bio[:60],
                        url="https://www.reddit.com/user/" + handle,
                        snippet="Reddit bio: " + bio[:100],
                        evidence="api_check", tier=2,
                        data={"class": "news", "value": "reddit_bio=" + bio[:60]},
                    ))

                    # Look for email in bio
                    email_m = re.search(r'[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}', bio)
                    if email_m:
                        email = email_m.group(0)
                        findings.append(Finding(
                            kind="identity", source="reddit_deep2",
                            title="Reddit bio email: " + email,
                            url="https://www.reddit.com/user/" + handle,
                            snippet="Reddit: bio_email=" + email,
                            evidence="page_check", tier=1,
                            data={"class": "email", "value": email},
                            emit_lead={"kind": "email", "value": email},
                        ))
    except Exception:
        pass

    # 2. Reddit user trophies (find veteran year!)
    try:
        trophies = await client.get_json(
            "https://www.reddit.com/user/" + handle + "/trophies.json",
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if isinstance(trophies, dict):
            data = trophies.get("data") or {}
            trophy_list = data.get("trophies") or []

            veteran_trophy = None
            for trophy_wrap in trophy_list:
                trophy = trophy_wrap.get("data") or {}
                name = trophy.get("name") or ""
                if "Veteran" in name or "veteran" in name:
                    veteran_trophy = name
                    break

            if veteran_trophy:
                year_m = re.search(r'(\d{4})', veteran_trophy)
                if year_m:
                    findings.append(Finding(
                        kind="signal", source="reddit_deep2",
                        title="Reddit veteran since: " + year_m.group(1) + " (@" + handle + ")",
                        url="https://www.reddit.com/user/" + handle,
                        snippet="Reddit trophy: " + veteran_trophy,
                        evidence="api_check", tier=2,
                        data={"class": "news",
                              "value": "reddit_veteran_year=" + year_m.group(1)},
                    ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="reddit_deep2: no data for u/" + handle)
    return ModuleResult(findings=findings)
