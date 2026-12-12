"""Crunchbase person profile + HackerNews user OSINT.

  1. GET https://www.crunchbase.com/person/{handle}
     og:title: "{Name} - Crunchbase Person Profile"
     og:description: job title, company, location
  2. GET https://hacker-news.firebaseio.com/v0/user/{handle}.json
     Returns: {id, name, about, created, karma, submitted}
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


async def crunchbase_person_intel(client: Client, seed: str) -> ModuleResult:
    """Crunchbase person page + HackerNews Firebase API."""
    handle = seed.strip()
    if not handle:
        return ModuleResult(skipped="crunchbase_person_intel: empty handle")

    findings: list[Finding] = []
    headers = {
        "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                      "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Safari/537.36",
        "Accept-Language": "en-US,en;q=0.9",
    }

    # 1. Crunchbase person page
    cb_url = "https://www.crunchbase.com/person/" + handle
    try:
        resp = await client.get(cb_url, headers=headers, follow_redirects=True)
        if resp.status_code == 200:
            html = resp.text
            # og:title
            m_title = re.search(r'<meta[^>]+property=["\']og:title["\'][^>]+content=["\']([^"\']+)["\']', html)
            if not m_title:
                m_title = re.search(r'<meta[^>]+content=["\']([^"\']+)["\'][^>]+property=["\']og:title["\']', html)
            # og:description
            m_desc = re.search(r'<meta[^>]+property=["\']og:description["\'][^>]+content=["\']([^"\']+)["\']', html)
            if not m_desc:
                m_desc = re.search(r'<meta[^>]+content=["\']([^"\']+)["\'][^>]+property=["\']og:description["\']', html)

            if m_title:
                og_title = m_title.group(1)
                # Pattern: "Name - Crunchbase Person Profile" or "Name - Job at Company"
                if "crunchbase" in og_title.lower() or " - " in og_title:
                    name = og_title.split(" - ")[0].strip()
                    if name and len(name) > 1:
                        findings.append(Finding(
                            kind="identity", source="crunchbase_person_intel",
                            title="Crunchbase person: " + name,
                            url=cb_url,
                            snippet="og:title: " + og_title,
                            evidence="profile_page", tier=2,
                            data={"class": "real_name", "value": name},
                        ))

            if m_desc:
                og_desc = m_desc.group(1)
                if og_desc and len(og_desc) > 5:
                    findings.append(Finding(
                        kind="signal", source="crunchbase_person_intel",
                        title="Crunchbase bio: " + og_desc[:60],
                        url=cb_url,
                        snippet=og_desc[:200],
                        evidence="profile_page", tier=2,
                        data={"class": "bio", "value": og_desc[:200]},
                    ))

            # Also try structured JSON-LD for location
            m_loc = re.search(r'"jobTitle"\s*:\s*"([^"]{2,80})"', html)
            m_co = re.search(r'"worksFor"\s*:\s*\{"@type"\s*:\s*"Organization"\s*,\s*"name"\s*:\s*"([^"]{2,80})"', html)
            if m_loc:
                findings.append(Finding(
                    kind="signal", source="crunchbase_person_intel",
                    title="Crunchbase job title: " + m_loc.group(1),
                    url=cb_url,
                    snippet="Job title from Crunchbase: " + m_loc.group(1),
                    evidence="profile_page", tier=2,
                    data={"class": "employer", "value": m_loc.group(1)},
                ))
            if m_co:
                findings.append(Finding(
                    kind="signal", source="crunchbase_person_intel",
                    title="Crunchbase employer: " + m_co.group(1),
                    url=cb_url,
                    snippet="Works for: " + m_co.group(1),
                    evidence="profile_page", tier=2,
                    data={"class": "employer", "value": m_co.group(1)},
                ))
    except Exception:
        pass

    # 2. HackerNews Firebase API (keyless, no auth required)
    hn_url = "https://hacker-news.firebaseio.com/v0/user/" + handle + ".json"
    try:
        resp = await client.get(hn_url, follow_redirects=True)
        if resp.status_code == 200:
            try:
                data = resp.json()
            except Exception:
                data = None
            if isinstance(data, dict) and data:
                hn_name = data.get("id") or handle
                karma = data.get("karma") or 0
                about = data.get("about") or ""
                created = data.get("created") or 0

                findings.append(Finding(
                    kind="account", source="crunchbase_person_intel",
                    title="HackerNews user: " + hn_name,
                    url="https://news.ycombinator.com/user?id=" + handle,
                    snippet="karma=" + str(karma) + (" | bio: " + about[:100] if about else ""),
                    evidence="profile_page", tier=2,
                    data={"class": "account", "platform": "hackernews",
                          "karma": karma, "created": created},
                ))

                # Bio may contain email, github, twitter links
                if about:
                    email_m = re.search(r'[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z]{2,}', about)
                    if email_m:
                        findings.append(Finding(
                            kind="identity", source="crunchbase_person_intel",
                            title="Email in HN bio: " + email_m.group(0),
                            url="https://news.ycombinator.com/user?id=" + handle,
                            snippet="Email found in HackerNews about: " + about[:200],
                            evidence="bio_link", tier=1,
                            data={"class": "email", "value": email_m.group(0)},
                            emit_lead={"kind": "email", "value": email_m.group(0)},
                        ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="crunchbase_person_intel: no data for: " + handle)
    return ModuleResult(findings=findings)
