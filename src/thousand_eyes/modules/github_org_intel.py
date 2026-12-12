from __future__ import annotations
import re
from ..http import Client
from ..models import Finding, ModuleResult


async def github_org_intel(client: Client, seed: str) -> ModuleResult:
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="github_org_intel: no handle")
    findings: list[Finding] = []

    # GitHub user/org API — public, no key needed
    try:
        resp = await client.get(
            f"https://api.github.com/users/{handle}",
            headers={"User-Agent": "Mozilla/5.0", "Accept": "application/vnd.github+json"},
        )
        if resp.status_code == 200:
            data = resp.json()
            name = data.get("name") or ""
            email = data.get("email") or ""
            company = data.get("company") or ""
            bio = data.get("bio") or ""
            blog = data.get("blog") or ""
            location = data.get("location") or ""
            account_type = data.get("type", "User")

            if name and name.lower() != handle.lower():
                findings.append(Finding(
                    kind="identity", source="github_org_intel",
                    title=f"GitHub API: @{handle} → {name}" + (f" ({company})" if company else ""),
                    url=f"https://github.com/{handle}",
                    snippet=f"GitHub: name={name}, company={company}, location={location}, bio={bio[:80]}",
                    evidence="api_keyed", tier=1,
                    data={
                        "class": "identity", "platform": "github", "value": handle,
                        "real_name": name, "company": company, "location": location,
                        "blog": blog, "bio": bio, "type": account_type,
                    },
                ))
            if email and "@" in email and "noreply" not in email:
                findings.append(Finding(
                    kind="email", source="github_org_intel",
                    title=f"GitHub API: @{handle} public email → {email}",
                    url=f"https://github.com/{handle}",
                    snippet=f"GitHub public email: {email}",
                    evidence="api_keyed", tier=1,
                    data={"class": "email", "value": email},
                    emit_lead={"kind": "email", "value": email},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error=f"github_org_intel: no data for @{handle}")
    return ModuleResult(findings=findings)
