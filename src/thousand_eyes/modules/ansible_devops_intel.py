"""DevOps / infrastructure platform intelligence — 15 arms.

Package registries and DevOps tooling platforms:
  Ansible Galaxy, Terraform Registry, Docker Hub, PyPI, RubyGems,
  NuGet, crates.io (Rust), pub.dev (Dart), Maven Central, Gradle plugins,
  Hackage (Haskell), CRAN (R), Conda-forge, Homebrew, OpenWrt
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


# ---------------------------------------------------------------------------
# 1. Ansible Galaxy
# ---------------------------------------------------------------------------
async def ansible_galaxy_intel(client: Client, seed: str) -> ModuleResult:
    """Ansible Galaxy author — JSON: download_count + content_count."""
    h = _h(seed)
    try:
        r = await client.get(
            f"https://galaxy.ansible.com/api/v3/namespaces/{h}/",
            headers={**_UA, "Accept": "application/json"},
        )
        if r.status_code != 200:
            return ModuleResult()
        d = r.json() or {}
        name = d.get("name") or h
        summary = d.get("summary_fields") or {}
        content_count = d.get("content_count") or 0
        download_count = d.get("download_count") or 0
        url = f"https://galaxy.ansible.com/{h}/"
        snippet = f"Ansible Galaxy: {name}"
        if download_count:
            snippet += f" — {download_count:,} downloads"
        if content_count:
            snippet += f", {content_count} roles"
        return ModuleResult(findings=[Finding(
            kind="account", source="ansible_galaxy_intel",
            title=f"Ansible Galaxy: {name}",
            url=url, snippet=snippet,
            evidence="api_response", tier=2,
            data={"class": "account", "platform": "ansible_galaxy", "value": h,
                  "url": url, "display_name": name,
                  "downloads": download_count, "content_count": content_count},
        )])
    except Exception:
        return ModuleResult()


# ---------------------------------------------------------------------------
# 2. Terraform Registry
# ---------------------------------------------------------------------------
async def terraform_registry_intel(client: Client, seed: str) -> ModuleResult:
    """Terraform Registry — JSON: providers by namespace."""
    h = _h(seed)
    try:
        r = await client.get(
            f"https://registry.terraform.io/api/v1/providers",
            params={"namespace": h, "page[size]": "5"},
            headers={**_UA, "Accept": "application/json"},
        )
        if r.status_code != 200:
            return ModuleResult()
        d = r.json() or {}
        providers = d.get("data") or []
        if not providers:
            return ModuleResult()
        names = [p.get("attributes", {}).get("full-name", "") or p.get("id", "") for p in providers[:5]]
        url = f"https://registry.terraform.io/namespaces/{h}"
        snippet = f"Terraform Registry: {h} has {len(providers)} providers: " + ", ".join(n for n in names if n)[:120]
        return ModuleResult(findings=[Finding(
            kind="account", source="terraform_registry_intel",
            title=f"Terraform Registry: {h}",
            url=url, snippet=snippet,
            evidence="api_response", tier=2,
            data={"class": "account", "platform": "terraform_registry", "value": h,
                  "url": url, "provider_count": len(providers), "providers": names},
        )])
    except Exception:
        return ModuleResult()


# ---------------------------------------------------------------------------
# 3. Docker Hub (deep)
# ---------------------------------------------------------------------------
async def docker_hub_deep_intel(client: Client, seed: str) -> ModuleResult:
    """Docker Hub — JSON API: total_count of repositories."""
    h = _h(seed)
    try:
        r = await client.get(
            f"https://hub.docker.com/v2/repositories/{h}/",
            params={"page_size": "5"},
            headers={**_UA, "Accept": "application/json"},
        )
        if r.status_code != 200:
            return ModuleResult()
        d = r.json() or {}
        total = d.get("count") or 0
        repos = d.get("results") or []
        names = [rp.get("name", "") for rp in repos[:5] if rp.get("name")]
        url = f"https://hub.docker.com/u/{h}/"
        snippet = f"Docker Hub: {h} has {total} images"
        if names:
            snippet += ": " + ", ".join(names[:5])
        return ModuleResult(findings=[Finding(
            kind="account", source="docker_hub_deep_intel",
            title=f"Docker Hub: {h} ({total} repos)",
            url=url, snippet=snippet,
            evidence="api_response", tier=1,
            data={"class": "account", "platform": "docker_hub", "value": h,
                  "url": url, "repo_count": total, "repos": names},
        )])
    except Exception:
        return ModuleResult()


# ---------------------------------------------------------------------------
# 4. PyPI (deep)
# ---------------------------------------------------------------------------
async def pypi_deep_intel(client: Client, seed: str) -> ModuleResult:
    """PyPI user profile — og:title + package count."""
    h = _h(seed)
    try:
        r = await client.get(
            f"https://pypi.org/user/{h}/",
            headers={**_UA, "Accept": "text/html"},
        )
        if r.status_code != 200:
            return ModuleResult()
        og = _og(r.text)
        name = _strip(og, "· PyPI", "- PyPI", "PyPI").strip()
        if not name:
            name = h
        m = re.search(r"(\d+)\s+project", r.text, re.I)
        count = int(m.group(1)) if m else 0
        url = f"https://pypi.org/user/{h}/"
        snippet = f"PyPI: {name}"
        if count:
            snippet += f" — {count} packages"
        return ModuleResult(findings=[Finding(
            kind="account", source="pypi_deep_intel",
            title=f"PyPI: {name}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "pypi", "value": h,
                  "url": url, "display_name": name, "package_count": count},
        )])
    except Exception:
        return ModuleResult()


# ---------------------------------------------------------------------------
# 5. RubyGems
# ---------------------------------------------------------------------------
async def rubygems_deep_intel(client: Client, seed: str) -> ModuleResult:
    """RubyGems profile — og:title + gem count."""
    h = _h(seed)
    try:
        r = await client.get(
            f"https://rubygems.org/profiles/{h}",
            headers={**_UA, "Accept": "text/html"},
        )
        if r.status_code != 200:
            return ModuleResult()
        og = _og(r.text)
        name = _strip(og, "| RubyGems.org", "RubyGems.org").strip()
        if not name:
            name = h
        m = re.search(r"(\d+)\s+gem", r.text, re.I)
        count = int(m.group(1)) if m else 0
        url = f"https://rubygems.org/profiles/{h}"
        snippet = f"RubyGems: {name}"
        if count:
            snippet += f" — {count} gems"
        return ModuleResult(findings=[Finding(
            kind="account", source="rubygems_deep_intel",
            title=f"RubyGems: {name}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "rubygems", "value": h,
                  "url": url, "display_name": name, "gem_count": count},
        )])
    except Exception:
        return ModuleResult()


# ---------------------------------------------------------------------------
# 6. NuGet
# ---------------------------------------------------------------------------
async def nuget_deep_intel(client: Client, seed: str) -> ModuleResult:
    """NuGet profile — og:title + package count."""
    h = _h(seed)
    try:
        r = await client.get(
            f"https://www.nuget.org/profiles/{h}",
            headers={**_UA, "Accept": "text/html"},
        )
        if r.status_code != 200:
            return ModuleResult()
        og = _og(r.text)
        name = _strip(og, "| NuGet Gallery", "NuGet Gallery").strip()
        if not name:
            name = h
        m = re.search(r"(\d+)\s+package", r.text, re.I)
        count = int(m.group(1)) if m else 0
        url = f"https://www.nuget.org/profiles/{h}"
        snippet = f"NuGet: {name}"
        if count:
            snippet += f" — {count} packages"
        return ModuleResult(findings=[Finding(
            kind="account", source="nuget_deep_intel",
            title=f"NuGet: {name}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "nuget", "value": h,
                  "url": url, "display_name": name, "package_count": count},
        )])
    except Exception:
        return ModuleResult()


# ---------------------------------------------------------------------------
# 7. crates.io (Rust)
# ---------------------------------------------------------------------------
async def cargo_deep_intel(client: Client, seed: str) -> ModuleResult:
    """crates.io — JSON API: user stats."""
    h = _h(seed)
    try:
        r = await client.get(
            f"https://crates.io/api/v1/users/{h}/stats",
            headers={**_UA, "Accept": "application/json"},
        )
        if r.status_code != 200:
            return ModuleResult()
        d = r.json() or {}
        total_downloads = d.get("total_downloads") or 0
        url = f"https://crates.io/users/{h}"
        snippet = f"crates.io: {h}"
        if total_downloads:
            snippet += f" — {total_downloads:,} total downloads"
        return ModuleResult(findings=[Finding(
            kind="account", source="cargo_deep_intel",
            title=f"crates.io: {h}",
            url=url, snippet=snippet,
            evidence="api_response", tier=2,
            data={"class": "account", "platform": "crates_io", "value": h,
                  "url": url, "total_downloads": total_downloads},
        )])
    except Exception:
        return ModuleResult()


# ---------------------------------------------------------------------------
# 8. pub.dev (Dart)
# ---------------------------------------------------------------------------
async def pub_dev_intel(client: Client, seed: str) -> ModuleResult:
    """Dart pub.dev publisher — package count from page."""
    h = _h(seed)
    try:
        r = await client.get(
            f"https://pub.dev/publishers/{h}/packages",
            headers={**_UA, "Accept": "text/html"},
        )
        if r.status_code != 200:
            return ModuleResult()
        og = _og(r.text)
        name = _strip(og, "| Dart packages", "pub.dev").strip()
        m = re.search(r"(\d+)\s+package", r.text, re.I)
        count = int(m.group(1)) if m else 0
        url = f"https://pub.dev/publishers/{h}/packages"
        snippet = f"pub.dev: {name or h}"
        if count:
            snippet += f" — {count} packages"
        return ModuleResult(findings=[Finding(
            kind="account", source="pub_dev_intel",
            title=f"pub.dev: {name or h}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "pub_dev", "value": h,
                  "url": url, "package_count": count},
        )])
    except Exception:
        return ModuleResult()


# ---------------------------------------------------------------------------
# 9. Maven Central
# ---------------------------------------------------------------------------
async def maven_deep_intel(client: Client, seed: str) -> ModuleResult:
    """Maven Central — JSON search by groupId."""
    h = _h(seed)
    try:
        r = await client.get(
            "https://search.maven.org/solrsearch/select",
            params={"q": f"g:{h}", "rows": "5", "wt": "json"},
            headers={**_UA, "Accept": "application/json"},
        )
        if r.status_code != 200:
            return ModuleResult()
        d = r.json() or {}
        resp = d.get("response") or {}
        num_found = resp.get("numFound") or 0
        docs = resp.get("docs") or []
        if not num_found:
            return ModuleResult()
        artifacts = [f"{doc.get('g', '')}:{doc.get('a', '')}" for doc in docs[:5] if doc.get("a")]
        url = f"https://search.maven.org/search?q=g:{h}"
        snippet = f"Maven Central: {h} — {num_found} artifacts: " + ", ".join(artifacts[:5])
        return ModuleResult(findings=[Finding(
            kind="account", source="maven_deep_intel",
            title=f"Maven Central: {h} ({num_found} artifacts)",
            url=url, snippet=snippet,
            evidence="api_response", tier=2,
            data={"class": "account", "platform": "maven_central", "value": h,
                  "url": url, "artifact_count": num_found, "artifacts": artifacts},
        )])
    except Exception:
        return ModuleResult()


# ---------------------------------------------------------------------------
# 10. Gradle Plugins Portal
# ---------------------------------------------------------------------------
async def gradle_intel(client: Client, seed: str) -> ModuleResult:
    """Gradle plugins portal — search page og:title."""
    h = _h(seed)
    try:
        r = await client.get(
            f"https://plugins.gradle.org/search",
            params={"term": h},
            headers={**_UA, "Accept": "text/html"},
        )
        if r.status_code != 200:
            return ModuleResult()
        m = re.search(r"(\d+)\s+plugin", r.text, re.I)
        count = int(m.group(1)) if m else 0
        if not count:
            return ModuleResult()
        url = f"https://plugins.gradle.org/search?term={h}"
        snippet = f"Gradle Plugins Portal: {count} plugins matching '{h}'"
        return ModuleResult(findings=[Finding(
            kind="signal", source="gradle_intel",
            title=f"Gradle plugins: {h} ({count} matches)",
            url=url, snippet=snippet,
            evidence="profile_page", tier=3,
            data={"class": "content", "platform": "gradle", "value": h,
                  "url": url, "plugin_count": count},
        )])
    except Exception:
        return ModuleResult()


# ---------------------------------------------------------------------------
# 11. Hackage (Haskell)
# ---------------------------------------------------------------------------
async def hackage_intel(client: Client, seed: str) -> ModuleResult:
    """Hackage Haskell — user profile og:title + package count."""
    h = _h(seed)
    try:
        r = await client.get(
            f"https://hackage.haskell.org/user/{h}",
            headers={**_UA, "Accept": "text/html"},
        )
        if r.status_code != 200:
            return ModuleResult()
        og = _og(r.text)
        name = _strip(og, "| Hackage", "Hackage").strip()
        m = re.search(r"(\d+)\s+package", r.text, re.I)
        count = int(m.group(1)) if m else 0
        url = f"https://hackage.haskell.org/user/{h}"
        snippet = f"Hackage: {name or h}"
        if count:
            snippet += f" — {count} packages"
        return ModuleResult(findings=[Finding(
            kind="account", source="hackage_intel",
            title=f"Hackage: {name or h}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "hackage", "value": h,
                  "url": url, "display_name": name or h, "package_count": count},
        )])
    except Exception:
        return ModuleResult()


# ---------------------------------------------------------------------------
# 12. CRAN (R packages)
# ---------------------------------------------------------------------------
async def cran_intel(client: Client, seed: str) -> ModuleResult:
    """CRAN R package check results — maintainer check."""
    h = _h(seed)
    try:
        r = await client.get(
            f"https://cran.r-project.org/web/checks/check_results_{h}.html",
            headers={**_UA, "Accept": "text/html"},
        )
        if r.status_code != 200:
            return ModuleResult()
        m = re.search(r"<title>([^<]+)</title>", r.text, re.I)
        title = m.group(1).strip() if m else ""
        m2 = re.search(r"(\d+)\s+package", r.text, re.I)
        count = int(m2.group(1)) if m2 else 0
        if not title or "cran" not in title.lower():
            return ModuleResult()
        url = f"https://cran.r-project.org/web/checks/check_results_{h}.html"
        snippet = f"CRAN: {title}"
        if count:
            snippet += f" — {count} packages"
        return ModuleResult(findings=[Finding(
            kind="account", source="cran_intel",
            title=f"CRAN: {title}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "cran", "value": h,
                  "url": url, "package_count": count},
        )])
    except Exception:
        return ModuleResult()


# ---------------------------------------------------------------------------
# 13. Conda-forge
# ---------------------------------------------------------------------------
async def conda_forge_intel(client: Client, seed: str) -> ModuleResult:
    """Conda-forge feedstock outputs page."""
    h = _h(seed)
    try:
        r = await client.get(
            f"https://conda-forge.org/feedstock-outputs/",
            params={"q": h},
            headers={**_UA, "Accept": "text/html"},
        )
        if r.status_code != 200:
            return ModuleResult()
        m = re.search(rf"{re.escape(h)}[^<]*feedstock", r.text, re.I)
        if not m:
            return ModuleResult()
        url = f"https://conda-forge.org/feedstock-outputs/?q={h}"
        snippet = f"Conda-forge: feedstock found for {h}"
        return ModuleResult(findings=[Finding(
            kind="signal", source="conda_forge_intel",
            title=f"Conda-forge: {h}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=3,
            data={"class": "content", "platform": "conda_forge", "value": h,
                  "url": url},
        )])
    except Exception:
        return ModuleResult()


# ---------------------------------------------------------------------------
# 14. Homebrew formula
# ---------------------------------------------------------------------------
async def homebrew_intel(client: Client, seed: str) -> ModuleResult:
    """Homebrew formula JSON — description + latest version."""
    h = _h(seed)
    try:
        r = await client.get(
            f"https://formulae.brew.sh/api/formula/{h}.json",
            headers={**_UA, "Accept": "application/json"},
        )
        if r.status_code != 200:
            return ModuleResult()
        d = r.json() or {}
        name = d.get("name") or h
        desc = d.get("desc") or ""
        versions = d.get("versions") or {}
        latest = versions.get("stable") or ""
        homepage = d.get("homepage") or ""
        url = f"https://formulae.brew.sh/formula/{h}"
        snippet = f"Homebrew formula: {name}"
        if latest:
            snippet += f" v{latest}"
        if desc:
            snippet += f" — {desc[:80]}"
        return ModuleResult(findings=[Finding(
            kind="signal", source="homebrew_intel",
            title=f"Homebrew: {name}",
            url=url, snippet=snippet,
            evidence="api_response", tier=2,
            data={"class": "content", "platform": "homebrew", "value": h,
                  "url": url, "description": desc, "version": latest,
                  "homepage": homepage},
        )])
    except Exception:
        return ModuleResult()


# ---------------------------------------------------------------------------
# 15. OpenWrt package maintainer
# ---------------------------------------------------------------------------
async def openwrt_intel(client: Client, seed: str) -> ModuleResult:
    """OpenWrt package maintainer search."""
    h = _h(seed)
    try:
        r = await client.get(
            "https://openwrt.org/packages/pkgdata",
            params={"query": h},
            headers={**_UA, "Accept": "text/html"},
        )
        if r.status_code != 200:
            return ModuleResult()
        m = re.search(rf"maintainer[^>]*>[^<]*{re.escape(h)}[^<]*<", r.text, re.I)
        if not m:
            return ModuleResult()
        url = f"https://openwrt.org/packages/pkgdata?query={h}"
        snippet = f"OpenWrt: package maintainer entry found for {h}"
        return ModuleResult(findings=[Finding(
            kind="signal", source="openwrt_intel",
            title=f"OpenWrt maintainer: {h}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=3,
            data={"class": "content", "platform": "openwrt", "value": h,
                  "url": url},
        )])
    except Exception:
        return ModuleResult()
