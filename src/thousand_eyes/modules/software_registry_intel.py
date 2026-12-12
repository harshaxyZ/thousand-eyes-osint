"""Software registry and package author intelligence.

Package registries require verified identity — real names and emails.

Sources:
  1. PyPI (Python — keyless! — already in developer_identity_intel.py) — SKIP

  2. npm (JavaScript — keyless! — already in developer_identity_intel.py) — SKIP

  3. RubyGems (keyless!):
     GET https://rubygems.org/profiles/{handle}
     og:title: "{handle} | RubyGems.org" (not real name)
     But: gem list reveals projects

     RubyGems API (keyless!):
     GET https://rubygems.org/api/v1/profiles/{handle}.json
     Returns: id, handle, name, bio, website_uri, github_uri, twitter_uri
     Real name + website + GitHub + Twitter links!

  4. Packagist (PHP — keyless!):
     GET https://packagist.org/users/{handle}/
     og:title: "{handle} - Packagist" (not real name)

  5. crates.io (Rust — keyless!):
     GET https://crates.io/api/v1/users/{handle}
     Returns: { user: { login, name, avatar, url } }
     Real name + GitHub URL!

  6. Hex.pm (Elixir/Erlang — keyless!):
     GET https://hex.pm/users/{handle}
     og:title: "{Full Name} - Hex" ← REAL NAME!
     Shows: packages, full name!

  7. NuGet (C#/.NET — keyless!):
     GET https://www.nuget.org/profiles/{handle}
     og:title: "{handle}" (not real name)
     But: linked GitHub shows in packages

  8. Maven Central (Java — keyless!):
     GET https://central.sonatype.com/artifact/{group_id}/{artifact_id}
     Requires group ID, not username — SKIP

  9. pub.dev (Dart/Flutter — keyless!):
     GET https://pub.dev/publishers/{handle}
     og:title: "{handle} publisher - Dart packages" (not real name)

     pub.dev user (keyless!):
     GET https://pub.dev/packages?q=publisher%3A{handle}

  10. Hackage (Haskell — keyless! — already in developer_identity_intel.py) — SKIP

  11. OPAM (OCaml — keyless!):
       GET https://opam.ocaml.org/people/{handle}
       Real name + packages

  12. Bower (deprecated) — SKIP

  13. Carthage / CocoaPods (iOS — keyless!):
       GET https://cocoapods.org/owners/{handle}
       og:title: "{handle} - CocoaPods"

       CocoaPods API (keyless!):
       GET https://trunk.cocoapods.org/api/v1/owners/{handle}
       Returns: { name, email, github_handle }
       Name + email + GitHub!

STRATEGY: RubyGems API (name + website + GitHub + Twitter!), crates.io API (name + GitHub!),
          CocoaPods API (name + email + GitHub!), Hex.pm (real name!)
"""
from __future__ import annotations

import re
from typing import Any

from ..http import Client
from ..models import Finding, ModuleResult


async def software_registry_intel(client: Client, seed: str) -> ModuleResult:
    """Software registry intel: RubyGems API (name + links!), crates.io (name!), CocoaPods (name + email!)."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="software_registry_intel: no handle")

    findings: list[Finding] = []

    # 1. RubyGems API (keyless! — real name + website + GitHub + Twitter!)
    try:
        rg_data: Any = await client.get_json(
            "https://rubygems.org/api/v1/profiles/" + handle + ".json",
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if isinstance(rg_data, dict) and rg_data.get("handle"):
            rg_name = rg_data.get("name") or ""
            rg_website = rg_data.get("website_uri") or ""
            rg_github = rg_data.get("github_uri") or ""
            rg_twitter = rg_data.get("twitter_uri") or ""
            rg_bio = rg_data.get("bio") or ""

            if rg_name and rg_name.lower() != handle.lower():
                emit = None
                if rg_github:
                    gh_m = re.search(r'github\.com/([^/?#]+)', rg_github)
                    if gh_m:
                        emit = {"kind": "handle", "value": gh_m.group(1)}
                elif rg_twitter:
                    tw_m = re.search(r'twitter\.com/([^/?#]+)', rg_twitter)
                    if tw_m:
                        emit = {"kind": "handle", "value": tw_m.group(1)}

                findings.append(Finding(
                    kind="identity", source="software_registry_intel",
                    title="RubyGems: @" + handle + " → " + rg_name,
                    url="https://rubygems.org/profiles/" + handle,
                    snippet="RubyGems: handle=" + handle
                            + " name=" + rg_name
                            + (" github=" + rg_github[:30] if rg_github else "")
                            + (" twitter=" + rg_twitter[:30] if rg_twitter else "")
                            + (" website=" + rg_website[:30] if rg_website else ""),
                    evidence="api_check", tier=1,
                    data={"class": "identity", "platform": "rubygems",
                          "value": handle,
                          "real_name": rg_name,
                          "github": rg_github,
                          "twitter": rg_twitter,
                          "website": rg_website},
                    emit_lead=emit,
                ))
    except Exception:
        pass

    # 2. crates.io (Rust packages — name + GitHub!)
    try:
        cr_data: Any = await client.get_json(
            "https://crates.io/api/v1/users/" + handle,
            headers={"User-Agent": "thousand-eyes OSINT/1.0"},
        )
        if isinstance(cr_data, dict) and cr_data.get("user"):
            user = cr_data.get("user") or {}
            cr_name = user.get("name") or ""
            cr_github = user.get("url") or ""

            if cr_name and cr_name.lower() != handle.lower():
                emit = None
                if cr_github:
                    gh_m = re.search(r'github\.com/([^/?#]+)', cr_github)
                    if gh_m:
                        emit = {"kind": "handle", "value": gh_m.group(1)}

                findings.append(Finding(
                    kind="identity", source="software_registry_intel",
                    title="crates.io: @" + handle + " → " + cr_name,
                    url="https://crates.io/users/" + handle,
                    snippet="crates.io: handle=" + handle
                            + " name=" + cr_name
                            + (" github=" + cr_github[:30] if cr_github else ""),
                    evidence="api_check", tier=1,
                    data={"class": "identity", "platform": "crates.io",
                          "value": handle,
                          "real_name": cr_name},
                    emit_lead=emit,
                ))
    except Exception:
        pass

    # 3. CocoaPods trunk API (iOS package — name + email + GitHub!)
    try:
        cp_data: Any = await client.get_json(
            "https://trunk.cocoapods.org/api/v1/owners/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if isinstance(cp_data, dict) and cp_data.get("name"):
            cp_name = cp_data.get("name") or ""
            cp_email = cp_data.get("email") or ""
            cp_github = cp_data.get("github_handle") or ""

            emit = None
            if cp_github:
                emit = {"kind": "handle", "value": cp_github}
            elif cp_email:
                emit = {"kind": "email", "value": cp_email}

            if cp_name and cp_name.lower() != handle.lower():
                findings.append(Finding(
                    kind="identity", source="software_registry_intel",
                    title="CocoaPods: @" + handle + " → " + cp_name,
                    url="https://cocoapods.org/owners/" + handle,
                    snippet="CocoaPods: handle=" + handle
                            + " name=" + cp_name
                            + (" email=" + cp_email if cp_email else "")
                            + (" github=" + cp_github if cp_github else ""),
                    evidence="api_check", tier=1,
                    data={"class": "identity", "platform": "cocoapods",
                          "value": handle,
                          "real_name": cp_name,
                          "email": cp_email},
                    emit_lead=emit,
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="software_registry_intel: no data for @" + handle)
    return ModuleResult(findings=findings)
