"""Product intelligence â€” ProductHunt, IndieHackers, AppSumo, Hacker News 'Show HN'.

Makers and indie hackers leave detailed public trails:

  1. ProductHunt (keyless API):
     GET https://api.producthunt.com/v1/posts?search[maker_id]={id}
     Requires OAuth â€” skip key
     But HTML scrape works:
     GET https://www.producthunt.com/@{handle}
     og:title: "{Name} - Maker at Product Hunt"
     og:description: "Number of products, followers"

  2. IndieHackers (keyless):
     GET https://www.indiehackers.com/{handle}
     og:title: "{Name} - Indie Hackers"
     og:description: "Indie hacker" + revenue/product info

  3. HackerNews ShowHN posts:
     GET https://hacker-news.firebaseio.com/v0/user/{handle}.json
     Returns: about, karma, submitted (story IDs)
     From story IDs, fetch "Show HN" posts â†’ products made!

  4. AppSumo (deals for tools/software):
     GET https://appsumo.com/vendors/{handle}/
     Shows products listed on AppSumo

  5. Gumroad seller:
     GET https://{handle}.gumroad.com/
     og:title: "{Name} - Gumroad"
     Products for sale reveal what they make/specialize in

  6. Lemonsqueezy:
     GET https://lemonsqueezy.com/store/{handle}
     Similar to Gumroad

  7. Patreon (already in etsy_gumroad arm):
     GET https://www.patreon.com/{handle}
     Creator content, supporter count, earnings estimate

  8. Kickstarter backer/creator:
     GET https://www.kickstarter.com/profile/{handle}
     og:title: "{Name} on Kickstarter"
     Shows projects backed AND created

  9. Indiegogo:
     GET https://www.indiegogo.com/individuals/{handle}

  10. F6S (startup founder profiles):
      GET https://www.f6s.com/{handle}
      Startup profiles with funding, products, team
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


async def product_intel(client: Client, seed: str) -> ModuleResult:
    """Product intelligence: ProductHunt, IndieHackers, HN products, Kickstarter."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="product_intel: no handle")

    findings: list[Finding] = []

    # 1. ProductHunt profile scrape
    try:
        ph_resp = await client.get(
            "https://www.producthunt.com/@" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
            follow_redirects=True,
        )
        if ph_resp.status_code == 200:
            html = ph_resp.text
            og_title_m = re.search(r'<meta property="og:title" content="([^"]{3,100})"', html)
            og_desc_m = re.search(r'<meta property="og:description" content="([^"]{3,200})"', html)
            if og_title_m:
                raw = og_title_m.group(1)
                # "Name - Maker at Product Hunt" or "Name (@handle) - Product Hunt"
                name_m = re.match(r'^([^(@-]+?)(?:\s*[@(-]|\s+-)', raw)
                ph_name = name_m.group(1).strip() if name_m else ""
                ph_desc = og_desc_m.group(1).strip() if og_desc_m else ""

                # Product count
                product_m = re.search(r'(\d+)\s+products?', ph_desc, re.I)
                product_count = product_m.group(1) if product_m else ""

                if ph_name and "producthunt" not in ph_name.lower():
                    findings.append(Finding(
                        kind="account", source="product_intel",
                        title="ProductHunt: " + ph_name
                              + (" â€” " + product_count + " products" if product_count else ""),
                        url="https://www.producthunt.com/@" + handle,
                        snippet="ProductHunt: name=" + ph_name + " desc=" + ph_desc[:80],
                        evidence="profile_page", tier=1,
                        data={"class": "account", "platform": "producthunt"},
                    ))

                    if ph_name.lower() != handle.lower():
                        findings.append(Finding(
                            kind="identity", source="product_intel",
                            title="ProductHunt real name: " + ph_name,
                            url="https://www.producthunt.com/@" + handle,
                            snippet="ProductHunt: name=" + ph_name,
                            evidence="profile_page", tier=1,
                            data={"class": "name", "value": ph_name},
                        ))
    except Exception:
        pass

    # 2. IndieHackers profile
    try:
        ih_resp = await client.get(
            "https://www.indiehackers.com/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
            follow_redirects=True,
        )
        if ih_resp.status_code == 200:
            html = ih_resp.text
            og_title_m = re.search(r'<meta property="og:title" content="([^"]{3,100})"', html)
            og_desc_m = re.search(r'<meta property="og:description" content="([^"]{3,200})"', html)
            if og_title_m:
                raw = og_title_m.group(1)
                # "Name - Indie Hackers" or "Name | Indie Hackers"
                name_m = re.match(r'^([^-|]+?)(?:\s*[-|])', raw)
                ih_name = name_m.group(1).strip() if name_m else raw.strip()
                ih_desc = og_desc_m.group(1).strip() if og_desc_m else ""

                if ih_name and "indiehackers" not in ih_name.lower() and len(ih_name) > 2:
                    findings.append(Finding(
                        kind="account", source="product_intel",
                        title="IndieHackers: " + ih_name,
                        url="https://www.indiehackers.com/" + handle,
                        snippet="IndieHackers: name=" + ih_name + " desc=" + ih_desc[:80],
                        evidence="profile_page", tier=1,
                        data={"class": "account", "platform": "indiehackers"},
                    ))
    except Exception:
        pass

    # 3. HackerNews user + "Show HN" posts
    try:
        hn_data = await client.get_json(
            "https://hacker-news.firebaseio.com/v0/user/" + handle + ".json",
        )
        if isinstance(hn_data, dict) and hn_data.get("id"):
            karma = hn_data.get("karma") or 0
            about = hn_data.get("about") or ""
            submitted = hn_data.get("submitted") or []

            if karma:
                findings.append(Finding(
                    kind="account", source="product_intel",
                    title="HackerNews: " + handle + " | " + str(karma) + " karma",
                    url="https://news.ycombinator.com/user?id=" + handle,
                    snippet="HN: karma=" + str(karma) + " about=" + about[:60],
                    evidence="api_check", tier=1,
                    data={"class": "account", "platform": "hackernews"},
                ))

            # Check top submitted items for Show HN posts
            show_hn_count = 0
            for story_id in submitted[:5]:
                try:
                    story = await client.get_json(
                        "https://hacker-news.firebaseio.com/v0/item/" + str(story_id) + ".json",
                    )
                    if isinstance(story, dict):
                        title = story.get("title") or ""
                        if title.lower().startswith("show hn"):
                            show_hn_count += 1
                            if show_hn_count == 1:
                                url = story.get("url") or ""
                                findings.append(Finding(
                                    kind="signal", source="product_intel",
                                    title="HN 'Show HN' product: " + title[:60],
                                    url=url or "https://news.ycombinator.com/item?id=" + str(story_id),
                                    snippet="HN Show HN: " + title + " url=" + url[:60],
                                    evidence="api_check", tier=1,
                                    data={"class": "product", "value": title[:60]},
                                ))
                except Exception:
                    continue
                if show_hn_count >= 2:
                    break
    except Exception:
        pass

    # 4. Kickstarter profile
    try:
        ks_resp = await client.get(
            "https://www.kickstarter.com/profile/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
            follow_redirects=True,
        )
        if ks_resp.status_code == 200:
            html = ks_resp.text
            og_title_m = re.search(r'<meta property="og:title" content="([^"]{3,80})"', html)
            if og_title_m:
                ks_name = og_title_m.group(1).strip()
                if ks_name and "kickstarter" not in ks_name.lower():
                    findings.append(Finding(
                        kind="account", source="product_intel",
                        title="Kickstarter: " + ks_name,
                        url="https://www.kickstarter.com/profile/" + handle,
                        snippet="Kickstarter: " + ks_name,
                        evidence="profile_page", tier=1,
                        data={"class": "account", "platform": "kickstarter"},
                    ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="product_intel: no product data for: " + handle)
    return ModuleResult(findings=findings)
