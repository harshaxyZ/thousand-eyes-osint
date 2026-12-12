from __future__ import annotations
import re
from ..http import Client
from ..models import Finding, ModuleResult


async def language_learning_intel(client: Client, seed: str) -> ModuleResult:
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="language_learning_intel: no handle")
    findings: list[Finding] = []

    # Duolingo JSON API
    try:
        dl_resp = await client.get(
            f"https://www.duolingo.com/2017-06-30/users?username={handle}",
            headers={"User-Agent": "Mozilla/5.0", "Accept": "application/json"},
        )
        if dl_resp.status_code == 200:
            dl_data = dl_resp.json()
            users = dl_data.get("users", [])
            if users:
                user = users[0]
                fullname = user.get("fullname") or user.get("name") or ""
                streak = user.get("streak", 0)
                if fullname and fullname.lower() != handle.lower() and len(fullname) > 2:
                    findings.append(Finding(
                        kind="identity", source="language_learning_intel",
                        title=f"Duolingo: @{handle} → {fullname} (streak: {streak})",
                        url=f"https://www.duolingo.com/profile/{handle}",
                        snippet=f"Duolingo: name={fullname}, streak={streak}",
                        evidence="api_keyed", tier=1,
                        data={"class": "identity", "platform": "duolingo", "value": handle,
                              "real_name": fullname, "streak": streak},
                    ))
    except Exception:
        pass

    # Memrise
    try:
        mem_resp = await client.get(
            f"https://app.memrise.com/user/{handle}/",
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if mem_resp.status_code == 200:
            html = mem_resp.text
            m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html, re.IGNORECASE)
            if m:
                name = re.sub(r'\s*[-–|]\s*Memrise.*$', '', m.group(1), flags=re.IGNORECASE).strip()
                if name and len(name) > 2 and "memrise" not in name.lower():
                    findings.append(Finding(
                        kind="identity", source="language_learning_intel",
                        title=f"Memrise: @{handle} → {name}",
                        url=f"https://app.memrise.com/user/{handle}/",
                        snippet=f"Memrise: name={name}",
                        evidence="page_check", tier=1,
                        data={"class": "identity", "platform": "memrise", "value": handle, "real_name": name},
                    ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error=f"language_learning_intel: no data for @{handle}")
    return ModuleResult(findings=findings)
