"""Film, TV, and anime tracking platform intelligence."""
from __future__ import annotations
import re
from ..http import Client
from ..models import Finding, ModuleResult


def _og(html: str) -> str:
    m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html, re.I)
    return m.group(1).strip() if m else ""


async def entertainment_tracking_intel(client: Client, seed: str) -> ModuleResult:
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="entertainment_tracking_intel: no handle")
    findings: list[Finding] = []

    # Letterboxd — "{Name}'s films - Letterboxd"
    try:
        r = await client.get("https://letterboxd.com/" + handle + "/", headers={"User-Agent": "Mozilla/5.0"})
        if r.status_code == 200:
            raw = _og(r.text)
            name = re.sub(r"'s films.*$", "", raw, flags=re.I).strip()
            name = re.sub(r"’s films.*$", "", name, flags=re.I).strip()
            if name and name.lower() != handle.lower() and "letterboxd" not in name.lower():
                findings.append(Finding(
                    kind="identity", source="entertainment_tracking_intel",
                    title="Letterboxd: @" + handle + " → " + name,
                    url="https://letterboxd.com/" + handle + "/",
                    snippet="Letterboxd: handle=" + handle + " name=" + name + " [films watched + reviews]",
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "letterboxd", "value": handle, "real_name": name},
                ))
    except Exception:
        pass

    # Trakt — "{Full Name} - Trakt"
    try:
        r = await client.get("https://trakt.tv/users/" + handle, headers={"User-Agent": "Mozilla/5.0"})
        if r.status_code == 200:
            name = re.sub(r"\s*-\s*Trakt.*$", "", _og(r.text), flags=re.I).strip()
            if name and name.lower() != handle.lower() and "trakt" not in name.lower():
                findings.append(Finding(
                    kind="identity", source="entertainment_tracking_intel",
                    title="Trakt: @" + handle + " → " + name,
                    url="https://trakt.tv/users/" + handle,
                    snippet="Trakt: handle=" + handle + " name=" + name + " [movies + TV watched]",
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "trakt", "value": handle, "real_name": name},
                ))
    except Exception:
        pass

    # MyAnimeList — "{Full Name}'s Profile - MyAnimeList"
    try:
        r = await client.get("https://myanimelist.net/profile/" + handle, headers={"User-Agent": "Mozilla/5.0"})
        if r.status_code == 200:
            raw = _og(r.text)
            name = re.sub(r"'s\s+Profile.*$", "", raw, flags=re.I).strip()
            name = re.sub(r"’s\s+Profile.*$", "", name, flags=re.I).strip()
            if name and name.lower() != handle.lower() and "myanimelist" not in name.lower():
                findings.append(Finding(
                    kind="identity", source="entertainment_tracking_intel",
                    title="MyAnimeList: @" + handle + " → " + name,
                    url="https://myanimelist.net/profile/" + handle,
                    snippet="MyAnimeList: handle=" + handle + " name=" + name + " [anime + manga list]",
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "myanimelist", "value": handle, "real_name": name},
                ))
    except Exception:
        pass

    # Simkl — "{Full Name} - SIMKL"
    try:
        r = await client.get("https://simkl.com/users/" + handle + "/", headers={"User-Agent": "Mozilla/5.0"})
        if r.status_code == 200:
            name = re.sub(r"\s*-\s*SIMKL.*$", "", _og(r.text), flags=re.I).strip()
            if name and name.lower() != handle.lower() and "simkl" not in name.lower():
                findings.append(Finding(
                    kind="identity", source="entertainment_tracking_intel",
                    title="Simkl: @" + handle + " → " + name,
                    url="https://simkl.com/users/" + handle + "/",
                    snippet="Simkl: handle=" + handle + " name=" + name + " [anime/shows tracked]",
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "simkl", "value": handle, "real_name": name},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="entertainment_tracking_intel: no data for @" + handle)
    return ModuleResult(findings=findings)
