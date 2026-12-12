"""Developer registry platform arms — crates.io, NuGet, RubyGems, Hex.pm, Packagist.

Each function takes a handle seed and checks for the user's public profile on
developer package registries.
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult

_OG_TITLE = re.compile(r'<meta[^>]+property=["\']og:title["\'][^>]+content=["\']([^"\']+)["\']', re.I)
_OG_TITLE2 = re.compile(r'<meta[^>]+content=["\']([^"\']+)["\'][^>]+property=["\']og:title["\']', re.I)


def _og(text: str) -> str:
    m = _OG_TITLE.search(text) or _OG_TITLE2.search(text)
    return m.group(1).strip() if m else ""


async def cargo_crates(client: Client, seed: str) -> ModuleResult:
    """Crates.io (Rust) user profile — JSON API check."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="cargo_crates: no handle")

    api_url = f"https://crates.io/api/v1/users/{handle}"
    try:
        r = await client.get(api_url, headers={"Accept": "application/json",
                                               "User-Agent": "thousand-eyes-osint/1.0"})
        if r.status_code != 200:
            return ModuleResult()
        data = r.json() if hasattr(r, "json") else {}
        try:
            import json
            data = json.loads(r.text)
        except Exception:
            return ModuleResult()
        user = data.get("user") or {}
        login = user.get("login") or handle
        name = user.get("name") or login
        profile_url = f"https://crates.io/users/{handle}"
        return ModuleResult(findings=[Finding(
            kind="account", source="cargo_crates",
            title=f"Crates.io (Rust): {handle}",
            url=profile_url,
            snippet=f"Rust/cargo registry profile: {name}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "cargo_crates",
                  "value": handle, "url": profile_url, "display_name": name},
        )])
    except Exception:
        return ModuleResult()


async def nuget_profile(client: Client, seed: str) -> ModuleResult:
    """NuGet (.NET) user profile — og:title check."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="nuget_profile: no handle")

    url = f"https://www.nuget.org/profiles/{handle}"
    try:
        r = await client.get(url)
        if r.status_code != 200:
            return ModuleResult()
        title = _og(r.text)
        if not title or "not found" in title.lower():
            return ModuleResult()
        for suffix in [" | NuGet Gallery", " - NuGet Gallery", " | NuGet"]:
            if title.endswith(suffix):
                title = title[: -len(suffix)].strip()
        if not title:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="nuget_profile",
            title=f"NuGet: {handle}",
            url=url,
            snippet=f"NuGet .NET package registry profile: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "nuget_profile",
                  "value": handle, "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()


async def rubygems(client: Client, seed: str) -> ModuleResult:
    """RubyGems.org user profile — og:title check."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="rubygems: no handle")

    url = f"https://rubygems.org/profiles/{handle}"
    try:
        r = await client.get(url)
        if r.status_code != 200:
            return ModuleResult()
        title = _og(r.text)
        if not title or "not found" in title.lower():
            return ModuleResult()
        for suffix in [" | RubyGems.org", " - RubyGems.org"]:
            if title.endswith(suffix):
                title = title[: -len(suffix)].strip()
        if not title:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="rubygems",
            title=f"RubyGems: {handle}",
            url=url,
            snippet=f"RubyGems Ruby package profile: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "rubygems",
                  "value": handle, "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()


async def hex_pm(client: Client, seed: str) -> ModuleResult:
    """Hex.pm (Elixir/Erlang) user profile — JSON API check."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="hex_pm: no handle")

    api_url = f"https://hex.pm/api/users/{handle}"
    try:
        r = await client.get(api_url, headers={"Accept": "application/json"})
        if r.status_code != 200:
            return ModuleResult()
        import json
        try:
            data = json.loads(r.text)
        except Exception:
            return ModuleResult()
        username = data.get("username") or handle
        full_name = data.get("full_name") or username
        profile_url = f"https://hex.pm/users/{handle}"
        return ModuleResult(findings=[Finding(
            kind="account", source="hex_pm",
            title=f"Hex.pm: {handle}",
            url=profile_url,
            snippet=f"Hex.pm Elixir package registry: {full_name}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "hex_pm",
                  "value": handle, "url": profile_url, "display_name": full_name},
        )])
    except Exception:
        return ModuleResult()


async def packagist(client: Client, seed: str) -> ModuleResult:
    """Packagist (PHP/Composer) profile page — 200 check."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="packagist: no handle")

    url = f"https://packagist.org/packages/{handle}/"
    try:
        r = await client.get(url)
        if r.status_code != 200:
            return ModuleResult()
        title = _og(r.text)
        if not title:
            m = re.search(r"<title[^>]*>([^<]+)</title>", r.text, re.I)
            title = m.group(1).strip() if m else handle
        for suffix in [" - Packagist", " | Packagist"]:
            if title.endswith(suffix):
                title = title[: -len(suffix)].strip()
        if not title:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="packagist",
            title=f"Packagist (PHP): {handle}",
            url=url,
            snippet=f"Packagist PHP package registry: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "packagist",
                  "value": handle, "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()
