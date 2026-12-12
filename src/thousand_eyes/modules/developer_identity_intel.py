"""Developer identity intelligence — connecting code contributions to real identity.

Developers leave rich OSINT trails via their code contributions.

Sources:
  1. Git commit email extraction (keyless!):
     GitHub API: GET https://api.github.com/users/{handle}/events/public
     Returns: commit events with author email (sometimes MASKED now, but public emails visible!)
     "noreply" emails still reveal the GitHub username

  2. npm (keyless! — full name + email!):
     GET https://registry.npmjs.org/-/user/org.couchdb.user:{handle}
     Returns: { name, email }
     GET https://registry.npmjs.org/-/people/profiles/{handle}
     Returns: { login, email, name }
     (Some accounts have emails visible in package.json author fields)

  3. PyPI (keyless! — name + email in package metadata!):
     GET https://pypi.org/pypi/{package}/json
     Returns: author, author_email (from package.json author)
     But we don't know package names from handle alone

     GET https://pypi.org/user/{handle}/
     Returns: og:title: "{Full Name} - PyPI User" ← REAL NAME!

  4. RubyGems (keyless! — email + name!):
     Already covered in opensource_intel.py

  5. Packagist (keyless! — name + social links!):
     GET https://packagist.org/packages/vendor/{package}
     GET https://packagist.org/users/{handle}/packages.json
     Returns: package list

  6. Maven Central / Sonatype (keyless!):
     GET https://central.sonatype.com/artifact/{group}/{artifact}

  7. HuggingFace (keyless! — already in huggingface arm):
     Already covered

  8. pkg.go.dev (Go packages — keyless!):
     GET https://pkg.go.dev/{handle}

  9. Hackage (Haskell packages — keyless!):
     GET https://hackage.haskell.org/user/{handle}
     Returns: { name, email, packages }
     Email!

  10. OPAM (OCaml — keyless!):
       GET https://opam.ocaml.org/pkg/{package}
       Author information in package metadata

STRATEGY: PyPI user page (real name!), Hackage API (email + name!), npm profile (name + email!)
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


async def developer_identity_intel(client: Client, seed: str) -> ModuleResult:
    """Developer identity intel: PyPI profile (real name!), Hackage (email!), npm profile."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="developer_identity_intel: no handle")

    findings: list[Finding] = []

    # 1. PyPI user profile (keyless! — real name in og:title!)
    try:
        pypi_resp = await client.get(
            "https://pypi.org/user/" + handle + "/",
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if pypi_resp.status_code == 200:
            html = pypi_resp.text
            og_title_m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html, re.IGNORECASE)
            og_title = og_title_m.group(1).strip() if og_title_m else ""
            # "Full Name - PyPI User" or "@handle"
            pypi_name = re.sub(r'\s*[-–]\s*PyPI\s*User.*$', '', og_title).strip()

            if pypi_name and pypi_name != "@" + handle and "PyPI" not in pypi_name:
                findings.append(Finding(
                    kind="identity", source="developer_identity_intel",
                    title="PyPI: @" + handle + " → " + pypi_name,
                    url="https://pypi.org/user/" + handle + "/",
                    snippet="PyPI: handle=" + handle + " name=" + pypi_name,
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "pypi",
                          "value": handle,
                          "real_name": pypi_name},
                ))
    except Exception:
        pass

    # 2. Hackage (Haskell) user (keyless! — email + name!)
    try:
        hackage_data = await client.get_json(
            "https://hackage.haskell.org/user/" + handle,
            headers={"User-Agent": "Mozilla/5.0",
                     "Accept": "application/json"},
        )
        if isinstance(hackage_data, dict):
            hk_name = hackage_data.get("name") or ""
            hk_email = hackage_data.get("email") or ""
            hk_groups = hackage_data.get("groups") or []

            if hk_name or hk_email:
                emit = {"kind": "email", "value": hk_email} if hk_email else None
                findings.append(Finding(
                    kind="identity", source="developer_identity_intel",
                    title="Hackage: @" + handle
                          + (" → " + hk_name if hk_name else "")
                          + (" <" + hk_email + ">" if hk_email else ""),
                    url="https://hackage.haskell.org/user/" + handle,
                    snippet="Hackage: handle=" + handle
                            + (" name=" + hk_name if hk_name else "")
                            + (" email=" + hk_email if hk_email else ""),
                    evidence="api_check", tier=1,
                    data={"class": "identity", "platform": "hackage",
                          "value": handle,
                          "real_name": hk_name,
                          "email": hk_email},
                    emit_lead=emit,
                ))
    except Exception:
        pass

    # 3. npm profile (keyless! — name + email sometimes!)
    try:
        npm_data = await client.get_json(
            "https://registry.npmjs.org/-/user/org.couchdb.user:" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if isinstance(npm_data, dict) and npm_data.get("name"):
            npm_name = npm_data.get("name") or ""
            npm_email = npm_data.get("email") or ""

            if npm_name or npm_email:
                emit = {"kind": "email", "value": npm_email} if npm_email else None
                findings.append(Finding(
                    kind="identity", source="developer_identity_intel",
                    title="npm: @" + handle
                          + (" → " + npm_name if npm_name else "")
                          + (" <" + npm_email + ">" if npm_email else ""),
                    url="https://www.npmjs.com/~" + handle,
                    snippet="npm: handle=" + handle
                            + (" name=" + npm_name if npm_name else "")
                            + (" email=" + npm_email if npm_email else ""),
                    evidence="api_check", tier=1,
                    data={"class": "identity", "platform": "npm",
                          "value": handle,
                          "real_name": npm_name,
                          "email": npm_email},
                    emit_lead=emit,
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="developer_identity_intel: no data for @" + handle)
    return ModuleResult(findings=findings)
