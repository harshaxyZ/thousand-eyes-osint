"""Replit + CodePen + Glitch — code playground identity OSINT.

Code playground platforms are used by developers to share projects.
They reveal identity through:
  1. Replit: full name, bio, website, role (student/professional)
     API: https://replit.com/data/profiles/{handle}
  2. CodePen: display name, location, bio, website, Twitter, GitHub
     API: https://codepen.io/{handle} (HTML scrape)
  3. Glitch.com: display name, bio, website
     API: https://api.glitch.com/v1/users/{handle}

Replit is especially valuable:
  - Has 25M+ users (huge population)
  - Shows "role" field (student, teacher, professional)
  - Shows school/organization for students
  - Public projects list → tech stack fingerprint
  - Follower count

CodePen is frontend-focused:
  - Explicit Twitter/GitHub/website links
  - Location field
  - Pro badge (paid subscriber → more committed user)
"""
from __future__ import annotations

import re

from ..http import Client, describe
from ..models import Finding, ModuleResult


async def replit_codepen(client: Client, seed: str) -> ModuleResult:
    """Replit + CodePen + Glitch code playground OSINT."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="replit_codepen: no handle")

    findings: list[Finding] = []

    # 1. Replit profile
    try:
        repl_resp = await client.get(
            "https://replit.com/@" + handle,
            headers={
                "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                              "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Safari/537.36",
            },
            timeout=5.0,
            follow_redirects=True,
        )
        if repl_resp.status_code == 200:
            html = repl_resp.text
            # Replit embeds user data in JSON
            full_name_m = re.search(r'"fullName"\s*:\s*"([^"]{2,80})"', html)
            bio_m = re.search(r'"bio"\s*:\s*"([^"]{2,300})"', html)
            roles_m = re.search(r'"roles"\s*:\s*\[([^\]]{2,200})\]', html)
            followers_m = re.search(r'"followerCount"\s*:\s*(\d+)', html)
            org_m = re.search(r'"organization"\s*:\s*"([^"]{2,80})"', html)
            is_student_m = re.search(r'"isStudent"\s*:\s*(true|false)', html)
            twitter_m = re.search(r'"twitter"\s*:\s*"([^"]{2,60})"', html)
            github_m = re.search(r'"github"\s*:\s*"([^"]{2,60})"', html)

            full_name = full_name_m.group(1) if full_name_m else ""
            if full_name and len(full_name) > 1:
                findings.append(Finding(
                    kind="account", source="replit_codepen",
                    title="Replit: @" + handle + " (" + full_name + ")",
                    url="https://replit.com/@" + handle,
                    snippet="Replit profile=" + full_name,
                    evidence="profile_page", tier=2,
                    data={"class": "account", "platform": "replit"},
                ))
                if full_name.lower() != handle.lower():
                    findings.append(Finding(
                        kind="identity", source="replit_codepen",
                        title="Replit name: " + full_name,
                        url="https://replit.com/@" + handle,
                        snippet="Replit full name=" + full_name,
                        evidence="profile_page", tier=1,
                        data={"class": "name", "value": full_name},
                    ))

            if org_m:
                findings.append(Finding(
                    kind="identity", source="replit_codepen",
                    title="Replit org/school: " + org_m.group(1),
                    url="https://replit.com/@" + handle,
                    snippet="Replit organization=" + org_m.group(1),
                    evidence="profile_page", tier=1,
                    data={"class": "employer", "value": org_m.group(1)},
                ))

            is_student = is_student_m and is_student_m.group(1) == "true"
            if is_student:
                findings.append(Finding(
                    kind="signal", source="replit_codepen",
                    title="Replit: student account",
                    url="https://replit.com/@" + handle,
                    snippet="Replit isStudent=true",
                    evidence="profile_page", tier=2,
                    data={"class": "metric", "value": "is_student=true"},
                ))

            for platform, m_obj, pkey in [
                ("Twitter", twitter_m, "twitter"), ("GitHub", github_m, "github")
            ]:
                if m_obj:
                    p_val = m_obj.group(1).lstrip("@")
                    findings.append(Finding(
                        kind="signal", source="replit_codepen",
                        title="Replit → " + platform + ": " + p_val,
                        url=("https://twitter.com/" if platform == "Twitter"
                             else "https://github.com/") + p_val,
                        snippet="Replit explicit " + platform + ": " + p_val,
                        evidence="profile_page", tier=1,
                        data={"class": "account", "platform": pkey, "value": p_val},
                    ))
    except Exception:
        pass

    # 2. CodePen profile
    try:
        cp_resp = await client.get(
            "https://codepen.io/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
            timeout=5.0,
            follow_redirects=True,
        )
        if cp_resp.status_code == 200:
            html = cp_resp.text
            cp_name_m = re.search(r'<meta property="og:title" content="([^"]{3,80})"', html)
            cp_loc_m = re.search(r'"location"\s*:\s*"([^"]{2,80})"', html)
            cp_bio_m = re.search(r'"bio"\s*:\s*"([^"]{5,200})"', html)
            cp_twitter_m = re.search(r'twitter\.com/([A-Za-z0-9_]{1,30})', html)
            cp_github_m = re.search(r'github\.com/([A-Za-z0-9_-]{1,40})', html)
            cp_web_m = re.search(r'"url"\s*:\s*"(https?://[^"]{5,100})"', html)

            if cp_name_m:
                cp_name = cp_name_m.group(1).replace(" on CodePen", "").strip()
                if cp_name and cp_name.lower() != handle.lower():
                    findings.append(Finding(
                        kind="account", source="replit_codepen",
                        title="CodePen: " + cp_name,
                        url="https://codepen.io/" + handle,
                        snippet="CodePen profile=" + cp_name,
                        evidence="profile_page", tier=2,
                        data={"class": "account", "platform": "codepen"},
                    ))

            if cp_loc_m:
                findings.append(Finding(
                    kind="identity", source="replit_codepen",
                    title="CodePen location: " + cp_loc_m.group(1),
                    url="https://codepen.io/" + handle,
                    snippet="location=" + cp_loc_m.group(1),
                    evidence="profile_page", tier=2,
                    data={"class": "geo", "value": cp_loc_m.group(1)},
                ))

            for platform, m_obj, pkey in [
                ("Twitter", cp_twitter_m, "twitter"), ("GitHub", cp_github_m, "github")
            ]:
                if m_obj and m_obj.group(1).lower() not in (handle.lower(), "share", "web"):
                    findings.append(Finding(
                        kind="signal", source="replit_codepen",
                        title="CodePen → " + platform + ": " + m_obj.group(1),
                        url=("https://twitter.com/" if platform == "Twitter"
                             else "https://github.com/") + m_obj.group(1),
                        snippet="CodePen " + platform + " link: " + m_obj.group(1),
                        evidence="profile_page", tier=1,
                        data={"class": "account", "platform": pkey,
                              "value": m_obj.group(1)},
                    ))
    except Exception:
        pass

    # 3. Glitch.com API
    try:
        gl_data = await client.get_json(
            "https://api.glitch.com/v1/users/by/login?login=" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
            timeout=4.0,
        )
        if isinstance(gl_data, dict) and gl_data.get("login"):
            gl_name = gl_data.get("name") or ""
            gl_desc = gl_data.get("description") or ""
            if gl_name:
                findings.append(Finding(
                    kind="account", source="replit_codepen",
                    title="Glitch: " + gl_name,
                    url="https://glitch.com/@" + handle,
                    snippet="Glitch user=" + gl_name + " desc=" + gl_desc[:80],
                    evidence="profile_page", tier=2,
                    data={"class": "account", "platform": "glitch"},
                ))
                if gl_name.lower() != handle.lower():
                    findings.append(Finding(
                        kind="identity", source="replit_codepen",
                        title="Glitch name: " + gl_name,
                        url="https://glitch.com/@" + handle,
                        snippet="Glitch real name=" + gl_name,
                        evidence="profile_page", tier=1,
                        data={"class": "name", "value": gl_name},
                    ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="replit_codepen: not found on Replit, CodePen, or Glitch")
    return ModuleResult(findings=findings)
