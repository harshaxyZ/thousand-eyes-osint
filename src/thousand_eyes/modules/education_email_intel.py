"""Education platform intelligence via email — Coursera, edX, Khan Academy, Duolingo, Udemy.

Email prefix → username check on major learning platforms. Useful when the target's
email handle (e.g. jsmith from jsmith@gmail.com) also serves as their platform username.

Sources (all keyless):
  1. Coursera learner profile:
     GET https://www.coursera.org/user/i/{email_prefix}
     200 = profile exists; og:title has full name

  2. edX learner profile:
     GET https://courses.edx.org/u/{email_prefix}
     200 = profile exists; og:title "{Full Name} | edX"

  3. Khan Academy profile:
     GET https://www.khanacademy.org/profile/{email_prefix}
     200 = profile exists; og:title "{Full Name} | Khan Academy"

  4. Duolingo profile:
     GET https://www.duolingo.com/profile/{email_prefix}
     og:title: "{Name} on Duolingo"

  5. Udemy instructor/learner:
     GET https://www.udemy.com/user/{email_prefix}/
     og:title: "{Full Name} - Udemy"
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


def _email_prefix(seed: str) -> str:
    """Return the local-part of an email address."""
    if "@" in seed:
        return seed.split("@")[0].strip().lower()
    return seed.strip().lower()


async def education_email_intel(client: Client, seed: str) -> ModuleResult:
    """Education platform intel (email seed): Coursera, edX, Khan Academy, Duolingo, Udemy."""
    seed = seed.strip()
    if not seed:
        return ModuleResult(skipped="education_email_intel: empty seed")

    prefix = _email_prefix(seed)
    if not prefix:
        return ModuleResult(skipped="education_email_intel: no prefix")

    findings: list[Finding] = []

    # 1. Coursera learner profile
    try:
        resp = await client.get(
            "https://www.coursera.org/user/i/" + prefix,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if resp.status_code == 200:
            html = resp.text
            m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html, re.IGNORECASE)
            og = m.group(1).strip() if m else ""
            name = re.sub(r'\s*[-–|]\s*Coursera.*$', '', og, flags=re.IGNORECASE).strip()
            if name and "coursera" not in name.lower() and name.lower() != prefix:
                findings.append(Finding(
                    kind="identity", source="education_email_intel",
                    title="Coursera: " + prefix + " → " + name,
                    url="https://www.coursera.org/user/i/" + prefix,
                    snippet="Coursera profile: prefix=" + prefix + " name=" + name,
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "coursera",
                          "value": prefix, "real_name": name},
                ))
            elif resp.status_code == 200 and not name:
                findings.append(Finding(
                    kind="account", source="education_email_intel",
                    title="Coursera: profile exists for " + prefix,
                    url="https://www.coursera.org/user/i/" + prefix,
                    snippet="Coursera: profile page found for prefix=" + prefix,
                    evidence="page_check", tier=2,
                    data={"class": "account", "platform": "coursera", "value": prefix},
                ))
    except Exception:
        pass

    # 2. edX learner profile
    try:
        edx_resp = await client.get(
            "https://courses.edx.org/u/" + prefix,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if edx_resp.status_code == 200:
            html2 = edx_resp.text
            m2 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html2, re.IGNORECASE)
            og2 = m2.group(1).strip() if m2 else ""
            name2 = re.sub(r'\s*\|\s*edX.*$', '', og2, flags=re.IGNORECASE).strip()
            name2 = re.sub(r'\s*[-–]\s*edX.*$', '', name2, flags=re.IGNORECASE).strip()
            if name2 and "edx" not in name2.lower() and name2.lower() != prefix:
                findings.append(Finding(
                    kind="identity", source="education_email_intel",
                    title="edX: " + prefix + " → " + name2,
                    url="https://courses.edx.org/u/" + prefix,
                    snippet="edX profile: prefix=" + prefix + " name=" + name2,
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "edx",
                          "value": prefix, "real_name": name2},
                ))
            elif not name2:
                findings.append(Finding(
                    kind="account", source="education_email_intel",
                    title="edX: profile exists for " + prefix,
                    url="https://courses.edx.org/u/" + prefix,
                    snippet="edX: profile page found for prefix=" + prefix,
                    evidence="page_check", tier=2,
                    data={"class": "account", "platform": "edx", "value": prefix},
                ))
    except Exception:
        pass

    # 3. Khan Academy profile
    try:
        ka_resp = await client.get(
            "https://www.khanacademy.org/profile/" + prefix,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if ka_resp.status_code == 200:
            html3 = ka_resp.text
            m3 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html3, re.IGNORECASE)
            og3 = m3.group(1).strip() if m3 else ""
            name3 = re.sub(r'\s*\|\s*Khan Academy.*$', '', og3, flags=re.IGNORECASE).strip()
            if name3 and "khan" not in name3.lower() and name3.lower() != prefix:
                findings.append(Finding(
                    kind="identity", source="education_email_intel",
                    title="Khan Academy: " + prefix + " → " + name3,
                    url="https://www.khanacademy.org/profile/" + prefix,
                    snippet="KhanAcademy: prefix=" + prefix + " name=" + name3,
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "khanacademy",
                          "value": prefix, "real_name": name3},
                ))
    except Exception:
        pass

    # 4. Duolingo profile
    try:
        duo_resp = await client.get(
            "https://www.duolingo.com/profile/" + prefix,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if duo_resp.status_code == 200:
            html4 = duo_resp.text
            m4 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html4, re.IGNORECASE)
            og4 = m4.group(1).strip() if m4 else ""
            # Format: "{Name} on Duolingo"
            name4 = re.sub(r'\s+on\s+Duolingo.*$', '', og4, flags=re.IGNORECASE).strip()
            if name4 and "duolingo" not in name4.lower() and name4.lower() != prefix:
                # Check streak from JSON-LD if present
                streak_m = re.search(r'"streak"\s*:\s*(\d+)', html4)
                streak = streak_m.group(1) if streak_m else ""
                findings.append(Finding(
                    kind="identity", source="education_email_intel",
                    title="Duolingo: " + prefix + " → " + name4
                          + (" (streak " + streak + "d)" if streak else ""),
                    url="https://www.duolingo.com/profile/" + prefix,
                    snippet="Duolingo: prefix=" + prefix + " name=" + name4
                            + (" streak=" + streak if streak else ""),
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "duolingo",
                          "value": prefix, "real_name": name4},
                ))
    except Exception:
        pass

    # 5. Udemy instructor/user profile
    try:
        udemy_resp = await client.get(
            "https://www.udemy.com/user/" + prefix + "/",
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if udemy_resp.status_code == 200:
            html5 = udemy_resp.text
            m5 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html5, re.IGNORECASE)
            og5 = m5.group(1).strip() if m5 else ""
            name5 = re.sub(r'\s*[-–]\s*Udemy.*$', '', og5, flags=re.IGNORECASE).strip()
            students_m = re.search(r'(\d[\d,]+)\s*student', html5, re.IGNORECASE)
            students = students_m.group(1) if students_m else ""
            if name5 and "udemy" not in name5.lower() and name5.lower() != prefix:
                findings.append(Finding(
                    kind="identity", source="education_email_intel",
                    title="Udemy: " + prefix + " → " + name5
                          + (" (" + students + " students)" if students else ""),
                    url="https://www.udemy.com/user/" + prefix + "/",
                    snippet="Udemy: prefix=" + prefix + " name=" + name5
                            + (" students=" + students if students else ""),
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "udemy",
                          "value": prefix, "real_name": name5},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="education_email_intel: no education profiles found for " + prefix)
    return ModuleResult(findings=findings)
