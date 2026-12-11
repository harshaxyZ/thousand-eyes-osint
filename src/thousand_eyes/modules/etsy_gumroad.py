"""Etsy + Gumroad + Patreon — creator economy e-commerce OSINT.

Creator economy platforms reveal real identities because:
  1. Etsy seller: real name (first + last initial), shop location, bio, URL
     - Sellers use real names for buyer trust
     - Shop announcement often includes email, Instagram, website
     - About page: "I'm [Name], I make..."
     Scrape: https://www.etsy.com/shop/{handle}/about
  2. Gumroad: payment platform for creators
     - Profile: name, bio, website, Twitter, profile photo
     Scrape: https://gumroad.com/{handle}
  3. Patreon: creator subscription platform
     - Profile: name, bio, patron count, social links
     - Explicit website, Twitter, Instagram in profile
     Scrape: https://www.patreon.com/{handle} → JSON-LD → name, description
  4. Redbubble: art marketplace
     - Artist name, bio, location, website
     Scrape: https://www.redbubble.com/people/{handle}/shop

All of these require real identity for payment processing:
  - Patreon pays via PayPal/Stripe → real name in banking
  - Etsy pays to bank → real name required
  - Gumroad requires real name for payout

This makes them tier=1 for name extraction when found.
"""
from __future__ import annotations

import re

from ..http import Client, describe
from ..models import Finding, ModuleResult


