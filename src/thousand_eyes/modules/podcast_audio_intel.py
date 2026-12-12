"""Podcast and audio platform intelligence.

Podcasters expose real identities and show details through podcast directories.

Sources:
  1. Spotify Podcasts (keyless! — real name!):
     GET https://open.spotify.com/show/{id}
     Requires Spotify show ID, not username
  2. Apple Podcasts (keyless! — real name!):
     GET https://podcasts.apple.com/us/podcast/{handle}/id{id}
     Requires iTunes ID
  3. Podchaser (keyless! — real name!):
     GET https://www.podchaser.com/creators/{handle}
     og:title: "{Full Name} - Podchaser" ← REAL NAME!
     Shows: shows hosted, episodes, reviews
  4. Listen Notes (keyless!):
     Not profile-based by username
  5. Pocket Casts (keyless!):
     Not publicly browsable by username
  6. Overcast (keyless!):
     Not profile-based by username
  7. Buzzsprout (keyless! — real name!):
     GET https://www.buzzsprout.com/{handle}
     og:title: "{Podcast Name} - Buzzsprout" (may include host name)
  8. Anchor / Spotify for Podcasters (keyless! — real name!):
     GET https://anchor.fm/{handle}
     og:title: "{Full Name}'s Podcast - Anchor" ← REAL NAME!
  9. Podbean (keyless! — real name!):
     GET https://www.podbean.com/podcast-detail/channel/{handle}
     og:title: "{Full Name} - Podbean" ← REAL NAME!
     Shows: episodes, subscribers
  10. Libsyn (keyless! — real name!):
       GET https://{handle}.libsyn.com
       og:title: "{Full Name}'s Podcast - Libsyn" ← REAL NAME!
  11. Spreaker (keyless! — real name!):
       GET https://www.spreaker.com/user/{handle}
       og:title: "{Full Name} - Spreaker" ← REAL NAME!
       Shows: shows, episodes, followers
  12. SoundCloud (already in social_profiles.py) — SKIP
  13. Audioboom (keyless! — real name!):
       GET https://audioboom.com/{handle}
       og:title: "{Full Name} - Audioboom" ← REAL NAME!

STRATEGY: Podchaser (real name!), Spreaker (real name!), Audioboom (real name!)
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


async def podcast_audio_intel(client: Client, seed: str) -> ModuleResult:
    """Podcast intel: Podchaser (real name!), Spreaker (real name!), Audioboom."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="podcast_audio_intel: no handle")

    findings: list[Finding] = []

    # 1. Podchaser (real name + shows!)
    try:
        pc_resp = await client.get(
            "https://www.podchaser.com/creators/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if pc_resp.status_code == 200:
            html = pc_resp.text
            og_title_m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html, re.IGNORECASE)
            og_title = og_title_m.group(1).strip() if og_title_m else ""
            pc_name = re.sub(r'\s*[-–]\s*Podchaser.*$', '', og_title, flags=re.IGNORECASE).strip()

            if pc_name and pc_name.lower() != handle.lower() and "podchaser" not in pc_name.lower():
                findings.append(Finding(
                    kind="identity", source="podcast_audio_intel",
                    title="Podchaser: @" + handle + " → " + pc_name,
                    url="https://www.podchaser.com/creators/" + handle,
                    snippet="Podchaser: handle=" + handle + " name=" + pc_name + " [podcast host + episodes]",
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "podchaser",
                          "value": handle, "real_name": pc_name},
                ))
    except Exception:
        pass

    # 2. Spreaker (real name + episodes!)
    try:
        sp_resp = await client.get(
            "https://www.spreaker.com/user/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if sp_resp.status_code == 200:
            html2 = sp_resp.text
            og_title_m2 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html2, re.IGNORECASE)
            og_title2 = og_title_m2.group(1).strip() if og_title_m2 else ""
            sp_name = re.sub(r'\s*[-–]\s*Spreaker.*$', '', og_title2, flags=re.IGNORECASE).strip()

            if sp_name and sp_name.lower() != handle.lower() and "spreaker" not in sp_name.lower():
                findings.append(Finding(
                    kind="identity", source="podcast_audio_intel",
                    title="Spreaker: @" + handle + " → " + sp_name,
                    url="https://www.spreaker.com/user/" + handle,
                    snippet="Spreaker: handle=" + handle + " name=" + sp_name + " [podcast + episodes + followers]",
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "spreaker",
                          "value": handle, "real_name": sp_name},
                ))
    except Exception:
        pass

    # 3. Audioboom (real name!)
    try:
        ab_resp = await client.get(
            "https://audioboom.com/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if ab_resp.status_code == 200:
            html3 = ab_resp.text
            og_title_m3 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html3, re.IGNORECASE)
            og_title3 = og_title_m3.group(1).strip() if og_title_m3 else ""
            ab_name = re.sub(r'\s*[-–]\s*Audioboom.*$', '', og_title3, flags=re.IGNORECASE).strip()

            if ab_name and ab_name.lower() != handle.lower() and "audioboom" not in ab_name.lower():
                findings.append(Finding(
                    kind="identity", source="podcast_audio_intel",
                    title="Audioboom: @" + handle + " → " + ab_name,
                    url="https://audioboom.com/" + handle,
                    snippet="Audioboom: handle=" + handle + " name=" + ab_name + " [audio + podcast]",
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "audioboom",
                          "value": handle, "real_name": ab_name},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="podcast_audio_intel: no data for @" + handle)
    return ModuleResult(findings=findings)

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


