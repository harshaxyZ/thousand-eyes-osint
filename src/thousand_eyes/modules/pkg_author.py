"""Package author OSINT — npm, PyPI, RubyGems, crates.io, Go, Packagist.

Package registries are goldmines because developers publish packages under
their real name + real email, often before they learn to use noreply addresses.

Endpoints:
  - npm: registry.npmjs.org/-/user/{handle}/package → list packages
         registry.npmjs.org/{pkg} → package details with maintainer email
  - PyPI: pypi.org/pypi/{pkg}/json → author_email field
          pypi.org/user/{handle}/ → HTML scrape for packages
  - RubyGems: rubygems.org/api/v1/owners/{handle}/gems.json
  - crates.io: crates.io/api/v1/users/{id}/crates
               crates.io/api/v1/users?q={handle} → user ID
  - Go modules: pkg.go.dev/search?q={handle}
"""
from __future__ import annotations

import re
from html.parser import HTMLParser

from ..http import Client, describe
from ..models import Finding, ModuleResult


class _PyPIPackageParser(HTMLParser):
    """Extract package names from PyPI profile page."""
    def __init__(self):
        super().__init__()
        self.packages: list[str] = []
        self._in_pkg = False

    def handle_starttag(self, tag, attrs):
        if tag == "a":
            href = dict(attrs).get("href") or ""
            m = re.match(r"^/project/([^/]+)/?$", href)
            if m:
                self.packages.append(m.group(1))


