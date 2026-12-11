"""Calendly + Cal.com — scheduling identity OSINT.

Scheduling pages are THE most underrated OSINT target:
  1. Calendly public page: og:title → "Name | Job Title at Company"
     This explicitly reveals: full name, job title, AND employer!
     The timezone is always shown → geo intel
  2. Cal.com API (open): name, bio, timezone, avatar
  3. SavvyCal, Doodle, Acuity public pages (scrape)

Calendly is gold because:
  - It's used by sales reps, consultants, freelancers, HR people
  - The page title format is "First Last | Title at Company"
  - The timezone is shown to all visitors
  - The meeting types reveal what the person does
  - Some Calendly pages show company logo → confirms employer

Cal.com has a public API:
  GET https://cal.com/api/users/{handle}
  Returns: name, bio, timezone, avatar, username
"""
from __future__ import annotations

import re

from ..http import Client, describe
from ..models import Finding, ModuleResult


async def calendly_intel(client: Client, seed: str) -> ModuleResult:
    """Calendly + Cal.com scheduling page OSINT."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="calendly_intel: no handle")

    findings: list[Finding] = []

    # 1. Calendly public page
    try:
        cal_resp = await client.get(
            "https://calendly.com/" + handle,
            headers={
                "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                              "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Safari/537.36",
            },
            timeout=5.0,
            follow_redirects=True,
        )
        if cal_resp.status_code == 200:
            html = cal_resp.text
            # Calendly title format: "Name | Title at Company | Calendly"
            # or "Name | Calendly"
            og_title_m = re.search(r'<meta property="og:title" content="([^"]{3,200})"', html)
            # Timezone
            tz_m = re.search(r'"timezone"\s*:\s*"([^"]{3,50})"', html)
            # Meeting types
            meeting_ms = re.findall(r'"name"\s*:\s*"([^"]{5,100})"', html)
            # Company logo
            company_m = re.search(r'"organization"\s*:\s*"([^"]{2,80})"', html)
            # Avatar
            avatar_m = re.search(r'"avatar"\s*:\s*"(https://[^"]{10,200})"', html)

            if og_title_m:
                raw_title = og_title_m.group(1).strip()
                # Remove " | Calendly" suffix
                raw_title = re.sub(r'\s*\|\s*Calendly\s*$', '', raw_title).strip()

                findings.append(Finding(
                    kind="account", source="calendly_intel",
                    title="Calendly: " + raw_title[:80],
                    url="https://calendly.com/" + handle,
                    snippet="Calendly profile: " + raw_title,
                    evidence="profile_page", tier=2,
                    data={"class": "account", "platform": "calendly"},
                ))

                # Parse "Name | Job Title at Company"
                parts = [p.strip() for p in raw_title.split("|")]
                if len(parts) >= 1:
                    name = parts[0].strip()
                    if name and name.lower() != handle.lower() and len(name) > 2:
                        findings.append(Finding(
                            kind="identity", source="calendly_intel",
                            title="Calendly name: " + name,
                            url="https://calendly.com/" + handle,
                            snippet="Calendly name=" + name,
                            evidence="profile_page", tier=1,
                            data={"class": "name", "value": name},
                        ))

                if len(parts) >= 2:
                    title_part = parts[1].strip()
                    # "Job Title at Company"
                    at_m = re.search(r'^(.+?)\s+at\s+([A-Z][A-Za-z0-9 &.,]+?)$', title_part)
                    if at_m:
                        job_title = at_m.group(1).strip()
                        employer = at_m.group(2).strip()
                        findings.append(Finding(
                            kind="identity", source="calendly_intel",
                            title="Calendly: " + job_title + " at " + employer,
                            url="https://calendly.com/" + handle,
                            snippet="Job title: " + job_title + " Employer: " + employer,
                            evidence="profile_page", tier=1,
                            data={"class": "employer", "value": employer},
                        ))
                    else:
                        findings.append(Finding(
                            kind="identity", source="calendly_intel",
                            title="Calendly occupation: " + title_part[:80],
                            url="https://calendly.com/" + handle,
                            snippet="occupation=" + title_part,
                            evidence="profile_page", tier=2,
                            data={"class": "occupation", "value": title_part},
                        ))

            if tz_m:
                timezone = tz_m.group(1)
                # Convert timezone to rough geo
                tz_geo = ""
                if "America" in timezone:
                    tz_city = timezone.split("/")[-1].replace("_", " ") if "/" in timezone else ""
                    tz_geo = "Americas" + (" (" + tz_city + ")" if tz_city else "")
                elif "Europe" in timezone:
                    tz_city = timezone.split("/")[-1].replace("_", " ") if "/" in timezone else ""
                    tz_geo = "Europe" + (" (" + tz_city + ")" if tz_city else "")
                elif "Asia" in timezone or "Pacific" in timezone:
                    tz_city = timezone.split("/")[-1].replace("_", " ") if "/" in timezone else ""
                    tz_geo = "Asia/Pacific" + (" (" + tz_city + ")" if tz_city else "")

                findings.append(Finding(
                    kind="identity", source="calendly_intel",
                    title="Calendly timezone: " + timezone + (" → " + tz_geo if tz_geo else ""),
                    url="https://calendly.com/" + handle,
                    snippet="timezone=" + timezone + " geo_hint=" + tz_geo,
                    evidence="profile_page", tier=1,
                    data={"class": "geo", "value": "timezone=" + timezone},
                ))
    except Exception:
        pass

    # 2. Cal.com API
    try:
        calcom_data = await client.get_json(
            "https://api.cal.com/v1/users/" + handle,
            timeout=4.0,
        )
        if isinstance(calcom_data, dict) and calcom_data.get("user"):
            user = calcom_data["user"]
            cc_name = user.get("name") or ""
            cc_bio = user.get("bio") or ""
            cc_tz = user.get("timeZone") or ""

            if cc_name:
                findings.append(Finding(
                    kind="account", source="calendly_intel",
                    title="Cal.com: " + cc_name,
                    url="https://cal.com/" + handle,
                    snippet="Cal.com user=" + cc_name + " tz=" + cc_tz,
                    evidence="profile_page", tier=2,
                    data={"class": "account", "platform": "calcom"},
                ))
                if cc_name.lower() != handle.lower():
                    findings.append(Finding(
                        kind="identity", source="calendly_intel",
                        title="Cal.com name: " + cc_name,
                        url="https://cal.com/" + handle,
                        snippet="Cal.com name=" + cc_name,
                        evidence="profile_page", tier=1,
                        data={"class": "name", "value": cc_name},
                    ))
            if cc_tz:
                findings.append(Finding(
                    kind="identity", source="calendly_intel",
                    title="Cal.com timezone: " + cc_tz,
                    url="https://cal.com/" + handle,
                    snippet="timezone=" + cc_tz,
                    evidence="profile_page", tier=2,
                    data={"class": "geo", "value": "timezone=" + cc_tz},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="calendly_intel: not found on Calendly or Cal.com")
    return ModuleResult(findings=findings)
