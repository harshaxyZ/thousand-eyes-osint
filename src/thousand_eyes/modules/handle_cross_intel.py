"""Handle cross-reference intelligence — link the same handle across all platforms.

When we find handle X on GitHub, check if the same person uses it everywhere:
  - Twitter/X
  - Instagram
  - TikTok
  - Reddit
  - Telegram
  - Medium
  - Dev.to
  - etc.

The key: profile picture similarity + display name consistency = same person.

Platforms to cross-check (beyond the basic ones):
  1. Peerlist (developer community):
     GET https://peerlist.io/{handle}
     og:title: "Full Name | Peerlist"
     Good for tech people

  2. Polywork (professional milestones):
     GET https://www.polywork.com/{handle}
     og:title: "Full Name - Polywork"

  3. Contra (freelancer platform):
     GET https://contra.com/{handle}

  4. Toptal (elite freelancers):
     GET https://www.toptal.com/resume/{handle}

  5. Indie Hackers (indie bootstrappers):
     GET https://www.indiehackers.com/{handle}
     og:title: "Full Name | Indie Hackers"

  6. Buy Me a Coffee:
     GET https://www.buymeacoffee.com/{handle}
     og:title: "Buy {Name} a Coffee"
     → Extract name from title!

  7. Patreon:
     GET https://www.patreon.com/{handle}
     og:title: "{Name} is creating..."

  8. Ko-fi:
     GET https://ko-fi.com/{handle}
     og:title: "Ko-fi - {Name}"

  9. Gumroad:
     GET https://app.gumroad.com/{handle}
     (or {handle}.gumroad.com)

  10. Lemon Squeezy:
      GET https://app.lemonsqueezy.com/profiles/{handle}

  11. Carrd.co:
      GET https://{handle}.carrd.co
      Simple personal websites

  12. Notion public page:
      GET https://{handle}.notion.site
      Developers often use Notion for public docs/portfolio

  13. Mmm.page:
      Personal micro-sites

  14. Read.cv:
      GET https://read.cv/{handle}
      Professional CV site for creatives/developers

  15. Wellfound (AngelList for jobs):
      GET https://wellfound.com/u/{handle}
      Startup job profiles

STRATEGY: Check 6 high-yield platforms → extract names from og:titles
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


PLATFORMS = [
    ("Peerlist", "https://peerlist.io/{handle}"),
    ("IndieHackers", "https://www.indiehackers.com/{handle}"),
    ("BuyMeACoffee", "https://www.buymeacoffee.com/{handle}"),
    ("Patreon", "https://www.patreon.com/{handle}"),
    ("ReadCV", "https://read.cv/{handle}"),
    ("Wellfound", "https://wellfound.com/u/{handle}"),
]


async def handle_cross_intel(client: Client, seed: str) -> ModuleResult:
    """Handle cross-reference: check Peerlist, IndieHackers, BuyMeACoffee, Patreon, ReadCV."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="handle_cross_intel: no handle")

    findings: list[Finding] = []
    names_found: set[str] = set()

    for platform_name, url_template in PLATFORMS[:5]:
        url = url_template.format(handle=handle)
        try:
            resp = await client.get(url, headers={"User-Agent": "Mozilla/5.0"})
            if resp.status_code == 200:
                html = resp.text
                if handle.lower() in html.lower() or len(html) > 2000:
                    # Try og:title for name
                    og_title_m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]{5,80})"', html)
                    og_title = og_title_m.group(1).strip() if og_title_m else ""

                    # Extract name
                    real_name = ""
                    if og_title:
                        # Remove platform suffixes
                        for suffix in [" | " + platform_name, " - " + platform_name,
                                        " on " + platform_name, " | Indie Hackers",
                                        " is creating", " – Buy Me a Coffee", " @ Buy Me A Coffee"]:
                            og_title = og_title.replace(suffix, "").strip()

                        # Check if title contains a real name (not just handle)
                        if og_title and og_title.lower() != handle.lower() and len(og_title) > 2:
                            # Remove "Buy X a Coffee" prefix
                            buy_m = re.match(r'^Buy\s+(.+?)\s+[Aa]\s+Coffee', og_title)
                            if buy_m:
                                og_title = buy_m.group(1).strip()

                            real_name = og_title if len(og_title) < 50 else ""

                    if handle.lower() in html.lower():
                        findings.append(Finding(
                            kind="account", source="handle_cross_intel",
                            title=platform_name + ": " + (real_name or ("@" + handle)),
                            url=url,
                            snippet=platform_name + ": handle=" + handle
                                    + (" name=" + real_name if real_name else ""),
                            evidence="profile_page", tier=1,
                            data={"class": "account",
                                  "platform": platform_name.lower().replace(" ", "_")},
                        ))

                    if real_name and real_name not in names_found and real_name.lower() != handle.lower():
                        names_found.add(real_name)
                        findings.append(Finding(
                            kind="identity", source="handle_cross_intel",
                            title=platform_name + " real name: " + real_name,
                            url=url,
                            snippet=platform_name + ": og_title=" + og_title[:60],
                            evidence="profile_page", tier=1,
                            data={"class": "name", "value": real_name},
                        ))
        except Exception:
            continue

    if not findings:
        return ModuleResult(error="handle_cross_intel: no hits on additional platforms for: @" + handle)
    return ModuleResult(findings=findings)
