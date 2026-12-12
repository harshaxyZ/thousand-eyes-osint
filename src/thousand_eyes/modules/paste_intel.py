"""Paste and document sharing platform intelligence.

Paste sites are often where data leaks, code snippets, and accidental
credential exposure occurs. They also link to real identities.

Sources:
  1. Pastebin (keyless!):
     GET https://pastebin.com/u/{handle}
     og:title: "{handle} - Pastebin.com" (not real name)
     But: paste list revealed + sometimes PII in pastes

  2. GitHub Gist (keyless! — via GitHub API):
     GET https://api.github.com/users/{handle}/gists
     Returns: gists with filenames, descriptions
     Already covered by github arms

  3. Ghostbin (keyless!):
     GET https://ghostbin.co/u/{handle}

  4. Paste.ee (keyless!):
     GET https://paste.ee/u/{handle}

  5. Rentry.co (keyless!):
     GET https://rentry.co/{handle}
     Markdown-rendered pages

  6. HasteBin / pastebin clones:
     Various instances

  7. Notion public pages (keyless!):
     GET https://www.notion.so/{handle}
     Not searchable by username

  8. HackMD (keyless!):
     GET https://hackmd.io/@{handle}
     og:title: "{Full Name} - HackMD" ← REAL NAME!
     Collaborative markdown — often used by researchers with real names

  9. Replit (keyless!):
     GET https://replit.com/@{handle}
     og:title: "{handle} - Replit" (sometimes real name)
     But: linked GitHub username!

  10. JSFiddle (keyless!):
       GET https://jsfiddle.net/user/{handle}/
       og:title: "{handle}'s Fiddles - JSFiddle" (handle, not real name)

  11. CodePen (keyless!):
       GET https://codepen.io/{handle}
       og:title: "{Full Name} on CodePen" ← REAL NAME!
       Also: bio, location, website!

  12. CodeSandbox (keyless!):
       GET https://codesandbox.io/u/{handle}
       og:title: "{handle} - CodeSandbox"

  13. StackBlitz (keyless!):
       GET https://stackblitz.com/@{handle}

  14. Glitch (keyless!):
       GET https://glitch.com/@{handle}
       og:title: "{Full Name} (@{handle}) - Glitch" ← REAL NAME!

STRATEGY: HackMD (real name!), CodePen (real name + bio!), Glitch (real name!), Replit profile
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


async def paste_intel(client: Client, seed: str) -> ModuleResult:
    """Paste/code intel: HackMD (real name!), CodePen (real name + bio!), Glitch (real name!)."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="paste_intel: no handle")

    findings: list[Finding] = []

    # 1. HackMD collaborative markdown (real name!)
    try:
        hm_resp = await client.get(
            "https://hackmd.io/@" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if hm_resp.status_code == 200:
            html = hm_resp.text
            og_title_m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html, re.IGNORECASE)
            og_title = og_title_m.group(1).strip() if og_title_m else ""
            hm_name = re.sub(r'\s*[-–]\s*HackMD.*$', '', og_title, flags=re.IGNORECASE).strip()

            if hm_name and hm_name.lower() != handle.lower() and "hackmd" not in hm_name.lower():
                findings.append(Finding(
                    kind="identity", source="paste_intel",
                    title="HackMD: @" + handle + " → " + hm_name,
                    url="https://hackmd.io/@" + handle,
                    snippet="HackMD: handle=" + handle + " name=" + hm_name,
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "hackmd",
                          "value": handle,
                          "real_name": hm_name},
                ))
    except Exception:
        pass

    # 2. CodePen (real name + bio + location!)
    try:
        cp_resp = await client.get(
            "https://codepen.io/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if cp_resp.status_code == 200:
            html2 = cp_resp.text
            og_title_m2 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html2, re.IGNORECASE)
            og_desc_m2 = re.search(r'<meta[^>]+property="og:description"[^>]+content="([^"]+)"', html2, re.IGNORECASE)
            og_title2 = og_title_m2.group(1).strip() if og_title_m2 else ""
            og_desc2 = og_desc_m2.group(1).strip() if og_desc_m2 else ""
            cp_name = re.sub(r'\s+on\s+CodePen.*$', '', og_title2, flags=re.IGNORECASE).strip()

            if cp_name and cp_name.lower() != handle.lower() and "codepen" not in cp_name.lower():
                findings.append(Finding(
                    kind="identity", source="paste_intel",
                    title="CodePen: @" + handle + " → " + cp_name,
                    url="https://codepen.io/" + handle,
                    snippet="CodePen: handle=" + handle
                            + " name=" + cp_name
                            + (" bio=" + og_desc2[:40] if og_desc2 else ""),
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "codepen",
                          "value": handle,
                          "real_name": cp_name},
                ))
    except Exception:
        pass

    # 3. Glitch (real name!)
    try:
        gl_resp = await client.get(
            "https://glitch.com/@" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if gl_resp.status_code == 200:
            html3 = gl_resp.text
            og_title_m3 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html3, re.IGNORECASE)
            og_title3 = og_title_m3.group(1).strip() if og_title_m3 else ""
            # Format: "{Full Name} (@{handle}) - Glitch"
            gl_name_m = re.match(r'^(.+?)\s*\(@[^)]+\)', og_title3)
            gl_name = gl_name_m.group(1).strip() if gl_name_m else re.sub(r'\s*[-–]\s*Glitch.*$', '', og_title3).strip()

            if gl_name and gl_name.lower() != handle.lower() and "glitch" not in gl_name.lower():
                findings.append(Finding(
                    kind="identity", source="paste_intel",
                    title="Glitch: @" + handle + " → " + gl_name,
                    url="https://glitch.com/@" + handle,
                    snippet="Glitch: handle=" + handle + " name=" + gl_name,
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "glitch",
                          "value": handle,
                          "real_name": gl_name},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="paste_intel: no data for @" + handle)
    return ModuleResult(findings=findings)
