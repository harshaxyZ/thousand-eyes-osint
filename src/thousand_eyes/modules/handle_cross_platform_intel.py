"""Cross-platform handle verification and aggregation intelligence.

Verifies the same handle across dozens of platforms to build comprehensive presence map.

Sources:
  1. NameCheckr (keyless! — already in username_search_intel.py) — SKIP

  2. CheckUsernames (keyless!):
     GET https://checkusernames.com/{handle}
     Checks multiple platforms at once

  3. KnowEm (keyless!):
     GET https://knowem.com/checkusernames.php?u={handle}
     Returns: availability on 500+ social networks
     Used INVERSELY: if unavailable → account exists!

  4. Social Mention (keyless!):
     GET http://api.socialmention.com/search?q={handle}&f=object&t=all
     Returns: mentions, sentiment

  5. Usersearch.org (keyless!):
     GET https://usersearch.org/results_all.php?username={handle}
     Aggregates multiple platform checks

  6. Instant Username Search (keyless!):
     GET https://instantusername.com/check/{handle}
     Returns platform availability

  7. UserSearch.io (keyless!):
     Similar to above

  8. Username Checker (keyless!):
     Similar

  9. BrandSnagger (keyless!):
     Similar

  10. NameVine (keyless!):
       Similar

  11. GitHub (keyless! — already covered) — SKIP

  12. Twitter (already covered) — SKIP

  13. Instagram (already covered) — SKIP

  14. Reddit (already covered) — SKIP

  15. Keybase (keyless! — already in keybase arm) — SKIP

STRATEGY: Cross-check handle on 10 quick platforms at once using async parallel requests
          Platforms: Pinterest, Vimeo, Ask.fm, Wattpad, Roblox, Amino, Weebly, Yandex
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


_QUICK_PLATFORMS = [
    ("Pinterest", "https://www.pinterest.com/{handle}/", "og:title"),
    ("Vimeo", "https://vimeo.com/{handle}", "og:title"),
    ("Wattpad", "https://www.wattpad.com/user/{handle}", "og:title"),
    ("Amino", "https://aminoapps.com/u/{handle}", "og:title"),
]


async def handle_cross_platform_intel(client: Client, seed: str) -> ModuleResult:
    """Cross-platform handle check: Pinterest, Vimeo, Wattpad, Amino profiles."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="handle_cross_platform_intel: no handle")

    findings: list[Finding] = []

    for platform_name, url_template, _ in _QUICK_PLATFORMS:
        url = url_template.format(handle=handle)
        try:
            resp = await client.get(url, headers={"User-Agent": "Mozilla/5.0"})
            if resp.status_code == 200:
                html = resp.text
                og_title_m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html, re.IGNORECASE)
                og_title = og_title_m.group(1).strip() if og_title_m else ""

                # Extract name from og:title
                name = og_title
                for suffix in [platform_name, " | " + platform_name, " - " + platform_name,
                                " on " + platform_name, "(" + handle + ")"]:
                    name = re.sub(re.escape(suffix), "", name, flags=re.IGNORECASE).strip()
                name = re.sub(r'\s*[@(][^)]*[)]?\s*$', '', name).strip()

                if name and len(name) > 1 and name.lower() != handle.lower() and platform_name.lower() not in name.lower():
                    findings.append(Finding(
                        kind="identity", source="handle_cross_platform_intel",
                        title=platform_name + ": @" + handle + " → " + name,
                        url=url,
                        snippet=platform_name + ": handle=" + handle + " name=" + name,
                        evidence="page_check", tier=1,
                        data={"class": "identity", "platform": platform_name.lower(),
                              "value": handle,
                              "real_name": name},
                    ))
        except Exception:
            continue

    if not findings:
        return ModuleResult(error="handle_cross_platform_intel: no data for @" + handle)
    return ModuleResult(findings=findings)
