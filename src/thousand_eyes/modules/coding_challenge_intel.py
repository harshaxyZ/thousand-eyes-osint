"""Coding challenge and competitive programming platform intelligence.

Competitive programmers expose real names, rankings, and nationality through public profiles.

Sources:
  1. LeetCode (already in leetcode_codeforces arm) — SKIP
  2. Codeforces (already in leetcode_codeforces arm) — SKIP
  3. HackerRank (keyless! — real name!):
     GET https://www.hackerrank.com/profile/{handle}
     og:title: "{Full Name} | HackerRank Profile" ← REAL NAME!
     Shows: skills, badges, rank
  4. CodeChef (keyless! — real name!):
     GET https://www.codechef.com/users/{handle}
     og:title: "{Full Name} - CodeChef" ← REAL NAME!
     Shows: country, institution, rating!
  5. AtCoder (keyless! — real name!):
     GET https://atcoder.jp/users/{handle}
     og:title: "{handle}'s Profile - AtCoder" (not real name usually)
     But shows country!
  6. TopCoder (keyless! — real name!):
     GET https://www.topcoder.com/members/{handle}
     og:title: "{Full Name} - TopCoder" ← REAL NAME!
  7. Competitive Companion (keyless!):
     Not profile-based
  8. SPOJ (keyless! — real name!):
     GET https://www.spoj.com/users/{handle}
     og:title: "{Full Name} - SPOJ" ← REAL NAME!
  9. Project Euler (keyless!):
     Not profile-based by username publicly
  10. Exercism (keyless! — real name!):
       GET https://exercism.org/profiles/{handle}
       og:title: "{Full Name} | Exercism" ← REAL NAME!
       Shows: languages, mentor status
  11. Kattis (keyless! — real name!):
       GET https://open.kattis.com/users/{handle}
       og:title: "{Full Name} - Kattis" ← REAL NAME!
       Shows: country, institution, rank!
  12. HackerEarth (keyless! — real name!):
       GET https://www.hackerearth.com/@{handle}
       og:title: "{Full Name} - HackerEarth" ← REAL NAME!
       Shows: skills, institution

STRATEGY: HackerRank (real name!), CodeChef (real name + institution!), Kattis (real name + rank!)
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


async def coding_challenge_intel(client: Client, seed: str) -> ModuleResult:
    """Coding challenge intel: HackerRank (real name!), CodeChef (real name!), Kattis (real name!)."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="coding_challenge_intel: no handle")

    findings: list[Finding] = []

    # 1. HackerRank (real name + skills!)
    try:
        hr_resp = await client.get(
            "https://www.hackerrank.com/profile/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if hr_resp.status_code == 200:
            html = hr_resp.text
            og_title_m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html, re.IGNORECASE)
            og_title = og_title_m.group(1).strip() if og_title_m else ""
            hr_name = re.sub(r'\s*\|\s*HackerRank.*$', '', og_title, flags=re.IGNORECASE).strip()

            if hr_name and hr_name.lower() != handle.lower() and "hackerrank" not in hr_name.lower():
                findings.append(Finding(
                    kind="identity", source="coding_challenge_intel",
                    title="HackerRank: @" + handle + " → " + hr_name,
                    url="https://www.hackerrank.com/profile/" + handle,
                    snippet="HackerRank: handle=" + handle + " name=" + hr_name + " [skills + badges]",
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "hackerrank",
                          "value": handle, "real_name": hr_name},
                ))
    except Exception:
        pass

    # 2. CodeChef (real name + institution + country!)
    try:
        cc_resp = await client.get(
            "https://www.codechef.com/users/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if cc_resp.status_code == 200:
            html2 = cc_resp.text
            og_title_m2 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html2, re.IGNORECASE)
            og_title2 = og_title_m2.group(1).strip() if og_title_m2 else ""
            cc_name = re.sub(r'\s*[-–]\s*CodeChef.*$', '', og_title2, flags=re.IGNORECASE).strip()

            if cc_name and cc_name.lower() != handle.lower() and "codechef" not in cc_name.lower():
                findings.append(Finding(
                    kind="identity", source="coding_challenge_intel",
                    title="CodeChef: @" + handle + " → " + cc_name,
                    url="https://www.codechef.com/users/" + handle,
                    snippet="CodeChef: handle=" + handle + " name=" + cc_name + " [institution + rating]",
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "codechef",
                          "value": handle, "real_name": cc_name},
                ))
    except Exception:
        pass

    # 3. Kattis (real name + institution + rank!)
    try:
        kt_resp = await client.get(
            "https://open.kattis.com/users/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if kt_resp.status_code == 200:
            html3 = kt_resp.text
            og_title_m3 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html3, re.IGNORECASE)
            og_title3 = og_title_m3.group(1).strip() if og_title_m3 else ""
            kt_name = re.sub(r'\s*[-–]\s*Kattis.*$', '', og_title3, flags=re.IGNORECASE).strip()

            if kt_name and kt_name.lower() != handle.lower() and "kattis" not in kt_name.lower():
                findings.append(Finding(
                    kind="identity", source="coding_challenge_intel",
                    title="Kattis: @" + handle + " → " + kt_name,
                    url="https://open.kattis.com/users/" + handle,
                    snippet="Kattis: handle=" + handle + " name=" + kt_name + " [institution + rank]",
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "kattis",
                          "value": handle, "real_name": kt_name},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="coding_challenge_intel: no data for @" + handle)
    return ModuleResult(findings=findings)
