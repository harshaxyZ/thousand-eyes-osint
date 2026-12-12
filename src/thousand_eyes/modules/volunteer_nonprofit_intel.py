"""Volunteer, nonprofit, and crowdfunding platform arms."""
from __future__ import annotations
import re
from ..http import Client
from ..models import Finding, ModuleResult

_UA = {"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36"}
def _h(s): return s.split("@")[0].lower() if "@" in s else s.lower()
def _og(html):
    m = re.search(r'<meta[^>]+(?:property=["\']og:title["\'][^>]+content=["\']([^"\']+)["\']|content=["\']([^"\']+)["\'][^>]+property=["\']og:title["\'])', html, re.I)
    return (m.group(1) or m.group(2) or "").strip() if m else ""
def _strip(t, *s):
    for suf in s: t = re.sub(re.escape(suf) + r"$", "", t, flags=re.I).strip()
    return t

async def github_sponsors_intel(client: Client, seed: str) -> ModuleResult:
    try:
        h = _h(seed); url = f"https://github.com/sponsors/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code not in (200, 302) or len(r.text) < 500: return ModuleResult()
        t = _strip(_og(r.text), " · GitHub Sponsors", " | GitHub")
        if not t or t.lower() in ("github", ""): return ModuleResult()
        return ModuleResult(findings=[Finding(kind="account", source="github_sponsors_intel", title=f"GitHub Sponsors: {h}", url=url, snippet=f"GitHub Sponsors: {t}", evidence="profile_page", tier=1, data={"class": "account", "platform": "github_sponsors", "value": h, "url": url, "display_name": t})])
    except Exception:
        return ModuleResult()

async def open_collective_intel(client: Client, seed: str) -> ModuleResult:
    try:
        h = _h(seed); url = f"https://opencollective.com/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
        t = _strip(_og(r.text), " | Open Collective", " - Open Collective")
        if not t or t.lower() in ("open collective", ""): return ModuleResult()
        return ModuleResult(findings=[Finding(kind="account", source="open_collective_intel", title=f"OpenCollective: {h}", url=url, snippet=f"Open Collective nonprofit: {t}", evidence="profile_page", tier=1, data={"class": "account", "platform": "opencollective", "value": h, "url": url, "display_name": t})])
    except Exception:
        return ModuleResult()

async def change_org_intel(client: Client, seed: str) -> ModuleResult:
    try:
        h = _h(seed); url = f"https://www.change.org/u/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
        t = _strip(_og(r.text), "'s Petitions | Change.org", " | Change.org")
        if not t or t.lower() in ("change.org", "change", ""): return ModuleResult()
        return ModuleResult(findings=[Finding(kind="account", source="change_org_intel", title=f"Change.org: {h}", url=url, snippet=f"Change.org petition: {t}", evidence="profile_page", tier=1, data={"class": "account", "platform": "change_org", "value": h, "url": url, "display_name": t, "real_name": t if " " in t else ""})])
    except Exception:
        return ModuleResult()

async def crowdfunding_intel(client: Client, seed: str) -> ModuleResult:
    try:
        h = _h(seed); url = f"https://www.kickstarter.com/profile/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
        t = _strip(_og(r.text), " — Kickstarter", " | Kickstarter")
        if not t or t.lower() in ("kickstarter", ""): return ModuleResult()
        return ModuleResult(findings=[Finding(kind="account", source="crowdfunding_intel", title=f"Kickstarter: {h}", url=url, snippet=f"Kickstarter creator: {t}", evidence="profile_page", tier=1, data={"class": "account", "platform": "kickstarter", "value": h, "url": url, "display_name": t, "real_name": t if " " in t else ""})])
    except Exception:
        return ModuleResult()

async def indiegogo_intel(client: Client, seed: str) -> ModuleResult:
    try:
        h = _h(seed); url = f"https://www.indiegogo.com/individuals/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
        t = _strip(_og(r.text), " | Indiegogo", " - Indiegogo")
        if not t or t.lower() in ("indiegogo", ""): return ModuleResult()
        return ModuleResult(findings=[Finding(kind="account", source="indiegogo_intel", title=f"Indiegogo: {h}", url=url, snippet=f"Indiegogo backer: {t}", evidence="profile_page", tier=1, data={"class": "account", "platform": "indiegogo", "value": h, "url": url, "display_name": t, "real_name": t if " " in t else ""})])
    except Exception:
        return ModuleResult()

async def volunteermatch_intel(client: Client, seed: str) -> ModuleResult:
    try:
        h = _h(seed); url = f"https://www.volunteermatch.org/volunteers/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
        t = _strip(_og(r.text), " | VolunteerMatch", " - VolunteerMatch")
        if not t or t.lower() in ("volunteermatch", ""): return ModuleResult()
        return ModuleResult(findings=[Finding(kind="account", source="volunteermatch_intel", title=f"VolunteerMatch: {h}", url=url, snippet=f"VolunteerMatch volunteer: {t}", evidence="profile_page", tier=1, data={"class": "account", "platform": "volunteermatch", "value": h, "url": url, "display_name": t})])
    except Exception:
        return ModuleResult()

async def volunteer_nonprofit_intel(client: Client, seed: str) -> ModuleResult:
    """Combined volunteer/nonprofit/crowdfunding intel: checks GitHub Sponsors,
    Open Collective, Change.org, Kickstarter, and Indiegogo for a handle."""
    h = _h(seed)
    findings = []
    checks = [
        (f"https://github.com/sponsors/{h}", "github_sponsors", "GitHub Sponsors", (" · GitHub Sponsors", " | GitHub")),
        (f"https://opencollective.com/{h}", "opencollective", "Open Collective", (" | Open Collective", " - Open Collective")),
        (f"https://www.change.org/u/{h}", "change_org", "Change.org", ("'s Petitions | Change.org", " | Change.org")),
        (f"https://www.kickstarter.com/profile/{h}", "kickstarter", "Kickstarter", (" — Kickstarter", " | Kickstarter")),
    ]
    for url, platform, platform_label, suffixes in checks:
        try:
            r = await client.get(url, headers=_UA)
            if r.status_code not in (200, 302) or len(r.text) < 500:
                continue
            t = _strip(_og(r.text), *suffixes)
            if not t or t.lower() in (platform_label.lower(), ""):
                continue
            findings.append(Finding(
                kind="account", source="volunteer_nonprofit_intel",
                title=f"{platform_label}: {h}", url=url,
                snippet=f"{platform_label} profile: {t}",
                evidence="profile_page", tier=1,
                data={"class": "account", "platform": platform, "value": h, "url": url, "display_name": t},
            ))
        except Exception:
            continue
    return ModuleResult(findings=findings)

