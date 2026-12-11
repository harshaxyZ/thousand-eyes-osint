"""NPM/PyPI package deep intelligence — package author → real email, name, links.

Package registries are goldmines because they require a real email to publish!

NPM (keyless!):
  GET https://registry.npmjs.org/{package}
  Returns: author.name, author.email, maintainers[].email, homepage, repository!
  GET https://registry.npmjs.org/-/user/org.couchdb.user:{handle}
  Returns: user profile with email (if public)

PyPI (keyless!):
  GET https://pypi.org/pypi/{package}/json
  Returns: info.author, info.author_email, info.home_page, project_urls!
  GET https://pypi.org/user/{handle}
  Profile page → og:title has name

RubyGems (keyless!):
  GET https://rubygems.org/api/v1/gems/{package}.json
  Returns: authors, homepage_uri, documentation_uri

Cargo (Rust, keyless!):
  GET https://crates.io/api/v1/crates/{package}
  Returns: description, homepage, repository, downloads

Maven Central (Java):
  GET https://search.maven.org/solrsearch/select?q=g:{group}&rows=5&wt=json

NuGet (.NET):
  GET https://api.nuget.org/v3/registration5/{package}/index.json

Go modules:
  proxy.golang.org/{module}/@latest

Packagist (PHP):
  GET https://packagist.org/packages/{vendor}/{package}.json

GitHub Packages:
  GET https://api.github.com/users/{handle}/packages

STRATEGY: Search NPM for packages by handle → author email/links;
          Search PyPI for packages by author → email
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


async def npm_deep(client: Client, seed: str) -> ModuleResult:
    """NPM/PyPI deep: search packages by handle, extract author email from metadata."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="npm_deep: no handle")

    findings: list[Finding] = []

    # 1. NPM user profile + package search
    # First, check if handle is an NPM user
    try:
        npm_search = await client.get_json(
            "https://registry.npmjs.org/-/v1/search",
            params={"text": "maintainer:" + handle, "size": "5"},
        )
        if isinstance(npm_search, dict) and npm_search.get("objects"):
            packages = npm_search["objects"][:5]
            if packages:
                pkg_names = [p.get("package", {}).get("name", "") for p in packages if p.get("package", {}).get("name")]

                for pkg_data in packages[:3]:
                    pkg = pkg_data.get("package") or {}
                    pkg_name = pkg.get("name") or ""
                    pkg_desc = pkg.get("description") or ""
                    author = pkg.get("author") or {}
                    author_name = author.get("name") or "" if isinstance(author, dict) else ""
                    author_email = author.get("email") or "" if isinstance(author, dict) else ""
                    links = pkg.get("links") or {}
                    homepage = links.get("homepage") or links.get("repository") or ""

                    if pkg_name:
                        findings.append(Finding(
                            kind="signal", source="npm_deep",
                            title="NPM package: " + pkg_name + " by @" + handle,
                            url="https://www.npmjs.com/package/" + pkg_name,
                            snippet="NPM: package=" + pkg_name + " desc=" + pkg_desc[:40],
                            evidence="api_check", tier=1,
                            data={"class": "account", "platform": "npm"},
                        ))

                    if author_email and "@" in author_email and "npm" not in author_email:
                        findings.append(Finding(
                            kind="identity", source="npm_deep",
                            title="NPM author email: " + author_email,
                            url="https://www.npmjs.com/~" + handle,
                            snippet="NPM: package=" + pkg_name + " author.email=" + author_email,
                            evidence="api_check", tier=1,
                            data={"class": "email", "value": author_email},
                            emit_lead={"kind": "email", "value": author_email},
                        ))

                    if author_name and author_name.lower() != handle.lower():
                        findings.append(Finding(
                            kind="identity", source="npm_deep",
                            title="NPM author name: " + author_name,
                            url="https://www.npmjs.com/~" + handle,
                            snippet="NPM: package=" + pkg_name + " author.name=" + author_name,
                            evidence="api_check", tier=1,
                            data={"class": "name", "value": author_name},
                        ))
    except Exception:
        pass

    # 2. PyPI user search (profile page)
    try:
        pypi_resp = await client.get(
            "https://pypi.org/user/" + handle + "/",
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if pypi_resp.status_code == 200:
            html = pypi_resp.text
            og_title_m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]{5,80})"', html)
            if og_title_m:
                pypi_name = og_title_m.group(1).strip()
                # Format: "PyPI user: John Doe" or just the name
                pypi_name = re.sub(r'PyPI', '', pypi_name, flags=re.I).strip("- ").strip()
                findings.append(Finding(
                    kind="account", source="npm_deep",
                    title="PyPI user: " + (pypi_name or handle),
                    url="https://pypi.org/user/" + handle + "/",
                    snippet="PyPI: user=" + handle + " name=" + pypi_name,
                    evidence="profile_page", tier=1,
                    data={"class": "account", "platform": "pypi"},
                ))
    except Exception:
        pass

    # 3. RubyGems user profile
    try:
        rg_resp = await client.get_json(
            "https://rubygems.org/api/v1/owners/" + handle + "/gems.json",
        )
        if isinstance(rg_resp, list) and rg_resp:
            gem_names = [g.get("name") for g in rg_resp[:3] if g.get("name")]
            if gem_names:
                findings.append(Finding(
                    kind="signal", source="npm_deep",
                    title="RubyGems: @" + handle + " owns " + ", ".join(gem_names[:3]),
                    url="https://rubygems.org/profiles/" + handle,
                    snippet="RubyGems: gems=" + ", ".join(gem_names[:3]),
                    evidence="api_check", tier=1,
                    data={"class": "account", "platform": "rubygems"},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="npm_deep: no package registry data for: @" + handle)
    return ModuleResult(findings=findings)
