"""Productivity, business, and SaaS platform community intelligence.

15 arms covering Notion, Airtable, Monday, Asana, Basecamp, Trello, Zapier,
HubSpot, Salesforce, Zendesk, Freshdesk, Intercom, ClickUp, Typeform, Pipedrive.
"""
from __future__ import annotations
import re
from ..http import Client
from ..models import Finding, ModuleResult

_UA = {"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36"}

def _h(seed): return seed.split("@")[0].lower() if "@" in seed else seed.lower()

def _og(html):
    m = re.search(r'<meta[^>]+(?:property=["\']og:title["\'][^>]+content=["\']([^"\']+)["\']|content=["\']([^"\']+)["\'][^>]+property=["\']og:title["\'])', html, re.I)
    return (m.group(1) or m.group(2) or "").strip() if m else ""

def _strip(title, *suffixes):
    for suf in suffixes:
        title = re.sub(re.escape(suf) + r"$", "", title, flags=re.I).strip()
    return title


async def notion_intel(client: Client, seed: str) -> ModuleResult:
    """Notion.so public profile page."""
    h = _h(seed)
    url = f"https://www.notion.so/@{h}"
    try:
        r = await client.get(url, headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500:
        return ModuleResult()
    og = _strip(_og(r.text), " | Notion")
    if not og:
        return ModuleResult()
    return ModuleResult(findings=[Finding(
        kind="account", source="notion_intel",
        title=f"Notion: {og}", url=url,
        snippet=f"Notion profile: {og}",
        evidence="profile_page", tier=2,
        data={"class": "account", "platform": "notion", "value": h, "url": url, "display_name": og},
    )])


async def airtable_intel(client: Client, seed: str) -> ModuleResult:
    """Airtable community profile page."""
    h = _h(seed)
    url = f"https://community.airtable.com/u/{h}"
    try:
        r = await client.get(url, headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500:
        return ModuleResult()
    og = _strip(_og(r.text), " - Airtable Community", " | Airtable Community")
    if not og:
        return ModuleResult()
    return ModuleResult(findings=[Finding(
        kind="account", source="airtable_intel",
        title=f"Airtable Community: {og}", url=url,
        snippet=f"Airtable community member: {og}",
        evidence="profile_page", tier=2,
        data={"class": "account", "platform": "airtable_community", "value": h, "url": url, "display_name": og},
    )])


async def monday_intel(client: Client, seed: str) -> ModuleResult:
    """Monday.com community profile (Discourse JSON)."""
    h = _h(seed)
    url = f"https://community.monday.com/u/{h}.json"
    try:
        r = await client.get(url, headers={"Accept": "application/json", **_UA})
    except Exception:
        return ModuleResult()
    if r.status_code != 200:
        return ModuleResult()
    try:
        d = r.json()
    except Exception:
        return ModuleResult()
    name = d.get("user", {}).get("name") or d.get("user", {}).get("username")
    if not name:
        return ModuleResult()
    profile_url = f"https://community.monday.com/u/{h}"
    return ModuleResult(findings=[Finding(
        kind="account", source="monday_intel",
        title=f"Monday.com Community: {name}", url=profile_url,
        snippet=f"Monday.com community member: {name}",
        evidence="api_json", tier=2,
        data={"class": "account", "platform": "monday_community", "value": h, "url": profile_url, "display_name": name},
    )])


async def asana_intel(client: Client, seed: str) -> ModuleResult:
    """Asana community profile (Discourse JSON)."""
    h = _h(seed)
    url = f"https://forum.asana.com/u/{h}.json"
    try:
        r = await client.get(url, headers={"Accept": "application/json", **_UA})
    except Exception:
        return ModuleResult()
    if r.status_code != 200:
        return ModuleResult()
    try:
        d = r.json()
    except Exception:
        return ModuleResult()
    name = d.get("user", {}).get("name") or d.get("user", {}).get("username")
    if not name:
        return ModuleResult()
    profile_url = f"https://forum.asana.com/u/{h}"
    return ModuleResult(findings=[Finding(
        kind="account", source="asana_intel",
        title=f"Asana Forum: {name}", url=profile_url,
        snippet=f"Asana forum member: {name}",
        evidence="api_json", tier=2,
        data={"class": "account", "platform": "asana_forum", "value": h, "url": profile_url, "display_name": name},
    )])


async def basecamp_intel(client: Client, seed: str) -> ModuleResult:
    """Basecamp community profile page."""
    h = _h(seed)
    url = f"https://community.basecamp.com/u/{h}"
    try:
        r = await client.get(url, headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500:
        return ModuleResult()
    og = _strip(_og(r.text), " - Basecamp Community", " | Basecamp Community")
    if not og:
        return ModuleResult()
    return ModuleResult(findings=[Finding(
        kind="account", source="basecamp_intel",
        title=f"Basecamp Community: {og}", url=url,
        snippet=f"Basecamp community member: {og}",
        evidence="profile_page", tier=2,
        data={"class": "account", "platform": "basecamp_community", "value": h, "url": url, "display_name": og},
    )])


async def trello_intel(client: Client, seed: str) -> ModuleResult:
    """Trello public profile page."""
    h = _h(seed)
    url = f"https://trello.com/{h}"
    try:
        r = await client.get(url, headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500:
        return ModuleResult()
    og = _strip(_og(r.text), " | Trello")
    if not og:
        return ModuleResult()
    return ModuleResult(findings=[Finding(
        kind="account", source="trello_intel",
        title=f"Trello: {og}", url=url,
        snippet=f"Trello profile: {og}",
        evidence="profile_page", tier=2,
        data={"class": "account", "platform": "trello", "value": h, "url": url, "display_name": og},
    )])


async def zapier_intel(client: Client, seed: str) -> ModuleResult:
    """Zapier community profile (Discourse JSON)."""
    h = _h(seed)
    url = f"https://community.zapier.com/u/{h}.json"
    try:
        r = await client.get(url, headers={"Accept": "application/json", **_UA})
    except Exception:
        return ModuleResult()
    if r.status_code != 200:
        return ModuleResult()
    try:
        d = r.json()
    except Exception:
        return ModuleResult()
    name = d.get("user", {}).get("name") or d.get("user", {}).get("username")
    if not name:
        return ModuleResult()
    profile_url = f"https://community.zapier.com/u/{h}"
    return ModuleResult(findings=[Finding(
        kind="account", source="zapier_intel",
        title=f"Zapier Community: {name}", url=profile_url,
        snippet=f"Zapier community member: {name}",
        evidence="api_json", tier=2,
        data={"class": "account", "platform": "zapier_community", "value": h, "url": profile_url, "display_name": name},
    )])


async def hubspot_intel(client: Client, seed: str) -> ModuleResult:
    """HubSpot community profile page."""
    h = _h(seed)
    url = f"https://community.hubspot.com/t5/user/viewprofilepage/user-id/{h}"
    try:
        r = await client.get(url, headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500:
        return ModuleResult()
    og = _strip(_og(r.text), " - HubSpot Community", " | HubSpot Community")
    if not og:
        return ModuleResult()
    return ModuleResult(findings=[Finding(
        kind="account", source="hubspot_intel",
        title=f"HubSpot Community: {og}", url=url,
        snippet=f"HubSpot community member: {og}",
        evidence="profile_page", tier=2,
        data={"class": "account", "platform": "hubspot_community", "value": h, "url": url, "display_name": og},
    )])


async def salesforce_intel(client: Client, seed: str) -> ModuleResult:
    """Salesforce Trailblazer community profile."""
    h = _h(seed)
    url = f"https://trailblazer.salesforce.com/profileview/detail?uid={h}"
    try:
        r = await client.get(url, headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500:
        return ModuleResult()
    og = _strip(_og(r.text), " | Salesforce Trailblazer Community", " - Salesforce Trailblazer Community")
    if not og:
        return ModuleResult()
    return ModuleResult(findings=[Finding(
        kind="account", source="salesforce_intel",
        title=f"Salesforce Trailblazer: {og}", url=url,
        snippet=f"Salesforce Trailblazer profile: {og}",
        evidence="profile_page", tier=2,
        data={"class": "account", "platform": "salesforce_trailblazer", "value": h, "url": url, "display_name": og},
    )])


async def zendesk_intel(client: Client, seed: str) -> ModuleResult:
    """Zendesk community profile page."""
    h = _h(seed)
    url = f"https://support.zendesk.com/hc/en-us/profiles/{h}"
    try:
        r = await client.get(url, headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500:
        return ModuleResult()
    og = _strip(_og(r.text), " – Zendesk help", " - Zendesk help", " | Zendesk")
    if not og:
        return ModuleResult()
    return ModuleResult(findings=[Finding(
        kind="account", source="zendesk_intel",
        title=f"Zendesk: {og}", url=url,
        snippet=f"Zendesk community member: {og}",
        evidence="profile_page", tier=2,
        data={"class": "account", "platform": "zendesk", "value": h, "url": url, "display_name": og},
    )])


async def freshdesk_intel(client: Client, seed: str) -> ModuleResult:
    """Freshdesk community profile page."""
    h = _h(seed)
    url = f"https://support.freshdesk.com/en/support/discussions/users/{h}"
    try:
        r = await client.get(url, headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500:
        return ModuleResult()
    og = _strip(_og(r.text), " - Freshdesk", " | Freshdesk")
    if not og:
        return ModuleResult()
    return ModuleResult(findings=[Finding(
        kind="account", source="freshdesk_intel",
        title=f"Freshdesk: {og}", url=url,
        snippet=f"Freshdesk community member: {og}",
        evidence="profile_page", tier=2,
        data={"class": "account", "platform": "freshdesk", "value": h, "url": url, "display_name": og},
    )])


async def intercom_intel(client: Client, seed: str) -> ModuleResult:
    """Intercom community profile page."""
    h = _h(seed)
    url = f"https://community.intercom.com/u/{h}"
    try:
        r = await client.get(url, headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500:
        return ModuleResult()
    og = _strip(_og(r.text), " - Intercom Community", " | Intercom Community")
    if not og:
        return ModuleResult()
    return ModuleResult(findings=[Finding(
        kind="account", source="intercom_intel",
        title=f"Intercom Community: {og}", url=url,
        snippet=f"Intercom community member: {og}",
        evidence="profile_page", tier=2,
        data={"class": "account", "platform": "intercom_community", "value": h, "url": url, "display_name": og},
    )])


async def clickup_intel(client: Client, seed: str) -> ModuleResult:
    """ClickUp community profile page."""
    h = _h(seed)
    url = f"https://community.clickup.com/u/{h}"
    try:
        r = await client.get(url, headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500:
        return ModuleResult()
    og = _strip(_og(r.text), " - ClickUp Community", " | ClickUp Community")
    if not og:
        return ModuleResult()
    return ModuleResult(findings=[Finding(
        kind="account", source="clickup_intel",
        title=f"ClickUp Community: {og}", url=url,
        snippet=f"ClickUp community member: {og}",
        evidence="profile_page", tier=2,
        data={"class": "account", "platform": "clickup_community", "value": h, "url": url, "display_name": og},
    )])


async def typeform_intel(client: Client, seed: str) -> ModuleResult:
    """Typeform community profile (Discourse JSON)."""
    h = _h(seed)
    url = f"https://community.typeform.com/u/{h}.json"
    try:
        r = await client.get(url, headers={"Accept": "application/json", **_UA})
    except Exception:
        return ModuleResult()
    if r.status_code != 200:
        return ModuleResult()
    try:
        d = r.json()
    except Exception:
        return ModuleResult()
    name = d.get("user", {}).get("name") or d.get("user", {}).get("username")
    if not name:
        return ModuleResult()
    profile_url = f"https://community.typeform.com/u/{h}"
    return ModuleResult(findings=[Finding(
        kind="account", source="typeform_intel",
        title=f"Typeform Community: {name}", url=profile_url,
        snippet=f"Typeform community member: {name}",
        evidence="api_json", tier=2,
        data={"class": "account", "platform": "typeform_community", "value": h, "url": profile_url, "display_name": name},
    )])


async def pipedrive_intel(client: Client, seed: str) -> ModuleResult:
    """Pipedrive community profile (Discourse JSON)."""
    h = _h(seed)
    url = f"https://community.pipedrive.com/u/{h}.json"
    try:
        r = await client.get(url, headers={"Accept": "application/json", **_UA})
    except Exception:
        return ModuleResult()
    if r.status_code != 200:
        return ModuleResult()
    try:
        d = r.json()
    except Exception:
        return ModuleResult()
    name = d.get("user", {}).get("name") or d.get("user", {}).get("username")
    if not name:
        return ModuleResult()
    profile_url = f"https://community.pipedrive.com/u/{h}"
    return ModuleResult(findings=[Finding(
        kind="account", source="pipedrive_intel",
        title=f"Pipedrive Community: {name}", url=profile_url,
        snippet=f"Pipedrive community member: {name}",
        evidence="api_json", tier=2,
        data={"class": "account", "platform": "pipedrive_community", "value": h, "url": profile_url, "display_name": name},
    )])
