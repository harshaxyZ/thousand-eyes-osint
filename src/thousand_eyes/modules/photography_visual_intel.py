"""Photography, visual art, and design platform arms.

Passive public profile detection for visual creative platforms.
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
        html, re.I,
    )
    return (m.group(1) or m.group(2) or "").strip() if m else ""


def _strip(title: str, *suffixes: str) -> str:
    for suf in suffixes:
        title = re.sub(re.escape(suf) + r"$", "", title, flags=re.I).strip()
    return title


async def flickr_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Flickr photographer profile (JSON API: https://www.flickr.com/people/{h}/)."""
        h = _h(seed)
        url = f"https://www.flickr.com/people/{h}/"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _strip(_og(r.text), " | Flickr", " - Flickr")
        if not og:
            return ModuleResult()
        # Extract photo count
        photo_m = re.search(r'([\d,]+)\s+(?:photos?|items?)', r.text, re.I)
        snippet = f"Flickr: {og}"
        if photo_m:
            snippet += f" — {photo_m.group(1)} photos"
        return ModuleResult(findings=[Finding(
            kind="account", source="flickr_intel",
            title=f"Flickr: {og}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "flickr", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()

async def pixabay_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Pixabay stock photo contributor profile."""
        h = _h(seed)
        url = f"https://pixabay.com/users/{h}/"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _strip(_og(r.text), " - Pixabay", " | Pixabay")
        if not og:
            return ModuleResult()
        snippet = f"Pixabay: {og}"
        return ModuleResult(findings=[Finding(
            kind="account", source="pixabay_intel",
            title=f"Pixabay: {og}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "pixabay", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()

async def unsplash_deep_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Unsplash photographer (JSON API)."""
        h = _h(seed)
        r = await client.get(
            f"https://api.unsplash.com/users/{h}",
            headers={"Accept": "application/json",
                     "Authorization": "Client-ID "}
        )
        if r.status_code == 200:
            d = r.json() or {}
            name = d.get("name") or h
            username = d.get("username") or h
            bio = d.get("bio") or ""
            location = d.get("location") or ""
            photos = d.get("total_photos") or 0
            likes = d.get("total_likes") or 0
            followers = d.get("followers_count") or 0
            twitter = d.get("twitter_username") or ""
            instagram = d.get("instagram_username") or ""
            url = f"https://unsplash.com/@{username}"
            snippet = f"Unsplash: {name} (@{username})"
            if photos:
                snippet += f" — {photos} photos"
            if followers:
                snippet += f", {followers} followers"
            if location:
                snippet += f" / {location}"
            return ModuleResult(findings=[Finding(
                kind="account", source="unsplash_deep_intel",
                title=f"Unsplash: {name}",
                url=url, snippet=snippet,
                evidence="profile_page", tier=1,
                data={"class": "account", "platform": "unsplash", "value": h,
                      "url": url, "display_name": username, "real_name": name,
                      "photos": photos, "followers": followers,
                      "twitter": twitter, "instagram": instagram},
            )])
        # Fallback: public page og:title
        url2 = f"https://unsplash.com/@{h}"
        r2 = await client.get(url2, headers=_UA)
        if r2.status_code != 200 or len(r2.text) < 500:
            return ModuleResult()
        og = _strip(_og(r2.text), " (@{h})", " - Unsplash")
        if not og:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="unsplash_deep_intel",
            title=f"Unsplash: {og}",
            url=url2, snippet=f"Unsplash: {og}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "unsplash", "value": h,
                  "url": url2, "display_name": og},
        )])
    except Exception:
        return ModuleResult()

