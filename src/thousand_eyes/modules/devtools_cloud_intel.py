"""Developer tools, cloud platforms, and infrastructure intelligence arms.

Passive surface reconnaissance for developer and cloud platform profiles.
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


async def vercel_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Vercel deployment profile."""
        h = _h(seed)
        url = f"https://vercel.com/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _strip(_og(r.text), " – Vercel", " | Vercel")
        if not og:
            return ModuleResult()
        snippet = f"Vercel: {og}"
        return ModuleResult(findings=[Finding(
            kind="account", source="vercel_intel",
            title=f"Vercel: {og}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "vercel", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()

async def netlify_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Netlify site deployment profile."""
        h = _h(seed)
        url = f"https://app.netlify.com/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _strip(_og(r.text), " | Netlify", " - Netlify")
        if not og:
            return ModuleResult()
        snippet = f"Netlify: {og}"
        return ModuleResult(findings=[Finding(
            kind="account", source="netlify_intel",
            title=f"Netlify: {og}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "netlify", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()

async def heroku_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Heroku app/developer profile."""
        h = _h(seed)
        url = f"https://www.heroku.com/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _strip(_og(r.text), " | Heroku", " - Heroku")
        if not og:
            return ModuleResult()
        snippet = f"Heroku: {og}"
        return ModuleResult(findings=[Finding(
            kind="account", source="heroku_intel",
            title=f"Heroku: {og}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "heroku", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()

async def digitalocean_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """DigitalOcean community profile."""
        h = _h(seed)
        url = f"https://www.digitalocean.com/community/users/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _strip(_og(r.text), " | DigitalOcean", " - DigitalOcean")
        if not og:
            return ModuleResult()
        snippet = f"DigitalOcean: {og}"
        return ModuleResult(findings=[Finding(
            kind="account", source="digitalocean_intel",
            title=f"DigitalOcean: {og}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "digitalocean", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()

async def cloudflare_community_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Cloudflare community forum profile."""
        h = _h(seed)
        url = f"https://community.cloudflare.com/u/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _strip(_og(r.text), " - Cloudflare Community")
        if not og:
            return ModuleResult()
        snippet = f"Cloudflare Community: {og}"
        return ModuleResult(findings=[Finding(
            kind="account", source="cloudflare_community_intel",
            title=f"Cloudflare Community: {og}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "cloudflare_community", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()

async def aws_community_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """AWS re:Post community profile."""
        h = _h(seed)
        url = f"https://repost.aws/users/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _strip(_og(r.text), " | AWS re:Post", " - AWS re:Post")
        if not og:
            return ModuleResult()
        snippet = f"AWS re:Post: {og}"
        return ModuleResult(findings=[Finding(
            kind="account", source="aws_community_intel",
            title=f"AWS re:Post: {og}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "aws_community", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()

async def postman_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Postman API platform profile (JSON API)."""
        h = _h(seed)
        r = await client.get(
            f"https://api.getpostman.com/users/{h}",
            headers={"Accept": "application/json", "x-api-key": ""}
        )
        if r.status_code == 200:
            d = r.json() or {}
            user = d.get("user") or {}
            username = user.get("username") or h
            name = user.get("fullName") or ""
            url = f"https://www.postman.com/{username}"
            snippet = f"Postman: {username}"
            if name:
                snippet += f" ({name})"
            return ModuleResult(findings=[Finding(
                kind="account", source="postman_intel",
                title=f"Postman: {username}",
                url=url, snippet=snippet,
                evidence="profile_page", tier=1,
                data={"class": "account", "platform": "postman", "value": h,
                      "url": url, "display_name": username, "real_name": name},
            )])
        # Fallback: public profile
        url = f"https://www.postman.com/{h}"
        r2 = await client.get(url, headers=_UA)
        if r2.status_code != 200 or len(r2.text) < 500:
            return ModuleResult()
        og = _strip(_og(r2.text), " | Postman", " - Postman")
        if not og:
            return ModuleResult()
        snippet = f"Postman: {og}"
        return ModuleResult(findings=[Finding(
            kind="account", source="postman_intel",
            title=f"Postman: {og}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "postman", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()

async def jsfiddle_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """JSFiddle profile public page."""
        h = _h(seed)
        url = f"https://jsfiddle.net/user/{h}/"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _strip(_og(r.text), " - JSFiddle", " | JSFiddle")
        if not og:
            return ModuleResult()
        # Extract fiddle count
        fiddle_m = re.search(r'(\d+)\s+fiddles?', r.text, re.I)
        snippet = f"JSFiddle: {og}"
        if fiddle_m:
            snippet += f" — {fiddle_m.group(1)} fiddles"
        return ModuleResult(findings=[Finding(
            kind="account", source="jsfiddle_intel",
            title=f"JSFiddle: {og}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "jsfiddle", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()

async def codesandbox_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """CodeSandbox profile public page."""
        h = _h(seed)
        url = f"https://codesandbox.io/u/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _strip(_og(r.text), " | CodeSandbox", " - CodeSandbox")
        if not og:
            return ModuleResult()
        snippet = f"CodeSandbox: {og}"
        return ModuleResult(findings=[Finding(
            kind="account", source="codesandbox_intel",
            title=f"CodeSandbox: {og}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "codesandbox", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()

async def stackblitz_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """StackBlitz online IDE profile."""
        h = _h(seed)
        url = f"https://stackblitz.com/@{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _strip(_og(r.text), " on StackBlitz", " | StackBlitz")
        if not og:
            return ModuleResult()
        snippet = f"StackBlitz: {og}"
        return ModuleResult(findings=[Finding(
            kind="account", source="stackblitz_intel",
            title=f"StackBlitz: {og}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "stackblitz", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()

async def gitpod_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Gitpod cloud IDE profile."""
        h = _h(seed)
        url = f"https://gitpod.io/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _strip(_og(r.text), " | Gitpod", " - Gitpod")
        if not og:
            return ModuleResult()
        snippet = f"Gitpod: {og}"
        return ModuleResult(findings=[Finding(
            kind="account", source="gitpod_intel",
            title=f"Gitpod: {og}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "gitpod", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()

async def railway_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Railway cloud deployment platform profile."""
        h = _h(seed)
        url = f"https://railway.app/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _strip(_og(r.text), " | Railway", " - Railway")
        if not og:
            return ModuleResult()
        snippet = f"Railway: {og}"
        return ModuleResult(findings=[Finding(
            kind="account", source="railway_intel",
            title=f"Railway: {og}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "railway", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()

async def supabase_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Supabase backend-as-a-service profile."""
        h = _h(seed)
        url = f"https://supabase.com/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _strip(_og(r.text), " | Supabase", " - Supabase")
        if not og:
            return ModuleResult()
        snippet = f"Supabase: {og}"
        return ModuleResult(findings=[Finding(
            kind="account", source="supabase_intel",
            title=f"Supabase: {og}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "supabase", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()

async def planetscale_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """PlanetScale MySQL platform profile."""
        h = _h(seed)
        url = f"https://planetscale.com/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _strip(_og(r.text), " | PlanetScale", " - PlanetScale")
        if not og:
            return ModuleResult()
        snippet = f"PlanetScale: {og}"
        return ModuleResult(findings=[Finding(
            kind="account", source="planetscale_intel",
            title=f"PlanetScale: {og}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "planetscale", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()

