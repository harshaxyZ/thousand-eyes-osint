"""Glassdoor personal profile OSINT + Clearbit domain logo.

Checks for a user's personal Glassdoor profile (not a company page):
  1. GET https://www.glassdoor.com/profile/{handle}
     og:title: "{Name} | Glassdoor"
  2. GET https://www.glassdoor.co.in/Profile/glassdoor/en-US/profile/overview/{handle}.htm
     alternate Indian subdomain URL
  3. If seed is an email, also check Clearbit logo for the email domain.
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


async def glassdoor_deep_intel(client: Client, seed: str) -> ModuleResult:
    """Personal Glassdoor profile + Clearbit domain logo for email seeds."""
    seed = seed.strip()
    if not seed:
        return ModuleResult(skipped="glassdoor_deep_intel: empty seed")

    findings: list[Finding] = []
    is_email = "@" in seed
    handle = seed.split("@")[0] if is_email else seed

    # 1. Clearbit logo for email domain
    if is_email:
        email_domain = seed.split("@")[1]
        try:
            resp = await client.get(
                "https://logo.clearbit.com/" + email_domain,
                follow_redirects=True,
            )
            if resp.status_code == 200:
                findings.append(Finding(
                    kind="signal", source="glassdoor_deep_intel",
                    title="Clearbit logo: " + email_domain,
                    url="https://logo.clearbit.com/" + email_domain,
                    snippet="Domain logo confirmed via Clearbit for: " + email_domain,
                    evidence="profile_page", tier=3,
                    data={"class": "employer", "value": email_domain},
                ))
        except Exception:
            pass

    headers = {
        "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                      "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Safari/537.36",
        "Accept-Language": "en-US,en;q=0.9",
    }

    # 2. Glassdoor profile URL (US)
    profile_url = "https://www.glassdoor.com/profile/" + handle
    try:
        resp = await client.get(profile_url, headers=headers, follow_redirects=True)
        if resp.status_code == 200:
            html = resp.text
            m = re.search(r'<meta[^>]+property=["\']og:title["\'][^>]+content=["\']([^"\']+)["\']', html)
            if not m:
                m = re.search(r'<meta[^>]+content=["\']([^"\']+)["\'][^>]+property=["\']og:title["\']', html)
            if m:
                og_title = m.group(1)
                if "glassdoor" in og_title.lower() and "|" in og_title:
                    name = og_title.split("|")[0].strip()
                    if name and len(name) > 1:
                        findings.append(Finding(
                            kind="identity", source="glassdoor_deep_intel",
                            title="Glassdoor profile: " + name,
                            url=profile_url,
                            snippet="og:title: " + og_title,
                            evidence="profile_page", tier=2,
                            data={"class": "real_name", "value": name},
                        ))
    except Exception:
        pass

    # 3. Glassdoor India alternate URL
    alt_url = "https://www.glassdoor.co.in/Profile/glassdoor/en-US/profile/overview/" + handle + ".htm"
    already_found_name = any(f.data.get("class") == "real_name" for f in findings)
    if not already_found_name:
        try:
            resp = await client.get(alt_url, headers=headers, follow_redirects=True)
            if resp.status_code == 200:
                html = resp.text
                m = re.search(r'<meta[^>]+property=["\']og:title["\'][^>]+content=["\']([^"\']+)["\']', html)
                if not m:
                    m = re.search(r'<meta[^>]+content=["\']([^"\']+)["\'][^>]+property=["\']og:title["\']', html)
                if m:
                    og_title = m.group(1)
                    if "glassdoor" in og_title.lower() and "|" in og_title:
                        name = og_title.split("|")[0].strip()
                        if name and len(name) > 1:
                            findings.append(Finding(
                                kind="identity", source="glassdoor_deep_intel",
                                title="Glassdoor profile (IN): " + name,
                                url=alt_url,
                                snippet="og:title: " + og_title,
                                evidence="profile_page", tier=2,
                                data={"class": "real_name", "value": name},
                            ))
        except Exception:
            pass

    if not findings:
        return ModuleResult(error="glassdoor_deep_intel: no profile found for: " + seed)
    return ModuleResult(findings=findings)
