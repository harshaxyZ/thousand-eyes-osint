"""Naukri.com profile OSINT (Indian job portal) + LinkedIn public directory.

  1. GET https://www.naukri.com/{handle}-{handle}
     Naukri public profile URL format for Indian job seekers.
  2. GET https://www.naukri.com/mnjuser/profile
     og:title / og:description patterns for profile pages.
  3. LinkedIn public directory search for Indian professionals:
     GET https://www.linkedin.com/pub/dir/?keywords={handle}&country=in
  4. If seed is email, also try IndiaBix / Shine.com profile lookup.
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


async def naukri_deep_intel(client: Client, seed: str) -> ModuleResult:
    """Naukri.com + LinkedIn India directory OSINT for Indian professionals."""
    seed = seed.strip()
    if not seed:
        return ModuleResult(skipped="naukri_deep_intel: empty seed")

    findings: list[Finding] = []
    is_email = "@" in seed
    handle = seed.split("@")[0] if is_email else seed

    headers = {
        "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                      "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Safari/537.36",
        "Accept-Language": "en-US,en;q=0.9",
    }

    def extract_og(html: str, prop: str) -> str:
        m = re.search(
            r'<meta[^>]+property=["\']og:' + prop + r'["\'][^>]+content=["\']([^"\']{1,500})["\']',
            html,
        )
        if not m:
            m = re.search(
                r'<meta[^>]+content=["\']([^"\']{1,500})["\'][^>]+property=["\']og:' + prop + r'["\']',
                html,
            )
        return m.group(1).strip() if m else ""

    # 1. Naukri public profile URL (handle-handle format)
    naukri_url = "https://www.naukri.com/" + handle + "-" + handle
    try:
        resp = await client.get(naukri_url, headers=headers, follow_redirects=True)
        if resp.status_code == 200:
            html = resp.text
            og_title = extract_og(html, "title")
            og_desc = extract_og(html, "description")
            if og_title and "naukri" not in og_title.lower() and len(og_title) > 3:
                name = og_title.split("|")[0].split("-")[0].strip()
                findings.append(Finding(
                    kind="identity", source="naukri_deep_intel",
                    title="Naukri profile: " + og_title[:80],
                    url=naukri_url,
                    snippet=og_desc[:200] if og_desc else "Naukri.com professional profile",
                    evidence="profile_page", tier=2,
                    data={"class": "real_name", "value": name},
                ))
                if og_desc:
                    # Extract experience / job title
                    exp_m = re.search(r'(\d+)\s+years?\s+(?:of\s+)?experience', og_desc, re.I)
                    if exp_m:
                        findings.append(Finding(
                            kind="signal", source="naukri_deep_intel",
                            title="Experience: " + exp_m.group(0),
                            url=naukri_url,
                            snippet=og_desc[:200],
                            evidence="profile_page", tier=3,
                            data={"class": "experience", "value": exp_m.group(0)},
                        ))
    except Exception:
        pass

    # 2. Shine.com (Indian job portal) profile
    shine_url = "https://www.shine.com/profiles/" + handle
    try:
        resp = await client.get(shine_url, headers=headers, follow_redirects=True)
        if resp.status_code == 200:
            html = resp.text
            og_title = extract_og(html, "title")
            og_desc = extract_og(html, "description")
            if og_title and "shine" in og_title.lower() or (og_title and len(og_title) > 5):
                name_part = og_title.split("-")[0].split("|")[0].strip()
                findings.append(Finding(
                    kind="account", source="naukri_deep_intel",
                    title="Shine.com profile: " + og_title[:80],
                    url=shine_url,
                    snippet=og_desc[:200] if og_desc else "Shine.com professional profile",
                    evidence="profile_page", tier=3,
                    data={"class": "account", "platform": "shine.com", "value": name_part},
                ))
    except Exception:
        pass

    # 3. LinkedIn India public directory (GET only, no login)
    li_dir_url = (
        "https://www.linkedin.com/pub/dir/?keywords="
        + handle
        + "&country=in"
    )
    try:
        resp = await client.get(li_dir_url, headers=headers, follow_redirects=True)
        if resp.status_code == 200:
            html = resp.text
            # Count results
            count_m = re.search(r'(\d{1,6})\s+results?\s+for', html, re.I)
            if count_m:
                findings.append(Finding(
                    kind="signal", source="naukri_deep_intel",
                    title="LinkedIn India matches: " + count_m.group(0),
                    url=li_dir_url,
                    snippet="LinkedIn public directory: " + count_m.group(0) + " in India",
                    evidence="handle_only", tier=3,
                    data={"class": "metric", "value": count_m.group(1) + " LinkedIn India profiles"},
                ))
            # First result name
            name_m = re.search(
                r'class="[^"]*name[^"]*"[^>]*>\s*<a[^>]*>([^<]{3,60})</a>', html
            )
            if name_m:
                findings.append(Finding(
                    kind="signal", source="naukri_deep_intel",
                    title="LinkedIn India top match: " + name_m.group(1),
                    url=li_dir_url,
                    snippet="LinkedIn public directory top result",
                    evidence="handle_only", tier=3,
                    data={"class": "real_name", "value": name_m.group(1).strip()},
                ))
    except Exception:
        pass

    # 4. If email seed, try TimesJobs
    if is_email:
        tj_url = "https://www.timesjobs.com/candidate/resume-search.html?searchType=personalizedSearch&from=submit&txtKeywords=" + handle
        try:
            resp = await client.get(tj_url, headers=headers, follow_redirects=True)
            if resp.status_code == 200:
                html = resp.text
                name_m = re.search(r'<h3[^>]*class="[^"]*candidate-name[^"]*"[^>]*>([^<]{3,60})</h3>', html)
                if name_m:
                    findings.append(Finding(
                        kind="signal", source="naukri_deep_intel",
                        title="TimesJobs candidate: " + name_m.group(1),
                        url=tj_url,
                        snippet="TimesJobs candidate search result",
                        evidence="handle_only", tier=3,
                        data={"class": "real_name", "value": name_m.group(1).strip()},
                    ))
        except Exception:
            pass

    if not findings:
        return ModuleResult(error="naukri_deep_intel: no data for: " + seed)
    return ModuleResult(findings=findings)
