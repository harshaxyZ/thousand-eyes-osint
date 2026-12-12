from __future__ import annotations
import re
from ..http import Client
from ..models import Finding, ModuleResult


async def finance_investing_intel(client: Client, seed: str) -> ModuleResult:
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="finance_investing_intel: no handle")
    findings: list[Finding] = []

    # Seeking Alpha
    try:
        resp = await client.get(
            f"https://seekingalpha.com/user/{handle}/comments",
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if resp.status_code == 200:
            html = resp.text
            m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html, re.IGNORECASE)
            if m:
                name = re.sub(r'\s*[-–|]\s*Seeking Alpha.*$', '', m.group(1), flags=re.IGNORECASE).strip()
                if name and len(name) > 2 and "seeking" not in name.lower():
                    findings.append(Finding(
                        kind="identity", source="finance_investing_intel",
                        title=f"Seeking Alpha: @{handle} → {name}",
                        url=f"https://seekingalpha.com/user/{handle}/comments",
                        snippet=f"Seeking Alpha: name={name}",
                        evidence="page_check", tier=1,
                        data={"class": "identity", "platform": "seekingalpha", "value": handle, "real_name": name},
                    ))
    except Exception:
        pass

    # StockTwits
    try:
        st_resp = await client.get(
            f"https://api.stocktwits.com/api/2/users/show.json?username={handle}",
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if st_resp.status_code == 200:
            st_data = st_resp.json()
            user = st_data.get("user", {})
            st_name = user.get("name") or user.get("username") or ""
            if st_name and st_name.lower() != handle.lower() and len(st_name) > 2:
                findings.append(Finding(
                    kind="identity", source="finance_investing_intel",
                    title=f"StockTwits: @{handle} → {st_name}",
                    url=f"https://stocktwits.com/{handle}",
                    snippet=f"StockTwits: name={st_name}",
                    evidence="api_keyed", tier=1,
                    data={"class": "identity", "platform": "stocktwits", "value": handle, "real_name": st_name},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error=f"finance_investing_intel: no data for @{handle}")
    return ModuleResult(findings=findings)
