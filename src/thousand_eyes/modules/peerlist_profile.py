"""Peerlist + Polywork + read.cv — developer portfolio identity platforms.

These platforms are explicitly built for tech professionals to showcase
their real identity and work. All require real names for professional use.

Peerlist (peerlist.io):
  - Full name, headline, bio
  - Company + role + tech stack
  - GitHub, LinkedIn, Twitter, website
  - Verified badges (domain verification)

Polywork (polywork.com):
  - Full name, pronouns, role, location
  - Multiple roles/positions
  - Social links (explicitly listed)

read.cv:
  - CV-style profile: name, role, bio
  - Experience: company, role, dates (employment history!)
  - Education: university, degree, dates
  - Social links
"""
from __future__ import annotations

import re

from ..http import Client, describe
from ..models import Finding, ModuleResult


async def peerlist_profile(client: Client, seed: str) -> ModuleResult:
    """Peerlist / read.cv professional portfolio OSINT."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="peerlist_profile: no handle")

    findings: list[Finding] = []

    # 1. Peerlist
    try:
        resp = await client.get(
            "https://peerlist.io/" + handle,
            headers={
                "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                              "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Safari/537.36",
            },
            timeout=5.0,
            follow_redirects=True,
        )
        if resp.status_code == 200:
            html = resp.text
            title_m = re.search(r'<meta property="og:title" content="([^"]{3,100})"', html)
            desc_m = re.search(r'<meta property="og:description" content="([^"]{5,300})"', html)
            # Peerlist JSON data in page
            name_m = re.search(r'"name"\s*:\s*"([^"]{2,80})"', html)
            headline_m = re.search(r'"headline"\s*:\s*"([^"]{5,200})"', html)
            company_m = re.search(r'"currentCompany"\s*:\s*"([^"]{2,80})"', html)
            loc_m = re.search(r'"location"\s*:\s*"([^"]{2,80})"', html)
            gh_m = re.search(r'"github"\s*:\s*"([^"]{1,60})"', html)
            tw_m = re.search(r'"twitter"\s*:\s*"([^"]{1,60})"', html)
            li_m = re.search(r'"linkedin"\s*:\s*"([^"]{1,80})"', html)
            web_m = re.search(r'"website"\s*:\s*"(https?://[^"]{5,100})"', html)

            name = ""
            if name_m:
                name = name_m.group(1)
            elif title_m:
                og_title = title_m.group(1).strip()
                n_m = re.match(r"^(.+?)\s*[|—]\s*Peerlist", og_title)
                name = (n_m.group(1) if n_m else og_title.replace(" on Peerlist", "")).strip()

            if name and len(name) > 1:
                findings.append(Finding(
                    kind="account", source="peerlist_profile",
                    title="Peerlist: " + name,
                    url="https://peerlist.io/" + handle,
                    snippet="Peerlist profile=" + name,
                    evidence="profile_page", tier=2,
                    data={"class": "account", "platform": "peerlist"},
                ))
                if name.lower() not in (handle.lower(), handle.lower().replace("-", " ")):
                    findings.append(Finding(
                        kind="identity", source="peerlist_profile",
                        title="Peerlist name: " + name,
                        url="https://peerlist.io/" + handle,
                        snippet="Peerlist full name=" + name,
                        evidence="profile_page", tier=1,
                        data={"class": "name", "value": name},
                    ))

            if headline_m:
                headline = headline_m.group(1)
                findings.append(Finding(
                    kind="identity", source="peerlist_profile",
                    title="Peerlist headline: " + headline[:80],
                    url="https://peerlist.io/" + handle,
                    snippet="headline=" + headline[:200],
                    evidence="profile_page", tier=2,
                    data={"class": "occupation", "value": headline[:200]},
                ))

            if company_m:
                company = company_m.group(1)
                findings.append(Finding(
                    kind="identity", source="peerlist_profile",
                    title="Peerlist company: " + company[:60],
                    url="https://peerlist.io/" + handle,
                    snippet="company=" + company,
                    evidence="profile_page", tier=1,
                    data={"class": "employer", "value": company},
                ))

            if loc_m:
                findings.append(Finding(
                    kind="identity", source="peerlist_profile",
                    title="Peerlist location: " + loc_m.group(1),
                    url="https://peerlist.io/" + handle,
                    snippet="location=" + loc_m.group(1),
                    evidence="profile_page", tier=2,
                    data={"class": "geo", "value": loc_m.group(1)},
                ))

            for platform, m_obj, platform_key in [
                ("GitHub", gh_m, "github"), ("Twitter", tw_m, "twitter"),
                ("LinkedIn", li_m, "linkedin")
            ]:
                if m_obj:
                    p_handle = m_obj.group(1).rstrip("/").split("/")[-1]
                    findings.append(Finding(
                        kind="signal", source="peerlist_profile",
                        title="Peerlist → " + platform + ": " + p_handle,
                        url=("https://github.com/" if platform == "GitHub" else
                             "https://twitter.com/" if platform == "Twitter" else
                             "https://linkedin.com/in/") + p_handle,
                        snippet="Peerlist explicit " + platform + ": " + p_handle,
                        evidence="profile_page", tier=1,
                        data={"class": "account", "platform": platform_key,
                              "value": p_handle},
                    ))
    except Exception:
        pass

    # 2. read.cv
    try:
        rcv_resp = await client.get(
            "https://read.cv/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
            timeout=5.0,
            follow_redirects=True,
        )
        if rcv_resp.status_code == 200:
            html = rcv_resp.text
            title_m = re.search(r'<title>([^<]{3,80})</title>', html)
            # Experience items
            exp_ms = re.findall(r'"company"\s*:\s*"([^"]{2,80})"', html)
            role_ms = re.findall(r'"role"\s*:\s*"([^"]{2,80})"', html)

            if title_m:
                rcv_name = title_m.group(1).replace(" | read.cv", "").strip()
                if rcv_name and len(rcv_name) > 1 and rcv_name.lower() != handle.lower():
                    findings.append(Finding(
                        kind="account", source="peerlist_profile",
                        title="read.cv: " + rcv_name,
                        url="https://read.cv/" + handle,
                        snippet="read.cv profile=" + rcv_name,
                        evidence="profile_page", tier=2,
                        data={"class": "account", "platform": "readcv"},
                    ))

            for company, role in zip(exp_ms[:3], role_ms[:3]):
                if company and role:
                    findings.append(Finding(
                        kind="identity", source="peerlist_profile",
                        title="read.cv: " + role[:40] + " at " + company[:40],
                        url="https://read.cv/" + handle,
                        snippet="Experience: " + role + " at " + company,
                        evidence="profile_page", tier=1,
                        data={"class": "employer", "value": company},
                    ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="peerlist_profile: not found on Peerlist or read.cv")
    return ModuleResult(findings=findings)
