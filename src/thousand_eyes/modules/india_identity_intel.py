"""India identity intelligence — Naukri, Internshala, LinkedIn India, Shiksha, Workat.tech.

Finds real names and professional profiles of Indian users by checking major
Indian job and education platforms for the given email or handle.
"""
from __future__ import annotations

import re
from urllib.parse import quote

from ..http import Client
from ..models import Finding, ModuleResult


def _og_title(html: str) -> str:
    m = re.search(r'<meta[^>]+property=["\']og:title["\'][^>]+content=["\']([^"\']+)["\']', html, re.I)
    if not m:
        m = re.search(r'<meta[^>]+content=["\']([^"\']+)["\'][^>]+property=["\']og:title["\']', html, re.I)
    return m.group(1).strip() if m else ""


def _clean_name(title: str, platform_words: list[str], handle: str) -> str:
    """Strip site-specific suffixes and check the result is a plausible real name."""
    t = title
    for word in platform_words:
        t = re.sub(re.escape(word) + r".*$", "", t, flags=re.I).strip()
    t = re.sub(r"\s*[|\-–]\s*.*$", "", t).strip()
    if not t or t.lower() == handle.lower():
        return ""
    if len(t) < 3 or len(t) > 80:
        return ""
    return t


async def india_identity_intel(client: Client, seed: str) -> ModuleResult:
    """Check Indian professional/education platforms for the email or handle."""
    seed = seed.strip()
    if not seed:
        return ModuleResult(skipped="india_identity_intel: no seed")

    is_email = "@" in seed
    if is_email:
        handle = seed.split("@")[0].lower().split("+")[0]
        email = seed
    else:
        handle = seed.lstrip("@").lower()
        email = seed

    if not handle:
        return ModuleResult(skipped="india_identity_intel: no handle derived")

    findings: list[Finding] = []
    headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}

    # 1. Naukri.com profile
    naukri_url = "https://www.naukri.com/mnjuser/profile?id=" + quote(handle)
    try:
        r = await client.get(naukri_url, headers=headers)
        if r.status_code == 200:
            name = _clean_name(_og_title(r.text), [" - Naukri", "naukri", " - Upload"], handle)
            if name:
                findings.append(Finding(
                    kind="identity", source="india_identity_intel",
                    title="Naukri profile: " + handle + " → " + name,
                    url=naukri_url, snippet="Naukri.com: handle=" + handle + " real_name=" + name,
                    evidence="body_named", tier=1,
                    data={"class": "identity", "platform": "naukri", "value": handle, "real_name": name},
                ))
    except Exception:
        pass

    # 2. Internshala profile
    internshala_url = "https://internshala.com/student/profile/" + quote(handle)
    try:
        r = await client.get(internshala_url, headers=headers)
        if r.status_code == 200:
            name = _clean_name(_og_title(r.text), [" - Internshala", "internshala", "'s profile"], handle)
            if name:
                findings.append(Finding(
                    kind="identity", source="india_identity_intel",
                    title="Internshala profile: " + handle + " → " + name,
                    url=internshala_url, snippet="Internshala: handle=" + handle + " real_name=" + name,
                    evidence="body_named", tier=1,
                    data={"class": "identity", "platform": "internshala", "value": handle, "real_name": name},
                ))
    except Exception:
        pass

    # 3. LinkedIn India email search (for email seeds)
    if is_email:
        li_url = "https://www.linkedin.com/pub/dir/?email=" + quote(email)
        try:
            r = await client.get(li_url, headers=headers)
            if r.status_code == 200 and "profile" in r.text.lower():
                # Extract profile links
                li_profiles = re.findall(r'href="(https://www\.linkedin\.com/in/[^"?]+)"', r.text)
                for prof_url in li_profiles[:2]:
                    findings.append(Finding(
                        kind="identity", source="india_identity_intel",
                        title="LinkedIn India: email matches profile",
                        url=prof_url, snippet="LinkedIn pub/dir email search matched: " + email,
                        evidence="body_named", tier=1,
                        data={"class": "identity", "platform": "linkedin", "value": email},
                    ))
        except Exception:
            pass

    # 4. Shiksha profile
    shiksha_url = "https://www.shiksha.com/profile/" + quote(handle)
    try:
        r = await client.get(shiksha_url, headers=headers)
        if r.status_code == 200:
            name = _clean_name(_og_title(r.text), [" - Shiksha", "shiksha", "'s Profile"], handle)
            if name:
                findings.append(Finding(
                    kind="identity", source="india_identity_intel",
                    title="Shiksha profile: " + handle + " → " + name,
                    url=shiksha_url, snippet="Shiksha.com: handle=" + handle + " real_name=" + name,
                    evidence="body_named", tier=1,
                    data={"class": "identity", "platform": "shiksha", "value": handle, "real_name": name},
                ))
    except Exception:
        pass

    # 5. Workat.tech profile
    workat_url = "https://workat.tech/" + quote(handle)
    try:
        r = await client.get(workat_url, headers=headers)
        if r.status_code == 200:
            name = _clean_name(_og_title(r.text), [" - workat.tech", "workat.tech", "'s Profile"], handle)
            if not name:
                # Try JSON-LD or title tag
                tm = re.search(r"<title>([^<]+)</title>", r.text, re.I)
                if tm:
                    name = _clean_name(tm.group(1), [" - workat.tech", "workat.tech"], handle)
            if name:
                findings.append(Finding(
                    kind="identity", source="india_identity_intel",
                    title="Workat.tech profile: " + handle + " → " + name,
                    url=workat_url, snippet="Workat.tech: handle=" + handle + " real_name=" + name,
                    evidence="body_named", tier=1,
                    data={"class": "identity", "platform": "workat_tech", "value": handle, "real_name": name},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="india_identity_intel: no profiles found for " + seed[:60])
    return ModuleResult(findings=findings)
