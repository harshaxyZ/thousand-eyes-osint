from __future__ import annotations
import re
from ..http import Client
from ..models import Finding, ModuleResult


async def open_source_intel(client: Client, seed: str) -> ModuleResult:
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="open_source_intel: no handle")
    findings: list[Finding] = []

    # npm profile
    try:
        resp = await client.get(
            f"https://www.npmjs.com/~{handle}",
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if resp.status_code == 200:
            html = resp.text
            m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html, re.IGNORECASE)
            if m:
                name = re.sub(r'\s*[-–|]\s*(npm|npmjs).*$', '', m.group(1), flags=re.IGNORECASE).strip()
                if name and len(name) > 2 and "npm" not in name.lower():
                    findings.append(Finding(
                        kind="identity", source="open_source_intel",
                        title=f"npm: @{handle} → {name}",
                        url=f"https://www.npmjs.com/~{handle}",
                        snippet=f"npm: name={name}",
                        evidence="page_check", tier=1,
                        data={"class": "identity", "platform": "npm", "value": handle, "real_name": name},
                    ))
    except Exception:
        pass

    # crates.io — has JSON API
    try:
        cr_resp = await client.get(
            f"https://crates.io/api/v1/users/{handle}",
            headers={"User-Agent": "Mozilla/5.0", "Accept": "application/json"},
        )
        if cr_resp.status_code == 200:
            cr_data = cr_resp.json()
            cr_user = cr_data.get("user", {})
            cr_name = cr_user.get("name", "") or cr_user.get("login", "")
            if cr_name and cr_name.lower() != handle.lower():
                findings.append(Finding(
                    kind="identity", source="open_source_intel",
                    title=f"crates.io: @{handle} → {cr_name}",
                    url=f"https://crates.io/users/{handle}",
                    snippet=f"crates.io: name={cr_name}",
                    evidence="api_keyed", tier=1,
                    data={"class": "identity", "platform": "crates.io", "value": handle, "real_name": cr_name},
                ))
    except Exception:
        pass

    # RubyGems
    try:
        rg_resp = await client.get(
            f"https://rubygems.org/profiles/{handle}",
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if rg_resp.status_code == 200:
            html2 = rg_resp.text
            m2 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html2, re.IGNORECASE)
            if m2:
                rg_name = re.sub(r'\s*[-–|]\s*RubyGems.*$', '', m2.group(1), flags=re.IGNORECASE).strip()
                if rg_name and len(rg_name) > 2 and "rubygems" not in rg_name.lower():
                    findings.append(Finding(
                        kind="identity", source="open_source_intel",
                        title=f"RubyGems: @{handle} → {rg_name}",
                        url=f"https://rubygems.org/profiles/{handle}",
                        snippet=f"RubyGems: name={rg_name}",
                        evidence="page_check", tier=1,
                        data={"class": "identity", "platform": "rubygems", "value": handle, "real_name": rg_name},
                    ))
    except Exception:
        pass

    # PyPI user page
    try:
        pypi_resp = await client.get(
            f"https://pypi.org/user/{handle}/",
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if pypi_resp.status_code == 200:
            html3 = pypi_resp.text
            m3 = re.search(r'<h1[^>]*>\s*([^<]+)\s*</h1>', html3, re.IGNORECASE)
            if m3:
                pypi_name = m3.group(1).strip()
                if pypi_name and pypi_name.lower() != handle.lower() and len(pypi_name) > 2:
                    findings.append(Finding(
                        kind="identity", source="open_source_intel",
                        title=f"PyPI: @{handle} → {pypi_name}",
                        url=f"https://pypi.org/user/{handle}/",
                        snippet=f"PyPI: name={pypi_name}",
                        evidence="page_check", tier=1,
                        data={"class": "identity", "platform": "pypi", "value": handle, "real_name": pypi_name},
                    ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error=f"open_source_intel: no data for @{handle}")
    return ModuleResult(findings=findings)
