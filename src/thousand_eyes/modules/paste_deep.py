"""Paste site deep intelligence — search for identity data in public paste sites.

Paste sites are goldmines for leaked/public data:
Pastebin, GitHub Gist, Hastebin, Ghostbin, Pastecode, Pastelink, etc.

What can be found:
  - Email + password combos (from old breaches people paste)
  - Config files with API keys, usernames, emails
  - Developer contact info (email in scripts)
  - Personal data accidentally posted

Passive search endpoints (keyless):

  1. Google custom search for paste sites:
     site:pastebin.com "{email|handle|name}"
     (Via Brave Search API)

  2. Pastebin Google:
     GET https://pastebin.com/u/{handle}
     If public profile exists → lists their pastes

  3. GitHub Gist:
     GET https://api.github.com/users/{handle}/gists?per_page=10
     Returns public gists (usually code) with:
     - Description (often contains name/purpose)
     - Files (config files may have emails, API keys, etc.)

  4. Ghostbin.co:
     GET https://ghostbin.co/u/{handle}

  5. Pastebin scraper:
     GET https://scrape.pastebin.com/api_scraping.php?limit=100
     Scrapes latest public pastes (requires allowlist — skip)

  6. Pasted.co:
     GET https://pasted.co/{id}

  7. hpaste.haskell.org, ix.io, etc.

  8. ControlC (controlc.com):
     GET https://controlc.com/{id}

  9. Pastie:
     GET https://pastie.org/{id}

  10. PrivateBin instances:
       Many public instances

  11. dpaste.de, dpaste.com:
      GET https://dpaste.com/users/{handle}/

  12. GitHub gist searching:
      GET https://gist.github.com/search?q={email}&ref=searchresults
      Searches all gists for email mentions!
      Often finds config files, .env files, scripts with email hard-coded

STRATEGY: Pastebin public profile + GitHub gists analysis + Brave gist search
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


async def paste_deep(client: Client, seed: str) -> ModuleResult:
    """Paste deep: GitHub gists analysis, Pastebin profile, Brave gist search."""
    seed_clean = seed.strip()
    is_email = "@" in seed_clean and " " not in seed_clean
    handle = seed_clean.lstrip("@") if not is_email else seed_clean.split("@")[0]

    if not seed_clean:
        return ModuleResult(skipped="paste_deep: no seed")

    findings: list[Finding] = []

    # 1. GitHub gists (keyless!)
    if handle and not is_email:
        try:
            gists_data = await client.get_json(
                "https://api.github.com/users/" + handle + "/gists",
                params={"per_page": "8"},
                headers={"Accept": "application/vnd.github.v3+json"},
            )
            if isinstance(gists_data, list) and gists_data:
                gist_count = len(gists_data)
                # Look for config/data gists (not pure code)
                interesting = []
                for gist in gists_data[:8]:
                    desc = (gist.get("description") or "").strip()
                    files = gist.get("files") or {}
                    for fname in files:
                        if any(ext in fname.lower() for ext in [".env", ".json", ".conf", ".cfg", ".ini", ".yaml", ".yml"]):
                            interesting.append(fname + ": " + desc[:30])

                if gist_count > 0:
                    findings.append(Finding(
                        kind="signal", source="paste_deep",
                        title="GitHub Gist: " + str(gist_count) + " public gists"
                              + (" (" + interesting[0] + ")" if interesting else ""),
                        url="https://gist.github.com/" + handle,
                        snippet="GitHub gists: count=" + str(gist_count)
                                + (" interesting=" + ", ".join(interesting[:2]) if interesting else ""),
                        evidence="api_check", tier=2,
                        data={"class": "news",
                              "value": "gist_count=" + str(gist_count)},
                    ))

                # Scan for emails in gist descriptions
                for gist in gists_data[:8]:
                    desc = (gist.get("description") or "").strip()
                    email_m = re.search(r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}', desc)
                    if email_m:
                        found_email = email_m.group(0).lower()
                        if "noreply" not in found_email and "example" not in found_email:
                            findings.append(Finding(
                                kind="identity", source="paste_deep",
                                title="GitHub Gist email: " + found_email,
                                url=gist.get("html_url") or "https://gist.github.com/" + handle,
                                snippet="Gist description: " + desc[:60],
                                evidence="api_check", tier=1,
                                data={"class": "email", "value": found_email},
                                emit_lead={"kind": "email", "value": found_email},
                            ))
        except Exception:
            pass

    # 2. Pastebin public profile scrape
    try:
        pb_resp = await client.get(
            "https://pastebin.com/u/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if pb_resp.status_code == 200:
            html = pb_resp.text
            # Count public pastes
            paste_count_m = re.search(r'Public Pastes</a>\s*\((\d+)\)', html)
            if paste_count_m:
                paste_count = paste_count_m.group(1)
                findings.append(Finding(
                    kind="account", source="paste_deep",
                    title="Pastebin: @" + handle + " (" + paste_count + " public pastes)",
                    url="https://pastebin.com/u/" + handle,
                    snippet="Pastebin: public_pastes=" + paste_count,
                    evidence="profile_page", tier=2,
                    data={"class": "account", "platform": "pastebin"},
                ))
    except Exception:
        pass

    # 3. GitHub gist search for email (direct search)
    if is_email:
        try:
            gist_search = await client.get(
                "https://gist.github.com/search",
                params={"q": seed_clean},
                headers={"User-Agent": "Mozilla/5.0", "Accept": "text/html"},
            )
            if gist_search.status_code == 200:
                html = gist_search.text
                gist_links = re.findall(r'href="(/[A-Za-z0-9_-]+/[a-f0-9]{32})"', html)
                if gist_links:
                    findings.append(Finding(
                        kind="signal", source="paste_deep",
                        title="Gist search: " + str(len(gist_links)) + " gists mention " + seed_clean[:30],
                        url="https://gist.github.com/search?q=" + seed_clean.replace("@", "%40"),
                        snippet="Gist search: " + str(len(gist_links)) + " results for " + seed_clean,
                        evidence="profile_page", tier=2,
                        data={"class": "breach",
                              "value": "gist_hits=" + str(len(gist_links))},
                    ))
        except Exception:
            pass

    if not findings:
        return ModuleResult(error="paste_deep: no paste data for: " + seed_clean[:40])
    return ModuleResult(findings=findings)
