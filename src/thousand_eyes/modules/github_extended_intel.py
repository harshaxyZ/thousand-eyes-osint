from __future__ import annotations
import re
from ..http import Client
from ..models import Finding, ModuleResult


async def github_extended_intel(client: Client, seed: str) -> ModuleResult:
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="github_extended_intel: no handle")
    findings: list[Finding] = []

    # GitHub contributions calendar — count of commits/contributions
    try:
        resp = await client.get(
            f"https://github.com/{handle}",
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if resp.status_code == 200:
            html = resp.text
            # Try to extract real name from profile
            m = re.search(r'itemprop="name"[^>]*>\s*([^<]+)\s*<', html, re.IGNORECASE)
            if m:
                real_name = m.group(1).strip()
                if real_name and real_name.lower() != handle.lower() and len(real_name) > 2:
                    findings.append(Finding(
                        kind="identity", source="github_extended_intel",
                        title=f"GitHub profile: @{handle} → {real_name}",
                        url=f"https://github.com/{handle}",
                        snippet=f"GitHub: real_name={real_name}",
                        evidence="page_check", tier=1,
                        data={"class": "identity", "platform": "github", "value": handle, "real_name": real_name},
                    ))
            # Also check for email in bio
            em = re.search(r'[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}', html)
            if em:
                email = em.group(0)
                if handle.lower() not in email.lower() and "github" not in email.lower():
                    findings.append(Finding(
                        kind="email", source="github_extended_intel",
                        title=f"GitHub: @{handle} email → {email}",
                        url=f"https://github.com/{handle}",
                        snippet=f"GitHub public email: {email}",
                        evidence="page_check", tier=1,
                        data={"class": "email", "value": email},
                        emit_lead={"kind": "email", "value": email},
                    ))
    except Exception:
        pass

    # GitHub public events API — find real name from push events
    try:
        ev_resp = await client.get(
            f"https://api.github.com/users/{handle}/events/public?per_page=5",
            headers={"User-Agent": "Mozilla/5.0", "Accept": "application/vnd.github+json"},
        )
        if ev_resp.status_code == 200:
            events = ev_resp.json()
            for event in events:
                commits = (event.get("payload") or {}).get("commits", [])
                for commit in commits:
                    author = commit.get("author") or {}
                    name = author.get("name", "")
                    email = author.get("email", "")
                    if name and name.lower() != handle.lower() and not any(w in name.lower() for w in ["bot", "action", "noreply"]):
                        findings.append(Finding(
                            kind="identity", source="github_extended_intel",
                            title=f"GitHub commits: @{handle} → {name}",
                            url=f"https://github.com/{handle}",
                            snippet=f"Git commit author name: {name}" + (f", email: {email}" if email and "@" in email and "noreply" not in email else ""),
                            evidence="api_keyed", tier=1,
                            data={"class": "identity", "platform": "github", "value": handle, "real_name": name, "commit_email": email},
                        ))
                        if email and "@" in email and "noreply" not in email and "github" not in email:
                            findings.append(Finding(
                                kind="email", source="github_extended_intel",
                                title=f"GitHub commit email: @{handle} → {email}",
                                url=f"https://github.com/{handle}",
                                snippet=f"Git commit email leaked: {email}",
                                evidence="api_keyed", tier=1,
                                data={"class": "email", "value": email},
                                emit_lead={"kind": "email", "value": email},
                            ))
                        break
                if findings:
                    break
    except Exception:
        pass

    if not findings:
        return ModuleResult(error=f"github_extended_intel: no data for @{handle}")
    return ModuleResult(findings=findings)
