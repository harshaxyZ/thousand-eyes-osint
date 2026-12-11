"""Newsletter intelligence — Substack, Ghost, Revue, Buttondown discovery.

Newsletter platforms often reveal real name + email + about section.

  1. Substack (keyless!):
     GET https://{handle}.substack.com
     og:title: "{Full Name} | Substack"
     og:description: author bio!

     API (keyless!):
     GET https://{handle}.substack.com/api/v1/homepage_data
     Returns: JSON with author name, bio, subscriber count!

     GET https://substack.com/@{handle}
     → Profile page with posts and bio

     Author API:
     GET https://{handle}.substack.com/api/v1/publication
     Returns: author_name, logo_url, description, twitter_handle, etc.

  2. Ghost Blog (keyless!):
     GET https://{handle}.ghost.io
     og: tags give real name and bio

     Ghost API (requires key — skip)

  3. Revue (by Twitter, defunct 2023) — skip

  4. Buttondown (keyless!):
     GET https://buttondown.email/{handle}
     og:title: "{handle}'s Newsletter | Buttondown"
     og:description: author bio!

  5. Beehiiv (keyless!):
     GET https://{handle}.beehiiv.com
     JSON data in page: author name, bio

  6. ConvertKit Creator Profile (keyless!):
     GET https://app.convertkit.com/landing_pages/{handle}
     → Requires ID not handle

     GET https://convertkit.com/{handle}
     → Profile page

  7. Mailchimp Archive (keyless!):
     Keyless if archive URL is known, but not by handle

STRATEGY: Substack publication API (author name, twitter!), Buttondown og: tags
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


async def newsletter_intel(client: Client, seed: str) -> ModuleResult:
    """Newsletter intel: Substack publication API (author + twitter!), Buttondown bio."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="newsletter_intel: no handle")

    findings: list[Finding] = []

    # 1. Substack publication API
    try:
        sub_data = await client.get_json(
            "https://" + handle + ".substack.com/api/v1/publication",
        )
        if isinstance(sub_data, dict):
            name = sub_data.get("author_name") or sub_data.get("name") or ""
            bio = sub_data.get("description") or ""
            twitter = sub_data.get("twitter_username") or sub_data.get("twitter_handle") or ""
            website = sub_data.get("website") or ""
            email = sub_data.get("email") or sub_data.get("contact_email") or ""
            custom_domain = sub_data.get("custom_domain") or ""

            if name:
                findings.append(Finding(
                    kind="identity", source="newsletter_intel",
                    title="Substack: " + name + " (@" + handle + ")",
                    url="https://" + handle + ".substack.com",
                    snippet="Substack: author=" + name
                            + (" twitter=@" + twitter if twitter else "")
                            + (" bio=" + bio[:40] if bio else "")
                            + (" website=" + website[:30] if website else ""),
                    evidence="api_check", tier=1,
                    data={"class": "identity", "platform": "substack",
                          "value": handle,
                          "real_name": name,
                          "twitter": twitter,
                          "website": website},
                ))

                if twitter:
                    findings.append(Finding(
                        kind="signal", source="newsletter_intel",
                        title="Substack author Twitter: @" + twitter,
                        url="https://twitter.com/" + twitter,
                        snippet="Substack: twitter_handle=" + twitter + " author=" + name,
                        evidence="api_check", tier=2,
                        data={"class": "account", "platform": "twitter",
                              "value": twitter},
                        emit_lead={"kind": "handle", "value": twitter},
                    ))

                if email:
                    findings.append(Finding(
                        kind="identity", source="newsletter_intel",
                        title="Substack contact email: " + email,
                        url="https://" + handle + ".substack.com",
                        snippet="Substack: contact_email=" + email,
                        evidence="api_check", tier=1,
                        data={"class": "email", "value": email},
                        emit_lead={"kind": "email", "value": email},
                    ))
    except Exception:
        pass

    # 2. Substack profile page (fallback)
    if not findings:
        try:
            resp = await client.get(
                "https://substack.com/@" + handle,
                headers={"User-Agent": "Mozilla/5.0"},
            )
            if resp.status_code == 200:
                html = resp.text
                name_m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html, re.IGNORECASE)
                desc_m = re.search(r'<meta[^>]+property="og:description"[^>]+content="([^"]+)"', html, re.IGNORECASE)
                og_title = name_m.group(1).strip() if name_m else ""
                og_desc = desc_m.group(1).strip() if desc_m else ""

                if og_title and "substack" in og_title.lower():
                    author_name = og_title.replace("Substack", "").replace("|", "").strip()
                    if author_name and author_name.lower() != handle.lower():
                        findings.append(Finding(
                            kind="identity", source="newsletter_intel",
                            title="Substack: " + author_name,
                            url="https://substack.com/@" + handle,
                            snippet="Substack og:title=" + author_name
                                    + (" desc=" + og_desc[:50] if og_desc else ""),
                            evidence="page_check", tier=1,
                            data={"class": "identity", "value": "substack_name=" + author_name},
                        ))
        except Exception:
            pass

    # 3. Buttondown newsletter
    try:
        btn_resp = await client.get(
            "https://buttondown.email/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if btn_resp.status_code == 200:
            html3 = btn_resp.text
            name_m3 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html3, re.IGNORECASE)
            desc_m3 = re.search(r'<meta[^>]+property="og:description"[^>]+content="([^"]+)"', html3, re.IGNORECASE)
            og_title3 = name_m3.group(1).strip() if name_m3 else ""
            og_desc3 = desc_m3.group(1).strip() if desc_m3 else ""

            if og_title3 and handle.lower() in og_title3.lower():
                # Format: "handle's Newsletter | Buttondown" or "Real Name | Buttondown"
                author_part = og_title3.replace("| Buttondown", "").replace("'s Newsletter", "").strip()
                if author_part and author_part.lower() != handle.lower():
                    findings.append(Finding(
                        kind="signal", source="newsletter_intel",
                        title="Buttondown newsletter: " + author_part,
                        url="https://buttondown.email/" + handle,
                        snippet="Buttondown: " + og_title3[:60]
                                + (" desc=" + og_desc3[:50] if og_desc3 else ""),
                        evidence="page_check", tier=2,
                        data={"class": "account", "platform": "buttondown",
                              "value": handle},
                    ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="newsletter_intel: no newsletter for @" + handle)
    return ModuleResult(findings=findings)
