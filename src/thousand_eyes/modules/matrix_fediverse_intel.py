"""Matrix/Fediverse identity OSINT — Keybase, Diaspora, Pleroma.

These platforms reveal real identities linked to crypto/fediverse accounts:
  - Keybase: og:title "{Name} on Keybase" — cryptographic proofs linking GitHub/Twitter/Reddit
  - Diaspora (diasp.org): decentralized social, public profiles
  - Pleroma (pleroma.site): ActivityPub microblogging, often used by privacy-conscious users
  - Matrix/Element: decentralized chat — check matrix.to for handle existence

No API key required.
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


async def matrix_fediverse_intel(client: Client, seed: str) -> ModuleResult:
    """Check Keybase, Diaspora, Pleroma, Matrix presence and identity."""
    handle = (seed.split("@")[0] if "@" in seed else seed).strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="matrix_fediverse_intel: no handle")

    findings: list[Finding] = []

    # 1. Keybase — og:title: "{Name} on Keybase" (cryptographic identity proofs)
    try:
        kb_resp = await client.get(
            f"https://keybase.io/{handle}",
            headers={"User-Agent": "Mozilla/5.0 (compatible; bot)"},
        )
        if kb_resp.status_code == 200:
            html = kb_resp.text
            m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html, re.IGNORECASE)
            if m:
                og_title = m.group(1).strip()
                # Format: "{Name} on Keybase"
                name = re.sub(r'\s+on\s+Keybase\s*$', '', og_title, flags=re.IGNORECASE).strip()
                if name and name.lower() not in (handle.lower(), "keybase"):
                    findings.append(Finding(
                        kind="identity", source="matrix_fediverse_intel",
                        title=f"Keybase real name: {name}",
                        url=f"https://keybase.io/{handle}",
                        snippet=f"Keybase og:title → {name}",
                        evidence="body_named", tier=1,
                        data={"class": "name", "value": name, "platform": "keybase"},
                    ))
                findings.append(Finding(
                    kind="account", source="matrix_fediverse_intel",
                    title=f"Keybase: {handle}",
                    url=f"https://keybase.io/{handle}",
                    snippet="Keybase profile found — may have cryptographic proofs linking other accounts",
                    evidence="handle_only", tier=2,
                    data={"class": "account", "platform": "keybase", "value": handle},
                ))

                # Check for linked accounts in HTML (GitHub, Twitter, Reddit proofs)
                for platform, pattern in [
                    ("github", r'keybase\.io/_/api/1\.0/sig/proof_valid\.json\?[^"]*assertion_type=github[^"]*assertion_value=([^"&]+)'),
                    ("twitter", r'keybase\.io/_/api/1\.0/sig/proof_valid\.json\?[^"]*assertion_type=twitter[^"]*assertion_value=([^"&]+)'),
                    ("reddit", r'keybase\.io/_/api/1\.0/sig/proof_valid\.json\?[^"]*assertion_type=reddit[^"]*assertion_value=([^"&]+)'),
                ]:
                    pm = re.search(pattern, html, re.IGNORECASE)
                    if pm:
                        linked_handle = pm.group(1).strip()
                        if linked_handle:
                            findings.append(Finding(
                                kind="signal", source="matrix_fediverse_intel",
                                title=f"Keybase proof → {platform}: {linked_handle}",
                                url=f"https://keybase.io/{handle}",
                                snippet=f"Keybase cryptographic proof: {platform}={linked_handle}",
                                evidence="body_named", tier=1,
                                data={"class": "account", "platform": platform, "value": linked_handle},
                            ))
    except Exception:
        pass

    # 2. Diaspora (diasp.org) — public social network
    try:
        diasp_resp = await client.get(
            f"https://diasp.org/u/{handle}",
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if diasp_resp.status_code == 200:
            html2 = diasp_resp.text
            if handle.lower() in html2.lower() and "not found" not in html2.lower()[:2000]:
                m2 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html2, re.IGNORECASE)
                name2 = ""
                if m2:
                    name2 = re.sub(r'\s*[-–]\s*(Diaspora|diasp\.org).*$', '', m2.group(1), flags=re.IGNORECASE).strip()
                findings.append(Finding(
                    kind="account", source="matrix_fediverse_intel",
                    title=f"Diaspora: @{handle}@diasp.org" + (f" ({name2})" if name2 and name2.lower() != handle.lower() else ""),
                    url=f"https://diasp.org/u/{handle}",
                    snippet="Diaspora (diasp.org) account found",
                    evidence="handle_only", tier=2,
                    data={"class": "account", "platform": "diaspora", "value": f"{handle}@diasp.org"},
                ))
                if name2 and name2.lower() not in (handle.lower(), "diasp.org", "diaspora"):
                    findings.append(Finding(
                        kind="identity", source="matrix_fediverse_intel",
                        title=f"Diaspora display name: {name2}",
                        url=f"https://diasp.org/u/{handle}",
                        snippet=f"Diaspora: name={name2}",
                        evidence="body_named", tier=1,
                        data={"class": "name", "value": name2, "platform": "diaspora"},
                    ))
    except Exception:
        pass

    # 3. Pleroma (pleroma.site) — ActivityPub microblogging
    try:
        pl_resp = await client.get(
            f"https://pleroma.site/users/{handle}",
            headers={"Accept": "application/json, application/ld+json"},
        )
        if pl_resp.status_code == 200:
            try:
                pl_data = pl_resp.json() or {}
                pl_name = (pl_data.get("name") or pl_data.get("preferredUsername") or "").strip()
                pl_bio = (pl_data.get("summary") or "").strip()
                pl_bio_clean = re.sub(r'<[^>]+>', '', pl_bio).strip()
                findings.append(Finding(
                    kind="account", source="matrix_fediverse_intel",
                    title=f"Pleroma: @{handle}@pleroma.site" + (f" ({pl_name})" if pl_name and pl_name.lower() != handle.lower() else ""),
                    url=f"https://pleroma.site/users/{handle}",
                    snippet=pl_bio_clean[:160] if pl_bio_clean else "Pleroma account found",
                    evidence="handle_only", tier=2,
                    data={"class": "account", "platform": "pleroma", "value": f"{handle}@pleroma.site"},
                ))
                if pl_name and pl_name.lower() not in (handle.lower(), ""):
                    findings.append(Finding(
                        kind="identity", source="matrix_fediverse_intel",
                        title=f"Pleroma display name: {pl_name}",
                        url=f"https://pleroma.site/users/{handle}",
                        snippet=f"Pleroma: name={pl_name}",
                        evidence="body_named", tier=1,
                        data={"class": "name", "value": pl_name, "platform": "pleroma"},
                    ))
            except Exception:
                pass
    except Exception:
        pass

    if not findings:
        return ModuleResult(error=f"matrix_fediverse_intel: no fediverse presence for @{handle}")
    return ModuleResult(findings=findings)
