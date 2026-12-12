"""Yelp user profile OSINT — real name, location, review count.

Yelp public user profiles expose real names in og:title:
  "{First Last} | Yelp"

Profile URLs:
  https://www.yelp.com/user_details?userid={handle}
  https://www.yelp.com/profile/{handle}

Review count, friend count, and location are visible on the page.
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult

_UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"


async def yelp_intel(client: Client, seed: str) -> ModuleResult:
    """Yelp user profile: real name, location, review count."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="yelp_intel: no handle")

    findings: list[Finding] = []

    # 1. Try user_details endpoint (Yelp user ID)
    try:
        resp = await client.get(
            f"https://www.yelp.com/user_details",
            params={"userid": handle},
            headers={"User-Agent": _UA, "Accept-Language": "en-US,en;q=0.9"},
        )
        if resp.status_code == 200:
            html = resp.text
            profile_url = f"https://www.yelp.com/user_details?userid={handle}"

            title_m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html, re.IGNORECASE)
            og_title = title_m.group(1).strip() if title_m else ""
            # Pattern: "{Name} | Yelp"
            name = re.sub(r'\s*\|\s*Yelp\s*$', '', og_title, flags=re.IGNORECASE).strip()

            if name and "yelp" not in name.lower() and len(name) > 1:
                findings.append(Finding(
                    kind="account", source="yelp_intel",
                    title=f"Yelp: @{handle} → {name}",
                    url=profile_url,
                    snippet=f"Yelp user profile: name={name}",
                    evidence="page_check", tier=2,
                    data={"class": "account", "platform": "yelp", "value": handle, "real_name": name},
                ))

                findings.append(Finding(
                    kind="identity", source="yelp_intel",
                    title=f"Yelp real name: {name}",
                    url=profile_url,
                    snippet=f"Yelp og:title real name: {name}",
                    evidence="page_check", tier=1,
                    data={"class": "name", "value": name},
                ))

            # Location
            loc_m = re.search(r'<span[^>]+class="[^"]*user-location[^"]*"[^>]*>([^<]+)', html, re.IGNORECASE)
            if not loc_m:
                loc_m = re.search(r'"location"\s*:\s*"([^"]+)"', html)
            if loc_m:
                location = loc_m.group(1).strip()
                if location and len(location) > 1:
                    findings.append(Finding(
                        kind="identity", source="yelp_intel",
                        title=f"Yelp location: {location}",
                        url=profile_url,
                        snippet=f"Yelp user location={location}",
                        evidence="page_check", tier=2,
                        data={"class": "geo", "value": location},
                    ))

            # Review count
            reviews_m = re.search(r'(\d+)\s+Reviews?', html, re.IGNORECASE)
            if reviews_m:
                review_count = reviews_m.group(1)
                findings.append(Finding(
                    kind="signal", source="yelp_intel",
                    title=f"Yelp reviews: {review_count}",
                    url=profile_url,
                    snippet=f"Yelp review count={review_count}",
                    evidence="page_check", tier=3,
                    data={"class": "metric", "value": f"reviews={review_count}"},
                ))
    except Exception:
        pass

    # 2. Try profile URL (vanity handle)
    if not findings:
        try:
            profile_url2 = f"https://www.yelp.com/profile/{handle}"
            resp2 = await client.get(
                profile_url2,
                headers={"User-Agent": _UA, "Accept-Language": "en-US,en;q=0.9"},
            )
            if resp2.status_code == 200:
                html2 = resp2.text
                title_m2 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html2, re.IGNORECASE)
                og_title2 = title_m2.group(1).strip() if title_m2 else ""
                name2 = re.sub(r'\s*\|\s*Yelp\s*$', '', og_title2, flags=re.IGNORECASE).strip()

                if name2 and "yelp" not in name2.lower() and len(name2) > 1:
                    findings.append(Finding(
                        kind="account", source="yelp_intel",
                        title=f"Yelp: @{handle} → {name2}",
                        url=profile_url2,
                        snippet=f"Yelp user profile: name={name2}",
                        evidence="page_check", tier=2,
                        data={"class": "account", "platform": "yelp", "value": handle, "real_name": name2},
                    ))

                    findings.append(Finding(
                        kind="identity", source="yelp_intel",
                        title=f"Yelp real name: {name2}",
                        url=profile_url2,
                        snippet=f"Yelp og:title real name: {name2}",
                        evidence="page_check", tier=1,
                        data={"class": "name", "value": name2},
                    ))
        except Exception:
            pass

    if not findings:
        return ModuleResult(error=f"yelp_intel: no data for @{handle}")
    return ModuleResult(findings=findings)
