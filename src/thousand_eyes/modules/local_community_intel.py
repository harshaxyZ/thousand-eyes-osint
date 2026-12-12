"""Local community platform intelligence — Meetup, Eventbrite, Luma.

People who organise or attend local events leave public traces. This module checks
community event platforms using the email prefix as the handle.

Sources (all keyless):
  1. Meetup profile (keyless!):
     GET https://www.meetup.com/members/?email={email}  (keyless fallback)
     Also: GET https://www.meetup.com/{email_prefix}
     og:title: "{Full Name} | Meetup" ← REAL NAME!

  2. Eventbrite profile (keyless!):
     GET https://www.eventbrite.com/u/{email_prefix}/
     200 = profile exists; og:title has organizer name

  3. Luma profile (keyless!):
     GET https://lu.ma/{email_prefix}
     200 = profile exists; og:title "{Name} | Luma"

Note: Nextdoor does not expose public profiles, so it is skipped.
      Facebook Events are not accessible via public API, so skipped.
"""
from __future__ import annotations

import re
from urllib.parse import quote

from ..http import Client
from ..models import Finding, ModuleResult


def _email_prefix(seed: str) -> str:
    if "@" in seed:
        return seed.split("@")[0].strip().lower()
    return seed.strip().lower()


async def local_community_intel(client: Client, seed: str) -> ModuleResult:
    """Local community intel: Meetup (name!), Eventbrite (organizer!), Luma (host!)."""
    seed = seed.strip()
    if not seed:
        return ModuleResult(skipped="local_community_intel: empty seed")

    is_email = "@" in seed
    prefix = _email_prefix(seed)

    findings: list[Finding] = []

    # 1. Meetup profile by email prefix (handle)
    try:
        meetup_resp = await client.get(
            "https://www.meetup.com/" + prefix,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if meetup_resp.status_code == 200:
            html = meetup_resp.text
            m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html, re.IGNORECASE)
            og = m.group(1).strip() if m else ""
            # Format: "{Full Name} | Meetup" or "Meetup Group Name | Meetup"
            name = re.sub(r'\s*\|\s*Meetup.*$', '', og, flags=re.IGNORECASE).strip()
            if name and "meetup" not in name.lower() and name.lower() != prefix and len(name) > 2:
                findings.append(Finding(
                    kind="identity", source="local_community_intel",
                    title="Meetup: @" + prefix + " → " + name,
                    url="https://www.meetup.com/" + prefix,
                    snippet="Meetup: handle=" + prefix + " name=" + name,
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "meetup",
                          "value": prefix, "real_name": name},
                ))
    except Exception:
        pass

    # 2. Meetup member search by email (if email provided)
    if is_email:
        try:
            meetup_email_resp = await client.get(
                "https://www.meetup.com/members/",
                params={"email": seed},
                headers={"User-Agent": "Mozilla/5.0"},
            )
            if meetup_email_resp.status_code == 200:
                html2 = meetup_email_resp.text
                em = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html2, re.IGNORECASE)
                og2 = em.group(1).strip() if em else ""
                name2 = re.sub(r'\s*\|\s*Meetup.*$', '', og2, flags=re.IGNORECASE).strip()
                if name2 and "meetup" not in name2.lower() and len(name2) > 2:
                    findings.append(Finding(
                        kind="identity", source="local_community_intel",
                        title="Meetup email lookup: " + seed + " → " + name2,
                        url="https://www.meetup.com/members/?email=" + quote(seed),
                        snippet="Meetup email lookup: email=" + seed + " name=" + name2,
                        evidence="page_check", tier=1,
                        data={"class": "identity", "platform": "meetup",
                              "value": seed, "real_name": name2},
                    ))
        except Exception:
            pass

    # 3. Eventbrite organizer profile
    try:
        eb_resp = await client.get(
            "https://www.eventbrite.com/u/" + prefix + "/",
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if eb_resp.status_code == 200:
            html3 = eb_resp.text
            m3 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html3, re.IGNORECASE)
            og3 = m3.group(1).strip() if m3 else ""
            # Also check for page title
            title_m = re.search(r'<title[^>]*>([^<]+)</title>', html3, re.IGNORECASE)
            title_text = title_m.group(1).strip() if title_m else ""
            name3 = re.sub(r'\s*\|\s*Eventbrite.*$', '', og3 or title_text, flags=re.IGNORECASE).strip()
            name3 = re.sub(r'\s*[-–]\s*Eventbrite.*$', '', name3, flags=re.IGNORECASE).strip()
            if name3 and "eventbrite" not in name3.lower() and name3.lower() != prefix and len(name3) > 2:
                findings.append(Finding(
                    kind="identity", source="local_community_intel",
                    title="Eventbrite: @" + prefix + " → " + name3,
                    url="https://www.eventbrite.com/u/" + prefix + "/",
                    snippet="Eventbrite organizer: prefix=" + prefix + " name=" + name3,
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "eventbrite",
                          "value": prefix, "real_name": name3},
                ))
            elif len(html3) > 1000:
                findings.append(Finding(
                    kind="account", source="local_community_intel",
                    title="Eventbrite: profile exists for @" + prefix,
                    url="https://www.eventbrite.com/u/" + prefix + "/",
                    snippet="Eventbrite: organizer profile found for prefix=" + prefix,
                    evidence="page_check", tier=2,
                    data={"class": "account", "platform": "eventbrite", "value": prefix},
                ))
    except Exception:
        pass

    # 4. Luma profile (event hosting)
    try:
        luma_resp = await client.get(
            "https://lu.ma/" + prefix,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if luma_resp.status_code == 200:
            html4 = luma_resp.text
            m4 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html4, re.IGNORECASE)
            og4 = m4.group(1).strip() if m4 else ""
            name4 = re.sub(r'\s*\|\s*Luma.*$', '', og4, flags=re.IGNORECASE).strip()
            name4 = re.sub(r'\s*[-–]\s*Luma.*$', '', name4, flags=re.IGNORECASE).strip()
            if name4 and "luma" not in name4.lower() and name4.lower() != prefix and len(name4) > 2:
                findings.append(Finding(
                    kind="identity", source="local_community_intel",
                    title="Luma: @" + prefix + " → " + name4,
                    url="https://lu.ma/" + prefix,
                    snippet="Luma host: prefix=" + prefix + " name=" + name4,
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "luma",
                          "value": prefix, "real_name": name4},
                ))
            elif len(html4) > 500 and "lu.ma" in str(luma_resp.url):
                findings.append(Finding(
                    kind="account", source="local_community_intel",
                    title="Luma: profile found for @" + prefix,
                    url="https://lu.ma/" + prefix,
                    snippet="Luma: profile page exists for prefix=" + prefix,
                    evidence="page_check", tier=2,
                    data={"class": "account", "platform": "luma", "value": prefix},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="local_community_intel: no community profiles found for " + prefix)
    return ModuleResult(findings=findings)
