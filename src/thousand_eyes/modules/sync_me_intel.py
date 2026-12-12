"""Sync.me phone intelligence — phone → real name, photo, social profiles.

Sources:
  - sync.me/search/ web og:meta scrape
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


def _normalise_phone(phone: str) -> str:
    p = re.sub(r"[^\d+]", "", phone.strip())
    if p.startswith("00"):
        p = "+" + p[2:]
    return p


async def sync_me_intel(client: Client, seed: str) -> ModuleResult:
    """Sync.me: resolve phone → real name and linked social profiles."""
    phone = _normalise_phone(seed)
    if not phone or len(phone) < 7:
        return ModuleResult(skipped="sync_me_intel: invalid phone: " + seed[:20])

    # Sync.me expects the number without + for the URL path
    digits = re.sub(r"[^\d]", "", phone)

    findings: list[Finding] = []
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                      "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Accept": "text/html,application/xhtml+xml,*/*;q=0.8",
        "Accept-Language": "en-US,en;q=0.5",
        "Referer": "https://sync.me/",
    }

    # 1. Sync.me search with the phone number
    try:
        resp = await client.get(
            f"https://sync.me/search/?number={digits}",
            headers=headers,
        )
        if resp.status_code == 200:
            html = resp.text or ""

            # og:title: "Name - Sync.me"
            og_title = re.search(r'<meta[^>]+property=["\']og:title["\'][^>]+content=["\']([^"\']+)["\']', html)
            if not og_title:
                og_title = re.search(r'<meta[^>]+content=["\']([^"\']+)["\'][^>]+property=["\']og:title["\']', html)

            name = ""
            if og_title:
                raw = og_title.group(1).strip()
                # "Name - Sync.me" pattern
                for sep in (" - Sync.me", " | Sync.me", " – Sync.me"):
                    if sep in raw:
                        name = raw.replace(sep, "").strip()
                        break
                if not name and "sync.me" not in raw.lower():
                    name = raw

            # og:image for photo URL
            og_image = re.search(r'<meta[^>]+property=["\']og:image["\'][^>]+content=["\']([^"\']+)["\']', html)
            if not og_image:
                og_image = re.search(r'<meta[^>]+content=["\']([^"\']+)["\'][^>]+property=["\']og:image["\']', html)
            photo_url = og_image.group(1).strip() if og_image else ""

            # og:description for additional info
            og_desc = re.search(r'<meta[^>]+property=["\']og:description["\'][^>]+content=["\']([^"\']+)["\']', html)
            if not og_desc:
                og_desc = re.search(r'<meta[^>]+name=["\']description["\'][^>]+content=["\']([^"\']+)["\']', html)
            description = og_desc.group(1).strip() if og_desc else ""

            # Extract social profile links from the page
            social_links = re.findall(
                r'href=["\']((https?://(?:facebook|twitter|instagram|linkedin|youtube|tiktok)\.[^"\']+))["\']',
                html, re.IGNORECASE,
            )
            social_urls = list(dict.fromkeys([m[0] for m in social_links]))[:5]

            if name and name.lower() not in ("", "sync.me", "search", "phone lookup"):
                snippet = f"name={name}"
                if photo_url:
                    snippet += f" | photo={photo_url[:80]}"
                if description:
                    snippet += f" | {description[:100]}"
                if social_urls:
                    snippet += f" | socials: {', '.join(social_urls[:3])}"

                findings.append(Finding(
                    kind="identity", source="sync_me_intel",
                    title=f"Sync.me: {phone} — {name}",
                    url=f"https://sync.me/search/?number={digits}",
                    snippet=snippet,
                    evidence="body_named", tier=1,
                    data={"class": "identity", "name": name, "phone": phone,
                          "photo_url": photo_url, "social_profiles": social_urls},
                ))
            elif html and ("<title>" in html or "og:title" in html):
                # Page loaded but no clear name — record the URL as found
                if "not found" not in html.lower() and "no results" not in html.lower():
                    findings.append(Finding(
                        kind="identity", source="sync_me_intel",
                        title=f"Sync.me: {phone} — page found",
                        url=f"https://sync.me/search/?number={digits}",
                        snippet=description[:120] if description else f"Sync.me page found for {phone}",
                        evidence="handle_only", tier=2,
                        data={"class": "identity", "phone": phone, "photo_url": photo_url},
                    ))
    except Exception:
        pass

    # 2. Try E.164 format with plus
    if not findings:
        try:
            plus_resp = await client.get(
                f"https://sync.me/search/?number={phone}",
                headers=headers,
            )
            if plus_resp.status_code == 200:
                html2 = plus_resp.text or ""
                og2 = re.search(r'<meta[^>]+property=["\']og:title["\'][^>]+content=["\']([^"\']+)["\']', html2)
                if og2:
                    raw2 = og2.group(1).strip()
                    if " - Sync.me" in raw2:
                        name2 = raw2.replace(" - Sync.me", "").strip()
                        if name2:
                            findings.append(Finding(
                                kind="identity", source="sync_me_intel",
                                title=f"Sync.me: {phone} — {name2}",
                                url=f"https://sync.me/search/?number={phone}",
                                snippet=f"name={name2}",
                                evidence="body_named", tier=1,
                                data={"class": "identity", "name": name2, "phone": phone},
                            ))
        except Exception:
            pass

    if not findings:
        return ModuleResult(error=f"sync_me_intel: no data for {phone}")
    return ModuleResult(findings=findings)
