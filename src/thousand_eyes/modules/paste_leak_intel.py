"""Paste site leak search — finds email in public paste dumps.

Sources:
  1. PSBDMP (keyless) — largest paste dump search
  2. XposedOrNot pastes-analytics (keyless)
  3. Pastes.io scrape
"""
from __future__ import annotations

import re
from urllib.parse import quote

from ..http import Client
from ..models import Finding, ModuleResult


async def paste_leak_intel(client: Client, seed: str) -> ModuleResult:
    email = seed.strip().lower()
    if "@" not in email:
        return ModuleResult(skipped="paste_leak_intel: not an email")

    findings: list[Finding] = []

    # 1. PSBDMP — largest searchable paste dump archive
    try:
        ps = await client.get(
            f"https://psbdmp.ws/api/v3/search/{quote(email)}",
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if ps.status_code == 200:
            try:
                ps_data = ps.json()
            except Exception:
                ps_data = {}
            items = ps_data.get("data", [])
            for item in items[:6]:
                pid = item.get("id", "")
                title = item.get("title", f"Paste {pid}") or f"Paste {pid}"
                ts = item.get("time", "")
                if pid:
                    findings.append(Finding(
                        kind="exposure", source="paste_leak_intel",
                        title=f"PASTE DUMP: {title}",
                        url=f"https://psbdmp.ws/{pid}",
                        snippet=f"Email found in paste: '{title}' — {ts}",
                        evidence="email_keyed", tier=1,
                        data={"class": "exposure", "paste_id": pid,
                              "title": title, "timestamp": ts},
                    ))
    except Exception:
        pass

    # 2. XposedOrNot paste analytics
    try:
        xon = await client.get(
            f"https://api.xposedornot.com/v1/pastes-analytics?Email={quote(email)}",
            headers={"User-Agent": "thousand-eyes-osint/1.0"},
        )
        if xon.status_code == 200:
            try:
                xon_data = xon.json()
            except Exception:
                xon_data = {}
            pastes = xon_data.get("paste_summary", [])
            for p in pastes[:5]:
                title = p.get("title", "Untitled paste")
                link = p.get("link", "")
                source = p.get("source", "")
                if link or title:
                    findings.append(Finding(
                        kind="exposure", source="paste_leak_intel",
                        title=f"PASTE: {title} [{source}]",
                        url=link or "https://api.xposedornot.com",
                        snippet=f"Found in {source} paste: {title}",
                        evidence="email_keyed", tier=1,
                        data={"class": "exposure", "title": title,
                              "source": source, "link": link},
                    ))
    except Exception:
        pass

    # 3. Grep.app — email in public git repos / pastes
    try:
        gp = await client.get(
            f"https://grep.app/api/search?q={quote(email)}&size=5",
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if gp.status_code == 200:
            try:
                gp_data = gp.json()
            except Exception:
                gp_data = {}
            hits = gp_data.get("hits", {}).get("hits", [])
            for h in hits[:4]:
                repo = h.get("repo", {}).get("raw", "")
                filepath = h.get("path", {}).get("raw", "")
                if repo:
                    findings.append(Finding(
                        kind="exposure", source="paste_leak_intel",
                        title=f"CODE EXPOSURE: {repo}/{filepath}",
                        url=f"https://github.com/{repo}/blob/HEAD/{filepath}",
                        snippet=f"Email found in public git repo: {repo} — {filepath}",
                        evidence="email_keyed", tier=1,
                        data={"class": "exposure", "repo": repo, "file": filepath},
                    ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="paste_leak_intel: no paste data for " + email)
    return ModuleResult(findings=findings)
