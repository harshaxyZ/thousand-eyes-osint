"""Open source contribution intelligence — package ecosystems and contribution graphs.

Open source contributions are publicly indexed. A developer's packages reveal:
- Real name from package metadata
- Email from git commits in packages
- Affiliated organization
- Other projects they contribute to

Sources:
  1. PyPI (Python packages — keyless!):
     GET https://pypi.org/pypi/{handle}/json
     Returns: author, author_email!, home_page, license, requires_python

     Search by author:
     GET https://pypi.org/search/?q=&o=&c=author%3A{name}
     Returns: list of packages by that author

  2. npm (Node packages — keyless!):
     Already in npm_user.py but this goes deeper
     GET https://registry.npmjs.org/-/v1/search?text=author:{handle}&size=5
     Returns: packages authored by {handle}

  3. RubyGems (keyless!):
     GET https://rubygems.org/profiles/{handle}.json
     Returns: id, handle (login), email (!), name (full name!), avatar
     Also:
     GET https://rubygems.org/api/v1/owners/{handle}/gems.json
     Returns: list of gems with downloads, version, etc.

  4. Maven Central (Java):
     GET https://search.maven.org/solrsearch/select?q=g:{group_id}&rows=5&wt=json
     Hard without knowing group ID

  5. Packagist (PHP — keyless!):
     GET https://packagist.org/users/{handle}/packages.json
     Returns: packages array

  6. Pub.dev (Dart/Flutter — keyless!):
     GET https://pub.dev/api/account/options
     GET https://pub.dev/packages?q=publisher:{handle}
     Publisher profile:
     GET https://pub.dev/publishers/{handle}/packages
     og: tags

  7. CPAN (Perl — keyless!):
     GET https://metacpan.org/author/{handle}
     Returns: og:title: "{Full Name} - CPAN Author"
     og:description: "{packages list}"

  8. Cargo (Rust — already in devops_intel.py via crates.io)

  9. Hex.pm (Elixir — already in devops_intel.py)

  10. OpenCollective (open source funding — already in volunteer_intel.py)

  11. Conan (C++ packages):
       GET https://conan.io/center/{handle}
       Hard to pivot

  12. Conda-forge:
       GET https://github.com/conda-forge/{handle}-feedstock
       Hard to pivot

STRATEGY: RubyGems profile (email + name!), Packagist packages (PHP developer!), CPAN (Perl author name!), npm author search
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


async def opensource_intel(client: Client, seed: str) -> ModuleResult:
    """Open source intel: RubyGems (email + name!), Packagist, CPAN (author name!), npm author search."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="opensource_intel: no handle")

    findings: list[Finding] = []

    # 1. RubyGems profile (keyless! — email + full name!)
    try:
        rg_data = await client.get_json(
            "https://rubygems.org/profiles/" + handle + ".json",
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if isinstance(rg_data, dict) and rg_data.get("handle"):
            rg_name = rg_data.get("full_name") or rg_data.get("handle") or handle
            rg_email = rg_data.get("email") or ""
            rg_handle = rg_data.get("handle") or handle

            if rg_name or rg_email:
                findings.append(Finding(
                    kind="identity" if rg_name != handle else "account",
                    source="opensource_intel",
                    title="RubyGems: " + rg_name + " (@" + rg_handle + ")",
                    url="https://rubygems.org/profiles/" + rg_handle,
                    snippet="RubyGems: handle=" + rg_handle
                            + (" name=" + rg_name if rg_name != handle else "")
                            + (" email=" + rg_email if rg_email else ""),
                    evidence="api_check", tier=1,
                    data={"class": "identity" if rg_email else "account",
                          "platform": "rubygems",
                          "value": rg_handle,
                          "real_name": rg_name,
                          "email": rg_email},
                    emit_lead={"kind": "email", "value": rg_email} if rg_email else None,
                ))
    except Exception:
        pass

    # 2. CPAN (Perl) MetaCPAN author (og: has real name!)
    try:
        cpan_resp = await client.get(
            "https://metacpan.org/author/" + handle.upper(),
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if cpan_resp.status_code == 200:
            html = cpan_resp.text
            title_m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html, re.IGNORECASE)
            og_title = title_m.group(1).strip() if title_m else ""

            if og_title and "CPAN" in og_title:
                # Format: "{Full Name} - CPAN Author"
                cpan_name = og_title.replace("- CPAN Author", "").replace("- MetaCPAN", "").strip()
                if cpan_name and cpan_name.upper() != handle.upper():
                    findings.append(Finding(
                        kind="identity", source="opensource_intel",
                        title="CPAN/MetaCPAN: " + cpan_name + " (@" + handle.upper() + ")",
                        url="https://metacpan.org/author/" + handle.upper(),
                        snippet="CPAN: author=" + cpan_name + " handle=" + handle.upper(),
                        evidence="page_check", tier=1,
                        data={"class": "identity", "platform": "cpan",
                              "value": handle.upper(),
                              "real_name": cpan_name},
                    ))
    except Exception:
        pass

    # 3. Packagist (PHP) packages by username
    try:
        packagist_data = await client.get_json(
            "https://packagist.org/users/" + handle + "/packages.json",
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if isinstance(packagist_data, dict) and packagist_data.get("packages"):
            packages = packagist_data.get("packages") or []
            if isinstance(packages, list) and packages:
                pkg_count = len(packages)
                # Get first package name as sample
                first_pkg = packages[0] if packages else ""
                if isinstance(first_pkg, dict):
                    first_pkg = first_pkg.get("name", "")

                findings.append(Finding(
                    kind="signal", source="opensource_intel",
                    title="Packagist (PHP): @" + handle + " — " + str(pkg_count) + " packages",
                    url="https://packagist.org/users/" + handle + "/",
                    snippet="Packagist: handle=" + handle + " packages=" + str(pkg_count)
                            + (" sample=" + str(first_pkg)[:30] if first_pkg else ""),
                    evidence="api_check", tier=2,
                    data={"class": "account", "platform": "packagist",
                          "value": handle,
                          "package_count": pkg_count},
                ))
    except Exception:
        pass

    # 4. npm author search (packages by author)
    try:
        npm_data = await client.get_json(
            "https://registry.npmjs.org/-/v1/search?text=author:" + handle + "&size=3",
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if isinstance(npm_data, dict) and npm_data.get("objects"):
            pkgs = npm_data.get("objects") or []
            npm_total = npm_data.get("total") or 0
            # Collect package names
            pkg_names = []
            for obj in pkgs[:3]:
                if isinstance(obj, dict):
                    pkg = obj.get("package") or {}
                    if isinstance(pkg, dict):
                        pkg_names.append(pkg.get("name") or "")

            if npm_total > 0:
                findings.append(Finding(
                    kind="signal", source="opensource_intel",
                    title="npm author: @" + handle + " — " + str(npm_total) + " packages",
                    url="https://www.npmjs.com/~" + handle,
                    snippet="npm: author=" + handle + " total_packages=" + str(npm_total)
                            + (" packages=" + ",".join([p for p in pkg_names if p])[:50] if pkg_names else ""),
                    evidence="api_check", tier=2,
                    data={"class": "account", "platform": "npm",
                          "value": handle,
                          "package_count": npm_total},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="opensource_intel: no open source data for @" + handle)
    return ModuleResult(findings=findings)
