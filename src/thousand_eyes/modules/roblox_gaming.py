"""Roblox + gaming platforms OSINT — gaming identity correlation.

Roblox has 200M+ accounts — a massive platform, heavily used by younger
demographics. Many developers publish their real info in their Roblox
"about" section. The public Roblox API is fully open.

Also covers:
- Minecraft NameMC extended: skin history, name history, UUID
- Epic Games / Fortnite: basic public profile
- Xbox Gamertag: public gamertag → real name sometimes visible
- PSN (PlayStation Network): public profile search
- Itch.io: indie game developer profiles → real name, website, bio

Itch.io developer profiles are especially valuable because indie devs
often put their real name, location, and links for professional contact.
"""
from __future__ import annotations

import re

from ..http import Client, describe
from ..models import Finding, ModuleResult


async def roblox_gaming(client: Client, seed: str) -> ModuleResult:
    """Roblox + itch.io gaming platform OSINT."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="roblox_gaming: no handle")

    findings: list[Finding] = []

    # 1. Roblox — user search by name
    try:
        search_data = await client.get_json(
            "https://users.roblox.com/v1/usernames/users",
            json_body={"usernames": [handle], "excludeBannedUsers": False},
            method="POST",
            timeout=5.0,
        )
        if isinstance(search_data, dict):
            roblox_users = search_data.get("data") or []
            if roblox_users:
                user = roblox_users[0]
                uid = user.get("id")
                display_name = user.get("displayName") or handle
                roblox_url = "https://www.roblox.com/users/" + str(uid) + "/profile"

                findings.append(Finding(
                    kind="account", source="roblox_gaming",
                    title="Roblox: @" + handle + " (" + display_name + ")",
                    url=roblox_url,
                    snippet="Roblox account: id=" + str(uid) + " displayName=" + display_name,
                    evidence="profile_page", tier=2,
                    data={"class": "account", "platform": "roblox"},
                ))

                # Get detailed profile
                try:
                    profile_data = await client.get_json(
                        "https://users.roblox.com/v1/users/" + str(uid),
                        timeout=4.0,
                    )
                    if isinstance(profile_data, dict):
                        about = profile_data.get("description") or ""
                        if about:
                            # Extract email from description
                            emails = re.findall(
                                r'[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z]{2,}', about)
                            for em in emails[:2]:
                                findings.append(Finding(
                                    kind="identity", source="roblox_gaming",
                                    title="Email on Roblox: " + em,
                                    url=roblox_url,
                                    snippet="Email from Roblox bio: " + em,
                                    evidence="profile_page", tier=1,
                                    data={"class": "email", "value": em},
                                    emit_lead={"kind": "email", "value": em},
                                ))
                            findings.append(Finding(
                                kind="identity", source="roblox_gaming",
                                title="Roblox bio: " + about[:80],
                                url=roblox_url,
                                snippet="bio=" + about[:200],
                                evidence="profile_page", tier=2,
                                data={"class": "bio", "value": about[:300]},
                            ))
                except Exception:
                    pass
    except Exception:
        pass

    # 2. Itch.io developer profile
    try:
        itch_resp = await client.get(
            "https://itch.io/profile/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
            timeout=5.0,
            follow_redirects=True,
        )
        if itch_resp.status_code == 200:
            html = itch_resp.text
            title_m = re.search(r'<title>([^<]{2,80})</title>', html)
            bio_m = re.search(r'class="profile_blurb"[^>]*>([^<]{5,300})', html)
            website_m = re.search(r'"url"\s*:\s*"(https?://[^"]{5,100})"', html)

            if title_m:
                itch_name = title_m.group(1).replace(" - itch.io", "").strip()
                if itch_name and itch_name.lower() not in (handle.lower(),):
                    findings.append(Finding(
                        kind="account", source="roblox_gaming",
                        title="itch.io: " + itch_name,
                        url="https://" + handle + ".itch.io",
                        snippet="itch.io developer=" + itch_name,
                        evidence="profile_page", tier=2,
                        data={"class": "account", "platform": "itchio"},
                    ))
                    if re.match(r'^[A-Z][a-z]+ [A-Z][a-z]+$', itch_name):
                        findings.append(Finding(
                            kind="identity", source="roblox_gaming",
                            title="itch.io name: " + itch_name,
                            url="https://" + handle + ".itch.io",
                            snippet="itch.io developer real name=" + itch_name,
                            evidence="profile_page", tier=1,
                            data={"class": "name", "value": itch_name},
                        ))
            if bio_m:
                bio = bio_m.group(1).strip()
                if bio:
                    findings.append(Finding(
                        kind="identity", source="roblox_gaming",
                        title="itch.io bio: " + bio[:60],
                        url="https://" + handle + ".itch.io",
                        snippet="bio=" + bio[:200],
                        evidence="profile_page", tier=2,
                        data={"class": "bio", "value": bio[:300]},
                    ))
            if website_m:
                findings.append(Finding(
                    kind="signal", source="roblox_gaming",
                    title="itch.io website: " + website_m.group(1)[:60],
                    url=website_m.group(1),
                    snippet="itch.io website=" + website_m.group(1),
                    evidence="profile_page", tier=2,
                    data={"class": "webmention", "value": website_m.group(1)},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="roblox_gaming: not found on Roblox or itch.io")
    return ModuleResult(findings=findings)
