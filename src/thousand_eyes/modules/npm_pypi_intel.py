"""Package registry intelligence — npm, PyPI, RubyGems, crates.io, Go modules.

Package registries are GOLD for developer identity — they require REAL contact info:
  1. npm (Node Package Manager) — most popular:
     GET https://registry.npmjs.org/{package-name}
     Returns: {package metadata including "author", "maintainers", "homepage", "repository"}
     Author email is real (npm requires real email!)
     GET https://registry.npmjs.org/-/user/org.couchdb.user:{handle}
     GET https://www.npmjs.com/~{handle} → lists all published packages

  2. PyPI (Python Package Index):
     GET https://pypi.org/pypi/{package}/json
     Returns: author, author_email, home_page, project_urls, keywords
     GET https://pypi.org/user/{handle}/ → scrape for packages
     GET https://pypi.org/search/?q={email}&o= → search by email

  3. crates.io (Rust ecosystem):
     GET https://crates.io/api/v1/crates/{crate-name}
     GET https://crates.io/api/v1/users/{user-id}/crates
     Keyless JSON API!

  4. RubyGems.org:
     GET https://rubygems.org/api/v1/owners/{handle}/gems.json
     Returns all gems by owner: name, downloads, description

  5. pub.dev (Dart/Flutter):
     GET https://pub.dev/api/packages/{package}
     Returns: uploader email (required by pub.dev!)
     GET https://pub.dev/packages?q={handle}

  6. Go modules proxy:
     GET https://sum.golang.org/lookup/{module}@{version}
     Go modules are version-stamped git repos — email from git config

  7. Maven Central (Java/JVM):
     GET https://search.maven.org/solrsearch/select?q=g:{groupId}&rows=5&wt=json

  8. NuGet (.NET):
     GET https://www.nuget.org/profiles/{handle}
     GET https://api.nuget.org/v3/registration5-gz-semver2/{package}/index.json

The seed for this arm: handle (search all registries for packages by that handle)
or email (search by email directly where possible)
"""
from __future__ import annotations

import re

from ..http import Client, describe
from ..models import Finding, ModuleResult


