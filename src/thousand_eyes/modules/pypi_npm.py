"""Package registry search — PyPI and npm.

Finds published packages by the email/handle, which reveals:
- Real name (from package author_email field)
- Employer domain (from email domain)
- Tech stack (what languages/frameworks they publish)
- Project URLs (documentation, source, homepage)

Both registries have public search APIs — no key required.
"""
from __future__ import annotations

from ..http import Client, describe
from ..models import Finding, ModuleResult


async def _pypi_by_email(client: Client, email: str) -> list[Finding]:
    """Search PyPI for packages authored by this email."""
    findings: list[Finding] = []
    try:
        # PyPI JSON search endpoint
        data = await client.get_json(
            "https://pypi.org/search/",
            params={"q": email, "o": "", "c": ""},
            headers={"Accept": "application/json"},
            timeout=10.0,
        )
    except Exception:
        # PyPI search doesn't return JSON - use their search page
        return findings

    # PyPI doesn't have a proper JSON search API; use the simple index approach
    # For email, search for author_email in package metadata via bigquery-style
    # Fallback: try known handle from email local part
    return findings


async def _pypi_by_handle(client: Client, handle: str) -> list[Finding]:
    """Search PyPI for packages where maintainer matches handle."""
    findings: list[Finding] = []
    try:
        # PyPI user page shows packages
        resp = await client.get("https://pypi.org/user/" + handle + "/",
                                timeout=8.0)
        if resp.status_code == 200:
            import re
            body = resp.text
            # Find packages listed on user profile page
            pkg_matches = re.findall(r'href="/project/([^/"]+)/', body)
            for pkg in pkg_matches[:8]:
                if pkg:
                    findings.append(Finding(
                        kind="account",
                        source="pypi",
                        title="PyPI package: " + pkg,
                        url="https://pypi.org/project/" + pkg + "/",
                        snippet="package published by " + handle + " on PyPI",
                        evidence="handle_only",
                        tier=2,
                        data={"platform": "PyPI", "class": "account",
                              "value": handle, "from": "pypi_npm"},
                    ))
            # Get deeper info from one package's JSON
            if pkg_matches:
                try:
                    pkg_data = await client.get_json(
                        "https://pypi.org/pypi/" + pkg_matches[0] + "/json",
                        timeout=8.0)
                    if pkg_data:
                        info = pkg_data.get("info") or {}
                        author = info.get("author") or ""
                        author_email = info.get("author_email") or ""
                        home_page = info.get("home_page") or ""
                        requires = info.get("requires_python") or ""
                        if author and author.lower() not in (handle.lower(),):
                            findings.append(Finding(
                                kind="identity", source="pypi",
                                title="PyPI package author name: " + author,
                                url="https://pypi.org/project/" + pkg_matches[0] + "/",
                                snippet="author from " + pkg_matches[0] + " package metadata",
                                evidence="handle_only", tier=2,
                                data={"class": "name", "value": author}))
                        if author_email and "@" in author_email:
                            findings.append(Finding(
                                kind="identity", source="pypi",
                                title="PyPI package email: " + author_email,
                                url="https://pypi.org/project/" + pkg_matches[0] + "/",
                                snippet="author_email from " + pkg_matches[0] + " package metadata",
                                evidence="handle_only", tier=2,
                                data={"class": "name", "value": author_email,
                                      "field": "email"}))
                        if home_page and home_page.startswith("http"):
                            findings.append(Finding(
                                kind="signal", source="pypi",
                                title="PyPI package homepage: " + home_page,
                                url=home_page,
                                snippet="home_page from " + pkg_matches[0] + " package",
                                evidence="handle_only", tier=3,
                                data={"class": "webmention",
                                      "value": "Homepage " + home_page}))
                except Exception:
                    pass
    except Exception as exc:
        pass
    return findings


async def _npm_by_handle(client: Client, handle: str) -> list[Finding]:
    """Search npm registry for packages by this handle."""
    findings: list[Finding] = []
    try:
        data = await client.get_json(
            "https://registry.npmjs.org/-/v1/search",
            params={"text": "maintainer:" + handle, "size": "10"},
            timeout=10.0,
        )
        objects = (data or {}).get("objects") or []
        for obj in objects[:6]:
            pkg = (obj.get("package") or {})
            name = pkg.get("name") or ""
            desc = pkg.get("description") or ""
            npm_url = "https://www.npmjs.com/package/" + name
            if name:
                findings.append(Finding(
                    kind="account",
                    source="npm_pkg",
                    title="npm package: " + name,
                    url=npm_url,
                    snippet=desc[:100] if desc else "npm package by " + handle,
                    evidence="handle_only",
                    tier=2,
                    data={"platform": "npm", "class": "account",
                          "value": handle, "from": "pypi_npm"},
                ))
    except Exception:
        pass
    return findings


async def pypi_npm_search(client: Client, seed: str) -> ModuleResult:
    """Search PyPI and npm package registries for the seed."""
    is_email = "@" in seed
    handle = (seed.split("@")[0] if is_email else seed).strip().lstrip("@")

    findings: list[Finding] = []
    if is_email:
        # For email seeds: check the local part as a PyPI/npm username
        findings += await _pypi_by_handle(client, handle)
        findings += await _npm_by_handle(client, handle)
    else:
        findings += await _pypi_by_handle(client, seed)
        findings += await _npm_by_handle(client, seed)

    return ModuleResult(findings=findings)
