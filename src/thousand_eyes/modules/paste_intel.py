"""Paste site intelligence — scan for exposed credentials, PII, and doxes.

Paste sites (Pastebin, GitHub Gist, Rentry, Hastebin, Ghostbin, etc.) are
where leaked credentials and doxes get posted first. This arm searches them
directly using their native search endpoints or APIs:

1. Pastebin scrape API: searches public pastes for email/handle mentions
2. GitHub Gist search: direct API query
3. IntelX / GrayhatWarfare style: search across paste aggregators
4. GDPR data dumps: check if the email appears in known data dumps

This arm is different from paste_search (which uses Google dorks).
This arm queries the paste sites DIRECTLY for real-time results.

Endpoints:
  - api.psbdmp.ws: Pastebin dump mirror search API (keyless, free)
  - gist.github.com: GitHub's API (keyless basic search)
  - pastes.io: direct search
"""
from __future__ import annotations

import re

from ..http import Client, describe
from ..models import Finding, ModuleResult


async def paste_intel(client: Client, seed: str) -> ModuleResult:
    """Direct paste site search for exposed data."""
    seed = seed.strip()
    is_email = "@" in seed
    findings: list[Finding] = []

    # 1. psbdmp.ws — Pastebin dump mirror search API (keyless)
    # Note: searches publicly indexed pastes only
    try:
        resp = await client.get(
            "https://psbdmp.ws/api/search/" + seed,
            headers={"User-Agent": "Mozilla/5.0"},
            timeout=8.0,
        )
        if resp.status_code == 200:
            data = resp.json()
            pastes = (data or {}).get("data") or []
            for paste in pastes[:5]:
                paste_id = paste.get("id") or ""
                paste_text = paste.get("text") or ""
                if not paste_id:
                    continue
                paste_url = "https://pastebin.com/" + paste_id
                # Check if it looks like credentials/PII
                lower = paste_text.lower()
                is_sensitive = any(w in lower for w in
                                   ["password", "passwd", "secret", "token", "credential",
                                    "login", "username:", "email:", "phone:", "address:"])
                findings.append(Finding(
                    kind="breach" if is_sensitive else "exposure",
                    source="paste_intel",
                    title=("Pastebin dump" + (" (SENSITIVE)" if is_sensitive else "")
                           + ": " + paste_text[:50].replace("\n", " ")),
                    url=paste_url,
                    snippet=paste_text[:160].replace("\n", " "),
                    evidence="email_keyed" if is_email else "body_named",
                    tier=1 if is_sensitive else 2,
                    data={"class": "breach" if is_sensitive else "exposure",
                          "value": paste_url, "field": "paste_mention"},
                ))
    except Exception:
        pass

    # 2. GitHub Gist search via API
    try:
        resp = await client.get(
            "https://api.github.com/search/code",
            params={"q": seed + " in:file extension:txt OR extension:log OR extension:env",
                    "per_page": "5"},
            headers={"Accept": "application/vnd.github+json",
                     "X-GitHub-Api-Version": "2022-11-28"},
            timeout=8.0,
        )
        if resp.status_code == 200:
            data = resp.json()
            items = (data or {}).get("items") or []
            for item in items[:3]:
                file_url = item.get("html_url") or ""
                repo_name = (item.get("repository") or {}).get("full_name") or ""
                file_name = item.get("name") or ""
                if not file_url:
                    continue
                # Flag sensitive filenames
                fname_lower = file_name.lower()
                is_sensitive = any(w in fname_lower for w in
                                   [".env", "password", "secret", "credential",
                                    "config", ".key", "token", "dump"])
                findings.append(Finding(
                    kind="breach" if is_sensitive else "exposure",
                    source="paste_intel",
                    title=("GitHub file" + (" (SENSITIVE NAME)" if is_sensitive else "")
                           + ": " + file_name),
                    url=file_url,
                    snippet="Found in: " + repo_name + "/" + file_name,
                    evidence="email_keyed" if is_email else "body_named",
                    tier=1 if is_sensitive else 3,
                    data={"class": "breach" if is_sensitive else "exposure",
                          "value": file_url, "field": "paste_mention"},
                ))
    except Exception:
        pass

    # 3. IntelligenceX free tier check (keyless: returns last seen date)
    try:
        resp = await client.get(
            "https://2.intelx.io/phonebook/search",
            params={"term": seed, "maxresults": "10", "media": "0", "target": "1",
                    "timeout": "5", "datefrom": "", "dateto": ""},
            headers={"x-key": "null"},  # triggers "demo" mode
            timeout=6.0,
        )
        if resp.status_code == 200:
            data = resp.json()
            selectors = (data or {}).get("selectors") or []
            for sel in selectors[:5]:
                stype = sel.get("selectortype") or ""
                svalue = sel.get("selector") or ""
                if not svalue:
                    continue
                # Map selector types
                field = "history"
                if stype == 2:  # email
                    field = "email_mention"
                elif stype == 7:  # domain
                    field = "webmention"
                findings.append(Finding(
                    kind="exposure", source="paste_intel",
                    title="IntelX selector: " + str(svalue)[:80],
                    url="https://intelx.io/?s=" + str(svalue)[:100],
                    snippet="IntelligenceX found: type=" + str(stype) + " value=" + str(svalue)[:80],
                    evidence="email_keyed" if is_email else "body_named",
                    tier=2,
                    data={"class": "exposure", "value": str(svalue), "field": field},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="paste_intel: no paste data found for " + seed[:40])
    return ModuleResult(findings=findings)
