"""Spiritual, wellness, meditation, and personal development platform intelligence.

Spiritual and wellness platforms often carry real names and teacher/practitioner profiles:

  1. Insight Timer (keyless!):
     GET https://insighttimer.com/{handle}
     og:title: "{Full Name} | Insight Timer"

  2. Headspace Community (keyless!):
     GET https://community.headspace.com/m/{handle}
     og:title: "{Full Name}"

  3. Calm Community (keyless!):
     GET https://community.calm.com/p/{handle}
     og:title: "{Full Name}"

  4. MindBody Online (keyless!):
     GET https://www.mindbodyonline.com/explore/staff/{handle}
     og:title: "{Full Name} | Mindbody"

  5. Yoga Journal (keyless!):
     GET https://www.yogajournal.com/teacher/{handle}/
     og:title: "{Full Name} | Yoga Journal"

  6. Gaia (keyless!):
     GET https://www.gaia.com/contributor/{handle}
     og:title: "{Full Name} | Gaia"

  7. Eckhart Tolle TV (keyless!):
     GET https://www.eckharttolle.com/{handle}
     og:title: "{Full Name} | Eckhart Tolle"

  8. Chopra Center (keyless!):
     GET https://chopra.com/contributors/{handle}
     og:title: "{Full Name} | Chopra"

  9. SoundCloud (keyless! — meditation/spirituality niche):
     GET https://soundcloud.com/{handle}
     og:title: "{Full Name}"

  10. Patreon (keyless! — spiritual content creator):
      GET https://www.patreon.com/{handle}
      og:title: "{Full Name} | Patreon"

  11. Ko-fi (keyless!):
      GET https://ko-fi.com/{handle}
      og:title: "{Full Name} - Ko-fi"

  12. Donorbox (keyless!):
      GET https://donorbox.org/{handle}
      og:title: "{Campaign/Org Name} | Donorbox"

  13. GoFundMe (keyless!):
      GET https://www.gofundme.com/f/{handle}
      og:title: "{Campaign Name}"

  14. Open Collective (keyless! JSON API):
      GET https://opencollective.com/{handle}.json
      Returns: name, description, website, twitter, github

  15. Change.org (keyless!):
      GET https://www.change.org/p/{handle}
      og:title: "{Petition Title}"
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


async def insight_timer_deep_intel(client: Client, seed: str) -> ModuleResult:
    """Insight Timer teacher profile: og:title."""
    h = _h(seed)
    if not h:
        return ModuleResult(skipped="insight_timer_deep_intel: no handle")
    findings: list[Finding] = []
    try:
        r = await client.get("https://insighttimer.com/" + h, headers=_UA)
        if r.status_code == 200:
            title = _strip(_og(r.text), " | Insight Timer")
            if title and title.lower() != h.lower():
                findings.append(Finding(
                    kind="account", source="insight_timer_deep_intel",
                    title="Insight Timer: " + title,
                    url="https://insighttimer.com/" + h,
                    snippet="Insight Timer teacher: " + title,
                    evidence="profile_page", tier=2,
                    data={"class": "account", "platform": "insighttimer", "value": h},
                ))
    except Exception:
        pass
    if not findings:
        return ModuleResult(error="insight_timer_deep_intel: no data for " + h)
    return ModuleResult(findings=findings)


async def headspace_community_intel(client: Client, seed: str) -> ModuleResult:
    """Headspace community member profile: og:title."""
    h = _h(seed)
    if not h:
        return ModuleResult(skipped="headspace_community_intel: no handle")
    findings: list[Finding] = []
    try:
        r = await client.get("https://community.headspace.com/m/" + h, headers=_UA)
        if r.status_code == 200:
            title = _og(r.text)
            if title and title.lower() != h.lower():
                findings.append(Finding(
                    kind="account", source="headspace_community_intel",
                    title="Headspace Community: " + title,
                    url="https://community.headspace.com/m/" + h,
                    snippet="Headspace community member: " + title,
                    evidence="profile_page", tier=2,
                    data={"class": "account", "platform": "headspace_community", "value": h},
                ))
    except Exception:
        pass
    if not findings:
        return ModuleResult(error="headspace_community_intel: no data for " + h)
    return ModuleResult(findings=findings)


async def calm_intel_deep(client: Client, seed: str) -> ModuleResult:
    """Calm community member profile: og:title."""
    h = _h(seed)
    if not h:
        return ModuleResult(skipped="calm_intel_deep: no handle")
    findings: list[Finding] = []
    try:
        r = await client.get("https://community.calm.com/p/" + h, headers=_UA)
        if r.status_code == 200:
            title = _og(r.text)
            if title and title.lower() != h.lower():
                findings.append(Finding(
                    kind="account", source="calm_intel_deep",
                    title="Calm Community: " + title,
                    url="https://community.calm.com/p/" + h,
                    snippet="Calm community member: " + title,
                    evidence="profile_page", tier=2,
                    data={"class": "account", "platform": "calm_community", "value": h},
                ))
    except Exception:
        pass
    if not findings:
        return ModuleResult(error="calm_intel_deep: no data for " + h)
    return ModuleResult(findings=findings)


async def mindbodyonline_intel(client: Client, seed: str) -> ModuleResult:
    """MindBody wellness staff profile: og:title."""
    h = _h(seed)
    if not h:
        return ModuleResult(skipped="mindbodyonline_intel: no handle")
    findings: list[Finding] = []
    try:
        r = await client.get("https://www.mindbodyonline.com/explore/staff/" + h, headers=_UA)
        if r.status_code == 200:
            title = _strip(_og(r.text), " | Mindbody", " | MINDBODY")
            if title and title.lower() != h.lower():
                findings.append(Finding(
                    kind="account", source="mindbodyonline_intel",
                    title="MindBody: " + title,
                    url="https://www.mindbodyonline.com/explore/staff/" + h,
                    snippet="MindBody wellness staff: " + title,
                    evidence="profile_page", tier=2,
                    data={"class": "account", "platform": "mindbody", "value": h},
                ))
    except Exception:
        pass
    if not findings:
        return ModuleResult(error="mindbodyonline_intel: no data for " + h)
    return ModuleResult(findings=findings)


async def yoga_journal_intel(client: Client, seed: str) -> ModuleResult:
    """Yoga Journal teacher profile: og:title."""
    h = _h(seed)
    if not h:
        return ModuleResult(skipped="yoga_journal_intel: no handle")
    findings: list[Finding] = []
    try:
        r = await client.get("https://www.yogajournal.com/teacher/" + h + "/", headers=_UA)
        if r.status_code == 200:
            title = _strip(_og(r.text), " | Yoga Journal")
            if title and title.lower() != h.lower():
                findings.append(Finding(
                    kind="account", source="yoga_journal_intel",
                    title="Yoga Journal: " + title,
                    url="https://www.yogajournal.com/teacher/" + h + "/",
                    snippet="Yoga Journal teacher: " + title,
                    evidence="profile_page", tier=2,
                    data={"class": "account", "platform": "yogajournal", "value": h},
                ))
    except Exception:
        pass
    if not findings:
        return ModuleResult(error="yoga_journal_intel: no data for " + h)
    return ModuleResult(findings=findings)


async def gaia_intel(client: Client, seed: str) -> ModuleResult:
    """Gaia spiritual content contributor profile: og:title."""
    h = _h(seed)
    if not h:
        return ModuleResult(skipped="gaia_intel: no handle")
    findings: list[Finding] = []
    try:
        r = await client.get("https://www.gaia.com/contributor/" + h, headers=_UA)
        if r.status_code == 200:
            title = _strip(_og(r.text), " | Gaia")
            if title and title.lower() != h.lower():
                findings.append(Finding(
                    kind="account", source="gaia_intel",
                    title="Gaia: " + title,
                    url="https://www.gaia.com/contributor/" + h,
                    snippet="Gaia spiritual contributor: " + title,
                    evidence="profile_page", tier=2,
                    data={"class": "account", "platform": "gaia", "value": h},
                ))
    except Exception:
        pass
    if not findings:
        return ModuleResult(error="gaia_intel: no data for " + h)
    return ModuleResult(findings=findings)


async def eckharttv_intel(client: Client, seed: str) -> ModuleResult:
    """Eckhart Tolle TV teacher/contributor profile: og:title."""
    h = _h(seed)
    if not h:
        return ModuleResult(skipped="eckharttv_intel: no handle")
    findings: list[Finding] = []
    try:
        r = await client.get("https://www.eckharttolle.com/" + h, headers=_UA)
        if r.status_code == 200:
            title = _strip(_og(r.text), " | Eckhart Tolle", " | Eckhart TV")
            if title and title.lower() != h.lower():
                findings.append(Finding(
                    kind="account", source="eckharttv_intel",
                    title="Eckhart TV: " + title,
                    url="https://www.eckharttolle.com/" + h,
                    snippet="Eckhart Tolle TV: " + title,
                    evidence="profile_page", tier=2,
                    data={"class": "account", "platform": "eckharttv", "value": h},
                ))
    except Exception:
        pass
    if not findings:
        return ModuleResult(error="eckharttv_intel: no data for " + h)
    return ModuleResult(findings=findings)


async def chopra_intel(client: Client, seed: str) -> ModuleResult:
    """Chopra Center contributor profile: og:title."""
    h = _h(seed)
    if not h:
        return ModuleResult(skipped="chopra_intel: no handle")
    findings: list[Finding] = []
    try:
        r = await client.get("https://chopra.com/contributors/" + h, headers=_UA)
        if r.status_code == 200:
            title = _strip(_og(r.text), " | Chopra")
            if title and title.lower() != h.lower():
                findings.append(Finding(
                    kind="account", source="chopra_intel",
                    title="Chopra: " + title,
                    url="https://chopra.com/contributors/" + h,
                    snippet="Chopra Center contributor: " + title,
                    evidence="profile_page", tier=2,
                    data={"class": "account", "platform": "chopra", "value": h},
                ))
    except Exception:
        pass
    if not findings:
        return ModuleResult(error="chopra_intel: no data for " + h)
    return ModuleResult(findings=findings)


async def sound_cloud_spiritual(client: Client, seed: str) -> ModuleResult:
    """SoundCloud profile (meditation/spirituality niche): og:title."""
    h = _h(seed)
    if not h:
        return ModuleResult(skipped="sound_cloud_spiritual: no handle")
    findings: list[Finding] = []
    try:
        r = await client.get("https://soundcloud.com/" + h, headers=_UA)
        if r.status_code == 200:
            title = _og(r.text)
            if title and title.lower() != h.lower():
                findings.append(Finding(
                    kind="account", source="sound_cloud_spiritual",
                    title="SoundCloud: " + title,
                    url="https://soundcloud.com/" + h,
                    snippet="SoundCloud profile: " + title,
                    evidence="profile_page", tier=2,
                    data={"class": "account", "platform": "soundcloud", "value": h},
                ))
    except Exception:
        pass
    if not findings:
        return ModuleResult(error="sound_cloud_spiritual: no data for " + h)
    return ModuleResult(findings=findings)


async def patreon_spiritual(client: Client, seed: str) -> ModuleResult:
    """Patreon creator profile (spiritual/wellness niche): og:title."""
    h = _h(seed)
    if not h:
        return ModuleResult(skipped="patreon_spiritual: no handle")
    findings: list[Finding] = []
    try:
        r = await client.get("https://www.patreon.com/" + h, headers=_UA)
        if r.status_code == 200:
            title = _strip(_og(r.text), " | Patreon", " are creating", " is creating")
            if title and title.lower() != h.lower():
                findings.append(Finding(
                    kind="account", source="patreon_spiritual",
                    title="Patreon: " + title,
                    url="https://www.patreon.com/" + h,
                    snippet="Patreon creator: " + title,
                    evidence="profile_page", tier=2,
                    data={"class": "account", "platform": "patreon", "value": h},
                ))
    except Exception:
        pass
    if not findings:
        return ModuleResult(error="patreon_spiritual: no data for " + h)
    return ModuleResult(findings=findings)


async def ko_fi_intel(client: Client, seed: str) -> ModuleResult:
    """Ko-fi creator support page: og:title."""
    h = _h(seed)
    if not h:
        return ModuleResult(skipped="ko_fi_intel: no handle")
    findings: list[Finding] = []
    try:
        r = await client.get("https://ko-fi.com/" + h, headers=_UA)
        if r.status_code == 200:
            title = _strip(_og(r.text), " - Ko-fi", " | Ko-fi")
            if title and title.lower() != h.lower():
                findings.append(Finding(
                    kind="account", source="ko_fi_intel",
                    title="Ko-fi: " + title,
                    url="https://ko-fi.com/" + h,
                    snippet="Ko-fi creator: " + title,
                    evidence="profile_page", tier=2,
                    data={"class": "account", "platform": "kofi", "value": h},
                ))
    except Exception:
        pass
    if not findings:
        return ModuleResult(error="ko_fi_intel: no data for " + h)
    return ModuleResult(findings=findings)


async def donorbox_intel(client: Client, seed: str) -> ModuleResult:
    """Donorbox nonprofit/personal fundraiser page: og:title."""
    h = _h(seed)
    if not h:
        return ModuleResult(skipped="donorbox_intel: no handle")
    findings: list[Finding] = []
    try:
        r = await client.get("https://donorbox.org/" + h, headers=_UA)
        if r.status_code == 200:
            title = _strip(_og(r.text), " | Donorbox", " - Donorbox")
            if title and title.lower() != h.lower():
                findings.append(Finding(
                    kind="account", source="donorbox_intel",
                    title="Donorbox: " + title,
                    url="https://donorbox.org/" + h,
                    snippet="Donorbox fundraiser: " + title,
                    evidence="profile_page", tier=2,
                    data={"class": "account", "platform": "donorbox", "value": h},
                ))
    except Exception:
        pass
    if not findings:
        return ModuleResult(error="donorbox_intel: no data for " + h)
    return ModuleResult(findings=findings)


async def gofundme_intel(client: Client, seed: str) -> ModuleResult:
    """GoFundMe campaign/organizer page: og:title."""
    h = _h(seed)
    if not h:
        return ModuleResult(skipped="gofundme_intel: no handle")
    findings: list[Finding] = []
    try:
        r = await client.get("https://www.gofundme.com/f/" + h, headers=_UA)
        if r.status_code == 200:
            title = _og(r.text)
            if title and title.lower() != h.lower():
                findings.append(Finding(
                    kind="account", source="gofundme_intel",
                    title="GoFundMe: " + title,
                    url="https://www.gofundme.com/f/" + h,
                    snippet="GoFundMe campaign: " + title,
                    evidence="profile_page", tier=2,
                    data={"class": "account", "platform": "gofundme", "value": h},
                ))
    except Exception:
        pass
    if not findings:
        return ModuleResult(error="gofundme_intel: no data for " + h)
    return ModuleResult(findings=findings)


async def open_collective_intel(client: Client, seed: str) -> ModuleResult:
    """Open Collective transparent funding JSON API: name, description."""
    h = _h(seed)
    if not h:
        return ModuleResult(skipped="open_collective_intel: no handle")
    findings: list[Finding] = []
    try:
        oc_data = await client.get_json(
            "https://opencollective.com/" + h + ".json",
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if isinstance(oc_data, dict) and not oc_data.get("error"):
            name = oc_data.get("name") or ""
            description = oc_data.get("description") or ""
            website = oc_data.get("website") or ""
            twitter = oc_data.get("twitterHandle") or ""
            github = oc_data.get("githubHandle") or ""
            collective_type = oc_data.get("type") or ""

            if name:
                findings.append(Finding(
                    kind="identity" if collective_type == "USER" else "signal",
                    source="open_collective_intel",
                    title="Open Collective: " + name
                          + (" (" + collective_type + ")" if collective_type else ""),
                    url="https://opencollective.com/" + h,
                    snippet="OpenCollective: name=" + name
                            + (" desc=" + description[:40] if description else "")
                            + (" twitter=@" + twitter if twitter else "")
                            + (" github=@" + github if github else ""),
                    evidence="api_check", tier=1,
                    data={"class": "identity" if collective_type == "USER" else "affiliation",
                          "platform": "opencollective",
                          "value": h,
                          "real_name": name if collective_type == "USER" else ""},
                ))
                if twitter:
                    findings.append(Finding(
                        kind="signal", source="open_collective_intel",
                        title="Open Collective Twitter: @" + twitter,
                        url="https://twitter.com/" + twitter,
                        snippet="OpenCollective twitter=" + twitter,
                        evidence="api_check", tier=2,
                        data={"class": "account", "platform": "twitter", "value": twitter},
                        emit_lead={"kind": "handle", "value": twitter},
                    ))
                if github:
                    findings.append(Finding(
                        kind="signal", source="open_collective_intel",
                        title="Open Collective GitHub: @" + github,
                        url="https://github.com/" + github,
                        snippet="OpenCollective github=" + github,
                        evidence="api_check", tier=2,
                        data={"class": "account", "platform": "github", "value": github},
                        emit_lead={"kind": "handle", "value": github},
                    ))
                if website:
                    findings.append(Finding(
                        kind="signal", source="open_collective_intel",
                        title="Open Collective website: " + website[:50],
                        url=website,
                        snippet="OpenCollective website=" + website[:50],
                        evidence="api_check", tier=2,
                        data={"class": "url", "value": website[:50]},
                    ))
    except Exception:
        pass
    if not findings:
        return ModuleResult(error="open_collective_intel: no data for " + h)
    return ModuleResult(findings=findings)


async def change_org_intel(client: Client, seed: str) -> ModuleResult:
    """Change.org petition author page: og:title."""
    h = _h(seed)
    if not h:
        return ModuleResult(skipped="change_org_intel: no handle")
    findings: list[Finding] = []
    try:
        r = await client.get("https://www.change.org/p/" + h, headers=_UA)
        if r.status_code == 200:
            title = _og(r.text)
            if title and title.lower() != h.lower():
                findings.append(Finding(
                    kind="account", source="change_org_intel",
                    title="Change.org: " + title,
                    url="https://www.change.org/p/" + h,
                    snippet="Change.org petition: " + title,
                    evidence="profile_page", tier=2,
                    data={"class": "account", "platform": "changeorg", "value": h},
                ))
    except Exception:
        pass
    if not findings:
        return ModuleResult(error="change_org_intel: no data for " + h)
    return ModuleResult(findings=findings)
