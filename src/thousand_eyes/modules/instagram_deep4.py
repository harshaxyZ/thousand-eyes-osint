"""Instagram intelligence deep tier 4 — public feed analysis.

Instagram is one of the most important platforms for OSINT.
This arm uses alternative frontends to access public data.

Sources:
  1. Picuki (Instagram web viewer — keyless!):
     GET https://www.picuki.com/profile/{handle}
     Returns: full profile with bio, posts, followers, following
     (Alternative frontend, no login needed for public profiles)

  2. ImgInn (Instagram viewer — keyless!):
     GET https://imginn.com/{handle}/
     Returns: profile info

  3. Inflact (Instagram viewer — keyless!):
     GET https://inflact.com/profiles/{handle}/
     Returns: profile data

  4. Piokok (Instagram viewer — keyless!):
     GET https://piokok.com/{handle}/

  5. Dumpor (Instagram analytics — keyless!):
     GET https://dumpor.com/v/{handle}
     Returns: profile data

  6. Instagram's official page (og: tags — already covered in instagram.py):
     Already covered in multiple instagram arms

  7. iGram (Instagram downloader — keyless!):
     GET https://igram.io/user/{handle}

  8. StoriesIG (keyless!):
     GET https://storiesig.info/{handle}

  9. Gramhir.com (Instagram analytics — keyless!):
     GET https://gramhir.com/profile/{handle}
     Returns: og:title: "{Full Name} - Gramhir" ← REAL NAME sometimes!

  10. Instagram web public embeds:
       GET https://www.instagram.com/{handle}/?__a=1&__d=dis
       Used to work without auth, but now requires login

       BUT: embed endpoint still works for public posts!
       GET https://www.instagram.com/p/{shortcode}/embed/

STRATEGY: Picuki (follower + following + bio!), Gramhir (name!), DM/handle-specific analytics
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


async def instagram_deep4(client: Client, seed: str) -> ModuleResult:
    """Instagram deep4: Picuki (followers + bio!), Dumpor analytics, Gramhir (name!)."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="instagram_deep4: no handle")

    findings: list[Finding] = []

    # 1. Picuki (keyless Instagram viewer)
    try:
        pk_resp = await client.get(
            "https://www.picuki.com/profile/" + handle,
            headers={"User-Agent": "Mozilla/5.0",
                     "Accept": "text/html"},
        )
        if pk_resp.status_code == 200:
            html = pk_resp.text
            # Look for Instagram-style data
            followers_m = re.search(r'(\d[\d,]+)\s*(?:Followers|followers)', html, re.IGNORECASE)
            following_m = re.search(r'(\d[\d,]+)\s*(?:Following|following)', html, re.IGNORECASE)
            posts_m = re.search(r'(\d[\d,]+)\s*(?:posts|Posts)', html, re.IGNORECASE)
            # Bio text often in a paragraph
            bio_m = re.search(r'<p[^>]+class="profile-description[^"]*"[^>]*>(.*?)</p>', html, re.IGNORECASE | re.DOTALL)
            bio = re.sub(r'<[^>]+>', '', bio_m.group(1)).strip()[:60] if bio_m else ""

            # Name
            name_m = re.search(r'<h1[^>]+class="profile-name[^"]*"[^>]*>(.*?)</h1>', html, re.IGNORECASE | re.DOTALL)
            ig_name = re.sub(r'<[^>]+>', '', name_m.group(1)).strip() if name_m else ""

            followers = followers_m.group(1) if followers_m else ""
            following = following_m.group(1) if following_m else ""

            if followers or ig_name:
                findings.append(Finding(
                    kind="identity" if ig_name else "signal",
                    source="instagram_deep4",
                    title="Instagram (Picuki): @" + handle
                          + (" → " + ig_name if ig_name else "")
                          + (" (" + followers + " followers)" if followers else ""),
                    url="https://www.instagram.com/" + handle + "/",
                    snippet="Instagram: handle=" + handle
                            + (" name=" + ig_name if ig_name else "")
                            + (" followers=" + followers if followers else "")
                            + (" following=" + following if following else "")
                            + (" bio=" + bio if bio else ""),
                    evidence="page_check", tier=1 if ig_name else 2,
                    data={"class": "identity" if ig_name else "account",
                          "platform": "instagram",
                          "value": handle,
                          "real_name": ig_name,
                          "followers": followers},
                ))
    except Exception:
        pass

    # 2. Gramhir (og:title has display name!)
    try:
        gr_resp = await client.get(
            "https://gramhir.com/profile/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if gr_resp.status_code == 200:
            html2 = gr_resp.text
            title_m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html2, re.IGNORECASE)
            og_title = title_m.group(1).strip() if title_m else ""

            if og_title and "Gramhir" in og_title:
                gr_name = og_title.replace("- Gramhir", "").strip()
                if gr_name and gr_name.lower() != handle.lower():
                    findings.append(Finding(
                        kind="identity", source="instagram_deep4",
                        title="Instagram (Gramhir): @" + handle + " → " + gr_name,
                        url="https://gramhir.com/profile/" + handle,
                        snippet="Gramhir: handle=" + handle + " name=" + gr_name,
                        evidence="page_check", tier=1,
                        data={"class": "identity", "platform": "instagram",
                              "value": handle,
                              "real_name": gr_name},
                    ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="instagram_deep4: no data for @" + handle)
    return ModuleResult(findings=findings)
