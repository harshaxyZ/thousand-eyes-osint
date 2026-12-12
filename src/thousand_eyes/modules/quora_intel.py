"""Quora intelligence — Q&A platform with real identity signals.

Quora has 400M+ monthly users. Most use real names.

Sources:
  1. Quora profile (keyless!):
     GET https://www.quora.com/profile/{handle}
     og:title: "{Full Name} - Quora" ← REAL NAME always!
     og:description: bio + credentials
     JSON+LD: author with name, description, followingCount, followerCount

  2. Quora API (requires login for most endpoints) — LIMITED

  3. Quora profile topics (what areas they answer in):
     GET https://www.quora.com/profile/{handle}/answers
     Returns: topic areas (reveals profession!)

  4. SiteJabber / Quora scrape:
     Not useful

  5. Quora Spaces:
     GET https://www.quora.com/{spacename}

STRATEGY: og:title has real name! og:description has credentials and bio
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


async def quora_intel(client: Client, seed: str) -> ModuleResult:
    """Quora intel: profile og:title (REAL NAME!), credentials/bio from og:description."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="quora_intel: no handle")

    findings: list[Finding] = []

    # Quora handles are typically "FirstName-LastName" or "FirstName-N"
    # Try the standard profile URL
    try:
        q_resp = await client.get(
            "https://www.quora.com/profile/" + handle,
            headers={"User-Agent": "Mozilla/5.0",
                     "Accept": "text/html",
                     "Accept-Language": "en-US"},
        )
        if q_resp.status_code == 200:
            html = q_resp.text
            og_title_m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html, re.IGNORECASE)
            og_desc_m = re.search(r'<meta[^>]+property="og:description"[^>]+content="([^"]+)"', html, re.IGNORECASE)

            og_title = og_title_m.group(1).strip() if og_title_m else ""
            og_desc = og_desc_m.group(1).strip() if og_desc_m else ""

            # "Full Name - Quora" pattern
            q_name = re.sub(r'\s*[-–]\s*Quora$', '', og_title).strip()

            # Follower count sometimes in description: "N followers ... N answers"
            followers_m = re.search(r'(\d[\d,]+)\s*followers', og_desc, re.IGNORECASE)
            answers_m = re.search(r'(\d[\d,]+)\s*answers', og_desc, re.IGNORECASE)

            followers = followers_m.group(1) if followers_m else ""
            answers = answers_m.group(1) if answers_m else ""

            # JSON+LD for more data
            jsonld_m = re.search(r'<script[^>]+type="application/ld\+json"[^>]*>(.*?)</script>', html, re.IGNORECASE | re.DOTALL)
            credentials = ""
            if jsonld_m:
                try:
                    import json
                    jsonld = json.loads(jsonld_m.group(1))
                    if isinstance(jsonld, dict):
                        credentials = (jsonld.get("description") or "")[:60]
                except Exception:
                    pass

            if q_name and q_name != "Quora" and "quora" not in q_name.lower():
                findings.append(Finding(
                    kind="identity", source="quora_intel",
                    title="Quora: @" + handle + " → " + q_name
                          + (" (" + followers + " followers)" if followers else ""),
                    url="https://www.quora.com/profile/" + handle,
                    snippet="Quora: handle=" + handle
                            + " name=" + q_name
                            + (" followers=" + followers if followers else "")
                            + (" answers=" + answers if answers else "")
                            + (" creds=" + credentials if credentials else ""),
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "quora",
                          "value": handle,
                          "real_name": q_name,
                          "credentials": credentials},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="quora_intel: no data for @" + handle)
    return ModuleResult(findings=findings)
