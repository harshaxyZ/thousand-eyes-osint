"""Nonprofit, activism, charity, and civic engagement platform intelligence.

Covers 15 platforms where people reveal identity through charitable work,
fundraising, volunteering, and civic activism:

  1.  Idealist.org — volunteer and nonprofit profiles
  2.  VolunteerMatch — volunteer profiles
  3.  GlobalGiving — fundraiser profiles
  4.  GoFundMe (CrowdRise) — personal fundraiser pages
  5.  JustGiving — UK charity fundraiser profiles
  6.  Virgin Money Giving — UK charitable fundraiser pages
  7.  Razoo — fundraising team pages
  8.  Rally.org — cause fundraiser pages
  9.  Causes.com — cause/campaigner profiles
 10.  ActBlue — political fundraiser pages
 11.  Fundly — fundraiser pages
 12.  MightyCause — nonprofit user profiles
 13.  Charity Navigator — EIN-based nonprofit lookup
 14.  GuideStar/Candid — nonprofit profiles by EIN/handle
 15.  CauseIQ — nonprofit data via JSON search
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult

_UA = {"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36"}


def _h(seed: str) -> str:
    return seed.split("@")[0].lower() if "@" in seed else seed.lower()


def _og(html: str) -> str:
    m = re.search(
        r'<meta[^>]+(?:property=["\']og:title["\'][^>]+content=["\']([^"\']+)["\']'
        r'|content=["\']([^"\']+)["\'][^>]+property=["\']og:title["\'])',
        html, re.I,
    )
    return (m.group(1) or m.group(2) or "").strip() if m else ""


def _strip(title: str, *suffixes: str) -> str:
    for suf in suffixes:
        title = re.sub(re.escape(suf) + r"$", "", title, flags=re.I).strip()
    return title


async def idealist_intel(client: Client, seed: str) -> ModuleResult:
    """Idealist.org volunteer/nonprofit profile."""
    h = _h(seed)
    if not h:
        return ModuleResult(skipped="idealist_intel: no handle")
    findings: list[Finding] = []
    try:
        r = await client.get(
            f"https://www.idealist.org/en/profile/{h}",
            headers=_UA,
        )
        if r.status_code == 200:
            title = _strip(_og(r.text), " | Idealist")
            if title and title.lower() not in {h.lower(), "idealist"}:
                findings.append(Finding(
                    kind="account", source="idealist_intel",
                    title=f"Idealist: {title}",
                    url=f"https://www.idealist.org/en/profile/{h}",
                    snippet=f"Idealist og:title={title}",
                    evidence="profile_page", tier=1,
                    data={"class": "account", "platform": "idealist"},
                ))
    except Exception:
        pass
    return ModuleResult(findings=findings)


async def volunteermatch_intel(client: Client, seed: str) -> ModuleResult:
    """VolunteerMatch.org volunteer profile."""
    h = _h(seed)
    if not h:
        return ModuleResult(skipped="volunteermatch_intel: no handle")
    findings: list[Finding] = []
    try:
        r = await client.get(
            f"https://www.volunteermatch.org/volunteers/vp.jsp?v={h}",
            headers=_UA,
        )
        if r.status_code == 200:
            title = _strip(_og(r.text), " | VolunteerMatch", " - VolunteerMatch")
            if title and title.lower() not in {h.lower(), "volunteermatch"}:
                findings.append(Finding(
                    kind="account", source="volunteermatch_intel",
                    title=f"VolunteerMatch: {title}",
                    url=f"https://www.volunteermatch.org/volunteers/vp.jsp?v={h}",
                    snippet=f"VolunteerMatch og:title={title}",
                    evidence="profile_page", tier=1,
                    data={"class": "account", "platform": "volunteermatch"},
                ))
    except Exception:
        pass
    return ModuleResult(findings=findings)


async def globalgiving_intel(client: Client, seed: str) -> ModuleResult:
    """GlobalGiving fundraiser profile."""
    h = _h(seed)
    if not h:
        return ModuleResult(skipped="globalgiving_intel: no handle")
    findings: list[Finding] = []
    try:
        r = await client.get(
            f"https://www.globalgiving.org/author/{h}/",
            headers=_UA,
        )
        if r.status_code == 200:
            title = _strip(_og(r.text), " | GlobalGiving")
            if title and title.lower() not in {h.lower(), "globalgiving"}:
                findings.append(Finding(
                    kind="account", source="globalgiving_intel",
                    title=f"GlobalGiving: {title}",
                    url=f"https://www.globalgiving.org/author/{h}/",
                    snippet=f"GlobalGiving og:title={title}",
                    evidence="profile_page", tier=1,
                    data={"class": "account", "platform": "globalgiving"},
                ))
    except Exception:
        pass
    return ModuleResult(findings=findings)


async def crowdrise_intel(client: Client, seed: str) -> ModuleResult:
    """GoFundMe/CrowdRise fundraiser page."""
    h = _h(seed)
    if not h:
        return ModuleResult(skipped="crowdrise_intel: no handle")
    findings: list[Finding] = []
    try:
        r = await client.get(
            f"https://www.gofundme.com/f/{h}",
            headers=_UA,
        )
        if r.status_code == 200:
            title = _strip(_og(r.text), " - GoFundMe")
            if title and title.lower() not in {h.lower(), "gofundme"}:
                findings.append(Finding(
                    kind="account", source="crowdrise_intel",
                    title=f"GoFundMe: {title}",
                    url=f"https://www.gofundme.com/f/{h}",
                    snippet=f"GoFundMe og:title={title}",
                    evidence="profile_page", tier=1,
                    data={"class": "account", "platform": "gofundme"},
                ))
    except Exception:
        pass
    return ModuleResult(findings=findings)


async def justgiving_intel(client: Client, seed: str) -> ModuleResult:
    """JustGiving UK charity fundraiser profile."""
    h = _h(seed)
    if not h:
        return ModuleResult(skipped="justgiving_intel: no handle")
    findings: list[Finding] = []
    try:
        r = await client.get(
            f"https://www.justgiving.com/{h}",
            headers=_UA,
        )
        if r.status_code == 200:
            title = _strip(_og(r.text), " | JustGiving")
            if title and title.lower() not in {h.lower(), "justgiving"}:
                findings.append(Finding(
                    kind="account", source="justgiving_intel",
                    title=f"JustGiving: {title}",
                    url=f"https://www.justgiving.com/{h}",
                    snippet=f"JustGiving og:title={title}",
                    evidence="profile_page", tier=1,
                    data={"class": "account", "platform": "justgiving"},
                ))
    except Exception:
        pass
    return ModuleResult(findings=findings)


async def virgin_money_giving_intel(client: Client, seed: str) -> ModuleResult:
    """Virgin Money Giving charitable fundraiser page."""
    h = _h(seed)
    if not h:
        return ModuleResult(skipped="virgin_money_giving_intel: no handle")
    findings: list[Finding] = []
    try:
        r = await client.get(
            f"https://uk.virginmoneygiving.com/fundraiser-display/showROFundraiserPage.action?userUrl={h}",
            headers=_UA,
        )
        if r.status_code == 200:
            title = _strip(_og(r.text), " | Virgin Money Giving", " - Virgin Money Giving")
            if title and title.lower() not in {h.lower(), "virgin money giving"}:
                findings.append(Finding(
                    kind="account", source="virgin_money_giving_intel",
                    title=f"Virgin Money Giving: {title}",
                    url=f"https://uk.virginmoneygiving.com/fundraiser-display/showROFundraiserPage.action?userUrl={h}",
                    snippet=f"Virgin Money Giving og:title={title}",
                    evidence="profile_page", tier=1,
                    data={"class": "account", "platform": "virgin_money_giving"},
                ))
    except Exception:
        pass
    return ModuleResult(findings=findings)


async def razoo_intel(client: Client, seed: str) -> ModuleResult:
    """Razoo.com fundraising team page."""
    h = _h(seed)
    if not h:
        return ModuleResult(skipped="razoo_intel: no handle")
    findings: list[Finding] = []
    try:
        r = await client.get(
            f"https://www.razoo.com/team/{h}",
            headers=_UA,
        )
        if r.status_code == 200:
            title = _strip(_og(r.text), " | Razoo", " - Razoo")
            if title and title.lower() not in {h.lower(), "razoo"}:
                findings.append(Finding(
                    kind="account", source="razoo_intel",
                    title=f"Razoo: {title}",
                    url=f"https://www.razoo.com/team/{h}",
                    snippet=f"Razoo og:title={title}",
                    evidence="profile_page", tier=1,
                    data={"class": "account", "platform": "razoo"},
                ))
    except Exception:
        pass
    return ModuleResult(findings=findings)


async def rally_intel(client: Client, seed: str) -> ModuleResult:
    """Rally.org cause fundraiser page."""
    h = _h(seed)
    if not h:
        return ModuleResult(skipped="rally_intel: no handle")
    findings: list[Finding] = []
    try:
        r = await client.get(
            f"https://www.rally.org/{h}",
            headers=_UA,
        )
        if r.status_code == 200:
            title = _strip(_og(r.text), " | Rally", " - Rally")
            if title and title.lower() not in {h.lower(), "rally"}:
                findings.append(Finding(
                    kind="account", source="rally_intel",
                    title=f"Rally: {title}",
                    url=f"https://www.rally.org/{h}",
                    snippet=f"Rally og:title={title}",
                    evidence="profile_page", tier=1,
                    data={"class": "account", "platform": "rally"},
                ))
    except Exception:
        pass
    return ModuleResult(findings=findings)


async def causes_intel(client: Client, seed: str) -> ModuleResult:
    """Causes.com campaigner profile."""
    h = _h(seed)
    if not h:
        return ModuleResult(skipped="causes_intel: no handle")
    findings: list[Finding] = []
    try:
        r = await client.get(
            f"https://www.causes.com/{h}",
            headers=_UA,
        )
        if r.status_code == 200:
            title = _strip(_og(r.text), " | Causes", " - Causes")
            if title and title.lower() not in {h.lower(), "causes"}:
                findings.append(Finding(
                    kind="account", source="causes_intel",
                    title=f"Causes: {title}",
                    url=f"https://www.causes.com/{h}",
                    snippet=f"Causes og:title={title}",
                    evidence="profile_page", tier=1,
                    data={"class": "account", "platform": "causes"},
                ))
    except Exception:
        pass
    return ModuleResult(findings=findings)


async def actblue_intel(client: Client, seed: str) -> ModuleResult:
    """ActBlue political fundraiser page."""
    h = _h(seed)
    if not h:
        return ModuleResult(skipped="actblue_intel: no handle")
    findings: list[Finding] = []
    try:
        r = await client.get(
            f"https://www.actblue.com/fundraisers/{h}",
            headers=_UA,
        )
        if r.status_code == 200:
            title = _strip(_og(r.text), " | ActBlue", " - ActBlue")
            if title and title.lower() not in {h.lower(), "actblue"}:
                findings.append(Finding(
                    kind="account", source="actblue_intel",
                    title=f"ActBlue: {title}",
                    url=f"https://www.actblue.com/fundraisers/{h}",
                    snippet=f"ActBlue og:title={title}",
                    evidence="profile_page", tier=1,
                    data={"class": "account", "platform": "actblue"},
                ))
    except Exception:
        pass
    return ModuleResult(findings=findings)


async def fundly_intel(client: Client, seed: str) -> ModuleResult:
    """Fundly.com fundraiser page."""
    h = _h(seed)
    if not h:
        return ModuleResult(skipped="fundly_intel: no handle")
    findings: list[Finding] = []
    try:
        r = await client.get(
            f"https://fundly.com/{h}",
            headers=_UA,
        )
        if r.status_code == 200:
            title = _strip(_og(r.text), " | Fundly", " - Fundly")
            if title and title.lower() not in {h.lower(), "fundly"}:
                findings.append(Finding(
                    kind="account", source="fundly_intel",
                    title=f"Fundly: {title}",
                    url=f"https://fundly.com/{h}",
                    snippet=f"Fundly og:title={title}",
                    evidence="profile_page", tier=1,
                    data={"class": "account", "platform": "fundly"},
                ))
    except Exception:
        pass
    return ModuleResult(findings=findings)


async def mightycause_intel(client: Client, seed: str) -> ModuleResult:
    """MightyCause.com nonprofit user profile."""
    h = _h(seed)
    if not h:
        return ModuleResult(skipped="mightycause_intel: no handle")
    findings: list[Finding] = []
    try:
        r = await client.get(
            f"https://www.mightycause.com/user/profile/{h}",
            headers=_UA,
        )
        if r.status_code == 200:
            title = _strip(_og(r.text), " | MightyCause", " - MightyCause")
            if title and title.lower() not in {h.lower(), "mightycause"}:
                findings.append(Finding(
                    kind="account", source="mightycause_intel",
                    title=f"MightyCause: {title}",
                    url=f"https://www.mightycause.com/user/profile/{h}",
                    snippet=f"MightyCause og:title={title}",
                    evidence="profile_page", tier=1,
                    data={"class": "account", "platform": "mightycause"},
                ))
    except Exception:
        pass
    return ModuleResult(findings=findings)


async def charity_navigator_intel(client: Client, seed: str) -> ModuleResult:
    """Charity Navigator EIN-based nonprofit lookup."""
    h = _h(seed)
    if not h:
        return ModuleResult(skipped="charity_navigator_intel: no handle")
    findings: list[Finding] = []
    try:
        r = await client.get(
            f"https://www.charitynavigator.org/ein/{h}",
            headers=_UA,
        )
        if r.status_code == 200:
            title = _strip(_og(r.text), " | Charity Navigator", " - Charity Navigator")
            if title and title.lower() not in {h.lower(), "charity navigator"}:
                findings.append(Finding(
                    kind="account", source="charity_navigator_intel",
                    title=f"Charity Navigator: {title}",
                    url=f"https://www.charitynavigator.org/ein/{h}",
                    snippet=f"Charity Navigator og:title={title}",
                    evidence="profile_page", tier=1,
                    data={"class": "account", "platform": "charity_navigator"},
                ))
    except Exception:
        pass
    return ModuleResult(findings=findings)


async def guidestar_intel(client: Client, seed: str) -> ModuleResult:
    """GuideStar/Candid nonprofit profile."""
    h = _h(seed)
    if not h:
        return ModuleResult(skipped="guidestar_intel: no handle")
    findings: list[Finding] = []
    try:
        r = await client.get(
            f"https://www.guidestar.org/profile/{h}",
            headers=_UA,
        )
        if r.status_code == 200:
            title = _strip(_og(r.text), " | GuideStar", " - GuideStar", " | Candid", " - Candid")
            if title and title.lower() not in {h.lower(), "guidestar", "candid"}:
                findings.append(Finding(
                    kind="account", source="guidestar_intel",
                    title=f"GuideStar: {title}",
                    url=f"https://www.guidestar.org/profile/{h}",
                    snippet=f"GuideStar og:title={title}",
                    evidence="profile_page", tier=1,
                    data={"class": "account", "platform": "guidestar"},
                ))
    except Exception:
        pass
    return ModuleResult(findings=findings)


async def causeiq_intel(client: Client, seed: str) -> ModuleResult:
    """CauseIQ nonprofit data via JSON search by EIN."""
    h = _h(seed)
    if not h:
        return ModuleResult(skipped="causeiq_intel: no handle")
    findings: list[Finding] = []
    try:
        r = await client.get(
            f"https://www.causeiq.com/api/organizations/?ein={h}",
            headers=_UA,
        )
        if r.status_code == 200:
            try:
                data = r.json()
                results = data.get("results") or data.get("organizations") or []
                if isinstance(results, list) and results:
                    org = results[0]
                    name = org.get("name") or org.get("organization_name") or ""
                    if name and name.lower() not in {h.lower(), "causeiq"}:
                        findings.append(Finding(
                            kind="account", source="causeiq_intel",
                            title=f"CauseIQ: {name}",
                            url=f"https://www.causeiq.com/organizations/view/{h}/",
                            snippet=f"CauseIQ JSON name={name}",
                            evidence="api_response", tier=1,
                            data={"class": "account", "platform": "causeiq", "name": name},
                        ))
            except Exception:
                pass
    except Exception:
        pass
    return ModuleResult(findings=findings)
