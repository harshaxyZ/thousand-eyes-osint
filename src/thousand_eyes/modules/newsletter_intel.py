from __future__ import annotations
import re
from ..http import Client
from ..models import Finding, ModuleResult


async def newsletter_intel(client: Client, seed: str) -> ModuleResult:
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="newsletter_intel: no handle")
    findings: list[Finding] = []

    # Substack — dedicated newsletter check (by handle)
    try:
        resp = await client.get(
            f"https://{handle}.substack.com",
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if resp.status_code == 200:
            html = resp.text
            m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html, re.IGNORECASE)
            if m:
                name = m.group(1).strip()
                if name and "substack" not in name.lower() and len(name) > 2:
                    findings.append(Finding(
                        kind="identity", source="newsletter_intel",
                        title=f"Substack newsletter: {handle}.substack.com → {name}",
                        url=f"https://{handle}.substack.com",
                        snippet=f"Substack newsletter: title={name}",
                        evidence="page_check", tier=1,
                        data={"class": "identity", "platform": "substack_subdomain", "value": handle, "newsletter_title": name},
                    ))
    except Exception:
        pass

    # Beehiiv newsletter
    try:
        bh_resp = await client.get(
            f"https://{handle}.beehiiv.com",
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if bh_resp.status_code == 200:
            html2 = bh_resp.text
            m2 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html2, re.IGNORECASE)
            if m2:
                bh_name = m2.group(1).strip()
                if bh_name and "beehiiv" not in bh_name.lower() and len(bh_name) > 2:
                    findings.append(Finding(
                        kind="identity", source="newsletter_intel",
                        title=f"Beehiiv: {handle}.beehiiv.com → {bh_name}",
                        url=f"https://{handle}.beehiiv.com",
                        snippet=f"Beehiiv newsletter: title={bh_name}",
                        evidence="page_check", tier=1,
                        data={"class": "identity", "platform": "beehiiv", "value": handle, "newsletter_title": bh_name},
                    ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error=f"newsletter_intel: no data for @{handle}")
    return ModuleResult(findings=findings)


_UA = {"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36"}


def _og2(html: str) -> str:
    m = re.search(
        r'<meta[^>]+(?:property=["\']og:title["\'][^>]+content=["\']([^"\']+)["\']'
        r'|content=["\']([^"\']+)["\'][^>]+property=["\']og:title["\'])',
        html, re.I,
    )
    return (m.group(1) or m.group(2) or "").strip() if m else ""


def _strip2(title: str, *suffixes: str) -> str:
    for suf in suffixes:
        title = re.sub(re.escape(suf) + r"$", "", title, flags=re.I).strip()
    return title


async def ghost_newsletter_intel(client: Client, seed: str) -> ModuleResult:
    """Ghost newsletter subdomain (.ghost.io)."""
    h = seed.strip().lstrip("@")
    if not h:
        return ModuleResult(skipped="ghost_newsletter_intel: no handle")
    url = f"https://{h}.ghost.io/"
    try:
        r = await client.get(url, headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 300:
        return ModuleResult()
    title = _strip2(_og2(r.text), " — Ghost", " - Ghost", " | Ghost")
    if not title or "ghost" in title.lower():
        return ModuleResult()
    return ModuleResult(findings=[Finding(
        kind="account", source="ghost_newsletter_intel",
        title=f"Ghost: @{h}",
        url=url,
        snippet=f"Ghost newsletter: {title}",
        evidence="profile_page", tier=1,
        data={"class": "account", "platform": "ghost_io", "value": h, "url": url},
    )])


async def revue_newsletter_intel(client: Client, seed: str) -> ModuleResult:
    """Revue (Twitter/X newsletter) profile."""
    h = seed.strip().lstrip("@")
    if not h:
        return ModuleResult(skipped="revue_newsletter_intel: no handle")
    url = f"https://www.getrevue.co/profile/{h}"
    try:
        r = await client.get(url, headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 300:
        return ModuleResult()
    title = _strip2(_og2(r.text), " | Revue", " - Revue", " – Revue")
    if not title or "revue" in title.lower():
        return ModuleResult()
    return ModuleResult(findings=[Finding(
        kind="account", source="revue_newsletter_intel",
        title=f"Revue: @{h}",
        url=url,
        snippet=f"Revue newsletter: {title}",
        evidence="profile_page", tier=1,
        data={"class": "account", "platform": "revue", "value": h, "url": url},
    )])


async def beehiiv_at_intel(client: Client, seed: str) -> ModuleResult:
    """beehiiv @handle profile URL."""
    h = seed.strip().lstrip("@")
    if not h:
        return ModuleResult(skipped="beehiiv_at_intel: no handle")
    url = f"https://www.beehiiv.com/@{h}"
    try:
        r = await client.get(url, headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 300:
        return ModuleResult()
    title = _strip2(_og2(r.text), " | beehiiv", " - beehiiv", " – beehiiv")
    if not title or "beehiiv" in title.lower():
        return ModuleResult()
    return ModuleResult(findings=[Finding(
        kind="account", source="beehiiv_at_intel",
        title=f"beehiiv: @{h}",
        url=url,
        snippet=f"beehiiv newsletter: {title}",
        evidence="profile_page", tier=1,
        data={"class": "account", "platform": "beehiiv", "value": h, "url": url},
    )])


async def convertkit_creator_intel(client: Client, seed: str) -> ModuleResult:
    """ConvertKit creator profile."""
    h = seed.strip().lstrip("@")
    if not h:
        return ModuleResult(skipped="convertkit_creator_intel: no handle")
    url = f"https://app.convertkit.com/profile/{h}"
    try:
        r = await client.get(url, headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 300:
        return ModuleResult()
    title = _strip2(_og2(r.text), " | ConvertKit", " - ConvertKit", " – ConvertKit")
    if not title or "convertkit" in title.lower():
        return ModuleResult()
    return ModuleResult(findings=[Finding(
        kind="account", source="convertkit_creator_intel",
        title=f"ConvertKit: @{h}",
        url=url,
        snippet=f"ConvertKit creator profile: {title}",
        evidence="profile_page", tier=1,
        data={"class": "account", "platform": "convertkit", "value": h, "url": url},
    )])


async def mailchimp_archive_intel(client: Client, seed: str) -> ModuleResult:
    """Mailchimp audience archive by handle."""
    h = seed.strip().lstrip("@")
    if not h:
        return ModuleResult(skipped="mailchimp_archive_intel: no handle")
    url = f"https://mailchi.mp/archive/{h}"
    try:
        r = await client.get(url, headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 300:
        return ModuleResult()
    title = _strip2(_og2(r.text), " | Mailchimp", " - Mailchimp", " – Mailchimp")
    if not title or "mailchimp" in title.lower():
        return ModuleResult()
    return ModuleResult(findings=[Finding(
        kind="account", source="mailchimp_archive_intel",
        title=f"Mailchimp: @{h}",
        url=url,
        snippet=f"Mailchimp archive: {title}",
        evidence="profile_page", tier=1,
        data={"class": "account", "platform": "mailchimp", "value": h, "url": url},
    )])


async def constantcontact_intel(client: Client, seed: str) -> ModuleResult:
    """Constant Contact public page check."""
    h = seed.strip().lstrip("@")
    if not h:
        return ModuleResult(skipped="constantcontact_intel: no handle")
    url = f"https://www.constantcontact.com/{h}"
    try:
        r = await client.get(url, headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 300:
        return ModuleResult()
    title = _strip2(_og2(r.text), " | Constant Contact", " - Constant Contact")
    if not title or "constant contact" in title.lower():
        return ModuleResult()
    return ModuleResult(findings=[Finding(
        kind="account", source="constantcontact_intel",
        title=f"Constant Contact: @{h}",
        url=url,
        snippet=f"Constant Contact page: {title}",
        evidence="profile_page", tier=1,
        data={"class": "account", "platform": "constant_contact", "value": h, "url": url},
    )])
