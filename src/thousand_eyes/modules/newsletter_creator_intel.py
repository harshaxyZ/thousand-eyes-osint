"""Newsletter and content creator intelligence — Substack, Ghost, Beehiiv.

Newsletter creators are some of the most identifiable people online.

Sources:
  1. Substack (keyless!):
     GET https://{handle}.substack.com
     og:title: "{Full Name}" ← REAL NAME!
     og:description: subscriber count + publication description

     Substack API (keyless!):
     GET https://substack.com/api/v1/user/by_subdomain/{handle}
     Returns: { name, photo_url, bio, subscriber_count, type }
     Real name + subscriber count!

  2. Ghost (keyless!):
     Ghost blogs at {handle}.ghost.io
     og: metadata depends on theme

  3. Beehiiv (keyless!):
     GET https://{handle}.beehiiv.com
     og:title: Publication name

  4. Revue (by Twitter, now discontinued) — SKIP

  5. ConvertKit (keyless!):
     GET https://app.convertkit.com/landing_pages/{id}
     Not searchable by handle

  6. Mailchimp (keyless!):
     Not searchable by handle

  7. Newsletter by GitHub:
     Not a thing

  8. HackerNewsletter (keyless!):
     Not searchable

  9. Leanpub (already in newsletter_deep_intel.py):
     Already covered

  10. TinyLetter (now part of Mailchimp, discontinued) — SKIP

  11. getrevue.co (discontinued) — SKIP

STRATEGY: Substack API (subscriber count + name!), Beehiiv og: tags
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


async def newsletter_creator_intel(client: Client, seed: str) -> ModuleResult:
    """Newsletter creator intel: Substack API (name + subscriber count!), Beehiiv."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="newsletter_creator_intel: no handle")

    findings: list[Finding] = []

    # 1. Substack API (keyless! — real name + subscriber count!)
    try:
        ss_data = await client.get_json(
            "https://substack.com/api/v1/user/by_subdomain/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if isinstance(ss_data, dict) and ss_data.get("name"):
            ss_name = ss_data.get("name") or ""
            ss_bio = ss_data.get("bio") or ""
            ss_subs = ss_data.get("subscriber_count") or 0
            ss_type = ss_data.get("type") or ""

            if ss_name:
                findings.append(Finding(
                    kind="identity", source="newsletter_creator_intel",
                    title="Substack: @" + handle + " → " + ss_name
                          + (" (" + str(ss_subs) + " subscribers)" if ss_subs else ""),
                    url="https://" + handle + ".substack.com",
                    snippet="Substack: handle=" + handle
                            + " name=" + ss_name
                            + (" subscribers=" + str(ss_subs) if ss_subs else "")
                            + (" type=" + ss_type if ss_type else "")
                            + (" bio=" + ss_bio[:40] if ss_bio else ""),
                    evidence="api_check", tier=1,
                    data={"class": "identity", "platform": "substack",
                          "value": handle,
                          "real_name": ss_name,
                          "subscribers": ss_subs},
                ))
    except Exception:
        pass

    # 2. Substack page og: (fallback)
    if not findings:
        try:
            sub_resp = await client.get(
                "https://" + handle + ".substack.com",
                headers={"User-Agent": "Mozilla/5.0"},
            )
            if sub_resp.status_code == 200:
                html = sub_resp.text
                og_title_m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html, re.IGNORECASE)
                og_desc_m = re.search(r'<meta[^>]+property="og:description"[^>]+content="([^"]+)"', html, re.IGNORECASE)
                og_title = og_title_m.group(1).strip() if og_title_m else ""
                og_desc = og_desc_m.group(1).strip() if og_desc_m else ""

                if og_title:
                    findings.append(Finding(
                        kind="signal", source="newsletter_creator_intel",
                        title="Substack: " + handle + ".substack.com — " + og_title,
                        url="https://" + handle + ".substack.com",
                        snippet="Substack page: handle=" + handle
                                + " title=" + og_title
                                + (" desc=" + og_desc[:40] if og_desc else ""),
                        evidence="page_check", tier=2,
                        data={"class": "account", "platform": "substack",
                              "value": handle,
                              "publication_name": og_title},
                    ))
        except Exception:
            pass

    # 3. Beehiiv newsletter
    try:
        bh_resp = await client.get(
            "https://" + handle + ".beehiiv.com",
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if bh_resp.status_code == 200:
            html2 = bh_resp.text
            og_title_m2 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html2, re.IGNORECASE)
            og_title2 = og_title_m2.group(1).strip() if og_title_m2 else ""

            if og_title2 and og_title2.lower() != handle.lower():
                findings.append(Finding(
                    kind="signal", source="newsletter_creator_intel",
                    title="Beehiiv: " + handle + ".beehiiv.com — " + og_title2,
                    url="https://" + handle + ".beehiiv.com",
                    snippet="Beehiiv: handle=" + handle + " publication=" + og_title2,
                    evidence="page_check", tier=2,
                    data={"class": "account", "platform": "beehiiv",
                          "value": handle,
                          "publication_name": og_title2},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="newsletter_creator_intel: no data for @" + handle)
    return ModuleResult(findings=findings)
