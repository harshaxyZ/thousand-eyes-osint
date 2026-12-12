"""Blogging platform and personal website intelligence.

Bloggers expose real identities through their public blogging platform profiles.

Sources:
  1. WordPress.com (keyless! — real name!):
     GET https://{handle}.wordpress.com/author/author/
     Not directly profile-based
  2. Blogger (keyless! — real name!):
     GET https://www.blogger.com/profile/{id}
     Requires numeric Blogger profile ID
  3. Ghost.org (keyless! — real name!):
     GET https://{handle}.ghost.io
     Not profile-based by standard username
  4. Wix Blog (keyless!):
     Not profile-based
  5. Medium (already in social_profiles.py) — SKIP
  6. Dev.to (already in social_profiles.py) — SKIP
  7. Hashnode (keyless! — real name!):
     GET https://hashnode.com/@{handle}
     og:title: "{Full Name} - Hashnode" ← REAL NAME!
     Shows: blog posts, followers, tech stacks
  8. Coil (keyless! — real name!):
     GET https://coil.com/u/{handle}
     og:title: "{Full Name} - Coil" ← REAL NAME!
     Shows: web monetization content
  9. Vocal.Media (keyless! — real name!):
     GET https://vocal.media/creators/{handle}
     og:title: "{Full Name} - Vocal" ← REAL NAME!
     Shows: stories, reads, hearts
  10. HubPages (keyless! — real name!):
       GET https://discover.hubpages.com/authors/{handle}
       og:title: "{Full Name} - HubPages" ← REAL NAME!
       Shows: articles, hubber score, real name!
  11. Steemit (keyless! — real name!):
       GET https://steemit.com/@{handle}
       og:title: "{Full Name} - Steemit" ← REAL NAME!
       Shows: blockchain blog, reputation
  12. Hive Blog (keyless! — real name!):
       GET https://hive.blog/@{handle}
       og:title: "{Full Name} - Hive Blog" ← REAL NAME!
       Shows: blockchain posts, reputation

STRATEGY: Hashnode (real name!), Vocal.Media (real name!), HubPages (real name!)
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


async def domain_blogger_intel(client: Client, seed: str) -> ModuleResult:
    """Blogging intel: Hashnode (real name!), Vocal.Media (real name!), HubPages (real name!)."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="domain_blogger_intel: no handle")

    findings: list[Finding] = []

    # 1. Hashnode (real name + posts!)
    try:
        hn_resp = await client.get(
            "https://hashnode.com/@" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if hn_resp.status_code == 200:
            html = hn_resp.text
            og_title_m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html, re.IGNORECASE)
            og_title = og_title_m.group(1).strip() if og_title_m else ""
            hn_name = re.sub(r'\s*[-–]\s*Hashnode.*$', '', og_title, flags=re.IGNORECASE).strip()

            if hn_name and hn_name.lower() != handle.lower() and "hashnode" not in hn_name.lower():
                findings.append(Finding(
                    kind="identity", source="domain_blogger_intel",
                    title="Hashnode: @" + handle + " → " + hn_name,
                    url="https://hashnode.com/@" + handle,
                    snippet="Hashnode: handle=" + handle + " name=" + hn_name + " [tech blog + posts]",
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "hashnode",
                          "value": handle, "real_name": hn_name},
                ))
    except Exception:
        pass

    # 2. Vocal.Media (real name + stories!)
    try:
        vm_resp = await client.get(
            "https://vocal.media/creators/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if vm_resp.status_code == 200:
            html2 = vm_resp.text
            og_title_m2 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html2, re.IGNORECASE)
            og_title2 = og_title_m2.group(1).strip() if og_title_m2 else ""
            vm_name = re.sub(r'\s*[-–]\s*Vocal.*$', '', og_title2, flags=re.IGNORECASE).strip()

            if vm_name and vm_name.lower() != handle.lower() and "vocal" not in vm_name.lower():
                findings.append(Finding(
                    kind="identity", source="domain_blogger_intel",
                    title="Vocal.Media: @" + handle + " → " + vm_name,
                    url="https://vocal.media/creators/" + handle,
                    snippet="Vocal.Media: handle=" + handle + " name=" + vm_name + " [stories + reads]",
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "vocal_media",
                          "value": handle, "real_name": vm_name},
                ))
    except Exception:
        pass

    # 3. HubPages (real name + articles!)
    try:
        hp_resp = await client.get(
            "https://discover.hubpages.com/authors/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if hp_resp.status_code == 200:
            html3 = hp_resp.text
            og_title_m3 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html3, re.IGNORECASE)
            og_title3 = og_title_m3.group(1).strip() if og_title_m3 else ""
            hp_name = re.sub(r'\s*[-–]\s*HubPages.*$', '', og_title3, flags=re.IGNORECASE).strip()

            if hp_name and hp_name.lower() != handle.lower() and "hub" not in hp_name.lower():
                findings.append(Finding(
                    kind="identity", source="domain_blogger_intel",
                    title="HubPages: @" + handle + " → " + hp_name,
                    url="https://discover.hubpages.com/authors/" + handle,
                    snippet="HubPages: handle=" + handle + " name=" + hp_name + " [articles + hubber score]",
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "hubpages",
                          "value": handle, "real_name": hp_name},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="domain_blogger_intel: no data for @" + handle)
    return ModuleResult(findings=findings)
