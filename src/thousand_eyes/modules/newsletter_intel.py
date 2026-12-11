"""Newsletter and mailing list intelligence.

Newsletters are increasingly used for professional identity:

  1. Substack (handle + custom domain):
     GET https://{handle}.substack.com
     og:title: "{Name} | Substack"
     og:description: subscriber count sometimes visible
     GET https://{handle}.substack.com/about
     Returns: author bio, real name, photo description
     API: GET https://{handle}.substack.com/api/v1/publication
     Returns: name, author_name, description, subscriber_count

  2. Ghost blogs (open source blogging platform):
     GET https://{domain}/ghost/api/content/settings/?key=
     Ghost has a keyless content API for public blogs
     Returns: title, description, cover_image, navigation

  3. ConvertKit (popular for creators):
     GET https://app.convertkit.com/landing_pages/{id}
     Shows landing page with creator name

  4. Mailchimp:
     GET https://us1.list-manage.com/subscribe/post?u={uid}&id={id}
     Shows form with creator info (from HTML)
     Campaign archive: GET https://{handle}.list.gg/p/{id}

  5. Beehiiv:
     GET https://{handle}.beehiiv.com
     og:title: "X Newsletter by {Author Name}"
     Popular for media/tech newsletters

  6. Revue (Twitter newsletters):
     GET https://www.getrevue.co/profile/{handle}
     Shows: bio, subscriber count hint

  7. Buttondown:
     GET https://buttondown.email/{handle}
     og:title: "{Name}'s newsletter"

  8. Luma (event newsletters):
     GET https://lu.ma/{handle}
     Event organizer profile with real name

  9. TinyLetter:
     GET https://tinyletter.com/{handle}
     Shows: "Subscribe to {name}'s newsletter"

  10. Ghost public API:
      GET https://{domain}/ghost/api/content/authors/?key={pub_key}
      Author emails sometimes visible in author fields
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


async def newsletter_intel(client: Client, seed: str) -> ModuleResult:
    """Newsletter intelligence: Substack, Beehiiv, Buttondown, TinyLetter."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="newsletter_intel: no handle")

    findings: list[Finding] = []

    # 1. Substack (most popular newsletter platform)
    try:
        # Substack publication API
        ss_api = await client.get_json(
            "https://" + handle + ".substack.com/api/v1/publication",
            timeout=4.0,
        )
        if isinstance(ss_api, dict) and ss_api.get("name"):
            ss_name = ss_api.get("name") or ""
            ss_author = ss_api.get("author_name") or ""
            ss_desc = ss_api.get("description") or ""
            ss_subs = ss_api.get("active_subscriber_count") or 0
            ss_url = "https://" + handle + ".substack.com"

            findings.append(Finding(
                kind="account", source="newsletter_intel",
                title="Substack: " + ss_name
                      + (" by " + ss_author if ss_author else "")
                      + (" | " + str(ss_subs) + " subscribers" if ss_subs else ""),
                url=ss_url,
                snippet="Substack: name=" + ss_name + " author=" + ss_author
                        + " subs=" + str(ss_subs),
                evidence="api_check", tier=1,
                data={"class": "account", "platform": "substack"},
            ))

            if ss_author and ss_author.lower() != handle.lower():
                findings.append(Finding(
                    kind="identity", source="newsletter_intel",
                    title="Substack author name: " + ss_author,
                    url=ss_url,
                    snippet="Substack: author_name=" + ss_author,
                    evidence="api_check", tier=1,
                    data={"class": "name", "value": ss_author},
                ))

            # Email in description
            if ss_desc:
                emails = re.findall(r'[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z]{2,}', ss_desc)
                for em in emails[:1]:
                    em_lower = em.lower()
                    findings.append(Finding(
                        kind="identity", source="newsletter_intel",
                        title="Email in Substack: " + em_lower,
                        url=ss_url,
                        snippet="Substack description email: " + em_lower,
                        evidence="api_check", tier=1,
                        data={"class": "email", "value": em_lower},
                        emit_lead={"kind": "email", "value": em_lower},
                    ))
    except Exception:
        pass

    # 2. Beehiiv newsletter
    try:
        bh_resp = await client.get(
            "https://" + handle + ".beehiiv.com",
            headers={"User-Agent": "Mozilla/5.0"},
            timeout=4.0,
            follow_redirects=True,
        )
        if bh_resp.status_code == 200:
            html = bh_resp.text
            og_title_m = re.search(r'<meta property="og:title" content="([^"]{3,100})"', html)
            og_desc_m = re.search(r'<meta property="og:description" content="([^"]{3,200})"', html)
            if og_title_m:
                raw = og_title_m.group(1)
                # "X Newsletter by Author Name"
                author_m = re.search(r'\bby\s+(.{3,50})', raw, re.I)
                bh_author = author_m.group(1).strip() if author_m else ""
                bh_desc = og_desc_m.group(1).strip() if og_desc_m else ""

                if bh_author:
                    findings.append(Finding(
                        kind="identity", source="newsletter_intel",
                        title="Beehiiv newsletter by: " + bh_author,
                        url="https://" + handle + ".beehiiv.com",
                        snippet="Beehiiv: author=" + bh_author,
                        evidence="profile_page", tier=1,
                        data={"class": "name", "value": bh_author},
                    ))
    except Exception:
        pass

    # 3. Buttondown newsletter
    try:
        bd_resp = await client.get(
            "https://buttondown.email/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
            timeout=4.0,
            follow_redirects=True,
        )
        if bd_resp.status_code == 200:
            html = bd_resp.text
            og_title_m = re.search(r'<meta property="og:title" content="([^"]{3,80})"', html)
            if og_title_m:
                raw = og_title_m.group(1)
                # "{Name}'s newsletter" or just the newsletter name
                name_m = re.match(r'^(.+?)(?:\'s newsletter|$)', raw, re.I)
                bd_name = name_m.group(1).strip() if name_m else ""
                if bd_name and "buttondown" not in bd_name.lower():
                    findings.append(Finding(
                        kind="account", source="newsletter_intel",
                        title="Buttondown newsletter: " + bd_name,
                        url="https://buttondown.email/" + handle,
                        snippet="Buttondown: " + bd_name,
                        evidence="profile_page", tier=1,
                        data={"class": "account", "platform": "buttondown"},
                    ))
    except Exception:
        pass

    # 4. Luma event organizer (popular for tech events)
    try:
        luma_resp = await client.get(
            "https://lu.ma/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
            timeout=4.0,
            follow_redirects=True,
        )
        if luma_resp.status_code == 200:
            html = luma_resp.text
            og_title_m = re.search(r'<meta property="og:title" content="([^"]{3,80})"', html)
            og_desc_m = re.search(r'<meta property="og:description" content="([^"]{3,200})"', html)
            if og_title_m:
                luma_name = og_title_m.group(1).strip()
                luma_desc = og_desc_m.group(1).strip() if og_desc_m else ""

                if luma_name and "lu.ma" not in luma_name.lower():
                    findings.append(Finding(
                        kind="account", source="newsletter_intel",
                        title="Luma event organizer: " + luma_name,
                        url="https://lu.ma/" + handle,
                        snippet="Luma: " + luma_name + " | " + luma_desc[:60],
                        evidence="profile_page", tier=1,
                        data={"class": "account", "platform": "luma"},
                    ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="newsletter_intel: no newsletter for: " + handle)
    return ModuleResult(findings=findings)
