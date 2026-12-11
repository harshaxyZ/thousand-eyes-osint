"""Design platform OSINT — Behance, Dribbble, Figma Community.

Designers maintain professional portfolios on:
  Behance (Adobe): open API + HTML profiles
    - Full name (required, professional context)
    - Location, occupation, company
    - Project URLs, website
    - Social links (Twitter, LinkedIn, etc.)

  Dribbble: HTML profile
    - Display name, bio, location
    - Website, Twitter link
    - Skills/technologies listed

  Figma Community: profile
    - Real name, bio, company, role

These platforms are used by professional designers who need their
real identity visible for client work. Location and company are
often accurately filled in.
"""
from __future__ import annotations

import re

from ..http import Client, describe
from ..models import Finding, ModuleResult

_BEHANCE = "https://www.behance.net"
_DRIBBBLE = "https://dribbble.com"


async def design_platforms(client: Client, seed: str) -> ModuleResult:
    """Design platform (Behance + Dribbble) profile OSINT."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="design_platforms: no handle")

    findings: list[Finding] = []

    # 1. Behance
    try:
        # Behance has a public API (requires API key) AND HTML profiles
        bh_resp = await client.get(
            _BEHANCE + "/" + handle,
            headers={
                "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                              "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Safari/537.36",
                "Accept": "text/html",
            },
            timeout=5.0,
            follow_redirects=True,
        )
        if bh_resp.status_code == 200:
            html = bh_resp.text
            # og:title → "Name | Behance" or "Name on Behance"
            title_m = re.search(r'<meta property="og:title" content="([^"]{2,100})"', html)
            # Location
            loc_m = re.search(r'"city"\s*:\s*"([^"]{2,60})"', html)
            # Company
            company_m = re.search(r'"company"\s*:\s*"([^"]{2,80})"', html)
            # Occupation
            occ_m = re.search(r'"occupation"\s*:\s*"([^"]{2,80})"', html)
            # Website
            web_m = re.search(r'"url"\s*:\s*"(https?://(?!behance)[^"]{5,100})"', html)
            # Twitter
            tw_m = re.search(r'twitter\.com/([A-Za-z0-9_]{1,30})', html)

            name = ""
            if title_m:
                og_title = title_m.group(1).strip()
                name_m = re.match(r"^(.+?)\s*[|]\s*Behance", og_title)
                name = (name_m.group(1) if name_m else og_title.replace(" on Behance", "")).strip()

            if name:
                findings.append(Finding(
                    kind="account", source="design_platforms",
                    title="Behance: " + name,
                    url=_BEHANCE + "/" + handle,
                    snippet="name=" + name,
                    evidence="profile_page", tier=2,
                    data={"class": "account", "platform": "behance"},
                ))
                if name.lower() != handle.lower():
                    findings.append(Finding(
                        kind="identity", source="design_platforms",
                        title="Behance name: " + name,
                        url=_BEHANCE + "/" + handle,
                        snippet="Behance display name=" + name,
                        evidence="profile_page", tier=2,
                        data={"class": "name", "value": name},
                    ))

            if loc_m:
                loc = loc_m.group(1)
                findings.append(Finding(
                    kind="identity", source="design_platforms",
                    title="Behance location: " + loc,
                    url=_BEHANCE + "/" + handle,
                    snippet="location=" + loc,
                    evidence="profile_page", tier=2,
                    data={"class": "geo", "value": loc},
                ))

            if company_m:
                company = company_m.group(1)
                findings.append(Finding(
                    kind="identity", source="design_platforms",
                    title="Behance company: " + company[:60],
                    url=_BEHANCE + "/" + handle,
                    snippet="company=" + company,
                    evidence="profile_page", tier=2,
                    data={"class": "employer", "value": company},
                ))

            if occ_m:
                occ = occ_m.group(1)
                findings.append(Finding(
                    kind="identity", source="design_platforms",
                    title="Behance occupation: " + occ[:60],
                    url=_BEHANCE + "/" + handle,
                    snippet="occupation=" + occ,
                    evidence="profile_page", tier=2,
                    data={"class": "occupation", "value": occ},
                ))

            if web_m:
                website = web_m.group(1)
                findings.append(Finding(
                    kind="signal", source="design_platforms",
                    title="Behance website: " + website[:60],
                    url=website,
                    snippet="website=" + website,
                    evidence="profile_page", tier=2,
                    data={"class": "webmention", "value": website},
                ))

            if tw_m:
                tw_handle = tw_m.group(1)
                findings.append(Finding(
                    kind="signal", source="design_platforms",
                    title="Behance → Twitter: @" + tw_handle,
                    url="https://twitter.com/" + tw_handle,
                    snippet="Behance explicit Twitter: @" + tw_handle,
                    evidence="profile_page", tier=1,
                    data={"class": "account", "platform": "twitter", "value": tw_handle},
                ))
    except Exception:
        pass

    # 2. Dribbble
    try:
        db_resp = await client.get(
            _DRIBBBLE + "/" + handle,
            headers={
                "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                              "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Safari/537.36",
            },
            timeout=5.0,
            follow_redirects=True,
        )
        if db_resp.status_code == 200:
            html = db_resp.text
            title_m = re.search(r'<meta property="og:title" content="([^"]{2,100})"', html)
            loc_m = re.search(r'"location"\s*:\s*"([^"]{2,60})"', html)
            bio_m = re.search(r'"description"\s*:\s*"([^"]{5,300})"', html)
            web_m = re.search(r'href="(https?://(?!dribbble)[^"]{5,80})"[^>]*class="[^"]*website[^"]*"', html)

            if title_m:
                og_title = title_m.group(1).strip()
                name_m = re.match(r"^(.+?)\s*[|—-]\s*Dribbble", og_title)
                db_name = (name_m.group(1) if name_m else og_title.replace(" on Dribbble", "")).strip()
                if db_name and len(db_name) > 1:
                    findings.append(Finding(
                        kind="account", source="design_platforms",
                        title="Dribbble: " + db_name,
                        url=_DRIBBBLE + "/" + handle,
                        snippet="Dribbble designer=" + db_name,
                        evidence="profile_page", tier=2,
                        data={"class": "account", "platform": "dribbble"},
                    ))
                    if db_name.lower() != handle.lower():
                        findings.append(Finding(
                            kind="identity", source="design_platforms",
                            title="Dribbble name: " + db_name,
                            url=_DRIBBBLE + "/" + handle,
                            snippet="Dribbble display name=" + db_name,
                            evidence="profile_page", tier=2,
                            data={"class": "name", "value": db_name},
                        ))

            if loc_m:
                findings.append(Finding(
                    kind="identity", source="design_platforms",
                    title="Dribbble location: " + loc_m.group(1),
                    url=_DRIBBBLE + "/" + handle,
                    snippet="location=" + loc_m.group(1),
                    evidence="profile_page", tier=2,
                    data={"class": "geo", "value": loc_m.group(1)},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="design_platforms: not found on Behance or Dribbble")
    return ModuleResult(findings=findings)
