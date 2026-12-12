from __future__ import annotations
import re
from ..http import Client
from ..models import Finding, ModuleResult


async def sports_reference_intel(client: Client, seed: str) -> ModuleResult:
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="sports_reference_intel: no handle")
    findings: list[Finding] = []

    # Lichess stats (already in chess_deep_intel but adding broader sporting)
    # Fide chess rating lookup
    try:
        resp = await client.get(
            f"https://ratings.fide.com/search.phtml?search={handle}",
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if resp.status_code == 200:
            html = resp.text
            m = re.search(r'<td[^>]*>\s*<a[^>]+href="[^"]+player_info[^"]*"[^>]*>\s*([^<]+)</a>', html, re.IGNORECASE)
            if m:
                fide_name = m.group(1).strip()
                if fide_name and len(fide_name) > 2:
                    findings.append(Finding(
                        kind="identity", source="sports_reference_intel",
                        title=f"FIDE: {handle} → {fide_name} (chess rating)",
                        url=f"https://ratings.fide.com/search.phtml?search={handle}",
                        snippet=f"FIDE chess player: {fide_name}",
                        evidence="page_check", tier=1,
                        data={"class": "identity", "platform": "fide", "value": handle, "real_name": fide_name},
                    ))
    except Exception:
        pass

    # Challengermode esports
    try:
        cm_resp = await client.get(
            f"https://challengermode.com/users/{handle}",
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if cm_resp.status_code == 200:
            html2 = cm_resp.text
            m2 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html2, re.IGNORECASE)
            if m2:
                cm_name = re.sub(r'\s*[-–|]\s*Challengermode.*$', '', m2.group(1), flags=re.IGNORECASE).strip()
                if cm_name and len(cm_name) > 2 and "challengermode" not in cm_name.lower():
                    findings.append(Finding(
                        kind="identity", source="sports_reference_intel",
                        title=f"Challengermode: @{handle} → {cm_name}",
                        url=f"https://challengermode.com/users/{handle}",
                        snippet=f"Challengermode esports: name={cm_name}",
                        evidence="page_check", tier=1,
                        data={"class": "identity", "platform": "challengermode", "value": handle, "real_name": cm_name},
                    ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error=f"sports_reference_intel: no data for @{handle}")
    return ModuleResult(findings=findings)