async def pexels_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Pexels stock photo contributor."""
        h = _h(seed)
        url = f"https://www.pexels.com/@{h}/"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _strip(_og(r.text), " - Pexels", " | Pexels")
        if not og:
            return ModuleResult()
        snippet = f"Pexels: {og}"
        return ModuleResult(findings=[Finding(
            kind="account", source="pexels_intel",
            title=f"Pexels: {og}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "pexels", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()

async def shutterstock_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Shutterstock contributor portfolio."""
        h = _h(seed)
        url = f"https://www.shutterstock.com/g/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _strip(_og(r.text), " | Shutterstock", " - Shutterstock")
        if not og:
            return ModuleResult()
        snippet = f"Shutterstock: {og}"
        return ModuleResult(findings=[Finding(
            kind="account", source="shutterstock_intel",
            title=f"Shutterstock: {og}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "shutterstock", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()

async def fivehundredpx_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """500px photographer profile."""
        h = _h(seed)
        url = f"https://500px.com/p/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _strip(_og(r.text), " on 500px", " | 500px")
        if not og:
            return ModuleResult()
        snippet = f"500px: {og}"
        return ModuleResult(findings=[Finding(
            kind="account", source="fivehundredpx_intel",
            title=f"500px: {og}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "500px", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()

async def viewbug_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """ViewBug photography community."""
        h = _h(seed)
        url = f"https://www.viewbug.com/member/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _strip(_og(r.text), " | ViewBug", " - ViewBug")
        if not og:
            return ModuleResult()
        snippet = f"ViewBug: {og}"
        return ModuleResult(findings=[Finding(
            kind="account", source="viewbug_intel",
            title=f"ViewBug: {og}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "viewbug", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()

async def smugmug_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """SmugMug photographer portfolio (JSON API)."""
        h = _h(seed)
        r = await client.get(
            f"https://api.smugmug.com/api/v2/user/{h}!authuser",
            headers={"Accept": "application/json"}
        )
        if r.status_code == 200:
            d = r.json() or {}
            resp = d.get("Response") or {}
            user = resp.get("User") or {}
            display_name = user.get("NickName") or h
            name = user.get("Name") or ""
            url = user.get("Uris", {}).get("UserProfile", {}).get("Uri") or f"https://{h}.smugmug.com"
            image_count = user.get("ImageCount") or 0
            snippet = f"SmugMug: {display_name}"
            if name:
                snippet += f" ({name})"
            if image_count:
                snippet += f" — {image_count} images"
            return ModuleResult(findings=[Finding(
                kind="account", source="smugmug_intel",
                title=f"SmugMug: {display_name}",
                url=f"https://{h}.smugmug.com",
                snippet=snippet,
                evidence="profile_page", tier=1,
                data={"class": "account", "platform": "smugmug", "value": h,
                      "url": f"https://{h}.smugmug.com", "display_name": display_name},
            )])
        # Fallback: homepage
        url2 = f"https://{h}.smugmug.com"
        r2 = await client.get(url2, headers=_UA)
        if r2.status_code != 200 or len(r2.text) < 500:
            return ModuleResult()
        og = _strip(_og(r2.text), " | SmugMug", " - SmugMug")
        if not og:
            return ModuleResult()
        snippet = f"SmugMug: {og}"
        return ModuleResult(findings=[Finding(
            kind="account", source="smugmug_intel",
            title=f"SmugMug: {og}",
            url=url2, snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "smugmug", "value": h,
                  "url": url2, "display_name": og},
        )])
    except Exception:
        return ModuleResult()

async def behance_deep_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Behance creative portfolio (JSON API)."""
        h = _h(seed)
        r = await client.get(
            f"https://api.behance.net/v2/users/{h}",
            headers={"Accept": "application/json"}
        )
        if r.status_code == 200:
            d = r.json() or {}
            user = d.get("user") or {}
            display_name = user.get("display_name") or h
            url_val = user.get("url") or f"https://www.behance.net/{h}"
            followers = user.get("stats", {}).get("followers") or 0 if isinstance(user.get("stats"), dict) else 0
            appreciations = user.get("stats", {}).get("appreciations") or 0 if isinstance(user.get("stats"), dict) else 0
            location = user.get("location") or ""
            occupation = user.get("occupation") or ""
            snippet = f"Behance: {display_name}"
            if occupation:
                snippet += f" — {occupation}"
            if followers:
                snippet += f" / {followers} followers"
            return ModuleResult(findings=[Finding(
                kind="account", source="behance_deep_intel",
                title=f"Behance: {display_name}",
                url=url_val, snippet=snippet,
                evidence="profile_page", tier=1,
                data={"class": "account", "platform": "behance", "value": h,
                      "url": url_val, "display_name": display_name,
                      "followers": followers, "appreciations": appreciations},
            )])
        # Fallback
        url2 = f"https://www.behance.net/{h}"
        r2 = await client.get(url2, headers=_UA)
        if r2.status_code != 200 or len(r2.text) < 500:
            return ModuleResult()
        og = _strip(_og(r2.text), " | Behance", " on Behance")
        if not og:
            return ModuleResult()
        snippet = f"Behance: {og}"
        return ModuleResult(findings=[Finding(
            kind="account", source="behance_deep_intel",
            title=f"Behance: {og}",
            url=url2, snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "behance", "value": h,
                  "url": url2, "display_name": og},
        )])
    except Exception:
        return ModuleResult()

async def dribbble_deep_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Dribbble designer profile."""
        h = _h(seed)
        url = f"https://dribbble.com/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _strip(_og(r.text), " on Dribbble", " | Dribbble")
        if not og:
            return ModuleResult()
        # Extract follower count
        follower_m = re.search(r'([\d,.]+[kKmM]?)\s*followers?', r.text, re.I)
        snippet = f"Dribbble: {og}"
        if follower_m:
            snippet += f" — {follower_m.group(1)} followers"
        return ModuleResult(findings=[Finding(
            kind="account", source="dribbble_deep_intel",
            title=f"Dribbble: {og}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "dribbble", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()

async def artstation_deep_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """ArtStation 3D/game art portfolio (JSON API)."""
        h = _h(seed)
        r = await client.get(
            f"https://www.artstation.com/users/{h}/quick.json",
            headers={"Accept": "application/json"}
        )
        if r.status_code == 200:
            d = r.json() or {}
            full_name = d.get("full_name") or h
            username = d.get("username") or h
            followers = d.get("followers_count") or 0
            following = d.get("following_count") or 0
            projects = d.get("projects_count") or 0
            url = f"https://www.artstation.com/{username}"
            snippet = f"ArtStation: {full_name} (@{username})"
            if projects:
                snippet += f" — {projects} projects"
            if followers:
                snippet += f", {followers} followers"
            return ModuleResult(findings=[Finding(
                kind="account", source="artstation_deep_intel",
                title=f"ArtStation: {full_name}",
                url=url, snippet=snippet,
                evidence="profile_page", tier=1,
                data={"class": "account", "platform": "artstation", "value": h,
                      "url": url, "display_name": username, "real_name": full_name,
                      "followers": followers, "projects": projects},
            )])
        # Fallback
        url2 = f"https://www.artstation.com/{h}"
        r2 = await client.get(url2, headers=_UA)
        if r2.status_code != 200 or len(r2.text) < 500:
            return ModuleResult()
        og = _strip(_og(r2.text), " | ArtStation", " on ArtStation")
        if not og:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="artstation_deep_intel",
            title=f"ArtStation: {og}",
            url=url2, snippet=f"ArtStation: {og}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "artstation", "value": h,
                  "url": url2, "display_name": og},
        )])
    except Exception:
        return ModuleResult()

async def deviantart_deep_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """DeviantArt artist profile (JSON API: https://www.deviantart.com/api/v1/oauth2/deviation/user/{h})."""
        h = _h(seed)
        url = f"https://www.deviantart.com/{h}/"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _strip(_og(r.text), " User Profile | DeviantArt", " | DeviantArt")
        if not og:
            return ModuleResult()
        # Extract deviation count + follower count
        dev_m = re.search(r'([\d,]+)\s+Deviations?', r.text, re.I)
        fol_m = re.search(r'([\d,]+)\s+Watchers?', r.text, re.I)
        snippet = f"DeviantArt: {og}"
        if dev_m:
            snippet += f" — {dev_m.group(1)} deviations"
        if fol_m:
            snippet += f", {fol_m.group(1)} watchers"
        return ModuleResult(findings=[Finding(
            kind="account", source="deviantart_deep_intel",
            title=f"DeviantArt: {og}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "deviantart", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()

async def canva_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Canva design profile public page."""
        h = _h(seed)
        url = f"https://www.canva.com/{h}/"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _strip(_og(r.text), " | Canva", " - Canva")
        if not og:
            return ModuleResult()
        snippet = f"Canva: {og}"
        return ModuleResult(findings=[Finding(
            kind="account", source="canva_intel",
            title=f"Canva: {og}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "canva", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()

async def figma_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Figma design community profile."""
        h = _h(seed)
        url = f"https://www.figma.com/@{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _strip(_og(r.text), " – Figma", " | Figma", " - Figma")
        if not og:
            return ModuleResult()
        snippet = f"Figma: {og}"
        return ModuleResult(findings=[Finding(
            kind="account", source="figma_intel",
            title=f"Figma: {og}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "figma", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()

