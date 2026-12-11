"""Snapchat profile OSINT — public story and profile data.

Snapchat has a semi-public profile system:
  1. web.snapchat.com/add/{username} → public profile card
     - Display name, Bitmoji avatar
     - 'Add me' link existence confirms active account
  2. story.snapchat.com/p/{username} → public stories (if enabled)
     - Story count, most recent story time
  3. t.snapchat.com/XXX → redirect links often embedded in bios

Value: confirms account existence and display name. Display name is
often different from username (can be real name or nick).
"""
from __future__ import annotations

import re

from ..http import Client, describe
from ..models import Finding, ModuleResult


async def snapchat_profile(client: Client, seed: str) -> ModuleResult:
    """Snapchat public profile existence and display name."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="snapchat_profile: no handle")

    findings: list[Finding] = []
    profile_url = "https://www.snapchat.com/add/" + handle

    try:
        resp = await client.get(
            profile_url,
            headers={
                "User-Agent": "Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) "
                              "AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1",
                "Accept": "text/html,application/xhtml+xml",
            },
            timeout=5.0,
            follow_redirects=True,
        )
        if resp.status_code != 200:
            return ModuleResult(error="snapchat_profile: profile not found (HTTP " + str(resp.status_code) + ")")

        html = resp.text

        # Check if user exists
        if "this user" in html.lower() or "not found" in html.lower()[:1000]:
            return ModuleResult(error="snapchat_profile: Snapchat user not found: " + handle)

        # og:title → display name
        title_m = re.search(r'<meta property="og:title" content="([^"]{2,80})"', html)
        # og:description
        desc_m = re.search(r'<meta property="og:description" content="([^"]{5,200})"', html)
        # Avatar image
        image_m = re.search(r'<meta property="og:image" content="([^"]{10,200})"', html)

        display_name = ""
        if title_m:
            og_title = title_m.group(1).strip()
            # Format: "Display Name | Snapchat" or "Add Display Name on Snapchat"
            name_m = re.match(r"(?:Add\s+)?(.+?)(?:\s+on Snapchat|\s*\|)", og_title)
            if name_m:
                display_name = name_m.group(1).strip()
            else:
                display_name = og_title.replace(" | Snapchat", "").replace("Add ", "").strip()

        if display_name:
            findings.append(Finding(
                kind="account", source="snapchat_profile",
                title="Snapchat: @" + handle + " (" + display_name + ")",
                url=profile_url,
                snippet="Snapchat profile exists: " + display_name,
                evidence="profile_page", tier=2,
                data={"class": "account", "platform": "snapchat"},
            ))
            if display_name.lower() != handle.lower():
                findings.append(Finding(
                    kind="identity", source="snapchat_profile",
                    title="Snapchat display name: " + display_name,
                    url=profile_url,
                    snippet="Snapchat display_name=" + display_name,
                    evidence="profile_page", tier=2,
                    data={"class": "name", "value": display_name},
                ))
        else:
            # At minimum confirm existence
            findings.append(Finding(
                kind="account", source="snapchat_profile",
                title="Snapchat: @" + handle + " exists",
                url=profile_url,
                snippet="Snapchat account confirmed: @" + handle,
                evidence="profile_page", tier=3,
                data={"class": "account", "platform": "snapchat"},
            ))

        if desc_m:
            desc = desc_m.group(1).strip()
            if len(desc) > 10 and "snapchat" not in desc.lower()[:30]:
                findings.append(Finding(
                    kind="identity", source="snapchat_profile",
                    title="Snapchat bio: " + desc[:80],
                    url=profile_url,
                    snippet="Snapchat description: " + desc[:150],
                    evidence="profile_page", tier=2,
                    data={"class": "bio", "value": desc[:200]},
                ))

    except Exception as exc:
        return ModuleResult(error="snapchat_profile: " + describe(exc))

    if not findings:
        return ModuleResult(error="snapchat_profile: no data for @" + handle)
    return ModuleResult(findings=findings)
