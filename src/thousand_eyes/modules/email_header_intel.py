from __future__ import annotations
import re
from ..http import Client
from ..models import Finding, ModuleResult


async def email_header_intel(client: Client, seed: str) -> ModuleResult:
    email = seed.strip().lower()
    if "@" not in email:
        return ModuleResult(skipped="email_header_intel: not an email")
    findings: list[Finding] = []
    domain = email.split("@")[1]

    # EmailRep.io — email reputation
    try:
        resp = await client.get(
            f"https://emailrep.io/{email}",
            headers={"User-Agent": "Mozilla/5.0", "Accept": "application/json"},
        )
        if resp.status_code == 200:
            data = resp.json()
            reputation = data.get("reputation", "")
            details = data.get("details", {})
            profiles = details.get("profiles", [])
            first_seen = details.get("first_seen", "")
            last_seen = details.get("last_seen", "")
            malicious_activity = details.get("malicious_activity", False)
            if reputation:
                findings.append(Finding(
                    kind="exposure", source="email_header_intel",
                    title=f"EmailRep: {email} — reputation={reputation}, profiles={len(profiles)}",
                    url=f"https://emailrep.io/{email}",
                    snippet=f"EmailRep: reputation={reputation}, first_seen={first_seen}, profiles={','.join(profiles[:5])}",
                    evidence="email_keyed", tier=1,
                    data={
                        "class": "exposure", "source": "emailrep",
                        "reputation": reputation, "profiles": profiles,
                        "first_seen": first_seen, "last_seen": last_seen,
                        "malicious_activity": malicious_activity,
                    },
                ))
    except Exception:
        pass

    # MXToolbox SPF/DMARC check for domain info
    try:
        mx_resp = await client.get(
            f"https://mxtoolbox.com/SuperTool.aspx?action=mx%3a{domain}&run=toolpage",
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if mx_resp.status_code == 200:
            html = mx_resp.text
            m = re.search(r'(\d+)\s+MX\s+record', html, re.IGNORECASE)
            if m:
                findings.append(Finding(
                    kind="signal", source="email_header_intel",
                    title=f"MXToolbox: {domain} — {m.group(1)} MX record(s)",
                    url=f"https://mxtoolbox.com/SuperTool.aspx?action=mx%3a{domain}",
                    snippet=f"Mail domain {domain}: {m.group(1)} MX records found",
                    evidence="email_keyed", tier=2,
                    data={"class": "signal", "domain": domain, "mx_count": m.group(1)},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error=f"email_header_intel: no data for {email}")
    return ModuleResult(findings=findings)
