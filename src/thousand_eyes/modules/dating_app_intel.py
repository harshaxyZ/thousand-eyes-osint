"""Dating app and relationship platform intelligence.

Dating apps often expose: real name, age, location, profession, interests.
Many have public profiles or public-facing pages.

Sources:
  1. OkCupid (keyless!):
     GET https://www.okcupid.com/profile/{handle}
     og:title: "{handle}, {age}, {city}" or similar
     NOTE: Most profiles require login to view

  2. Plenty of Fish (PoF):
     GET https://www.pof.com/viewprofile.aspx?profile_id={id}
     Requires knowing numeric ID — hard to brute

  3. Bumble:
     Not publicly crawlable

  4. Hinge:
     Not publicly crawlable

  5. Coffee Meets Bagel:
     Not publicly crawlable

  6. Zoosk:
     Not publicly crawlable

  7. Tinder:
     Not publicly crawlable but Tinder has a public link share feature:
     GET https://go.tinder.com/profile/{handle}
     Returns: shareable profile

  PIVOT: Instead of dating apps, use lifestyle-adjacent services that have MORE signal:

  8. BeReal (keyless!):
     GET https://bere.al/{handle}
     og:title: "@{handle}'s profile | BeReal"

  9. VSCO (photography):
     GET https://vsco.co/{handle}/gallery
     og:title: "{handle} | VSCO"
     og:description: "{bio}"
     Often has real name, website

  10. Tumblr (keyless!):
      GET https://api.tumblr.com/v2/blog/{handle}.tumblr.com/info?api_key=fuiKNFp9vQFvjLNvx4sUwti4Yb5yGutBN4Xh10LXZhhRKjWlV4
      Returns: title, description, posts, is_nsfw, url
      NOTE: Tumblr has a public API with a fixed "api_key" in public docs

  11. Blogger/Blogspot (keyless!):
      GET https://{handle}.blogspot.com/
      og: tags, often has real name!

  12. WordPress.com (keyless!):
      GET https://{handle}.wordpress.com/wp-json/wp/v2/users/1
      Returns: name (real name!), description (bio!), url, link

STRATEGY: WordPress.com API (real name!), VSCO (bio + links), Tumblr API (description!), BeReal existence
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


async def dating_app_intel(client: Client, seed: str) -> ModuleResult:
    """Lifestyle intel: WordPress.com API (real name!), VSCO (bio), Tumblr API (description), Blogspot."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="dating_app_intel: no handle")

    findings: list[Finding] = []

    # 1. WordPress.com REST API (keyless! REAL NAME!)
    try:
        wp_data = await client.get_json(
            "https://" + handle + ".wordpress.com/wp-json/wp/v2/users/1",
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if isinstance(wp_data, dict) and wp_data.get("name"):
            wp_name = wp_data.get("name") or ""
            wp_desc = wp_data.get("description") or ""
            wp_link = wp_data.get("link") or ""

            if wp_name and wp_name.lower() != handle.lower():
                findings.append(Finding(
                    kind="identity", source="dating_app_intel",
                    title="WordPress.com: " + wp_name + " (@" + handle + ")",
                    url=wp_link or "https://" + handle + ".wordpress.com/",
                    snippet="WordPress.com: name=" + wp_name
                            + (" desc=" + wp_desc[:40] if wp_desc else ""),
                    evidence="api_check", tier=1,
                    data={"class": "identity", "platform": "wordpress_com",
                          "value": handle,
                          "real_name": wp_name},
                ))
    except Exception:
        pass

    # 2. Tumblr API (public API key — description + title!)
    try:
        tumblr_key = "fuiKNFp9vQFvjLNvx4sUwti4Yb5yGutBN4Xh10LXZhhRKjWlV4"
        tumblr_data = await client.get_json(
            "https://api.tumblr.com/v2/blog/" + handle + ".tumblr.com/info?api_key=" + tumblr_key,
        )
        if isinstance(tumblr_data, dict):
            meta = tumblr_data.get("meta") or {}
            if meta.get("status") == 200:
                response = tumblr_data.get("response") or {}
                blog = response.get("blog") or {}
                tumblr_title = blog.get("title") or ""
                tumblr_desc = blog.get("description") or ""
                tumblr_posts = blog.get("posts") or 0
                tumblr_url = blog.get("url") or ""

                if tumblr_title or tumblr_desc:
                    # Strip HTML from description
                    tumblr_desc_clean = re.sub(r'<[^>]+>', '', tumblr_desc).strip()[:60]
                    findings.append(Finding(
                        kind="signal", source="dating_app_intel",
                        title="Tumblr: @" + handle + ".tumblr.com"
                              + (" — " + tumblr_title if tumblr_title else ""),
                        url=tumblr_url or "https://" + handle + ".tumblr.com/",
                        snippet="Tumblr: handle=" + handle
                                + (" title=" + tumblr_title if tumblr_title else "")
                                + (" desc=" + tumblr_desc_clean if tumblr_desc_clean else "")
                                + (" posts=" + str(tumblr_posts) if tumblr_posts else ""),
                        evidence="api_check", tier=2,
                        data={"class": "account", "platform": "tumblr",
                              "value": handle,
                              "title": tumblr_title},
                    ))
    except Exception:
        pass

    # 3. VSCO (photography — bio + possibly real name or website)
    try:
        vsco_resp = await client.get(
            "https://vsco.co/" + handle + "/gallery",
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if vsco_resp.status_code == 200:
            html = vsco_resp.text
            title_m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html, re.IGNORECASE)
            desc_m = re.search(r'<meta[^>]+property="og:description"[^>]+content="([^"]+)"', html, re.IGNORECASE)
            og_title = title_m.group(1).strip() if title_m else ""
            og_desc = desc_m.group(1).strip() if desc_m else ""

            if og_title and "VSCO" in og_title:
                # Format: "{handle} | VSCO" or "{Display Name} | VSCO"
                vsco_name = og_title.replace("| VSCO", "").strip()
                if vsco_name or og_desc:
                    findings.append(Finding(
                        kind="signal", source="dating_app_intel",
                        title="VSCO: " + (vsco_name or handle),
                        url="https://vsco.co/" + handle + "/gallery",
                        snippet="VSCO: handle=" + handle
                                + (" name=" + vsco_name if vsco_name else "")
                                + (" bio=" + og_desc[:40] if og_desc else ""),
                        evidence="page_check", tier=2,
                        data={"class": "account", "platform": "vsco", "value": handle},
                    ))
    except Exception:
        pass

    # 4. Blogspot (keyless! often has real name in author field)
    try:
        blog_resp = await client.get(
            "https://" + handle + ".blogspot.com/",
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if blog_resp.status_code == 200:
            html2 = blog_resp.text
            title_m2 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html2, re.IGNORECASE)
            # Try title tag too
            page_title_m = re.search(r'<title>([^<]+)</title>', html2, re.IGNORECASE)
            # Look for author
            author_m = re.search(r'"author"[^"]*"name"\s*:\s*"([^"]+)"', html2, re.IGNORECASE)

            og_title2 = title_m2.group(1).strip() if title_m2 else ""
            page_title = page_title_m.group(1).strip() if page_title_m else ""
            author = author_m.group(1).strip() if author_m else ""

            blog_title = og_title2 or page_title
            if blog_title and blog_title.lower() not in ("blogger", "blogspot"):
                findings.append(Finding(
                    kind="signal", source="dating_app_intel",
                    title="Blogspot: " + blog_title
                          + (" (author=" + author + ")" if author else ""),
                    url="https://" + handle + ".blogspot.com/",
                    snippet="Blogspot: title=" + blog_title[:40]
                            + (" author=" + author if author else ""),
                    evidence="page_check", tier=2,
                    data={"class": "account", "platform": "blogspot",
                          "value": handle,
                          "real_name": author or ""},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="dating_app_intel: no lifestyle data for @" + handle)
    return ModuleResult(findings=findings)