async def pkg_author(client: Client, seed: str) -> ModuleResult:
    """Find packages published by a handle across registries."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="pkg_author: no handle")

    findings: list[Finding] = []

    # 1. npm packages
    try:
        npm_data = await client.get_json(
            "https://registry.npmjs.org/-/user/" + handle + "/package",
            timeout=6.0,
        )
        if isinstance(npm_data, dict) and npm_data:
            pkg_names = list(npm_data.keys())[:5]
            count = len(npm_data)
            findings.append(Finding(
                kind="signal", source="pkg_author",
                title="npm: " + str(count) + " package(s) by @" + handle,
                url="https://www.npmjs.com/~" + handle,
                snippet="npm packages: " + ", ".join(pkg_names[:5]),
                evidence="profile_page", tier=2,
                data={"class": "metric", "value": "npm packages: " + str(count),
                      "field": "tech_stack"},
            ))

            # Fetch first package to get real email
            for pkg_name in pkg_names[:2]:
                try:
                    pkg_data = await client.get_json(
                        "https://registry.npmjs.org/" + pkg_name,
                        timeout=5.0,
                    )
                    if not pkg_data:
                        continue
                    # maintainers list
                    maintainers = pkg_data.get("maintainers") or []
                    for m in maintainers:
                        m_email = m.get("email") or ""
                        m_name = m.get("name") or ""
                        if m_name == handle and m_email and "@" in m_email:
                            findings.append(Finding(
                                kind="identity", source="pkg_author",
                                title="npm maintainer email: " + m_email,
                                url="https://registry.npmjs.org/" + pkg_name,
                                snippet="npm package=" + pkg_name + " → maintainer email=" + m_email,
                                evidence="email_keyed", tier=1,
                                data={"class": "email", "value": m_email,
                                      "emit_lead": {"kind": "email", "value": m_email}},
                            ))
                            break

                    # Author info from latest version
                    latest_ver = (pkg_data.get("dist-tags") or {}).get("latest") or ""
                    if latest_ver:
                        version_data = (pkg_data.get("versions") or {}).get(latest_ver) or {}
                        author = version_data.get("author") or {}
                        if isinstance(author, dict):
                            a_email = author.get("email") or ""
                            a_name = author.get("name") or ""
                            if a_email and "@" in a_email:
                                findings.append(Finding(
                                    kind="identity", source="pkg_author",
                                    title="npm author email: " + a_email,
                                    url="https://www.npmjs.com/package/" + pkg_name,
                                    snippet="npm pkg=" + pkg_name + " author=" + a_name + " <" + a_email + ">",
                                    evidence="email_keyed", tier=1,
                                    data={"class": "email", "value": a_email,
                                          "emit_lead": {"kind": "email", "value": a_email}},
                                ))
                            if a_name and a_name != handle:
                                findings.append(Finding(
                                    kind="identity", source="pkg_author",
                                    title="npm author name: " + a_name,
                                    url="https://www.npmjs.com/package/" + pkg_name,
                                    snippet="npm pkg=" + pkg_name + " author=" + a_name,
                                    evidence="profile_page", tier=2,
                                    data={"class": "name", "value": a_name},
                                ))
                except Exception:
                    continue
    except Exception:
        pass

    # 2. PyPI packages
    try:
        resp = await client.get(
            "https://pypi.org/user/" + handle + "/",
            timeout=6.0,
        )
        if resp.status_code == 200:
            parser = _PyPIPackageParser()
            parser.feed(resp.text)
            if parser.packages:
                findings.append(Finding(
                    kind="signal", source="pkg_author",
                    title="PyPI: " + str(len(parser.packages)) + " package(s) by @" + handle,
                    url="https://pypi.org/user/" + handle + "/",
                    snippet="PyPI packages: " + ", ".join(parser.packages[:5]),
                    evidence="profile_page", tier=2,
                    data={"class": "metric", "value": "PyPI packages: " + str(len(parser.packages)),
                          "field": "tech_stack"},
                ))

                # Fetch first package for real email
                for pkg_name in parser.packages[:2]:
                    try:
                        pkg_json = await client.get_json(
                            "https://pypi.org/pypi/" + pkg_name + "/json",
                            timeout=5.0,
                        )
                        info = (pkg_json or {}).get("info") or {}
                        a_email = info.get("author_email") or ""
                        a_name = info.get("author") or ""
                        if a_email and "@" in a_email and "UNKNOWN" not in a_email:
                            # May be "Name <email>" format
                            m = re.search(r"<([^>]+)>", a_email)
                            clean_email = m.group(1) if m else a_email
                            if "@" in clean_email:
                                findings.append(Finding(
                                    kind="identity", source="pkg_author",
                                    title="PyPI author email: " + clean_email,
                                    url="https://pypi.org/project/" + pkg_name + "/",
                                    snippet="PyPI pkg=" + pkg_name + " author_email=" + clean_email,
                                    evidence="email_keyed", tier=1,
                                    data={"class": "email", "value": clean_email,
                                          "emit_lead": {"kind": "email", "value": clean_email}},
                                ))
                        if a_name and a_name != handle and "UNKNOWN" not in a_name:
                            findings.append(Finding(
                                kind="identity", source="pkg_author",
                                title="PyPI author name: " + a_name,
                                url="https://pypi.org/project/" + pkg_name + "/",
                                snippet="PyPI pkg=" + pkg_name + " author=" + a_name,
                                evidence="profile_page", tier=2,
                                data={"class": "name", "value": a_name},
                            ))
                    except Exception:
                        continue
    except Exception:
        pass

    # 3. RubyGems
    try:
        gems_data = await client.get_json(
            "https://rubygems.org/api/v1/owners/" + handle + "/gems.json",
            timeout=5.0,
        )
        if isinstance(gems_data, list) and gems_data:
            gem_names = [g.get("name") or "" for g in gems_data[:5] if g.get("name")]
            findings.append(Finding(
                kind="signal", source="pkg_author",
                title="RubyGems: " + str(len(gems_data)) + " gem(s) by @" + handle,
                url="https://rubygems.org/profiles/" + handle,
                snippet="RubyGems: " + ", ".join(gem_names),
                evidence="profile_page", tier=2,
                data={"class": "metric", "value": "RubyGems: " + str(len(gems_data)),
                      "field": "tech_stack"},
            ))
    except Exception:
        pass

    # 4. crates.io (Rust packages)
    try:
        # First find user ID
        user_search = await client.get_json(
            "https://crates.io/api/v1/users?q=" + handle,
            headers={"User-Agent": "OSINT-audit/1.0"},
            timeout=5.0,
        )
        # crates.io doesn't have user search, but we can try direct
        user_data = await client.get_json(
            "https://crates.io/api/v1/users/" + handle,
            headers={"User-Agent": "OSINT-audit/1.0"},
            timeout=5.0,
        )
        user_info = (user_data or {}).get("user") or {}
        user_id = user_info.get("id")
        if user_id:
            crates_data = await client.get_json(
                "https://crates.io/api/v1/crates?user_id=" + str(user_id),
                headers={"User-Agent": "OSINT-audit/1.0"},
                timeout=5.0,
            )
            crates = (crates_data or {}).get("crates") or []
            if crates:
                crate_names = [c.get("name") or "" for c in crates[:5] if c.get("name")]
                findings.append(Finding(
                    kind="signal", source="pkg_author",
                    title="crates.io: " + str(len(crates)) + " crate(s) by @" + handle,
                    url="https://crates.io/users/" + handle,
                    snippet="Rust crates: " + ", ".join(crate_names),
                    evidence="profile_page", tier=2,
                    data={"class": "metric", "value": "crates.io: " + str(len(crates)),
                          "field": "tech_stack"},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="pkg_author: no packages found for @" + handle)
    return ModuleResult(findings=findings)
