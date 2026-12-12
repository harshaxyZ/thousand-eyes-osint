"""Developer package registry arm — crates.io, NuGet, RubyGems, Hex.pm, Maven, Conda, pub.dev.

Package registries are OSINT goldmines: they require a verified handle to publish,
and many expose the author's real name, email and linked GitHub account.
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


def _og(html: str) -> str:
    m = re.search(r'<meta[^>]+property=["\']og:title["\'][^>]+content=["\']([^"\']+)["\']', html, re.I)
    if not m:
        m = re.search(r'<meta[^>]+content=["\']([^"\']+)["\'][^>]+property=["\']og:title["\']', html, re.I)
    return m.group(1).strip() if m else ""


async def crates_io_deep(client: Client, seed: str) -> ModuleResult:
    """crates.io: Rust package registry — JSON API exposes real name and GitHub link."""
    handle = seed.strip().lstrip("@").lower()
    if not handle:
        return ModuleResult(skipped="crates_io_deep: no handle")

    url = f"https://crates.io/api/v1/users/{handle}"
    try:
        r = await client.get(url, headers={"Accept": "application/json",
                                            "User-Agent": "thousand-eyes-osint/1.0"})
        if r.status_code != 200:
            return ModuleResult()
        data = r.json() if hasattr(r, "json") else {}
        user = (data or {}).get("user") or {}
        login = user.get("login") or ""
        name = user.get("name") or login
        if not login:
            return ModuleResult()
        profile_url = f"https://crates.io/users/{login}"
        return ModuleResult(findings=[Finding(
            kind="account", source="crates_io_deep",
            title=f"crates.io: {login}",
            url=profile_url,
            snippet=f"Rust package registry profile: {name or login}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "crates_io_deep",
                  "value": login, "url": profile_url, "display_name": name},
        )])
    except Exception:
        return ModuleResult()


async def nuget_gallery(client: Client, seed: str) -> ModuleResult:
    """NuGet Gallery: .NET package registry — og:title exposes real display name."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="nuget_gallery: no handle")

    url = f"https://www.nuget.org/profiles/{handle}"
    try:
        r = await client.get(url)
        if r.status_code != 200:
            return ModuleResult()
        title = _og(r.text)
        # NuGet og:title format: "handle - NuGet" or "Display Name - NuGet"
        for suf in [" - NuGet", " | NuGet"]:
            if suf.lower() in title.lower():
                title = title[:title.lower().rfind(suf.lower())].strip()
        if not title or title.lower() == handle.lower():
            # Still a valid profile even without a display name
            title = handle
        return ModuleResult(findings=[Finding(
            kind="account", source="nuget_gallery",
            title=f"NuGet Gallery: {handle}",
            url=url,
            snippet=f".NET package registry profile: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "nuget_gallery",
                  "value": handle, "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()


async def rubygems_deep(client: Client, seed: str) -> ModuleResult:
    """RubyGems: Ruby package registry — profile page and JSON API for gem count."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="rubygems_deep: no handle")

    url = f"https://rubygems.org/profiles/{handle}"
    try:
        r = await client.get(url)
        if r.status_code != 200:
            return ModuleResult()
        title = _og(r.text)
        # RubyGems og:title: "handle | RubyGems.org"
        for suf in [" | RubyGems.org", " - RubyGems", " | RubyGems"]:
            if suf.lower() in title.lower():
                title = title[:title.lower().rfind(suf.lower())].strip()
        if not title:
            title = handle
        return ModuleResult(findings=[Finding(
            kind="account", source="rubygems_deep",
            title=f"RubyGems: {handle}",
            url=url,
            snippet=f"Ruby package registry profile: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "rubygems_deep",
                  "value": handle, "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()


async def hex_packages(client: Client, seed: str) -> ModuleResult:
    """Hex.pm: Elixir/Erlang package registry — JSON API exposes username and email."""
    handle = seed.strip().lstrip("@").lower()
    if not handle:
        return ModuleResult(skipped="hex_packages: no handle")

    api_url = f"https://hex.pm/api/users/{handle}"
    try:
        r = await client.get(api_url, headers={"Accept": "application/json"})
        if r.status_code != 200:
            return ModuleResult()
        data = r.json() if hasattr(r, "json") else {}
        username = (data or {}).get("username") or ""
        full_name = (data or {}).get("full_name") or username
        if not username:
            return ModuleResult()
        profile_url = f"https://hex.pm/users/{username}"
        findings = [Finding(
            kind="account", source="hex_packages",
            title=f"Hex.pm: {username}",
            url=profile_url,
            snippet=f"Elixir/Erlang package registry: {full_name or username}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "hex_packages",
                  "value": username, "url": profile_url, "display_name": full_name},
        )]
        # Email is sometimes public
        email = (data or {}).get("email") or ""
        if email and "@" in email:
            findings.append(Finding(
                kind="email", source="hex_packages",
                title=f"Hex.pm email: {email}",
                url=profile_url,
                snippet=f"Email from Hex.pm package registry profile",
                evidence="email_keyed", tier=1,
                data={"class": "email", "value": email},
            ))
        return ModuleResult(findings=findings)
    except Exception:
        return ModuleResult()


async def maven_central(client: Client, seed: str) -> ModuleResult:
    """Maven Central: Java package registry — search for packages by groupId/artifactId."""
    handle = seed.strip().lstrip("@").lower()
    if not handle:
        return ModuleResult(skipped="maven_central: no handle")

    # Search Maven Central for packages where artifactId or groupId contains the handle
    api_url = f"https://search.maven.org/solrsearch/select?q=a:{handle}&rows=1&wt=json"
    try:
        r = await client.get(api_url)
        if r.status_code != 200:
            return ModuleResult()
        data = r.json() if hasattr(r, "json") else {}
        response = (data or {}).get("response") or {}
        num_found = response.get("numFound") or 0
        if not num_found:
            return ModuleResult()
        docs = response.get("docs") or []
        if not docs:
            return ModuleResult()
        first = docs[0]
        artifact = first.get("a") or handle
        group = first.get("g") or ""
        search_url = f"https://search.maven.org/search?q=a:{handle}"
        return ModuleResult(findings=[Finding(
            kind="account", source="maven_central",
            title=f"Maven Central: {handle}",
            url=search_url,
            snippet=f"Java package registry: {num_found} artifacts found (e.g. {group}:{artifact})",
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "maven_central",
                  "value": handle, "url": search_url, "artifact_count": num_found},
        )])
    except Exception:
        return ModuleResult()


async def conda_forge(client: Client, seed: str) -> ModuleResult:
    """Anaconda / conda-forge: Python data science package registry."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="conda_forge: no handle")

    url = f"https://anaconda.org/{handle}/"
    try:
        r = await client.get(url)
        if r.status_code != 200:
            return ModuleResult()
        title = _og(r.text)
        for suf in [" | Anaconda.org", " - Anaconda", " | Anaconda"]:
            if suf.lower() in title.lower():
                title = title[:title.lower().rfind(suf.lower())].strip()
        if not title:
            title = handle
        return ModuleResult(findings=[Finding(
            kind="account", source="conda_forge",
            title=f"Anaconda: {handle}",
            url=url,
            snippet=f"Anaconda/conda-forge package registry profile: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "conda_forge",
                  "value": handle, "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()


async def pub_dev(client: Client, seed: str) -> ModuleResult:
    """pub.dev: Dart/Flutter package registry — publisher page existence check."""
    handle = seed.strip().lstrip("@").lower()
    if not handle:
        return ModuleResult(skipped="pub_dev: no handle")

    # Try publisher page (requires .dev domain format for publishers)
    # Also try direct handle as a user
    url = f"https://pub.dev/publishers/{handle}.dev"
    findings: list[Finding] = []
    try:
        r = await client.get(url)
        if r.status_code == 200:
            title = _og(r.text)
            for suf in [" | Dart packages", " - pub.dev", " | pub.dev"]:
                if suf.lower() in title.lower():
                    title = title[:title.lower().rfind(suf.lower())].strip()
            findings.append(Finding(
                kind="account", source="pub_dev",
                title=f"pub.dev publisher: {handle}",
                url=url,
                snippet=f"Dart/Flutter package publisher: {title or handle}",
                evidence="profile_page", tier=1,
                data={"class": "account", "platform": "pub_dev",
                      "value": handle, "url": url, "display_name": title or handle},
            ))
    except Exception:
        pass

    # Also check packages search for this handle as author
    if not findings:
        pkg_url = f"https://pub.dev/packages?q=publisher%3A{handle}"
        try:
            r2 = await client.get(pkg_url)
            if r2.status_code == 200 and handle.lower() in r2.text.lower():
                findings.append(Finding(
                    kind="account", source="pub_dev",
                    title=f"pub.dev: {handle}",
                    url=pkg_url,
                    snippet=f"Dart/Flutter packages by {handle}",
                    evidence="profile_page", tier=2,
                    data={"class": "account", "platform": "pub_dev",
                          "value": handle, "url": pkg_url},
                ))
        except Exception:
            pass

    return ModuleResult(findings=findings)