async def npm_pypi_intel(client: Client, seed: str) -> ModuleResult:
    """Package registry OSINT: npm, PyPI, crates.io, RubyGems."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="npm_pypi_intel: no handle")

    findings: list[Finding] = []
    is_email = "@" in handle
    email = handle if is_email else ""
    username = handle if not is_email else handle.split("@")[0]

    # 1. npm packages by author handle
    try:
        npm_resp = await client.get_json(
            "https://registry.npmjs.org/-/v1/search",
            params={"text": "maintainer:" + username, "size": "5"},
            timeout=4.0,
        )
        if isinstance(npm_resp, dict) and npm_resp.get("total") and npm_resp["total"] > 0:
            total = npm_resp["total"]
            pkgs = npm_resp.get("objects") or []
            pkg_names = [p.get("package", {}).get("name", "") for p in pkgs[:5]]

            # Get email from first package
            npm_email = ""
            for pkg in pkgs[:2]:
                pkg_name = pkg.get("package", {}).get("name", "")
                if pkg_name:
                    try:
                        pkg_data = await client.get_json(
                            "https://registry.npmjs.org/" + pkg_name,
                            timeout=3.0,
                        )
                        if isinstance(pkg_data, dict):
                            author = pkg_data.get("author") or {}
                            if isinstance(author, dict):
                                npm_email = author.get("email") or ""
                                npm_name = author.get("name") or ""
                                if npm_email:
                                    break
                    except Exception:
                        continue

            findings.append(Finding(
                kind="signal", source="npm_pypi_intel",
                title="npm: " + str(total) + " packages by " + username,
                url="https://www.npmjs.com/~" + username,
                snippet="npm packages=" + str(total) + " names=" + str(pkg_names[:3]),
                evidence="profile_page", tier=1,
                data={"class": "account", "platform": "npm"},
            ))
            if npm_email:
                findings.append(Finding(
                    kind="identity", source="npm_pypi_intel",
                    title="npm author email: " + npm_email,
                    url="https://www.npmjs.com/~" + username,
                    snippet="Email from npm package metadata: " + npm_email,
                    evidence="profile_page", tier=1,
                    data={"class": "email", "value": npm_email},
                    emit_lead={"kind": "email", "value": npm_email},
                ))
    except Exception:
        pass

    # 2. PyPI packages by author
    try:
        pypi_search = await client.get(
            "https://pypi.org/search/",
            params={"q": username, "o": "-created"},
            headers={"User-Agent": "Mozilla/5.0"},
            timeout=5.0,
            follow_redirects=True,
        )
        if pypi_search.status_code == 200:
            html = pypi_search.text
            # Extract package names from search results
            pkg_links = re.findall(
                r'href="/project/([a-zA-Z0-9_.-]{2,50})/"', html)
            if pkg_links:
                # Try first package for author email
                try:
                    pypi_data = await client.get_json(
                        "https://pypi.org/pypi/" + pkg_links[0] + "/json",
                        timeout=3.0,
                    )
                    if isinstance(pypi_data, dict):
                        info = pypi_data.get("info") or {}
                        py_author = info.get("author") or ""
                        py_email = info.get("author_email") or ""
                        py_home = info.get("home_page") or ""
                        # Check if this package is actually by our target
                        author_match = (
                            username.lower() in (py_author or "").lower() or
                            (email and email.lower() == (py_email or "").lower())
                        )
                        if author_match:
                            findings.append(Finding(
                                kind="signal", source="npm_pypi_intel",
                                title="PyPI: " + str(len(pkg_links)) + " packages match " + username,
                                url="https://pypi.org/user/" + username + "/",
                                snippet="PyPI packages=" + str(pkg_links[:3]),
                                evidence="profile_page", tier=1,
                                data={"class": "account", "platform": "pypi"},
                            ))
                            if py_email and not is_email:
                                findings.append(Finding(
                                    kind="identity", source="npm_pypi_intel",
                                    title="PyPI author email: " + py_email,
                                    url="https://pypi.org/project/" + pkg_links[0] + "/",
                                    snippet="Email from PyPI package author_email: " + py_email,
                                    evidence="profile_page", tier=1,
                                    data={"class": "email", "value": py_email},
                                    emit_lead={"kind": "email", "value": py_email},
                                ))
                except Exception:
                    pass
    except Exception:
        pass

    # 3. RubyGems.org (keyless JSON API)
    try:
        gems_data = await client.get_json(
            "https://rubygems.org/api/v1/owners/" + username + "/gems.json",
            timeout=4.0,
        )
        if isinstance(gems_data, list) and gems_data:
            gem_names = [g.get("name", "") for g in gems_data[:5]]
            total_downloads = sum(g.get("downloads") or 0 for g in gems_data)
            findings.append(Finding(
                kind="signal", source="npm_pypi_intel",
                title="RubyGems: " + str(len(gems_data)) + " gems by " + username,
                url="https://rubygems.org/profiles/" + username,
                snippet="RubyGems: gems=" + str(len(gems_data)) + " downloads=" + str(total_downloads)
                        + " names=" + str(gem_names),
                evidence="profile_page", tier=1,
                data={"class": "account", "platform": "rubygems"},
            ))
    except Exception:
        pass

    # 4. crates.io (Rust)
    try:
        crates_data = await client.get_json(
            "https://crates.io/api/v1/crates",
            params={"q": username, "user_id": username},
            headers={"User-Agent": "thousand-eyes-osint/1.0"},
            timeout=4.0,
        )
        if isinstance(crates_data, dict) and crates_data.get("crates"):
            crates = crates_data["crates"]
            if crates:
                crate_names = [c.get("name", "") for c in crates[:5]]
                findings.append(Finding(
                    kind="signal", source="npm_pypi_intel",
                    title="crates.io: Rust crates by " + username,
                    url="https://crates.io/users/" + username,
                    snippet="crates.io: crates=" + str(crate_names[:3]),
                    evidence="profile_page", tier=1,
                    data={"class": "account", "platform": "crates.io"},
                ))
    except Exception:
        pass

    # 5. NuGet.org (.NET)
    try:
        nuget_resp = await client.get(
            "https://www.nuget.org/profiles/" + username,
            headers={"User-Agent": "Mozilla/5.0"},
            timeout=4.0,
            follow_redirects=True,
        )
        if nuget_resp.status_code == 200:
            html = nuget_resp.text
            pkg_links = re.findall(r'href="/packages/([^/"]{2,80})"', html)
            if pkg_links:
                findings.append(Finding(
                    kind="signal", source="npm_pypi_intel",
                    title="NuGet: " + str(len(pkg_links)) + " .NET packages by " + username,
                    url="https://www.nuget.org/profiles/" + username,
                    snippet="NuGet packages=" + str(pkg_links[:3]),
                    evidence="profile_page", tier=1,
                    data={"class": "account", "platform": "nuget"},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="npm_pypi_intel: no package data for: " + handle)
    return ModuleResult(findings=findings)
