"""DevOps/developer platform intelligence — CI/CD, registries, cloud deployments.

Developer infrastructure platforms reveal a lot:

  1. Docker Hub (keyless!):
     GET https://hub.docker.com/v2/users/{handle}/
     Returns: JSON with id, username, full_name, location, company, profile_url, bio, gravatar_url!
     This is GOLD — Docker Hub has REAL NAME and LOCATION!

  2. npm registry (already in npm_deep.py but deeper):
     GET https://registry.npmjs.org/-/v1/search?text={handle}&size=5
     Returns: packages by this author

  3. PyPI (already in npm_deep.py via academic_intel.py link)

  4. Rubygems (already in npm_deep.py)

  5. Crates.io (Rust packages, keyless!):
     GET https://crates.io/api/v1/users/{handle}
     Returns: Rust developer profile with:
     - url (personal website!)
     - github_id
     - name!
     - email (optional, some are public)

  6. Hex.pm (Elixir packages, keyless!):
     GET https://hex.pm/api/users/{handle}
     Returns: username, email (!), handles (github, twitter!)

  7. Packagist (PHP, keyless!):
     GET https://packagist.org/users/{handle}/
     og: tags with name

  8. pub.dev (Dart/Flutter, keyless!):
     GET https://pub.dev/publishers/{handle}

  9. Cloudflare Workers (keyless basic):
     Not searchable by handle

  10. Vercel (keyless!):
       GET https://vercel.com/{handle}
       og:title: has name

  11. Render (requires auth) — skip

  12. Terraform Registry (keyless!):
       GET https://registry.terraform.io/v1/providers?namespace={handle}
       Returns: provider list → confirms developer identity

  13. Ansible Galaxy (keyless!):
       GET https://galaxy.ansible.com/api/v2/namespaces/?name={handle}
       Returns: namespace info (name, description, github!

STRATEGY: Docker Hub (name + location + company!), Crates.io (name + website!), Hex.pm (email!)
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


async def devops_intel(client: Client, seed: str) -> ModuleResult:
    """DevOps intel: Docker Hub (name + location + company!), Crates.io (name!), Hex.pm (email!)."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="devops_intel: no handle")

    findings: list[Finding] = []

    # 1. Docker Hub (keyless! — name, location, company, bio!)
    try:
        docker_data = await client.get_json(
            "https://hub.docker.com/v2/users/" + handle + "/",
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if isinstance(docker_data, dict) and docker_data.get("username"):
            full_name = docker_data.get("full_name") or ""
            location = docker_data.get("location") or ""
            company = docker_data.get("company") or ""
            bio = docker_data.get("bio") or ""
            profile_url = docker_data.get("profile_url") or ""
            gravatar_id = docker_data.get("gravatar_id") or ""

            if full_name or company:
                findings.append(Finding(
                    kind="identity", source="devops_intel",
                    title="Docker Hub: " + (full_name or handle)
                          + (" @ " + company[:30] if company else "")
                          + (" [" + location + "]" if location else ""),
                    url="https://hub.docker.com/u/" + handle,
                    snippet="DockerHub: name=" + (full_name or handle)
                            + (" company=" + company[:30] if company else "")
                            + (" location=" + location if location else "")
                            + (" bio=" + bio[:40] if bio else "")
                            + (" url=" + profile_url[:30] if profile_url else ""),
                    evidence="api_check", tier=1,
                    data={"class": "identity", "platform": "dockerhub",
                          "value": handle,
                          "real_name": full_name,
                          "company": company,
                          "location": location,
                          "website": profile_url},
                ))

                if profile_url:
                    findings.append(Finding(
                        kind="signal", source="devops_intel",
                        title="Docker Hub profile URL: " + profile_url[:50],
                        url=profile_url,
                        snippet="DockerHub: profile_url=" + profile_url[:50],
                        evidence="api_check", tier=2,
                        data={"class": "url", "value": profile_url[:50]},
                    ))
    except Exception:
        pass

    # 2. Crates.io (Rust packages, keyless!)
    try:
        crates_data = await client.get_json(
            "https://crates.io/api/v1/users/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if isinstance(crates_data, dict):
            user = crates_data.get("user") or {}
            if isinstance(user, dict):
                name = user.get("name") or ""
                url = user.get("url") or ""
                github_id = user.get("github_id") or ""

                if name and name.lower() != handle.lower():
                    findings.append(Finding(
                        kind="identity", source="devops_intel",
                        title="Crates.io (Rust): " + name + " (@" + handle + ")",
                        url="https://crates.io/users/" + handle,
                        snippet="Crates.io: name=" + name
                                + (" url=" + url[:40] if url else "")
                                + (" github_id=" + str(github_id) if github_id else ""),
                        evidence="api_check", tier=1,
                        data={"class": "identity", "platform": "crates.io",
                              "value": handle,
                              "real_name": name,
                              "website": url},
                    ))

                    if url:
                        findings.append(Finding(
                            kind="signal", source="devops_intel",
                            title="Crates.io personal URL: " + url[:50],
                            url=url,
                            snippet="Crates.io: url=" + url[:50],
                            evidence="api_check", tier=2,
                            data={"class": "url", "value": url[:50]},
                        ))
    except Exception:
        pass

    # 3. Hex.pm (Elixir, keyless! — email sometimes public!)
    try:
        hex_data = await client.get_json(
            "https://hex.pm/api/users/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if isinstance(hex_data, dict) and hex_data.get("username"):
            email = hex_data.get("email") or ""
            handles = hex_data.get("handles") or {}
            gh = handles.get("github") or "" if isinstance(handles, dict) else ""
            twitter = handles.get("twitter") or "" if isinstance(handles, dict) else ""

            if email or gh:
                findings.append(Finding(
                    kind="identity" if email else "signal", source="devops_intel",
                    title="Hex.pm (Elixir): " + handle
                          + (" email=" + email if email else "")
                          + (" github=@" + gh if gh else ""),
                    url="https://hex.pm/users/" + handle,
                    snippet="Hex.pm: handle=" + handle
                            + (" email=" + email if email else "")
                            + (" github=" + gh if gh else "")
                            + (" twitter=" + twitter if twitter else ""),
                    evidence="api_check", tier=1 if email else 2,
                    data={"class": "identity" if email else "account",
                          "platform": "hex.pm",
                          "value": handle},
                ))

                if email:
                    findings.append(Finding(
                        kind="identity", source="devops_intel",
                        title="Hex.pm email: " + email,
                        url="https://hex.pm/users/" + handle,
                        snippet="Hex.pm: public_email=" + email,
                        evidence="api_check", tier=1,
                        data={"class": "email", "value": email},
                        emit_lead={"kind": "email", "value": email},
                    ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="devops_intel: no devops platform data for @" + handle)
    return ModuleResult(findings=findings)