async def etsy_gumroad(client: Client, seed: str) -> ModuleResult:
    """Etsy + Gumroad + Patreon creator economy OSINT."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="etsy_gumroad: no handle")

    findings: list[Finding] = []

    # 1. Etsy shop about page
    try:
        etsy_resp = await client.get(
            "https://www.etsy.com/shop/" + handle + "/about",
            headers={
                "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                              "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Safari/537.36",
                "Accept-Language": "en-US,en;q=0.9",
            },
            timeout=5.0,
            follow_redirects=True,
        )
        if etsy_resp.status_code == 200:
            html = etsy_resp.text
            og_title_m = re.search(r'<meta property="og:title" content="([^"]{3,100})"', html)
            og_desc_m = re.search(r'<meta property="og:description" content="([^"]{5,300})"', html)
            # Etsy JSON data
            owner_name_m = re.search(r'"owner_name"\s*:\s*"([^"]{2,80})"', html)
            shop_city_m = re.search(r'"city"\s*:\s*"([^"]{2,60})"', html)
            shop_country_m = re.search(r'"country_name"\s*:\s*"([^"]{2,60})"', html)

            shop_name = ""
            if og_title_m:
                shop_name = og_title_m.group(1).replace(" | Etsy", "").replace(" - Etsy", "").strip()

            if shop_name:
                findings.append(Finding(
                    kind="account", source="etsy_gumroad",
                    title="Etsy shop: " + shop_name,
                    url="https://www.etsy.com/shop/" + handle,
                    snippet="Etsy shop=" + shop_name + " desc=" + (og_desc_m.group(1)[:60] if og_desc_m else ""),
                    evidence="profile_page", tier=2,
                    data={"class": "account", "platform": "etsy"},
                ))

            if owner_name_m:
                owner_name = owner_name_m.group(1)
                findings.append(Finding(
                    kind="identity", source="etsy_gumroad",
                    title="Etsy owner: " + owner_name,
                    url="https://www.etsy.com/shop/" + handle + "/about",
                    snippet="Etsy shop owner name=" + owner_name,
                    evidence="profile_page", tier=1,
                    data={"class": "name", "value": owner_name},
                ))

            city = shop_city_m.group(1) if shop_city_m else ""
            country = shop_country_m.group(1) if shop_country_m else ""
            if city or country:
                location = ", ".join(filter(None, [city, country]))
                findings.append(Finding(
                    kind="identity", source="etsy_gumroad",
                    title="Etsy location: " + location,
                    url="https://www.etsy.com/shop/" + handle,
                    snippet="location=" + location,
                    evidence="profile_page", tier=2,
                    data={"class": "geo", "value": location},
                ))

            # Email in about/announcement
            emails = re.findall(
                r'[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z]{2,}', html)
            for em in emails[:2]:
                em_lower = em.lower()
                if not em_lower.endswith(("@etsy.com", "@example.com")):
                    findings.append(Finding(
                        kind="identity", source="etsy_gumroad",
                        title="Email on Etsy: " + em_lower,
                        url="https://www.etsy.com/shop/" + handle + "/about",
                        snippet="Email from Etsy shop: " + em_lower,
                        evidence="profile_page", tier=1,
                        data={"class": "email", "value": em_lower},
                        emit_lead={"kind": "email", "value": em_lower},
                    ))
                    break
    except Exception:
        pass

    # 2. Gumroad profile scrape
    try:
        gum_resp = await client.get(
            "https://gumroad.com/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
            timeout=4.0,
            follow_redirects=True,
        )
        if gum_resp.status_code == 200:
            html = gum_resp.text
            gum_title_m = re.search(r'<meta property="og:title" content="([^"]{3,80})"', html)
            gum_desc_m = re.search(r'<meta property="og:description" content="([^"]{5,300})"', html)
            gum_name_m = re.search(r'"name"\s*:\s*"([^"]{2,80})"', html)
            gum_twitter_m = re.search(r'"twitter_url"\s*:\s*"([^"]{5,100})"', html)

            gum_name = ""
            if gum_name_m:
                gum_name = gum_name_m.group(1)
            elif gum_title_m:
                gum_name = gum_title_m.group(1).replace(" | Gumroad", "").strip()

            if gum_name and len(gum_name) > 1:
                findings.append(Finding(
                    kind="account", source="etsy_gumroad",
                    title="Gumroad: " + gum_name,
                    url="https://gumroad.com/" + handle,
                    snippet="Gumroad creator=" + gum_name,
                    evidence="profile_page", tier=2,
                    data={"class": "account", "platform": "gumroad"},
                ))
                if gum_name.lower() != handle.lower():
                    findings.append(Finding(
                        kind="identity", source="etsy_gumroad",
                        title="Gumroad name: " + gum_name,
                        url="https://gumroad.com/" + handle,
                        snippet="Gumroad real name=" + gum_name,
                        evidence="profile_page", tier=1,
                        data={"class": "name", "value": gum_name},
                    ))
            if gum_twitter_m:
                tw_handle = gum_twitter_m.group(1).rstrip("/").split("/")[-1]
                findings.append(Finding(
                    kind="signal", source="etsy_gumroad",
                    title="Gumroad → Twitter: @" + tw_handle,
                    url="https://twitter.com/" + tw_handle,
                    snippet="Gumroad explicit Twitter: @" + tw_handle,
                    evidence="profile_page", tier=1,
                    data={"class": "account", "platform": "twitter", "value": tw_handle},
                ))
    except Exception:
        pass

    # 3. Patreon JSON-LD scrape
    try:
        pat_resp = await client.get(
            "https://www.patreon.com/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
            timeout=4.0,
            follow_redirects=True,
        )
        if pat_resp.status_code == 200:
            html = pat_resp.text
            pat_title_m = re.search(r'<meta property="og:title" content="([^"]{3,80})"', html)
            pat_desc_m = re.search(r'<meta property="og:description" content="([^"]{5,300})"', html)
            pat_name_m = re.search(r'"full_name"\s*:\s*"([^"]{2,80})"', html)
            pat_patrons_m = re.search(r'"patron_count"\s*:\s*(\d+)', html)

            pat_name = ""
            if pat_name_m:
                pat_name = pat_name_m.group(1)
            elif pat_title_m:
                pat_name = pat_title_m.group(1).replace(" is creating", "").replace(" | Patreon", "").strip()

            if pat_name and len(pat_name) > 1:
                patrons = pat_patrons_m.group(1) if pat_patrons_m else ""
                findings.append(Finding(
                    kind="account", source="etsy_gumroad",
                    title="Patreon: " + pat_name
                          + (" (" + patrons + " patrons)" if patrons else ""),
                    url="https://www.patreon.com/" + handle,
                    snippet="Patreon creator=" + pat_name,
                    evidence="profile_page", tier=2,
                    data={"class": "account", "platform": "patreon"},
                ))
                if pat_name.lower() not in (handle.lower(),
                                            handle.lower().replace("-", " ")):
                    findings.append(Finding(
                        kind="identity", source="etsy_gumroad",
                        title="Patreon name: " + pat_name,
                        url="https://www.patreon.com/" + handle,
                        snippet="Patreon full_name=" + pat_name,
                        evidence="profile_page", tier=1,
                        data={"class": "name", "value": pat_name},
                    ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="etsy_gumroad: not found on Etsy, Gumroad, or Patreon")
    return ModuleResult(findings=findings)
