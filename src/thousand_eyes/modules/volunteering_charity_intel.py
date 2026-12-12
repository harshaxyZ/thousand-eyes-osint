"""Volunteering, charity, and crowdfunding platform intelligence.

Covers fundraising platforms, charity directories, volunteering networks.
Different from nonprofit_activism_intel.py (which covers social-movement orgs).
All passive — public APIs and profile pages only.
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


def _strip(title: str, *suffixes) -> str:
    for suf in suffixes:
        title = re.sub(re.escape(suf) + r"$", "", title, flags=re.I).strip()
    return title


async def justgiving_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """JustGiving fundraising profile: fundraiser name + amount raised."""
        h = _h(seed)
        url = f"https://www.justgiving.com/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " | JustGiving", " - JustGiving")
        if not title or "justgiving" in title.lower():
            return ModuleResult()
        amount_m = re.search(r'[£$€]([\d,]+)', r.text)
        snippet = f"JustGiving fundraiser: {title}"
        if amount_m:
            snippet += f" — raised {amount_m.group(0)}"
        return ModuleResult(findings=[Finding(
            kind="account", source="justgiving_intel",
            title=f"JustGiving: {h}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "justgiving", "value": h,
                  "url": url, "display_name": title,
                  "real_name": title if " " in title else ""},
        )])
    except Exception:
        return ModuleResult()

async def crowdfunder_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Crowdfunder UK: crowdfunding project profile."""
        h = _h(seed)
        url = f"https://www.crowdfunder.co.uk/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " | Crowdfunder", " - Crowdfunder")
        if not title or "crowdfunder" in title.lower():
            return ModuleResult()
        amount_m = re.search(r'[£$€]([\d,]+)', r.text)
        snippet = f"Crowdfunder UK: {title}"
        if amount_m:
            snippet += f" — raised {amount_m.group(0)}"
        return ModuleResult(findings=[Finding(
            kind="account", source="crowdfunder_intel",
            title=f"Crowdfunder UK: {h}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "crowdfunder", "value": h,
                  "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()

async def gofundme_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """GoFundMe fundraising organizer profile."""
        h = _h(seed)
        url = f"https://www.gofundme.com/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " | GoFundMe", " - GoFundMe", " by GoFundMe")
        if not title or "gofundme" in title.lower():
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="gofundme_intel",
            title=f"GoFundMe: {h}",
            url=url, snippet=f"GoFundMe fundraiser: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "gofundme", "value": h,
                  "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()

async def kickstarter_deep_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Kickstarter creator profile: og:title + project count."""
        h = _h(seed)
        url = f"https://www.kickstarter.com/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " — Kickstarter", " | Kickstarter", " - Kickstarter")
        if not title or "kickstarter" in title.lower():
            return ModuleResult()
        proj_m = re.search(r'(\d+)\s+(?:project|backed|created)', r.text, re.I)
        snippet = f"Kickstarter creator: {title}"
        if proj_m:
            snippet += f" — {proj_m.group(1)} project(s)"
        return ModuleResult(findings=[Finding(
            kind="account", source="kickstarter_deep_intel",
            title=f"Kickstarter: {h}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "kickstarter", "value": h,
                  "url": url, "display_name": title,
                  "real_name": title if " " in title else ""},
        )])
    except Exception:
        return ModuleResult()

async def indiegogo_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Indiegogo crowdfunding profile."""
        h = _h(seed)
        url = f"https://www.indiegogo.com/individuals/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " | Indiegogo", " - Indiegogo")
        if not title or "indiegogo" in title.lower():
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="indiegogo_intel",
            title=f"Indiegogo: {h}",
            url=url, snippet=f"Indiegogo profile: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "indiegogo", "value": h,
                  "url": url, "display_name": title,
                  "real_name": title if " " in title else ""},
        )])
    except Exception:
        return ModuleResult()

async def opencollective_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Open Collective JSON API: collective profile with contributor count."""
        h = _h(seed)
        r = await client.get(
            f"https://opencollective.com/{h}.json",
            headers={"Accept": "application/json"}
        )
        if r.status_code != 200:
            return ModuleResult()
        d = r.json() or {}
        name = d.get("name") or h
        description = d.get("description") or ""
        website = d.get("website") or ""
        members_count = d.get("membersCount") or 0
        total_raised = d.get("stats", {}).get("totalAmountSpent") or 0 if d.get("stats") else 0
        url = f"https://opencollective.com/{h}"
        snippet = f"Open Collective: {name}"
        if members_count:
            snippet += f" — {members_count} contributors"
        if description:
            snippet += f" / {description[:60]}"
        return ModuleResult(findings=[Finding(
            kind="account", source="opencollective_intel",
            title=f"Open Collective: {name}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "opencollective", "value": h,
                  "url": url, "display_name": name, "members": members_count},
        )])
    except Exception:
        return ModuleResult()

async def donorbox_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """DonorBox charity donation page profile."""
        h = _h(seed)
        url = f"https://donorbox.org/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " | Donorbox", " - Donorbox")
        if not title or "donorbox" in title.lower():
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="donorbox_intel",
            title=f"DonorBox: {h}",
            url=url, snippet=f"DonorBox charity page: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "donorbox", "value": h,
                  "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()

async def fundrize_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Funraise charity fundraising page."""
        h = _h(seed)
        url = f"https://app.funraise.io/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " | Funraise", " - Funraise")
        if not title or "funraise" in title.lower():
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="fundrize_intel",
            title=f"Funraise: {h}",
            url=url, snippet=f"Funraise charity: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "funraise", "value": h,
                  "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()

