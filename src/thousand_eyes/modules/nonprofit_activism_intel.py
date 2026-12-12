"""Nonprofit, activism, and civic platform intelligence.

Activists, volunteers, and community organizers often use real names on
civic engagement platforms — high-value identity pivot points.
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
        html, re.I
    )
    return (m.group(1) or m.group(2) or "").strip() if m else ""


def _strip(title: str, *suffixes: str) -> str:
    for suf in suffixes:
        title = re.sub(re.escape(suf) + r"$", "", title, flags=re.I).strip()
    return title


async def change_org_deep_intel(client: Client, seed: str) -> ModuleResult:
    """Change.org petition or profile lookup — og:title extraction."""
    h = _h(seed)
    # Try petition URL first
    url = f"https://www.change.org/p/{h}"
    r = await client.get(url, headers=_UA)
    if r.status_code != 200 or len(r.text) < 500:
        # Try profile URL
        url = f"https://www.change.org/u/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
    title = _strip(_og(r.text), " | Change.org", " - Change.org")
    if not title or "change.org" in title.lower():
        return ModuleResult()
    snippet = f"Change.org: {title}"
    signatures_m = re.search(r'([\d,]+)\s+signatures?', r.text, re.I)
    if signatures_m:
        snippet += f" — {signatures_m.group(1)} signatures"
    return ModuleResult(findings=[Finding(
        kind="account", source="change_org_deep_intel",
        title=f"Change.org: {title}",
        url=url,
        snippet=snippet,
        evidence="profile_page", tier=1,
        data={"class": "account", "platform": "change_org", "value": h,
              "url": url, "display_name": title},
    )])


async def moveon_intel(client: Client, seed: str) -> ModuleResult:
    """MoveOn.org petition creator lookup — og:title extraction."""
    h = _h(seed)
    url = f"https://front.moveon.org/petition/{h}/"
    r = await client.get(url, headers=_UA)
    if r.status_code != 200 or len(r.text) < 500:
        url = f"https://petitions.moveon.org/sign/{h}.html"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
    title = _strip(_og(r.text), " — MoveOn Petitions", " - MoveOn", " | MoveOn")
    if not title or "moveon" in title.lower():
        return ModuleResult()
    snippet = f"MoveOn petition: {title}"
    return ModuleResult(findings=[Finding(
        kind="account", source="moveon_intel",
        title=f"MoveOn: {title}",
        url=url,
        snippet=snippet,
        evidence="page_check", tier=2,
        data={"class": "account", "platform": "moveon", "value": h,
              "url": url, "display_name": title},
    )])


async def meetup_intel(client: Client, seed: str) -> ModuleResult:
    """Meetup.com group lookup — og:title + member count."""
    h = _h(seed)
    url = f"https://www.meetup.com/{h}/"
    r = await client.get(url, headers=_UA)
    if r.status_code != 200 or len(r.text) < 500:
        return ModuleResult()
    title = _strip(_og(r.text), "| Meetup", "- Meetup", " | Meetup")
    if not title or "meetup" in title.lower():
        return ModuleResult()
    snippet = f"Meetup group: {title}"
    members_m = re.search(r'([\d,]+)\s+members?', r.text, re.I)
    if members_m:
        snippet += f" — {members_m.group(1)} members"
    return ModuleResult(findings=[Finding(
        kind="account", source="meetup_intel",
        title=f"Meetup: {title}",
        url=url,
        snippet=snippet,
        evidence="profile_page", tier=1,
        data={"class": "account", "platform": "meetup", "value": h,
              "url": url, "display_name": title},
    )])


async def eventbrite_intel(client: Client, seed: str) -> ModuleResult:
    """Eventbrite organizer profile — og:title + event count."""
    h = _h(seed)
    url = f"https://www.eventbrite.com/o/{h}/"
    r = await client.get(url, headers=_UA)
    if r.status_code != 200 or len(r.text) < 500:
        return ModuleResult()
    title = _strip(_og(r.text), "| Eventbrite", "- Eventbrite", " | Eventbrite")
    if not title or "eventbrite" in title.lower():
        return ModuleResult()
    snippet = f"Eventbrite organizer: {title}"
    events_m = re.search(r'([\d,]+)\s+events?', r.text, re.I)
    if events_m:
        snippet += f" — {events_m.group(1)} events"
    return ModuleResult(findings=[Finding(
        kind="account", source="eventbrite_intel",
        title=f"Eventbrite: {title}",
        url=url,
        snippet=snippet,
        evidence="profile_page", tier=1,
        data={"class": "account", "platform": "eventbrite", "value": h,
              "url": url, "display_name": title},
    )])


async def donatekindly_intel(client: Client, seed: str) -> ModuleResult:
    """DonateKindly charity profile lookup — og:title extraction."""
    h = _h(seed)
    url = f"https://www.donatekindly.org/charity/{h}"
    r = await client.get(url, headers=_UA)
    if r.status_code != 200 or len(r.text) < 500:
        return ModuleResult()
    title = _strip(_og(r.text), "| DonateKindly", "- DonateKindly")
    if not title or "donatekindly" in title.lower():
        return ModuleResult()
    snippet = f"DonateKindly charity: {title}"
    return ModuleResult(findings=[Finding(
        kind="account", source="donatekindly_intel",
        title=f"DonateKindly: {title}",
        url=url,
        snippet=snippet,
        evidence="profile_page", tier=2,
        data={"class": "account", "platform": "donatekindly", "value": h,
              "url": url, "display_name": title},
    )])


async def globalgiving_intel(client: Client, seed: str) -> ModuleResult:
    """GlobalGiving project search — og:title extraction."""
    h = _h(seed)
    url = f"https://www.globalgiving.org/search/?q={h}"
    r = await client.get(url, headers=_UA)
    if r.status_code != 200 or len(r.text) < 500:
        return ModuleResult()
    # Find project/org names in search results
    m = re.search(r'<h2[^>]*class="[^"]*title[^"]*"[^>]*>\s*<a[^>]+>([^<]+)</a>', r.text)
    if not m:
        m = re.search(r'"projectTitle"\s*:\s*"([^"]+)"', r.text)
    if not m:
        return ModuleResult()
    name = m.group(1).strip()
    if not name:
        return ModuleResult()
    snippet = f"GlobalGiving project: {name}"
    return ModuleResult(findings=[Finding(
        kind="account", source="globalgiving_intel",
        title=f"GlobalGiving: {name}",
        url=url,
        snippet=snippet,
        evidence="page_check", tier=2,
        data={"class": "account", "platform": "globalgiving", "value": h,
              "url": url, "display_name": name},
    )])


async def idealist_intel(client: Client, seed: str) -> ModuleResult:
    """Idealist.org volunteer profile lookup — og:title extraction."""
    h = _h(seed)
    url = f"https://www.idealist.org/en/volunteer/{h}"
    r = await client.get(url, headers=_UA)
    if r.status_code != 200 or len(r.text) < 500:
        return ModuleResult()
    title = _strip(_og(r.text), "| Idealist", "- Idealist", " | Idealist")
    if not title or "idealist" in title.lower():
        return ModuleResult()
    snippet = f"Idealist volunteer: {title}"
    return ModuleResult(findings=[Finding(
        kind="account", source="idealist_intel",
        title=f"Idealist: {title}",
        url=url,
        snippet=snippet,
        evidence="profile_page", tier=1,
        data={"class": "account", "platform": "idealist", "value": h,
              "url": url, "display_name": title},
    )])


async def volunteermatch_deep_intel(client: Client, seed: str) -> ModuleResult:
    """VolunteerMatch organization search — og:title extraction."""
    h = _h(seed)
    url = f"https://www.volunteermatch.org/search/orgs.jsp?v=true&q={h}"
    r = await client.get(url, headers=_UA)
    if r.status_code != 200 or len(r.text) < 500:
        return ModuleResult()
    # Look for organization name in results
    m = re.search(r'<span[^>]*class="[^"]*orgName[^"]*"[^>]*>([^<]+)<', r.text)
    if not m:
        m = re.search(r'"organizationName"\s*:\s*"([^"]+)"', r.text)
    if not m:
        title = _strip(_og(r.text), "| VolunteerMatch", "- VolunteerMatch")
        if not title or "volunteermatch" in title.lower():
            return ModuleResult()
        m_name = title
    else:
        m_name = m.group(1).strip()
    if not m_name:
        return ModuleResult()
    snippet = f"VolunteerMatch org: {m_name}"
    return ModuleResult(findings=[Finding(
        kind="account", source="volunteermatch_deep_intel",
        title=f"VolunteerMatch: {m_name}",
        url=url,
        snippet=snippet,
        evidence="page_check", tier=2,
        data={"class": "account", "platform": "volunteermatch", "value": h,
              "url": url, "display_name": m_name},
    )])


async def catchafire_intel(client: Client, seed: str) -> ModuleResult:
    """Catchafire skills volunteer profile — og:title extraction."""
    h = _h(seed)
    url = f"https://www.catchafire.org/profiles/{h}/"
    r = await client.get(url, headers=_UA)
    if r.status_code != 200 or len(r.text) < 500:
        return ModuleResult()
    title = _strip(_og(r.text), "| Catchafire", "- Catchafire", " | Catchafire")
    if not title or "catchafire" in title.lower():
        return ModuleResult()
    snippet = f"Catchafire volunteer: {title}"
    return ModuleResult(findings=[Finding(
        kind="account", source="catchafire_intel",
        title=f"Catchafire: {title}",
        url=url,
        snippet=snippet,
        evidence="profile_page", tier=1,
        data={"class": "account", "platform": "catchafire", "value": h,
              "url": url, "display_name": title},
    )])


async def united_way_intel(client: Client, seed: str) -> ModuleResult:
    """United Way volunteer profile lookup — og:title extraction."""
    h = _h(seed)
    url = f"https://www.unitedway.org/volunteers/{h}"
    r = await client.get(url, headers=_UA)
    if r.status_code != 200 or len(r.text) < 500:
        return ModuleResult()
    title = _strip(_og(r.text), "| United Way", "- United Way", " | United Way Worldwide")
    if not title or "united way" in title.lower():
        return ModuleResult()
    snippet = f"United Way volunteer: {title}"
    return ModuleResult(findings=[Finding(
        kind="account", source="united_way_intel",
        title=f"United Way: {title}",
        url=url,
        snippet=snippet,
        evidence="profile_page", tier=2,
        data={"class": "account", "platform": "united_way", "value": h,
              "url": url, "display_name": title},
    )])


async def habitat_intel(client: Client, seed: str) -> ModuleResult:
    """Habitat for Humanity affiliate or volunteer lookup — og:title extraction."""
    h = _h(seed)
    url = f"https://www.habitat.org/volunteer/find-volunteer-opportunity?q={h}"
    r = await client.get(url, headers=_UA)
    if r.status_code != 200 or len(r.text) < 500:
        return ModuleResult()
    title = _strip(_og(r.text), "| Habitat for Humanity", "- Habitat for Humanity")
    if not title or "habitat" in title.lower():
        return ModuleResult()
    snippet = f"Habitat for Humanity: {title}"
    return ModuleResult(findings=[Finding(
        kind="account", source="habitat_intel",
        title=f"Habitat for Humanity: {title}",
        url=url,
        snippet=snippet,
        evidence="page_check", tier=2,
        data={"class": "account", "platform": "habitat", "value": h,
              "url": url, "display_name": title},
    )])


async def amnesty_intel(client: Client, seed: str) -> ModuleResult:
    """Amnesty International member/activist lookup — og:title."""
    h = _h(seed)
    url = f"https://www.amnesty.org/en/search/{h}/"
    r = await client.get(url, headers=_UA)
    if r.status_code != 200 or len(r.text) < 500:
        return ModuleResult()
    # Look for author/contributor name in search results
    m = re.search(r'<span[^>]*class="[^"]*author[^"]*"[^>]*>([^<]+)<', r.text)
    if not m:
        m = re.search(r'"author"\s*:\s*"([^"]+)"', r.text)
    if not m:
        return ModuleResult()
    name = m.group(1).strip()
    if not name or "amnesty" in name.lower():
        return ModuleResult()
    snippet = f"Amnesty International: {name}"
    return ModuleResult(findings=[Finding(
        kind="account", source="amnesty_intel",
        title=f"Amnesty International: {name}",
        url=url,
        snippet=snippet,
        evidence="page_check", tier=2,
        data={"class": "account", "platform": "amnesty", "value": h,
              "url": url, "display_name": name},
    )])


async def oxfam_intel(client: Client, seed: str) -> ModuleResult:
    """Oxfam volunteer community search — og:title."""
    h = _h(seed)
    url = f"https://community.oxfam.org/users/{h}"
    r = await client.get(url, headers=_UA)
    if r.status_code != 200 or len(r.text) < 500:
        return ModuleResult()
    title = _strip(_og(r.text), "| Oxfam Community", "- Oxfam", " | Oxfam")
    if not title or "oxfam" in title.lower():
        return ModuleResult()
    snippet = f"Oxfam community: {title}"
    return ModuleResult(findings=[Finding(
        kind="account", source="oxfam_intel",
        title=f"Oxfam Community: {title}",
        url=url,
        snippet=snippet,
        evidence="profile_page", tier=1,
        data={"class": "account", "platform": "oxfam", "value": h,
              "url": url, "display_name": title},
    )])


async def redcross_intel(client: Client, seed: str) -> ModuleResult:
    """Red Cross volunteer profile lookup — og:title extraction."""
    h = _h(seed)
    url = f"https://www.redcross.org/volunteer/{h}"
    r = await client.get(url, headers=_UA)
    if r.status_code != 200 or len(r.text) < 500:
        return ModuleResult()
    title = _strip(_og(r.text), "| Red Cross", "- Red Cross", " | American Red Cross")
    if not title or "red cross" in title.lower():
        return ModuleResult()
    snippet = f"Red Cross volunteer: {title}"
    return ModuleResult(findings=[Finding(
        kind="account", source="redcross_intel",
        title=f"Red Cross: {title}",
        url=url,
        snippet=snippet,
        evidence="profile_page", tier=2,
        data={"class": "account", "platform": "redcross", "value": h,
              "url": url, "display_name": title},
    )])


async def rotary_intel(client: Client, seed: str) -> ModuleResult:
    """Rotary International member profile — og:title extraction."""
    h = _h(seed)
    url = f"https://my.rotary.org/en/user/{h}"
    r = await client.get(url, headers=_UA)
    if r.status_code != 200 or len(r.text) < 500:
        return ModuleResult()
    title = _strip(_og(r.text), "| Rotary International", "- Rotary", " | My Rotary")
    if not title or "rotary" in title.lower():
        return ModuleResult()
    snippet = f"Rotary International member: {title}"
    # Try to get club name
    club_m = re.search(r'Rotary Club of ([^<"]+)', r.text)
    if club_m:
        snippet += f" (Rotary Club of {club_m.group(1).strip()})"
    return ModuleResult(findings=[Finding(
        kind="account", source="rotary_intel",
        title=f"Rotary: {title}",
        url=url,
        snippet=snippet,
        evidence="profile_page", tier=1,
        data={"class": "account", "platform": "rotary", "value": h,
              "url": url, "display_name": title},
    )])
