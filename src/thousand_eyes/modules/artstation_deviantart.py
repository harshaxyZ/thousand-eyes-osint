"""ArtStation + DeviantArt + Pixiv — digital artist platform OSINT.

Artist platforms attract creative professionals who build real identities:
  1. ArtStation: THE professional platform for game/film/VFX artists
     - Full name (required for professional portfolio)
     - Current employer (many AAA game studio artists here)
     - Location, website, social links
     - Skills list (3D, concept art, etc.)
     - 'Working at' company directly stated
     API: https://www.artstation.com/users/{handle}/quick.json
  2. DeviantArt: 70M+ member art community
     - Display name, real name, bio, location
     - Website link
     - Social links
     API: https://www.deviantart.com/api/v1/oauth2/user/whoami (needs key)
     Fallback: HTML scrape with og: tags
  3. Behance (Adobe): creative portfolio
     (already in design_platforms but extending here)

ArtStation quick.json is a goldmine — it returns:
  - full_name, medium_name (display), country, city
  - headline (usually "Job Title at Company")
  - Current employer directly in the JSON
"""
from __future__ import annotations

import re

from ..http import Client, describe
from ..models import Finding, ModuleResult


async def artstation_deviantart(client: Client, seed: str) -> ModuleResult:
    """ArtStation + DeviantArt digital artist OSINT."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="artstation_deviantart: no handle")

    findings: list[Finding] = []

    # 1. ArtStation quick.json API (keyless!)
    try:
        as_data = await client.get_json(
            "https://www.artstation.com/users/" + handle + "/quick.json",
            headers={"User-Agent": "Mozilla/5.0"},
            timeout=5.0,
        )
        if isinstance(as_data, dict) and not as_data.get("error"):
            full_name = as_data.get("full_name") or ""
            headline = as_data.get("headline") or ""
            bio = as_data.get("summary") or ""
            location_city = as_data.get("city") or ""
            location_country = as_data.get("country") or ""
            website = as_data.get("website_url") or ""
            twitter = as_data.get("twitter_url") or ""
            linkedin = as_data.get("linkedin_url") or ""
            following = as_data.get("following_count") or 0
            followers = as_data.get("followers_count") or 0

            location_str = ", ".join(filter(None, [location_city, location_country]))

            findings.append(Finding(
                kind="account", source="artstation_deviantart",
                title="ArtStation: " + (full_name or handle),
                url="https://www.artstation.com/" + handle,
                snippet="ArtStation artist=" + full_name + " headline=" + headline[:60],
                evidence="profile_page", tier=2,
                data={"class": "account", "platform": "artstation"},
            ))

            if full_name and full_name.lower() != handle.lower():
                findings.append(Finding(
                    kind="identity", source="artstation_deviantart",
                    title="ArtStation name: " + full_name,
                    url="https://www.artstation.com/" + handle,
                    snippet="ArtStation full_name=" + full_name,
                    evidence="profile_page", tier=1,
                    data={"class": "name", "value": full_name},
                ))

            if headline:
                # Try to extract employer from headline: "Concept Artist at Blizzard"
                emp_m = re.search(r'\bat\s+([A-Z][A-Za-z0-9 &.,]+?)(?:\s*[|,]|$)', headline)
                if emp_m:
                    employer = emp_m.group(1).strip()
                    findings.append(Finding(
                        kind="identity", source="artstation_deviantart",
                        title="ArtStation employer: " + employer,
                        url="https://www.artstation.com/" + handle,
                        snippet="Headline: " + headline + " → employer: " + employer,
                        evidence="profile_page", tier=1,
                        data={"class": "employer", "value": employer},
                    ))
                else:
                    findings.append(Finding(
                        kind="identity", source="artstation_deviantart",
                        title="ArtStation headline: " + headline[:80],
                        url="https://www.artstation.com/" + handle,
                        snippet="headline=" + headline[:200],
                        evidence="profile_page", tier=2,
                        data={"class": "occupation", "value": headline[:200]},
                    ))

            if location_str:
                findings.append(Finding(
                    kind="identity", source="artstation_deviantart",
                    title="ArtStation location: " + location_str,
                    url="https://www.artstation.com/" + handle,
                    snippet="location=" + location_str,
                    evidence="profile_page", tier=2,
                    data={"class": "geo", "value": location_str},
                ))

            if website:
                findings.append(Finding(
                    kind="signal", source="artstation_deviantart",
                    title="ArtStation website: " + website[:60],
                    url=website,
                    snippet="ArtStation website=" + website,
                    evidence="profile_page", tier=2,
                    data={"class": "webmention", "value": website},
                ))

            for platform, url_val, pkey in [
                ("Twitter", twitter, "twitter"), ("LinkedIn", linkedin, "linkedin")
            ]:
                if url_val:
                    p_handle = url_val.rstrip("/").split("/")[-1]
                    findings.append(Finding(
                        kind="signal", source="artstation_deviantart",
                        title="ArtStation → " + platform + ": " + p_handle,
                        url=url_val,
                        snippet="ArtStation explicit " + platform + ": " + p_handle,
                        evidence="profile_page", tier=1,
                        data={"class": "account", "platform": pkey, "value": p_handle},
                    ))
    except Exception:
        pass

    # 2. DeviantArt HTML scrape
    try:
        da_resp = await client.get(
            "https://www.deviantart.com/" + handle,
            headers={
                "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                              "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Safari/537.36",
            },
            timeout=5.0,
            follow_redirects=True,
        )
        if da_resp.status_code == 200:
            html = da_resp.text
            da_title_m = re.search(r'<meta property="og:title" content="([^"]{3,80})"', html)
            da_desc_m = re.search(r'<meta property="og:description" content="([^"]{5,300})"', html)
            da_name_m = re.search(r'"realName"\s*:\s*"([^"]{2,80})"', html)
            da_loc_m = re.search(r'"location"\s*:\s*"([^"]{2,80})"', html)

            da_name = ""
            if da_name_m:
                da_name = da_name_m.group(1)
            elif da_title_m:
                da_title = da_title_m.group(1)
                n_m = re.match(r"(.+) on DeviantArt", da_title)
                da_name = n_m.group(1).strip() if n_m else da_title

            if da_name and len(da_name) > 1:
                findings.append(Finding(
                    kind="account", source="artstation_deviantart",
                    title="DeviantArt: " + da_name,
                    url="https://www.deviantart.com/" + handle,
                    snippet="DeviantArt artist=" + da_name,
                    evidence="profile_page", tier=2,
                    data={"class": "account", "platform": "deviantart"},
                ))

            if da_loc_m:
                findings.append(Finding(
                    kind="identity", source="artstation_deviantart",
                    title="DeviantArt location: " + da_loc_m.group(1),
                    url="https://www.deviantart.com/" + handle,
                    snippet="location=" + da_loc_m.group(1),
                    evidence="profile_page", tier=2,
                    data={"class": "geo", "value": da_loc_m.group(1)},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="artstation_deviantart: not found on ArtStation or DeviantArt")
    return ModuleResult(findings=findings)
