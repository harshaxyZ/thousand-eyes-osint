from __future__ import annotations
import re
from ..http import Client
from ..models import Finding, ModuleResult


async def npm_package_intel(client: Client, seed: str) -> ModuleResult:
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="npm_package_intel: no handle")
    findings: list[Finding] = []

    # npm packages by author — search API
    try:
        resp = await client.get(
            f"https://registry.npmjs.org/-/v1/search?text=author:{handle}&size=5",
            headers={"User-Agent": "Mozilla/5.0", "Accept": "application/json"},
        )
        if resp.status_code == 200:
            data = resp.json()
            packages = data.get("objects", [])
            if packages:
                pkg_names = [p["package"]["name"] for p in packages[:5]]
                # Get publisher real name from first package
                first_pkg = packages[0]["package"]
                pub_name = (first_pkg.get("publisher") or {}).get("username", "")
                findings.append(Finding(
                    kind="identity", source="npm_package_intel",
                    title=f"npm: @{handle} published {len(packages)} package(s): {', '.join(pkg_names[:3])}",
                    url=f"https://www.npmjs.com/~{handle}",
                    snippet=f"npm packages: {', '.join(pkg_names)}",
                    evidence="api_keyed", tier=1,
                    data={"class": "identity", "platform": "npm", "value": handle, "packages": pkg_names},
                ))
    except Exception:
        pass

    # PyPI packages by author
    try:
        pypi_resp = await client.get(
            f"https://pypi.org/search/?q={handle}&o=-created&c=&page=1",
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if pypi_resp.status_code == 200:
            html = pypi_resp.text
            pkgs = re.findall(r'class="package-snippet__name"[^>]*>([^<]+)<', html)
            if pkgs:
                findings.append(Finding(
                    kind="identity", source="npm_package_intel",
                    title=f"PyPI search: @{handle} — {len(pkgs)} result(s): {', '.join(pkgs[:3])}",
                    url=f"https://pypi.org/search/?q={handle}",
                    snippet=f"PyPI packages matching {handle}: {', '.join(pkgs[:5])}",
                    evidence="page_check", tier=2,
                    data={"class": "identity", "platform": "pypi_search", "value": handle, "packages": pkgs},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error=f"npm_package_intel: no packages for @{handle}")
    return ModuleResult(findings=findings)