async def spotify_podcast_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Spotify podcast show page lookup."""
        h = _h(seed)
        url = f"https://open.spotify.com/show/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " | Spotify", " - Spotify")
        if not title or "spotify" in title.lower():
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="spotify_podcast_intel",
            title=f"Spotify Podcast: {h}",
            url=url, snippet=f"Spotify podcast: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "spotify_podcast", "value": h,
                  "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()

async def apple_podcasts_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Apple Podcasts show page lookup."""
        h = _h(seed)
        url = f"https://podcasts.apple.com/us/podcast/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " on Apple Podcasts", " - Apple Podcasts")
        if not title or "apple" in title.lower():
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="apple_podcasts_intel",
            title=f"Apple Podcasts: {h}",
            url=url, snippet=f"Apple Podcasts: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "apple_podcasts", "value": h,
                  "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()

async def google_podcasts_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Google Podcasts search page lookup."""
        h = _h(seed)
        url = f"https://podcasts.google.com/search/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " - Google Podcasts", " | Google Podcasts")
        if not title or "google" in title.lower():
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="google_podcasts_intel",
            title=f"Google Podcasts: {h}",
            url=url, snippet=f"Google Podcasts search: {title}",
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "google_podcasts", "value": h,
                  "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()

async def anchor_fm_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Anchor.fm / Spotify for Podcasters profile: host name + episode count."""
        h = _h(seed)
        url = f"https://anchor.fm/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " | Anchor", " - Anchor", "'s Podcast")
        if not title or "anchor" in title.lower():
            return ModuleResult()
        # Try to extract episode count
        ep_m = re.search(r'(\d+)\s+episode', r.text, re.I)
        snippet = f"Anchor.fm: {title}"
        if ep_m:
            snippet += f" — {ep_m.group(1)} episodes"
        return ModuleResult(findings=[Finding(
            kind="account", source="anchor_fm_intel",
            title=f"Anchor.fm: {h}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "anchor_fm", "value": h,
                  "url": url, "display_name": title,
                  "real_name": title if " " in title else ""},
        )])
    except Exception:
        return ModuleResult()

async def podchaser_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Podchaser podcast creator profile: real name extraction."""
        h = _h(seed)
        url = f"https://www.podchaser.com/creators/{h}/credits"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " - Podchaser", " | Podchaser")
        if not title or "podchaser" in title.lower():
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="podchaser_intel",
            title=f"Podchaser: {h}",
            url=url, snippet=f"Podchaser creator: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "podchaser", "value": h,
                  "url": url, "display_name": title,
                  "real_name": title if " " in title else ""},
        )])
    except Exception:
        return ModuleResult()

async def podbean_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Podbean podcast hosting profile."""
        h = _h(seed)
        url = f"https://{h}.podbean.com"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " - Podbean", " | Podbean")
        if not title or "podbean" in title.lower():
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="podbean_intel",
            title=f"Podbean: {h}",
            url=url, snippet=f"Podbean podcast: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "podbean", "value": h,
                  "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()

