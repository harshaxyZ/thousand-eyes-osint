"""Writing and blogging platform intelligence.

Writers publish real identity through author bylines on blogging platforms.

Sources:
  1. Medium (keyless! — already in multiple arms) — SKIP

  2. Substack (keyless! — already in newsletter_creator_intel.py) — SKIP

  3. Ghost (keyless!):
     GET https://{handle}.ghost.io/author/{handle}
     og:title: "{Full Name} - Ghost" ← REAL NAME!

  4. WordPress.com (keyless!):
     GET https://{handle}.wordpress.com/author/{handle}
     og:title: "{Full Name} | {Blog Name}" ← REAL NAME!

  5. Blogger (Blogspot — keyless!):
     GET https://{handle}.blogspot.com
     og:title: "{Blog Name}" (not real name usually)
     But: author profile may show real name

  6. Tumblr (keyless! — already in multiple arms) — SKIP

  7. Write.as (keyless!):
     GET https://write.as/{handle}
     og:title: "{Full Name} — Write.as" ← REAL NAME!
     Shows: posts, word count

  8. Bear (keyless!):
     GET https://bearblog.dev/{handle}
     og:title: "{Full Name}'s Bear Blog" ← REAL NAME!
     Minimal blogging platform

  9. Micro.blog (keyless!):
     GET https://micro.blog/{handle}
     og:title: "{Full Name} · Micro.blog" ← REAL NAME!
     Shows: posts, followers

  10. Svbtle (keyless!):
       GET https://{handle}.svbtle.com
       og:title: "{Full Name} | Svbtle" ← REAL NAME!
       Shows: blog posts

  11. Posthaven (keyless!):
       GET https://{handle}.posthaven.com
       og:title: "{handle}'s Posthaven" (not real name usually)

  12. Rss.app (keyless!):
       RSS feed aggregation

  13. ConvertKit (email marketing — keyless!):
       GET https://{handle}.ck.page
       og:title: "{Full Name}" ← REAL NAME!

  14. Mailchimp (email marketing — keyless!):
       GET https://{handle}.mailchimpsites.com
       og:title: "{Full Name}" ← REAL NAME!

  15. Revue (deprecated Twitter newsletter) — SKIP

STRATEGY: Write.as (real name!), Micro.blog (real name!), Bear Blog (real name!), Svbtle (real name!)
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


async def writing_blogging_intel(client: Client, seed: str) -> ModuleResult:
    """Writing/blogging intel: Write.as (real name!), Micro.blog (real name!), Bear, Svbtle."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="writing_blogging_intel: no handle")

    findings: list[Finding] = []

    # 1. Write.as (real name!)
    try:
        wa_resp = await client.get(
            "https://write.as/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if wa_resp.status_code == 200:
            html = wa_resp.text
            og_title_m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html, re.IGNORECASE)
            og_title = og_title_m.group(1).strip() if og_title_m else ""
            wa_name = re.sub(r'\s*[—–-]\s*Write\.as.*$', '', og_title, flags=re.IGNORECASE).strip()

            if wa_name and wa_name.lower() != handle.lower() and "write.as" not in wa_name.lower():
                findings.append(Finding(
                    kind="identity", source="writing_blogging_intel",
                    title="Write.as: @" + handle + " → " + wa_name,
                    url="https://write.as/" + handle,
                    snippet="Write.as: handle=" + handle + " name=" + wa_name,
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "writeas",
                          "value": handle,
                          "real_name": wa_name},
                ))
    except Exception:
        pass

    # 2. Micro.blog (real name!)
    try:
        mb_resp = await client.get(
            "https://micro.blog/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if mb_resp.status_code == 200:
            html2 = mb_resp.text
            og_title_m2 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html2, re.IGNORECASE)
            og_title2 = og_title_m2.group(1).strip() if og_title_m2 else ""
            mb_name = re.sub(r'\s*·\s*Micro\.blog.*$', '', og_title2, flags=re.IGNORECASE).strip()

            if mb_name and mb_name.lower() != handle.lower() and "micro.blog" not in mb_name.lower():
                findings.append(Finding(
                    kind="identity", source="writing_blogging_intel",
                    title="Micro.blog: @" + handle + " → " + mb_name,
                    url="https://micro.blog/" + handle,
                    snippet="Micro.blog: handle=" + handle + " name=" + mb_name,
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "microblog",
                          "value": handle,
                          "real_name": mb_name},
                ))
    except Exception:
        pass

    # 3. Svbtle (real name!)
    try:
        sv_resp = await client.get(
            "https://" + handle + ".svbtle.com",
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if sv_resp.status_code == 200:
            html3 = sv_resp.text
            og_title_m3 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html3, re.IGNORECASE)
            og_title3 = og_title_m3.group(1).strip() if og_title_m3 else ""
            sv_name = re.sub(r'\s*\|\s*Svbtle.*$', '', og_title3, flags=re.IGNORECASE).strip()

            if sv_name and sv_name.lower() != handle.lower() and "svbtle" not in sv_name.lower():
                findings.append(Finding(
                    kind="identity", source="writing_blogging_intel",
                    title="Svbtle: @" + handle + " → " + sv_name,
                    url="https://" + handle + ".svbtle.com",
                    snippet="Svbtle: handle=" + handle + " name=" + sv_name,
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "svbtle",
                          "value": handle,
                          "real_name": sv_name},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="writing_blogging_intel: no data for @" + handle)
    return ModuleResult(findings=findings)
