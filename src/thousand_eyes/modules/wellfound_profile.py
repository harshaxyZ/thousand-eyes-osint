"""Wellfound (formerly AngelList) OSINT — startup founder/investor identity.

Wellfound is the premier platform for startup jobs and founders:
  - Full name (required, real identity for hiring)
  - Headline: "Co-founder & CTO at Startup X"
  - Bio: background, experience
  - Investments (if investor)
  - Founded companies (startup history)
  - Skills: programming languages, domains
  - LinkedIn, GitHub, Twitter (explicitly listed)
  - Location: city + country

This is HIGH VALUE for startup ecosystem OSINT:
  - Founders always use real names
  - Company affiliations are explicit and current
  - Investment history reveals professional network
"""
from __future__ import annotations

import re

from ..http import Client, describe
from ..models import Finding, ModuleResult


async def wellfound_profile(client: Client, seed: str) -> ModuleResult:
    """Wellfound (AngelList) startup profile OSINT."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="wellfound_profile: no handle")

    findings: list[Finding] = []
    profile_url = "https://wellfound.com/u/" + handle

    try:
        resp = await client.get(
            profile_url,
            headers={
                "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                              "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Safari/537.36",
                "Accept-Language": "en-US,en;q=0.9",
            },
            timeout=6.0,
            follow_redirects=True,
        )
        if resp.status_code == 404:
            return ModuleResult(error="wellfound_profile: not found on Wellfound")
        if resp.status_code != 200:
            return ModuleResult(error="wellfound_profile: HTTP " + str(resp.status_code))

        html = resp.text

        # og:title → "Name | Wellfound"
        title_m = re.search(r'<meta property="og:title" content="([^"]{3,100})"', html)
        # og:description → role/headline
        desc_m = re.search(r'<meta property="og:description" content="([^"]{5,300})"', html)
        # JSON-LD data
        ld_m = re.search(r'<script type="application/ld\+json">(.+?)</script>', html, re.DOTALL)
        # Bio
        bio_m = re.search(r'"bio"\s*:\s*"([^"]{5,500})"', html)
        # Location
        loc_m = re.search(r'"location"\s*:\s*"([^"]{2,80})"', html)
        # GitHub
        gh_m = re.search(r'github\.com/([A-Za-z0-9_-]{1,40})', html)
        # LinkedIn
        li_m = re.search(r'linkedin\.com/in/([A-Za-z0-9_-]{1,80})', html)
        # Twitter
        tw_m = re.search(r'twitter\.com/([A-Za-z0-9_]{1,30})', html)

        name = ""
        if title_m:
            og_title = title_m.group(1).strip()
            name_m = re.match(r"^(.+?)\s*\|\s*Wellfound", og_title)
            name = (name_m.group(1) if name_m else og_title.replace(" | Wellfound", "")).strip()

        if name:
            findings.append(Finding(
                kind="account", source="wellfound_profile",
                title="Wellfound: " + name,
                url=profile_url,
                snippet="Wellfound startup profile=" + name,
                evidence="profile_page", tier=2,
                data={"class": "account", "platform": "wellfound"},
            ))
            if name.lower() not in (handle.lower(), handle.lower().replace("-", " ")):
                findings.append(Finding(
                    kind="identity", source="wellfound_profile",
                    title="Wellfound name: " + name,
                    url=profile_url,
                    snippet="Wellfound full name=" + name,
                    evidence="profile_page", tier=1,
                    data={"class": "name", "value": name},
                ))

        if desc_m:
            desc = desc_m.group(1).strip()
            # Remove generic Wellfound boilerplate
            if "wellfound" not in desc.lower()[:50] and len(desc) > 10:
                findings.append(Finding(
                    kind="identity", source="wellfound_profile",
                    title="Wellfound headline: " + desc[:80],
                    url=profile_url,
                    snippet="headline=" + desc[:200],
                    evidence="profile_page", tier=2,
                    data={"class": "occupation", "value": desc[:200]},
                ))
                # Employer from "at Company"
                at_m = re.search(r"\bat\s+([A-Z][A-Za-z0-9 &,.]+?)(?:\s*[,|]|$)", desc)
                if at_m:
                    employer = at_m.group(1).strip()
                    if len(employer) > 2:
                        findings.append(Finding(
                            kind="identity", source="wellfound_profile",
                            title="Wellfound employer: " + employer,
                            url=profile_url,
                            snippet="Wellfound headline → employer: " + employer,
                            evidence="profile_page", tier=1,
                            data={"class": "employer", "value": employer},
                        ))

        if loc_m:
            findings.append(Finding(
                kind="identity", source="wellfound_profile",
                title="Wellfound location: " + loc_m.group(1),
                url=profile_url,
                snippet="location=" + loc_m.group(1),
                evidence="profile_page", tier=2,
                data={"class": "geo", "value": loc_m.group(1)},
            ))

        for platform, m, platform_key in [
            ("GitHub", gh_m, "github"), ("LinkedIn", li_m, "linkedin"), ("Twitter", tw_m, "twitter")
        ]:
            if m:
                platform_handle = m.group(1)
                findings.append(Finding(
                    kind="signal", source="wellfound_profile",
                    title="Wellfound → " + platform + ": " + platform_handle,
                    url=("https://github.com/" if platform == "GitHub" else
                         "https://linkedin.com/in/" if platform == "LinkedIn" else
                         "https://twitter.com/") + platform_handle,
                    snippet="Wellfound explicit " + platform + " link: " + platform_handle,
                    evidence="profile_page", tier=1,
                    data={"class": "account", "platform": platform_key,
                          "value": platform_handle},
                ))

    except Exception as exc:
        return ModuleResult(error="wellfound_profile: " + describe(exc))

    if not findings:
        return ModuleResult(error="wellfound_profile: no data for @" + handle)
    return ModuleResult(findings=findings)