async def charity_navigator_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Charity Navigator: charity search by name/handle."""
        h = _h(seed)
        url = f"https://www.charitynavigator.org/?bay=search.results&keyword={h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        count_m = re.search(r'(\d+)\s+(?:charities?|result)s?', r.text, re.I)
        if not count_m:
            return ModuleResult()
        count = count_m.group(1)
        if int(count) == 0:
            return ModuleResult()
        snippet = f"Charity Navigator: {count} matching charities for '{h}'"
        return ModuleResult(findings=[Finding(
            kind="account", source="charity_navigator_intel",
            title=f"Charity Navigator: {h}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "charity_navigator", "value": h,
                  "url": url, "result_count": count},
        )])
    except Exception:
        return ModuleResult()

async def give_org_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Give.org BBB charity review lookup."""
        h = _h(seed)
        url = f"https://give.org/charity-reviews/all/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " | Give.org", " - Give.org", " | BBB")
        if not title or "give.org" in title.lower() or "bbb" in title.lower():
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="give_org_intel",
            title=f"Give.org: {h}",
            url=url, snippet=f"Give.org/BBB charity review: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "give_org", "value": h,
                  "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()

async def globalgiving_deep_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """GlobalGiving project leader search."""
        h = _h(seed)
        url = f"https://www.globalgiving.org/dy/search/?keywordFilter={h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        count_m = re.search(r'(\d+)\s+(?:project|result)s?', r.text, re.I)
        if not count_m:
            return ModuleResult()
        count = count_m.group(1)
        if int(count) == 0:
            return ModuleResult()
        snippet = f"GlobalGiving: {count} project(s) matching '{h}'"
        return ModuleResult(findings=[Finding(
            kind="account", source="globalgiving_deep_intel",
            title=f"GlobalGiving: {h}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "globalgiving", "value": h,
                  "url": url, "result_count": count},
        )])
    except Exception:
        return ModuleResult()

async def benevity_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Benevity corporate giving / volunteer portal profile."""
        h = _h(seed)
        url = f"https://benevity.com/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " | Benevity", " - Benevity")
        if not title or "benevity" in title.lower():
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="benevity_intel",
            title=f"Benevity: {h}",
            url=url, snippet=f"Benevity corporate giving: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "benevity", "value": h,
                  "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()

async def volunteer_world_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Volunteer World volunteering profile."""
        h = _h(seed)
        url = f"https://volunteer-world.com/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " | Volunteer World", " - Volunteer World")
        if not title or "volunteer" in title.lower():
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="volunteer_world_intel",
            title=f"Volunteer World: {h}",
            url=url, snippet=f"Volunteer World profile: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "volunteer_world", "value": h,
                  "url": url, "display_name": title,
                  "real_name": title if " " in title else ""},
        )])
    except Exception:
        return ModuleResult()

async def workaway_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Workaway volunteer travel profile."""
        h = _h(seed)
        url = f"https://www.workaway.info/profile/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " | Workaway", " - Workaway")
        if not title or "workaway" in title.lower():
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="workaway_intel",
            title=f"Workaway: {h}",
            url=url, snippet=f"Workaway volunteer profile: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "workaway", "value": h,
                  "url": url, "display_name": title,
                  "real_name": title if " " in title else ""},
        )])
    except Exception:
        return ModuleResult()

async def worldpackers_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Worldpackers volunteer travel profile."""
        h = _h(seed)
        url = f"https://www.worldpackers.com/profiles/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " | Worldpackers", " - Worldpackers")
        if not title or "worldpackers" in title.lower():
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="worldpackers_intel",
            title=f"Worldpackers: {h}",
            url=url, snippet=f"Worldpackers volunteer: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "worldpackers", "value": h,
                  "url": url, "display_name": title,
                  "real_name": title if " " in title else ""},
        )])
    except Exception:
        return ModuleResult()

