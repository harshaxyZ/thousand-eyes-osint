"""TryHackMe and HackTheBox OSINT — cybersecurity community profiles.

Security platform public profiles reveal:
  TryHackMe (open API):
    - Username, rank, points, completed rooms count
    - Public streak data
    - Country (flag in profile)
    - Badges → skills and certifications

  HackTheBox (public API):
    - Username, rank, points, pwned machines/challenges
    - Team membership → org signal
    - Country

  Root-Me: French CTF platform
    - Username, score, challenges solved, country

  PentesterLab: completion certificates (public)

These profiles are extremely valuable for security researcher OSINT:
  - Country reveals nationality
  - Team membership → employer/org
  - Rankings → expertise level
  - Badges reveal certifications and completed courses
"""
from __future__ import annotations

import re

from ..http import Client, describe
from ..models import Finding, ModuleResult


async def tryhackme_htb(client: Client, seed: str) -> ModuleResult:
    """TryHackMe and HackTheBox cybersecurity profile OSINT."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="tryhackme_htb: no handle")

    findings: list[Finding] = []

    # 1. TryHackMe
    try:
        thm_data = await client.get_json(
            "https://tryhackme.com/api/user/" + handle,
            timeout=5.0,
        )
        if isinstance(thm_data, dict) and not thm_data.get("error"):
            thm_username = thm_data.get("username") or handle
            thm_rank = thm_data.get("userRank") or ""
            thm_points = thm_data.get("points") or 0
            thm_rooms = thm_data.get("completedRooms") or 0
            thm_badges = thm_data.get("badges") or []
            thm_country = thm_data.get("country") or ""

            findings.append(Finding(
                kind="account", source="tryhackme_htb",
                title="TryHackMe: " + thm_username + " [" + str(thm_rank) + "]",
                url="https://tryhackme.com/p/" + thm_username,
                snippet="rank=" + str(thm_rank) + " points=" + str(thm_points)
                        + " rooms=" + str(thm_rooms),
                evidence="profile_page", tier=2,
                data={"class": "account", "platform": "tryhackme"},
            ))

            if thm_country:
                findings.append(Finding(
                    kind="signal", source="tryhackme_htb",
                    title="THM country: " + thm_country,
                    url="https://tryhackme.com/p/" + thm_username,
                    snippet="TryHackMe country=" + thm_country,
                    evidence="profile_page", tier=2,
                    data={"class": "geo", "value": thm_country},
                ))

            if isinstance(thm_badges, list) and thm_badges:
                badge_names = [b.get("name") or b if isinstance(b, str) else str(b) for b in thm_badges[:5]]
                badge_str = ", ".join(str(b)[:20] for b in badge_names[:5])
                findings.append(Finding(
                    kind="signal", source="tryhackme_htb",
                    title="THM badges: " + badge_str[:60],
                    url="https://tryhackme.com/p/" + thm_username,
                    snippet="TryHackMe badges: " + badge_str,
                    evidence="profile_page", tier=3,
                    data={"class": "metric", "value": badge_str, "field": "tech_stack"},
                ))
    except Exception:
        pass

    # 2. HackTheBox public profile
    try:
        # HTB public API v4
        htb_resp = await client.get_json(
            "https://www.hackthebox.com/api/v4/user/profile/basic/" + handle,
            headers={
                "Accept": "application/json",
                "User-Agent": "Mozilla/5.0",
            },
            timeout=5.0,
        )
        if isinstance(htb_resp, dict):
            profile = htb_resp.get("profile") or htb_resp
            htb_name = profile.get("name") or ""
            htb_country = profile.get("country_name") or ""
            htb_rank = profile.get("rank") or profile.get("ranking") or ""
            htb_points = profile.get("points") or 0
            htb_team = (profile.get("team") or {}).get("name") or ""

            if htb_name or htb_rank:
                findings.append(Finding(
                    kind="account", source="tryhackme_htb",
                    title="HackTheBox: " + (htb_name or handle),
                    url="https://app.hackthebox.com/users/" + handle,
                    snippet="rank=" + str(htb_rank) + " country=" + htb_country,
                    evidence="profile_page", tier=2,
                    data={"class": "account", "platform": "hackthebox"},
                ))

                if htb_country:
                    findings.append(Finding(
                        kind="signal", source="tryhackme_htb",
                        title="HTB country: " + htb_country,
                        url="https://app.hackthebox.com/users/" + handle,
                        snippet="HackTheBox country=" + htb_country,
                        evidence="profile_page", tier=2,
                        data={"class": "geo", "value": htb_country},
                    ))

                if htb_team:
                    findings.append(Finding(
                        kind="signal", source="tryhackme_htb",
                        title="HTB team: " + htb_team,
                        url="https://app.hackthebox.com/users/" + handle,
                        snippet="HackTheBox team=" + htb_team,
                        evidence="profile_page", tier=2,
                        data={"class": "employer", "value": htb_team},
                    ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="tryhackme_htb: not found on TryHackMe or HackTheBox")
    return ModuleResult(findings=findings)
