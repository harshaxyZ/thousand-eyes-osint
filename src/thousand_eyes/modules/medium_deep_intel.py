"""Medium deep intelligence — blog authorship and social links.

Medium is a popular blog platform. Public profiles have rich OSINT data.

Sources:
  1. Medium profile (keyless!):
     GET https://medium.com/@{handle}
     Returns: og:title: "{Full Name} - Medium" ← REAL NAME!
     og:description: bio
     og:image: profile picture
     Also: JSON+LD with author data

  2. Medium API (keyless! — user detail):
     GET https://medium.com/@{handle}?format=json
     Returns JSON blob with user data:
     {
       "payload": {
         "user": {
           "name": "Full Name",
           "bio": "...",
           "twitterScreenName": "...", ← TWITTER!
           "websiteUrl": "..."
         }
       }
     }

  3. Medium by username:
     GET https://medium.com/u/{userId}
     (Requires knowing the userId first)

  4. Medium RSS (keyless!):
     GET https://medium.com/feed/@{handle}
     Returns: RSS feed with post titles, dates, links
     Full name in <author> element!

  5. Medium /api/users/{userId}/following (requires login) — SKIP

  6. Medium collections by author (keyless!):
     GET https://medium.com/@{handle}/latest

STRATEGY: og:title (real name!), ?format=json (twitter + website!), RSS feed (full name in author!)
"""
from __future__ import annotations

import json
import re

from ..http import Client
from ..models import Finding, ModuleResult


async def medium_deep_intel(client: Client, seed: str) -> ModuleResult:
    """Medium deep intel: profile (REAL NAME + twitter!), RSS (full name in author tag!)."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="medium_deep_intel: no handle")

    findings: list[Finding] = []

    # 1. Medium profile og:title + JSON format endpoint
    try:
        med_resp = await client.get(
            "https://medium.com/@" + handle,
            headers={"User-Agent": "Mozilla/5.0",
                     "Accept": "text/html"},
        )
        if med_resp.status_code == 200:
            html = med_resp.text
            # og:title: "Full Name – Medium"
            og_title_m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html, re.IGNORECASE)
            og_desc_m = re.search(r'<meta[^>]+property="og:description"[^>]+content="([^"]+)"', html, re.IGNORECASE)

            og_title = og_title_m.group(1).strip() if og_title_m else ""
            og_desc = og_desc_m.group(1).strip() if og_desc_m else ""

            med_name = re.sub(r'\s*[-–]\s*Medium$', '', og_title).strip()

            if med_name and med_name.lower() != handle.lower():
                findings.append(Finding(
                    kind="identity", source="medium_deep_intel",
                    title="Medium: @" + handle + " → " + med_name,
                    url="https://medium.com/@" + handle,
                    snippet="Medium: handle=" + handle
                            + " name=" + med_name
                            + (" bio=" + og_desc[:40] if og_desc else ""),
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "medium",
                          "value": handle,
                          "real_name": med_name},
                ))
    except Exception:
        pass

    # 2. Medium ?format=json (twitter + website fields!)
    try:
        med_json_resp = await client.get(
            "https://medium.com/@" + handle + "?format=json",
            headers={"User-Agent": "Mozilla/5.0",
                     "Accept": "application/json"},
        )
        if med_json_resp.status_code == 200:
            text = med_json_resp.text
            # Medium JSON starts with "])}while(1);</x>"
            text = re.sub(r'^[^{]+', '', text)
            try:
                data = json.loads(text)
                payload = data.get("payload") or {}
                user = payload.get("user") or {}

                name = user.get("name") or ""
                bio = user.get("bio") or ""
                twitter = user.get("twitterScreenName") or ""
                website = user.get("websiteUrl") or ""
                followers = user.get("followerCount") or 0

                if name or twitter:
                    emit = {"kind": "handle", "value": twitter} if twitter else None
                    findings.append(Finding(
                        kind="identity", source="medium_deep_intel",
                        title="Medium API: @" + handle
                              + (" → " + name if name else "")
                              + (" @" + twitter if twitter else "")
                              + (" (" + str(followers) + " followers)" if followers else ""),
                        url="https://medium.com/@" + handle,
                        snippet="Medium JSON: handle=" + handle
                                + (" name=" + name if name else "")
                                + (" twitter=@" + twitter if twitter else "")
                                + (" website=" + website[:30] if website else "")
                                + (" followers=" + str(followers) if followers else ""),
                        evidence="api_check", tier=1,
                        data={"class": "identity", "platform": "medium",
                              "value": handle,
                              "real_name": name,
                              "twitter": twitter,
                              "website": website},
                        emit_lead=emit,
                    ))
            except (json.JSONDecodeError, KeyError):
                pass
    except Exception:
        pass

    # 3. Medium RSS feed (full name in author tag!)
    try:
        rss_resp = await client.get(
            "https://medium.com/feed/@" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if rss_resp.status_code == 200:
            xml = rss_resp.text
            author_m = re.search(r'<author>\s*<name>([^<]+)</name>', xml, re.IGNORECASE)
            if author_m:
                rss_name = author_m.group(1).strip()
                if rss_name and not any(rss_name in f.title for f in findings):
                    findings.append(Finding(
                        kind="identity", source="medium_deep_intel",
                        title="Medium RSS: @" + handle + " → " + rss_name,
                        url="https://medium.com/feed/@" + handle,
                        snippet="Medium RSS: handle=" + handle + " author=" + rss_name,
                        evidence="api_check", tier=1,
                        data={"class": "identity", "platform": "medium",
                              "value": handle,
                              "real_name": rss_name},
                    ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="medium_deep_intel: no data for @" + handle)
    return ModuleResult(findings=findings)
