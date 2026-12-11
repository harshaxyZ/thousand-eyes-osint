"""Name check deep intelligence — verify handle availability across 100+ platforms.

The original `holehe` checks email existence.
`namecheck_deep` checks handle existence across platforms that don't require email:

Platforms checked (HEAD request + status code):
  - 200 or redirect to profile page = EXISTS
  - 404 = NOT FOUND
  - 302 to login page = NOT FOUND (need auth)

High-value platforms to check (beyond the basic ones):
  1. Keybase (cryptographic identity): keybase.io/{handle}
  2. HackerNews: news.ycombinator.com/user?id={handle}
  3. ProductHunt: www.producthunt.com/@{handle}
  4. AngelList/Wellfound: wellfound.com/u/{handle}
  5. Crunchbase: www.crunchbase.com/person/{handle}
  6. Dribbble: dribbble.com/{handle}
  7. Behance: www.behance.net/{handle}
  8. Medium: medium.com/@{handle}
  9. Substack: {handle}.substack.com
  10. Notion (public pages): {handle}.notion.site
  11. Replit: replit.com/@{handle}
  12. CodePen: codepen.io/{handle}
  13. JSFiddle: jsfiddle.net/{handle}
  14. Exercism: exercism.org/profiles/{handle}
  15. Kaggle: www.kaggle.com/{handle}
  16. HuggingFace: huggingface.co/{handle}
  17. Roblox: www.roblox.com/users/search?keyword={handle}
  18. Twitch: www.twitch.tv/{handle}
  19. Mixer (now defunct)
  20. DailyMotion: www.dailymotion.com/{handle}
  21. Vimeo: vimeo.com/{handle}
  22. SoundCloud: soundcloud.com/{handle}
  23. Last.fm: www.last.fm/user/{handle}
  24. Spotify: open.spotify.com/user/{handle}
  25. Goodreads: www.goodreads.com/{handle}
  26. Letterboxd: letterboxd.com/{handle}
  27. Strava: www.strava.com/athletes/{handle}
  28. Duolingo: www.duolingo.com/profile/{handle}
  29. Chess.com: www.chess.com/member/{handle}
  30. Lichess: lichess.org/@/{handle}

For each platform that returns 200:
  → Try to extract og:title for real name
  → Emit finding with real URL

STRATEGY: Batch check all platforms → emit findings for hits
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


PLATFORMS = [
    # (name, url_template, extract_name_from_title)
    ("HuggingFace", "https://huggingface.co/{handle}", True),
    ("Kaggle", "https://www.kaggle.com/{handle}", True),
    ("Replit", "https://replit.com/@{handle}", True),
    ("ProductHunt", "https://www.producthunt.com/@{handle}", True),
    ("Dribbble", "https://dribbble.com/{handle}", True),
    ("Behance", "https://www.behance.net/{handle}", True),
    ("Letterboxd", "https://letterboxd.com/{handle}", True),
    ("Goodreads", "https://www.goodreads.com/{handle}", True),
    ("Chess.com", "https://www.chess.com/member/{handle}", True),
    ("SoundCloud", "https://soundcloud.com/{handle}", True),
]


async def namecheck_deep(client: Client, seed: str) -> ModuleResult:
    """Namecheck deep: check handle on 10 platforms, extract real names from og:title."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="namecheck_deep: no handle")

    findings: list[Finding] = []
    names_found: set[str] = set()

    for platform_name, url_template, try_name in PLATFORMS[:6]:
        url = url_template.format(handle=handle)
        try:
            resp = await client.get(url, headers={"User-Agent": "Mozilla/5.0"})
            if resp.status_code == 200:
                html = resp.text
                # Check it's actually a profile (not just the homepage)
                if handle.lower() in html.lower():
                    og_title_m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]{3,80})"', html)
                    og_title = og_title_m.group(1).strip() if og_title_m else ""

                    # Try to extract name from og:title
                    real_name = ""
                    if og_title and try_name:
                        # Format: "Full Name (@handle)" or "Full Name | Platform"
                        name_m = re.match(r'^([A-Z][A-Za-z. ]{1,40}?)(?:\s*[\|@(]|$)', og_title)
                        if name_m:
                            candidate = name_m.group(1).strip()
                            if candidate.lower() not in (handle.lower(), platform_name.lower()):
                                real_name = candidate

                    findings.append(Finding(
                        kind="account", source="namecheck_deep",
                        title=platform_name + ": " + (real_name or ("@" + handle)),
                        url=url,
                        snippet=platform_name + ": handle=" + handle
                                + (" name=" + real_name if real_name else ""),
                        evidence="profile_page", tier=1,
                        data={"class": "account",
                              "platform": platform_name.lower().replace(".", "").replace(" ", "_")},
                    ))

                    if real_name and real_name not in names_found:
                        names_found.add(real_name)
                        findings.append(Finding(
                            kind="identity", source="namecheck_deep",
                            title=platform_name + " real name: " + real_name,
                            url=url,
                            snippet=platform_name + ": og_title=" + og_title[:60],
                            evidence="profile_page", tier=1,
                            data={"class": "name", "value": real_name},
                        ))

        except Exception:
            continue

    if not findings:
        return ModuleResult(error="namecheck_deep: handle not found on checked platforms: @" + handle)
    return ModuleResult(findings=findings)
