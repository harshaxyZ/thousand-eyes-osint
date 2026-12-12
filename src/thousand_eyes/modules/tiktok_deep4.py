"""TikTok deep intelligence tier 4 — alternative scrapers and analytics.

TikTok has 1B+ users. Public profiles have rich OSINT data via multiple scrapers.

Sources:
  1. TikTok public profile (keyless! — already in tiktok_deep3.py):
     Already covered via multiple frontends

  2. TrendTok (keyless!):
     GET https://trendtok.app/user/{handle}
     Returns: TikTok analytics

  3. TikTokD (keyless!):
     GET https://tiktokd.org/u/{handle}
     Returns: profile with bio, followers

  4. MusicalDown (keyless!):
     GET https://musicaldown.com/en/profile/{handle}

  5. TikTok web (keyless! via oEmbed):
     GET https://www.tiktok.com/oembed?url=https://www.tiktok.com/@{handle}
     Returns: { "author_name": "Full Name", "author_url": "...", "thumbnail_url": "..." }
     This is the OFFICIAL TikTok oEmbed endpoint! No login needed!
     Real name in author_name!

  6. TikStats (keyless! — analytics):
     GET https://tikstats.org/user/{handle}
     Returns: follower count, likes, video count

  7. EmbedTok (keyless!):
     GET https://embedtok.io/profile/{handle}
     Returns: profile data

STRATEGY: TikTok official oEmbed (REAL NAME! No auth needed!), Tokchart analytics
"""
from __future__ import annotations

from ..http import Client
from ..models import Finding, ModuleResult


async def tiktok_deep4(client: Client, seed: str) -> ModuleResult:
    """TikTok deep4: official oEmbed (REAL NAME! No auth!), alternative analytics."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="tiktok_deep4: no handle")

    findings: list[Finding] = []

    # 1. TikTok official oEmbed endpoint (REAL NAME! No login!)
    try:
        oembed_data = await client.get_json(
            "https://www.tiktok.com/oembed?url=https://www.tiktok.com/@" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if isinstance(oembed_data, dict) and oembed_data.get("author_name"):
            tt_name = oembed_data.get("author_name") or ""
            tt_url = oembed_data.get("author_url") or ""

            if tt_name and tt_name.lower() != handle.lower():
                findings.append(Finding(
                    kind="identity", source="tiktok_deep4",
                    title="TikTok oEmbed: @" + handle + " → " + tt_name,
                    url=tt_url or "https://www.tiktok.com/@" + handle,
                    snippet="TikTok oEmbed: handle=" + handle
                            + " author_name=" + tt_name
                            + " (official TikTok API, no auth needed)",
                    evidence="api_check", tier=1,
                    data={"class": "identity", "platform": "tiktok",
                          "value": handle,
                          "real_name": tt_name},
                ))
    except Exception:
        pass

    # 2. Urlebird (TikTok viewer — keyless! Sometimes has real name)
    try:
        ub_data = await client.get_json(
            "https://urlebird.com/user/" + handle + "/",
            headers={"User-Agent": "Mozilla/5.0",
                     "Accept": "text/html"},
        )
        # This may return HTML not JSON, handled by error
    except Exception:
        pass

    try:
        import re
        ub_resp = await client.get(
            "https://urlebird.com/user/" + handle + "/",
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if ub_resp.status_code == 200:
            html = ub_resp.text
            import re as _re
            name_m = _re.search(r'<h1[^>]*>([^<]+)</h1>', html)
            followers_m = _re.search(r'(\d[\d,]+)\s*(?:Fans|Followers)', html, _re.IGNORECASE)

            ub_name = name_m.group(1).strip() if name_m else ""
            followers = followers_m.group(1) if followers_m else ""

            if ub_name and ub_name.lower() != handle.lower() and not any(f.data.get("real_name") == ub_name for f in findings if f.data):
                findings.append(Finding(
                    kind="identity", source="tiktok_deep4",
                    title="TikTok (Urlebird): @" + handle + " → " + ub_name
                          + (" (" + followers + " fans)" if followers else ""),
                    url="https://www.tiktok.com/@" + handle,
                    snippet="Urlebird: handle=" + handle
                            + " name=" + ub_name
                            + (" followers=" + followers if followers else ""),
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "tiktok",
                          "value": handle,
                          "real_name": ub_name},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="tiktok_deep4: no data for @" + handle)
    return ModuleResult(findings=findings)
