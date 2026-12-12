"""Podcast platform intelligence — Spotify, Apple Podcasts, Anchor, Podchaser.

Podcasters leave real identity traces in show directories. This module focuses on
Spotify, Apple Podcasts, Anchor (Spotify for Podcasters), and Podchaser.

Sources (all keyless):
  1. Spotify podcast show:
     GET https://open.spotify.com/show/{handle}
     og:title: "{Show Name} | Podcast on Spotify" — show name may contain creator name

  2. Apple Podcasts (iTunes search, keyless!):
     GET https://itunes.apple.com/search?term={handle}&entity=podcast&limit=5
     Returns: { results: [{ trackName, artistName, feedUrl }] }
     Real author name!

  3. Anchor.fm / Spotify for Podcasters:
     GET https://anchor.fm/{handle}
     og:title: "{Full Name}'s Podcast - Anchor" ← REAL NAME!

  4. Podchaser creator profile (keyless!):
     GET https://www.podchaser.com/creators/{handle}
     og:title: "{Full Name} | Podchaser" ← REAL NAME!
"""
from __future__ import annotations

import re
from typing import Any

from ..http import Client
from ..models import Finding, ModuleResult


async def podcast_platforms_intel(client: Client, seed: str) -> ModuleResult:
    """Podcast platform intel: Spotify show, iTunes search (name!), Anchor (name!), Podchaser (name!)."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="podcast_platforms_intel: no handle")

    findings: list[Finding] = []

    # 1. Spotify podcast show page
    try:
        sp_resp = await client.get(
            "https://open.spotify.com/show/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if sp_resp.status_code == 200:
            html = sp_resp.text
            m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html, re.IGNORECASE)
            og = m.group(1).strip() if m else ""
            show_name = re.sub(r'\s*\|\s*Podcast on Spotify.*$', '', og, flags=re.IGNORECASE).strip()
            show_name = re.sub(r'\s*[-–]\s*Spotify.*$', '', show_name, flags=re.IGNORECASE).strip()
            # Look for author in page metadata
            author_m = re.search(r'"showV2"\s*:\s*\{[^}]*"publisher"\s*:\s*"([^"]{2,60})"', html)
            author = author_m.group(1).strip() if author_m else ""
            if show_name and "spotify" not in show_name.lower():
                findings.append(Finding(
                    kind="account", source="podcast_platforms_intel",
                    title="Spotify: show=" + show_name[:50]
                          + (" author=" + author if author else ""),
                    url="https://open.spotify.com/show/" + handle,
                    snippet="Spotify podcast: handle=" + handle
                            + " show=" + show_name[:50]
                            + (" publisher=" + author if author else ""),
                    evidence="page_check", tier=2,
                    data={"class": "account", "platform": "spotify_podcast",
                          "value": handle, "show": show_name,
                          "real_name": author},
                ))
    except Exception:
        pass

    # 2. Apple Podcasts / iTunes search
    try:
        it_data: Any = await client.get_json(
            "https://itunes.apple.com/search",
            params={"term": handle, "entity": "podcast", "limit": "5"},
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if isinstance(it_data, dict) and it_data.get("results"):
            for result in (it_data.get("results") or []):
                artist = result.get("artistName") or ""
                track = result.get("trackName") or ""
                if (artist and handle.lower() in artist.lower()) \
                        or (track and handle.lower() in track.lower()):
                    if artist and artist.lower() != handle.lower():
                        findings.append(Finding(
                            kind="identity", source="podcast_platforms_intel",
                            title="Apple Podcasts: " + track[:40] + " → " + artist,
                            url=result.get("trackViewUrl") or "https://podcasts.apple.com",
                            snippet="Apple Podcasts: podcast=" + track[:40]
                                    + " author=" + artist,
                            evidence="api_check", tier=1,
                            data={"class": "identity", "platform": "apple_podcasts",
                                  "value": handle, "real_name": artist,
                                  "show": track},
                        ))
                        break
    except Exception:
        pass

    # 3. Anchor.fm (Spotify for Podcasters)
    try:
        an_resp = await client.get(
            "https://anchor.fm/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if an_resp.status_code == 200:
            html3 = an_resp.text
            m3 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html3, re.IGNORECASE)
            og3 = m3.group(1).strip() if m3 else ""
            # Format: "{Full Name}'s Podcast - Anchor" or similar
            name3 = re.sub(r"'s\s+Podcast.*$", '', og3, flags=re.IGNORECASE).strip()
            name3 = re.sub(r'\s*[-–]\s*Anchor.*$', '', name3, flags=re.IGNORECASE).strip()
            if name3 and "anchor" not in name3.lower() and name3.lower() != handle and len(name3) > 2:
                findings.append(Finding(
                    kind="identity", source="podcast_platforms_intel",
                    title="Anchor: @" + handle + " → " + name3,
                    url="https://anchor.fm/" + handle,
                    snippet="Anchor: handle=" + handle + " name=" + name3,
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "anchor",
                          "value": handle, "real_name": name3},
                ))
            elif len(html3) > 500:
                findings.append(Finding(
                    kind="account", source="podcast_platforms_intel",
                    title="Anchor: podcast found for @" + handle,
                    url="https://anchor.fm/" + handle,
                    snippet="Anchor: podcast page exists for handle=" + handle,
                    evidence="page_check", tier=2,
                    data={"class": "account", "platform": "anchor", "value": handle},
                ))
    except Exception:
        pass

    # 4. Podchaser creator profile
    try:
        pc_resp = await client.get(
            "https://www.podchaser.com/creators/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if pc_resp.status_code == 200:
            html4 = pc_resp.text
            m4 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html4, re.IGNORECASE)
            og4 = m4.group(1).strip() if m4 else ""
            # Format: "{Full Name} | Podchaser" or "{Full Name} - Podchaser Creator"
            name4 = re.sub(r'\s*\|\s*Podchaser.*$', '', og4, flags=re.IGNORECASE).strip()
            name4 = re.sub(r'\s*[-–]\s*Podchaser.*$', '', name4, flags=re.IGNORECASE).strip()
            if name4 and "podchaser" not in name4.lower() and name4.lower() != handle and len(name4) > 2:
                findings.append(Finding(
                    kind="identity", source="podcast_platforms_intel",
                    title="Podchaser: @" + handle + " → " + name4,
                    url="https://www.podchaser.com/creators/" + handle,
                    snippet="Podchaser: handle=" + handle + " name=" + name4,
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "podchaser",
                          "value": handle, "real_name": name4},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="podcast_platforms_intel: no podcast profiles found for @" + handle)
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


async def listennotes_intel(client: Client, seed: str) -> ModuleResult:
    """Listen Notes podcast profile."""
    h = seed.strip().lstrip("@")
    if not h:
        return ModuleResult(skipped="listennotes_intel: no handle")
    url = f"https://www.listennotes.com/profiles/{h}/"
    try:
        r = await client.get(url, headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 300:
        return ModuleResult()
    title = _strip2(_og2(r.text), " | Listen Notes", " - Listen Notes")
    if not title or "listen notes" in title.lower():
        return ModuleResult()
    return ModuleResult(findings=[Finding(
        kind="account", source="listennotes_intel",
        title=f"Listen Notes: @{h}",
        url=url,
        snippet=f"Listen Notes podcast profile: {title}",
        evidence="profile_page", tier=1,
        data={"class": "account", "platform": "listennotes", "value": h, "url": url},
    )])


async def podbean_intel(client: Client, seed: str) -> ModuleResult:
    """Podbean podcast show subdomain."""
    h = seed.strip().lstrip("@")
    if not h:
        return ModuleResult(skipped="podbean_intel: no handle")
    url = f"https://{h}.podbean.com/"
    try:
        r = await client.get(url, headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 300:
        return ModuleResult()
    title = _strip2(_og2(r.text), " | Podbean", " - Podbean")
    if not title or "podbean" in title.lower():
        return ModuleResult()
    return ModuleResult(findings=[Finding(
        kind="account", source="podbean_intel",
        title=f"Podbean: @{h}",
        url=url,
        snippet=f"Podbean podcast: {title}",
        evidence="profile_page", tier=1,
        data={"class": "account", "platform": "podbean", "value": h, "url": url},
    )])


async def buzzsprout_intel(client: Client, seed: str) -> ModuleResult:
    """Buzzsprout podcast show page."""
    h = seed.strip().lstrip("@")
    if not h:
        return ModuleResult(skipped="buzzsprout_intel: no handle")
    url = f"https://www.buzzsprout.com/{h}"
    try:
        r = await client.get(url, headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 300:
        return ModuleResult()
    title = _strip2(_og2(r.text), " - Buzzsprout", " | Buzzsprout")
    if not title or "buzzsprout" in title.lower():
        return ModuleResult()
    return ModuleResult(findings=[Finding(
        kind="account", source="buzzsprout_intel",
        title=f"Buzzsprout: {h}",
        url=url,
        snippet=f"Buzzsprout podcast: {title}",
        evidence="profile_page", tier=1,
        data={"class": "account", "platform": "buzzsprout", "value": h, "url": url},
    )])


async def transistor_fm_intel(client: Client, seed: str) -> ModuleResult:
    """Transistor.fm podcast show subdomain."""
    h = seed.strip().lstrip("@")
    if not h:
        return ModuleResult(skipped="transistor_fm_intel: no handle")
    url = f"https://{h}.transistor.fm/"
    try:
        r = await client.get(url, headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 300:
        return ModuleResult()
    title = _strip2(_og2(r.text), " | Transistor", " - Transistor")
    if not title or "transistor" in title.lower():
        return ModuleResult()
    return ModuleResult(findings=[Finding(
        kind="account", source="transistor_fm_intel",
        title=f"Transistor.fm: @{h}",
        url=url,
        snippet=f"Transistor.fm podcast: {title}",
        evidence="profile_page", tier=1,
        data={"class": "account", "platform": "transistor_fm", "value": h, "url": url},
    )])


async def simplecast_intel(client: Client, seed: str) -> ModuleResult:
    """Simplecast podcast show subdomain."""
    h = seed.strip().lstrip("@")
    if not h:
        return ModuleResult(skipped="simplecast_intel: no handle")
    url = f"https://{h}.simplecast.com/"
    try:
        r = await client.get(url, headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 300:
        return ModuleResult()
    title = _strip2(_og2(r.text), " | Simplecast", " - Simplecast")
    if not title or "simplecast" in title.lower():
        return ModuleResult()
    return ModuleResult(findings=[Finding(
        kind="account", source="simplecast_intel",
        title=f"Simplecast: @{h}",
        url=url,
        snippet=f"Simplecast podcast: {title}",
        evidence="profile_page", tier=1,
        data={"class": "account", "platform": "simplecast", "value": h, "url": url},
    )])


async def podomatic_intel(client: Client, seed: str) -> ModuleResult:
    """Podomatic podcast profile."""
    h = seed.strip().lstrip("@")
    if not h:
        return ModuleResult(skipped="podomatic_intel: no handle")
    url = f"https://www.podomatic.com/podcasts/{h}"
    try:
        r = await client.get(url, headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 300:
        return ModuleResult()
    title = _strip2(_og2(r.text), " | Podomatic", " - Podomatic", " | Podomatic.com")
    if not title or "podomatic" in title.lower():
        return ModuleResult()
    return ModuleResult(findings=[Finding(
        kind="account", source="podomatic_intel",
        title=f"Podomatic: @{h}",
        url=url,
        snippet=f"Podomatic podcast: {title}",
        evidence="profile_page", tier=1,
        data={"class": "account", "platform": "podomatic", "value": h, "url": url},
    )])
