"""Tabletop gaming and trading-card-game platform intelligence.

Covers platforms for board game enthusiasts, Magic: The Gathering players,
Hearthstone players, and tabletop gaming communities:
  BoardGameGeek, MtgTop8, TappedOut, Moxfield, CubeCobra,
  LigaMagic, Star City Games, Manatraders, HearthPwn.
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


async def tabletop_gaming_intel(client: Client, seed: str) -> ModuleResult:
    """Tabletop gaming intel: BoardGameGeek, MtgTop8, TappedOut, Moxfield,
    CubeCobra, LigaMagic, Star City Games, Manatraders, HearthPwn."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="tabletop_gaming_intel: no handle")

    findings: list[Finding] = []
    UA = {"User-Agent": "Mozilla/5.0"}

    # 1. BoardGameGeek
    try:
        url = f"https://boardgamegeek.com/user/{handle}"
        r = await client.get(url, headers=UA)
        if r.status_code == 200:
            html = r.text
            m = re.search(r'<meta property="og:title" content="([^"]+)"', html)
            title = m.group(1) if m else ""
            if title and "boardgamegeek" in html.lower():
                findings.append(Finding(
                    kind="account", source="tabletop_gaming_intel",
                    title=f"BoardGameGeek: {title or handle}",
                    url=url,
                    snippet=f"BoardGameGeek profile og:title={title[:80]}",
                    evidence="profile_page", tier=1,
                    data={"class": "account", "platform": "boardgamegeek",
                          "value": handle, "url": url},
                ))
    except Exception:
        pass

    # 2. MtgTop8 (Magic: The Gathering tournament site)
    try:
        url = f"https://www.mtgtop8.com/player?p={handle}"
        r = await client.get(url, headers=UA)
        if r.status_code == 200:
            html = r.text
            m = re.search(r'<meta property="og:title" content="([^"]+)"', html)
            title = m.group(1) if m else ""
            if title and "mtgtop8" in html.lower():
                findings.append(Finding(
                    kind="account", source="tabletop_gaming_intel",
                    title=f"MtgTop8: {title or handle}",
                    url=url,
                    snippet=f"MtgTop8 tournament player page",
                    evidence="profile_page", tier=1,
                    data={"class": "account", "platform": "mtgtop8",
                          "value": handle, "url": url},
                ))
    except Exception:
        pass

    # 3. TappedOut (Magic: The Gathering deck builder)
    try:
        url = f"https://tappedout.net/users/{handle}/"
        r = await client.get(url, headers=UA)
        if r.status_code == 200:
            html = r.text
            m = re.search(r'<meta property="og:title" content="([^"]+)"', html)
            title = m.group(1) if m else ""
            if title and "tappedout" in html.lower():
                findings.append(Finding(
                    kind="account", source="tabletop_gaming_intel",
                    title=f"TappedOut: {title or handle}",
                    url=url,
                    snippet=f"TappedOut MTG deck builder profile og:title={title[:80]}",
                    evidence="profile_page", tier=1,
                    data={"class": "account", "platform": "tappedout",
                          "value": handle, "url": url},
                ))
    except Exception:
        pass

    # 4. Moxfield (MTG deck builder)
    try:
        url = f"https://www.moxfield.com/users/{handle}"
        r = await client.get(url, headers=UA)
        if r.status_code == 200:
            html = r.text
            m = re.search(r'<meta property="og:title" content="([^"]+)"', html)
            title = m.group(1) if m else ""
            if title and "moxfield" in html.lower():
                findings.append(Finding(
                    kind="account", source="tabletop_gaming_intel",
                    title=f"Moxfield: {title or handle}",
                    url=url,
                    snippet=f"Moxfield MTG deck builder profile",
                    evidence="profile_page", tier=1,
                    data={"class": "account", "platform": "moxfield",
                          "value": handle, "url": url},
                ))
    except Exception:
        pass

    # 5. CubeCobra (MTG cube drafting)
    try:
        url = f"https://cubecobra.com/user/{handle}/"
        r = await client.get(url, headers=UA)
        if r.status_code == 200:
            html = r.text
            m = re.search(r'<meta property="og:title" content="([^"]+)"', html)
            title = m.group(1) if m else ""
            if title and "cubecobra" in html.lower():
                findings.append(Finding(
                    kind="account", source="tabletop_gaming_intel",
                    title=f"CubeCobra: {title or handle}",
                    url=url,
                    snippet=f"CubeCobra MTG cube profile",
                    evidence="profile_page", tier=1,
                    data={"class": "account", "platform": "cubecobra",
                          "value": handle, "url": url},
                ))
    except Exception:
        pass

    # 6. LigaMagic (Brazilian MTG community)
    try:
        url = f"https://www.ligamagic.com.br/?view=usuario&id={handle}"
        r = await client.get(url, headers=UA)
        if r.status_code == 200:
            html = r.text
            m = re.search(r'<meta property="og:title" content="([^"]+)"', html)
            title = m.group(1) if m else ""
            if title and "ligamagic" in html.lower():
                findings.append(Finding(
                    kind="account", source="tabletop_gaming_intel",
                    title=f"LigaMagic: {title or handle}",
                    url=url,
                    snippet=f"LigaMagic Brazilian MTG profile",
                    evidence="profile_page", tier=1,
                    data={"class": "account", "platform": "ligamagic",
                          "value": handle, "url": url},
                ))
    except Exception:
        pass

    # 7. Star City Games (search)
    try:
        url = f"https://www.starcitygames.com/catalog/?q={handle}"
        r = await client.get(url, headers=UA)
        if r.status_code == 200:
            html = r.text
            m = re.search(r'<meta property="og:title" content="([^"]+)"', html)
            title = m.group(1) if m else ""
            if title and "starcitygames" in html.lower():
                findings.append(Finding(
                    kind="account", source="tabletop_gaming_intel",
                    title=f"Star City Games: {title or handle}",
                    url=url,
                    snippet=f"Star City Games catalog page",
                    evidence="profile_page", tier=1,
                    data={"class": "account", "platform": "starcitygames",
                          "value": handle, "url": url},
                ))
    except Exception:
        pass

    # 8. Manatraders (MTG card rental)
    try:
        url = f"https://www.manatraders.com/webshop/profile/{handle}"
        r = await client.get(url, headers=UA)
        if r.status_code == 200:
            html = r.text
            m = re.search(r'<meta property="og:title" content="([^"]+)"', html)
            title = m.group(1) if m else ""
            if title and "manatraders" in html.lower():
                findings.append(Finding(
                    kind="account", source="tabletop_gaming_intel",
                    title=f"Manatraders: {title or handle}",
                    url=url,
                    snippet=f"Manatraders MTG rental profile",
                    evidence="profile_page", tier=1,
                    data={"class": "account", "platform": "manatraders",
                          "value": handle, "url": url},
                ))
    except Exception:
        pass

    # 9. HearthPwn (Hearthstone)
    try:
        url = f"https://www.hearthpwn.com/members/{handle}"
        r = await client.get(url, headers=UA)
        if r.status_code == 200:
            html = r.text
            m = re.search(r'<meta property="og:title" content="([^"]+)"', html)
            title = m.group(1) if m else ""
            if title and "hearthpwn" in html.lower():
                findings.append(Finding(
                    kind="account", source="tabletop_gaming_intel",
                    title=f"HearthPwn: {title or handle}",
                    url=url,
                    snippet=f"HearthPwn Hearthstone profile og:title={title[:80]}",
                    evidence="profile_page", tier=1,
                    data={"class": "account", "platform": "hearthpwn",
                          "value": handle, "url": url},
                ))
    except Exception:
        pass

    # 10. EDHREC (MTG Commander/EDH community) - bonus
    try:
        url = f"https://edhrec.com/u/{handle}"
        r = await client.get(url, headers=UA)
        if r.status_code == 200:
            html = r.text
            m = re.search(r'<meta property="og:title" content="([^"]+)"', html)
            title = m.group(1) if m else ""
            if title and "edhrec" in html.lower():
                findings.append(Finding(
                    kind="account", source="tabletop_gaming_intel",
                    title=f"EDHREC: {title or handle}",
                    url=url,
                    snippet=f"EDHREC Commander/EDH profile",
                    evidence="profile_page", tier=1,
                    data={"class": "account", "platform": "edhrec",
                          "value": handle, "url": url},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(skipped="tabletop_gaming_intel: no profiles found")
    return ModuleResult(findings=findings)
