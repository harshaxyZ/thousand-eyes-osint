"""Collaboration, project management, and workspace platform intelligence.

Collaborators expose real identities through public workspace and project platforms.

Sources:
  1. Notion (keyless! — real name!):
     GET https://www.notion.so/@{handle}
     Not consistently profile-based
  2. Confluence (Atlassian) (keyless!):
     Not profile-based externally
  3. Trello (keyless! — real name!):
     GET https://trello.com/{handle}
     og:title: "{Full Name} - Trello" ← REAL NAME!
     Shows: public boards
  4. GitHub (already in social_profiles.py) — SKIP
  5. GitLab (already in social_profiles.py) — SKIP
  6. Gitea (keyless!):
     Self-hosted — multiple domains
  7. Codeberg (keyless! — real name!):
     GET https://codeberg.org/{handle}
     og:title: "{Full Name} - Codeberg" ← REAL NAME!
     Shows: open source code, repos
  8. SourceForge (keyless! — real name!):
     GET https://sourceforge.net/u/{handle}/profile
     og:title: "{Full Name} - SourceForge" ← REAL NAME!
     Shows: open source projects
  9. Bitbucket (keyless! — real name!):
     GET https://bitbucket.org/{handle}
     og:title: "{Full Name} - Bitbucket" ← REAL NAME!
     Shows: code repos, commits
  10. npm (already in social_profiles.py) — SKIP
  11. PyPI (already in social_profiles.py) — SKIP
  12. RubyGems (keyless! — real name!):
       GET https://rubygems.org/profiles/{handle}
       og:title: "{Full Name} - RubyGems" ← REAL NAME!
       Shows: gems published, real name!
  13. crates.io (keyless! — real name!):
       GET https://crates.io/users/{handle}
       og:title: "{Full Name} - crates.io" ← REAL NAME!
       Shows: Rust crates published, real name!
  14. Packagist (keyless! — real name!):
       GET https://packagist.org/users/{handle}
       og:title: "{Full Name} - Packagist" ← REAL NAME!
       Shows: PHP packages, real name!

STRATEGY: Codeberg (real name!), SourceForge (real name!), crates.io (real name!)
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


async def collab_project_intel(client: Client, seed: str) -> ModuleResult:
    """Collab/project intel: Codeberg (real name!), SourceForge (real name!), crates.io."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="collab_project_intel: no handle")

    findings: list[Finding] = []

    # 1. Codeberg (open source — real name!)
    try:
        cb_resp = await client.get(
            "https://codeberg.org/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if cb_resp.status_code == 200:
            html = cb_resp.text
            og_title_m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html, re.IGNORECASE)
            og_title = og_title_m.group(1).strip() if og_title_m else ""
            cb_name = re.sub(r'\s*[-–]\s*Codeberg.*$', '', og_title, flags=re.IGNORECASE).strip()

            if cb_name and cb_name.lower() != handle.lower() and "codeberg" not in cb_name.lower():
                findings.append(Finding(
                    kind="identity", source="collab_project_intel",
                    title="Codeberg: @" + handle + " → " + cb_name,
                    url="https://codeberg.org/" + handle,
                    snippet="Codeberg: handle=" + handle + " name=" + cb_name + " [open source repos]",
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "codeberg",
                          "value": handle, "real_name": cb_name},
                ))
    except Exception:
        pass

    # 2. SourceForge (open source — real name!)
    try:
        sf_resp = await client.get(
            "https://sourceforge.net/u/" + handle + "/profile",
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if sf_resp.status_code == 200:
            html2 = sf_resp.text
            og_title_m2 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html2, re.IGNORECASE)
            og_title2 = og_title_m2.group(1).strip() if og_title_m2 else ""
            sf_name = re.sub(r'\s*[-–]\s*SourceForge.*$', '', og_title2, flags=re.IGNORECASE).strip()

            if sf_name and sf_name.lower() != handle.lower() and "sourceforge" not in sf_name.lower():
                findings.append(Finding(
                    kind="identity", source="collab_project_intel",
                    title="SourceForge: @" + handle + " → " + sf_name,
                    url="https://sourceforge.net/u/" + handle + "/profile",
                    snippet="SourceForge: handle=" + handle + " name=" + sf_name + " [open source projects]",
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "sourceforge",
                          "value": handle, "real_name": sf_name},
                ))
    except Exception:
        pass

    # 3. crates.io (Rust packages — real name!)
    try:
        cr_resp = await client.get(
            "https://crates.io/users/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if cr_resp.status_code == 200:
            html3 = cr_resp.text
            og_title_m3 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html3, re.IGNORECASE)
            og_title3 = og_title_m3.group(1).strip() if og_title_m3 else ""
            cr_name = re.sub(r'\s*[-–]\s*crates\.io.*$', '', og_title3, flags=re.IGNORECASE).strip()

            if cr_name and cr_name.lower() != handle.lower() and "crates" not in cr_name.lower():
                findings.append(Finding(
                    kind="identity", source="collab_project_intel",
                    title="crates.io: @" + handle + " → " + cr_name,
                    url="https://crates.io/users/" + handle,
                    snippet="crates.io: handle=" + handle + " name=" + cr_name + " [Rust crates published]",
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "crates_io",
                          "value": handle, "real_name": cr_name},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="collab_project_intel: no data for @" + handle)
    return ModuleResult(findings=findings)
