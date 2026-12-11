"""Quora profile OSINT — credentials, employer, education.

Quora profiles are extremely rich in identity data:
  - Full real name (required by platform)
  - Credentials/bio: "PhD at MIT", "Engineer at Google", "Founded X"
  - Education: university, degree
  - Employer: company and role
  - Locations: hometown, current city
  - Topics they follow and answer (expertise + interests)
  - Linked websites (personal, LinkedIn)

Quora requires real identity — VERY high quality signals.
"""
from __future__ import annotations

import re

from ..http import Client, describe
from ..models import Finding, ModuleResult


async def quora_profile(client: Client, seed: str) -> ModuleResult:
    """Quora profile OSINT via HTML scrape."""
    handle = seed.strip()
    # Quora handles can be "First-Last-N" format or bare names
    if not handle:
        return ModuleResult(skipped="quora_profile: no handle")

    findings: list[Finding] = []
    profile_url = "https://www.quora.com/profile/" + handle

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
        if resp.status_code != 200:
            return ModuleResult(error="quora_profile: profile not found (HTTP " + str(resp.status_code) + ")")

        html = resp.text

        # Check if profile exists (Quora shows "doesn't exist" for 404)
        if "this profile doesn" in html.lower() or "not found" in html.lower()[:500]:
            return ModuleResult(error="quora_profile: Quora profile not found for " + handle)

        # 1. Real name from og:title
        og_title_m = re.search(r'<meta property="og:title" content="([^"]{3,80})"', html)
        if og_title_m:
            og_title = og_title_m.group(1).strip()
            # Format: "Name - Quora" or "Name | Quora"
            name_m = re.match(r"^(.+?)\s*[-|]\s*Quora", og_title)
            real_name = (name_m.group(1) if name_m else og_title).strip()
            if real_name and len(real_name) > 1:
                findings.append(Finding(
                    kind="account", source="quora_profile",
                    title="Quora: " + real_name,
                    url=profile_url,
                    snippet="Quora profile=" + real_name,
                    evidence="profile_page", tier=2,
                    data={"class": "account", "platform": "quora"},
                ))
                if real_name.lower() != handle.lower().replace("-", " "):
                    findings.append(Finding(
                        kind="identity", source="quora_profile",
                        title="Quora real name: " + real_name,
                        url=profile_url,
                        snippet="Quora name=" + real_name,
                        evidence="profile_page", tier=1,
                        data={"class": "name", "value": real_name},
                    ))

        # 2. og:description → credentials and bio
        og_desc_m = re.search(r'<meta property="og:description" content="([^"]{5,500})"', html)
        if og_desc_m:
            bio = og_desc_m.group(1).strip()
            # Strip "X answers, Y followers" etc.
            bio_clean = re.sub(r"\d+\s*(answers?|followers?|following)[^.]*\.", "", bio, flags=re.IGNORECASE)
            bio_clean = bio_clean.strip()
            if len(bio_clean) > 10:
                findings.append(Finding(
                    kind="identity", source="quora_profile",
                    title="Quora bio: " + bio_clean[:80],
                    url=profile_url,
                    snippet="bio=" + bio_clean[:200],
                    evidence="profile_page", tier=2,
                    data={"class": "bio", "value": bio_clean[:300]},
                ))

                # Extract employer from "at Company" or "Engineer at X"
                emp_m = re.search(r"\bat\s+([A-Z][A-Za-z0-9 &.,]+?)(?:\s+[·•]|\s*$|,|\.)", bio_clean)
                if emp_m:
                    employer = emp_m.group(1).strip()
                    if len(employer) > 2:
                        findings.append(Finding(
                            kind="identity", source="quora_profile",
                            title="Quora employer: " + employer,
                            url=profile_url,
                            snippet="Quora bio → employer: " + employer,
                            evidence="profile_page", tier=1,
                            data={"class": "employer", "value": employer},
                        ))

                # Extract education pattern "at University" / "PhD in X"
                edu_m = re.search(r"(?:PhD|MS|BS|BA|MBA|PhD|Masters?|Bachelors?|studied)\s+(?:at|from|in|@)\s+([A-Z][A-Za-z0-9 ]+?)(?:\s*[·•,]|$)", bio_clean, re.IGNORECASE)
                if edu_m:
                    edu = edu_m.group(1).strip()
                    if edu:
                        findings.append(Finding(
                            kind="identity", source="quora_profile",
                            title="Quora education: " + edu,
                            url=profile_url,
                            snippet="Quora bio → education: " + edu,
                            evidence="profile_page", tier=2,
                            data={"class": "education", "value": edu},
                        ))

        # 3. Location from meta or JSON-LD
        json_ld_m = re.search(r'<script type="application/ld\+json">(.+?)</script>', html, re.DOTALL)
        if json_ld_m:
            try:
                import json
                ld = json.loads(json_ld_m.group(1))
                loc = ld.get("address") or ld.get("location") or {}
                if isinstance(loc, dict):
                    loc_str = loc.get("addressLocality") or loc.get("name") or ""
                    if loc_str:
                        findings.append(Finding(
                            kind="identity", source="quora_profile",
                            title="Quora location: " + loc_str,
                            url=profile_url,
                            snippet="location=" + loc_str,
                            evidence="profile_page", tier=2,
                            data={"class": "geo", "value": loc_str},
                        ))
            except Exception:
                pass

    except Exception as exc:
        return ModuleResult(error="quora_profile: " + describe(exc))

    if not findings:
        return ModuleResult(error="quora_profile: no data for " + handle)
    return ModuleResult(findings=findings)