async def simplecast_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Simplecast podcast hosting profile."""
        h = _h(seed)
        url = f"https://{h}.simplecast.com"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " - Simplecast", " | Simplecast")
        if not title or "simplecast" in title.lower():
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="simplecast_intel",
            title=f"Simplecast: {h}",
            url=url, snippet=f"Simplecast podcast: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "simplecast", "value": h,
                  "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()

async def buzzsprout_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Buzzsprout podcast hosting profile."""
        h = _h(seed)
        url = f"https://www.buzzsprout.com/people/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " - Buzzsprout", " | Buzzsprout")
        if not title or "buzzsprout" in title.lower():
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="buzzsprout_intel",
            title=f"Buzzsprout: {h}",
            url=url, snippet=f"Buzzsprout podcast host: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "buzzsprout", "value": h,
                  "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()

async def transistorfm_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Transistor.fm podcast hosting profile."""
        h = _h(seed)
        url = f"https://transistor.fm/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " - Transistor", " | Transistor")
        if not title or "transistor" in title.lower():
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="transistorfm_intel",
            title=f"Transistor.fm: {h}",
            url=url, snippet=f"Transistor.fm podcast: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "transistorfm", "value": h,
                  "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()

async def castos_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Castos podcast hosting profile."""
        h = _h(seed)
        url = f"https://castos.com/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " - Castos", " | Castos")
        if not title or "castos" in title.lower():
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="castos_intel",
            title=f"Castos: {h}",
            url=url, snippet=f"Castos podcast: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "castos", "value": h,
                  "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()

async def redcircle_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """RedCircle podcast hosting profile."""
        h = _h(seed)
        url = f"https://redcircle.com/shows/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " - RedCircle", " | RedCircle")
        if not title or "redcircle" in title.lower():
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="redcircle_intel",
            title=f"RedCircle: {h}",
            url=url, snippet=f"RedCircle podcast: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "redcircle", "value": h,
                  "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()

async def player_fm_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Player.fm podcast directory: profile + subscriber count."""
        h = _h(seed)
        url = f"https://player.fm/series/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " - Player FM", " | Player FM")
        if not title or "player" in title.lower():
            return ModuleResult()
        sub_m = re.search(r'([\d,]+)\s+subscriber', r.text, re.I)
        snippet = f"Player.fm: {title}"
        if sub_m:
            snippet += f" — {sub_m.group(1)} subscribers"
        return ModuleResult(findings=[Finding(
            kind="account", source="player_fm_intel",
            title=f"Player.fm: {h}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "player_fm", "value": h,
                  "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()

async def listen_notes_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Listen Notes: podcast search API for podcast count."""
        h = _h(seed)
        url = f"https://www.listennotes.com/search/?q={h}&type=podcast"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        count_m = re.search(r'([\d,]+)\s+(?:podcast|result)s?', r.text, re.I)
        if not count_m:
            return ModuleResult()
        count = count_m.group(1).replace(",", "")
        if int(count) == 0:
            return ModuleResult()
        snippet = f"Listen Notes: {count} podcast(s) matching '{h}'"
        return ModuleResult(findings=[Finding(
            kind="account", source="listen_notes_intel",
            title=f"Listen Notes: {h}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "listen_notes", "value": h,
                  "url": url, "result_count": count},
        )])
    except Exception:
        return ModuleResult()

async def castbox_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Castbox podcast player profile."""
        h = _h(seed)
        url = f"https://castbox.fm/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " | Castbox", " - Castbox")
        if not title or "castbox" in title.lower():
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="castbox_intel",
            title=f"Castbox: {h}",
            url=url, snippet=f"Castbox podcast: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "castbox", "value": h,
                  "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()

async def overcast_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Overcast podcast player profile."""
        h = _h(seed)
        url = f"https://overcast.fm/+{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " — Overcast", " - Overcast", " | Overcast")
        if not title or "overcast" in title.lower():
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="overcast_intel",
            title=f"Overcast: {h}",
            url=url, snippet=f"Overcast podcast: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "overcast", "value": h,
                  "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()

