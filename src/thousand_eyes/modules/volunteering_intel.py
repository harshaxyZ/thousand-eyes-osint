"""Volunteering and nonprofit intelligence — VolunteerMatch, Idealist, All for Good, LinkedIn.

Volunteers often use their real names when registering for causes. This module checks
public volunteer and nonprofit directories using email prefix or handle.

Sources (all keyless):
  1. Idealist.org (keyless!):
     GET https://www.idealist.org/en/profile/{handle}
     og:title: "{Full Name} | Idealist" ← REAL NAME!

  2. VolunteerMatch (keyless!):
     GET https://www.volunteermatch.org/search/orgs.jsp?v=true&query={email}
     Search results may reveal org info tied to email.

  3. All for Good (keyless!):
     GET https://www.allforgood.org/search?q={email}
     Volunteer opportunity search — may show contact name.

  4. LinkedIn public directory:
     GET https://www.linkedin.com/pub/dir/?email={email}
     Returns public profile directory entry with name + headline.
"""
from __future__ import annotations

import re
from urllib.parse import quote

from ..http import Client
from ..models import Finding, ModuleResult


def _email_prefix(seed: str) -> str:
    if "@" in seed:
        return seed.split("@")[0].strip().lower()
    return seed.strip().lower().lstrip("@")


async def volunteering_intel(client: Client, seed: str) -> ModuleResult:
    """Volunteering intel: Idealist (real name!), VolunteerMatch, All for Good, LinkedIn dir."""
    seed = seed.strip()
    is_email = "@" in seed
    prefix = _email_prefix(seed)
    handle = prefix

    if not handle:
        return ModuleResult(skipped="volunteering_intel: empty seed")

    findings: list[Finding] = []

    # 1. Idealist profile (handle-based, works for email prefix too)
    try:
        resp = await client.get(
            "https://www.idealist.org/en/profile/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if resp.status_code == 200:
            html = resp.text
            m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html, re.IGNORECASE)
            og = m.group(1).strip() if m else ""
            name = re.sub(r'\s*\|\s*Idealist.*$', '', og, flags=re.IGNORECASE).strip()
            if name and "idealist" not in name.lower() and name.lower() != handle:
                findings.append(Finding(
                    kind="identity", source="volunteering_intel",
                    title="Idealist: @" + handle + " → " + name,
                    url="https://www.idealist.org/en/profile/" + handle,
                    snippet="Idealist: handle=" + handle + " name=" + name,
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "idealist",
                          "value": handle, "real_name": name},
                ))
            elif resp.status_code == 200 and len(html) > 500:
                findings.append(Finding(
                    kind="account", source="volunteering_intel",
                    title="Idealist: profile found for " + handle,
                    url="https://www.idealist.org/en/profile/" + handle,
                    snippet="Idealist: profile page exists for handle=" + handle,
                    evidence="page_check", tier=2,
                    data={"class": "account", "platform": "idealist", "value": handle},
                ))
    except Exception:
        pass

    # 2. VolunteerMatch search (email or handle)
    try:
        vm_query = seed if is_email else handle
        vm_resp = await client.get(
            "https://www.volunteermatch.org/search/orgs.jsp",
            params={"v": "true", "query": vm_query},
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if vm_resp.status_code == 200:
            html2 = vm_resp.text
            # Look for org names or email mentions in results
            # VolunteerMatch search results show org listings
            result_count_m = re.search(r'(\d+)\s+(?:organization|result)', html2, re.IGNORECASE)
            result_count = result_count_m.group(1) if result_count_m else ""
            # Check if email/handle appears in page (indicating a hit)
            if vm_query.lower() in html2.lower() and len(html2) > 1000:
                findings.append(Finding(
                    kind="signal", source="volunteering_intel",
                    title="VolunteerMatch: " + vm_query + " appears in search"
                          + (" (" + result_count + " results)" if result_count else ""),
                    url="https://www.volunteermatch.org/search/orgs.jsp?v=true&query=" + quote(vm_query),
                    snippet="VolunteerMatch: query=" + vm_query,
                    evidence="page_check", tier=3,
                    data={"class": "signal", "platform": "volunteermatch", "value": vm_query},
                ))
    except Exception:
        pass

    # 3. All for Good search (email or handle)
    try:
        afg_query = seed if is_email else handle
        afg_resp = await client.get(
            "https://www.allforgood.org/search",
            params={"q": afg_query},
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if afg_resp.status_code == 200:
            html3 = afg_resp.text
            if afg_query.lower() in html3.lower() and len(html3) > 500:
                findings.append(Finding(
                    kind="signal", source="volunteering_intel",
                    title="All for Good: " + afg_query + " found in volunteer search",
                    url="https://www.allforgood.org/search?q=" + quote(afg_query),
                    snippet="AllForGood: search hit for query=" + afg_query,
                    evidence="page_check", tier=3,
                    data={"class": "signal", "platform": "allforgood", "value": afg_query},
                ))
    except Exception:
        pass

    # 4. LinkedIn public directory (email only)
    if is_email:
        try:
            li_resp = await client.get(
                "https://www.linkedin.com/pub/dir/",
                params={"email": seed},
                headers={
                    "User-Agent": "Mozilla/5.0",
                    "Accept": "text/html",
                },
            )
            if li_resp.status_code == 200:
                html4 = li_resp.text
                # Look for profile names in directory listing
                name_m = re.search(r'<span[^>]*class="[^"]*name[^"]*"[^>]*>([^<]{3,60})<', html4, re.IGNORECASE)
                profile_name = name_m.group(1).strip() if name_m else ""
                # Also check og:title
                og_m = re.search(r'<title[^>]*>([^<]+)</title>', html4, re.IGNORECASE)
                og_name = og_m.group(1).strip() if og_m else ""
                display = profile_name or og_name
                if display and "linkedin" not in display.lower() and len(display) > 2:
                    findings.append(Finding(
                        kind="identity", source="volunteering_intel",
                        title="LinkedIn dir: " + seed + " → " + display,
                        url="https://www.linkedin.com/pub/dir/?email=" + quote(seed),
                        snippet="LinkedIn public dir: email=" + seed + " name=" + display,
                        evidence="page_check", tier=1,
                        data={"class": "identity", "platform": "linkedin",
                              "value": seed, "real_name": display},
                    ))
                elif li_resp.status_code == 200 and "profile" in html4.lower():
                    findings.append(Finding(
                        kind="signal", source="volunteering_intel",
                        title="LinkedIn: directory result for " + seed,
                        url="https://www.linkedin.com/pub/dir/?email=" + quote(seed),
                        snippet="LinkedIn: directory lookup hit for email=" + seed,
                        evidence="page_check", tier=2,
                        data={"class": "account", "platform": "linkedin", "value": seed},
                    ))
        except Exception:
            pass

    if not findings:
        return ModuleResult(error="volunteering_intel: no volunteering profiles found for " + handle)
    return ModuleResult(findings=findings)
