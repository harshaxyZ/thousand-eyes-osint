"""Rich breach/leak intelligence — shows WHAT was leaked, not just 'you were breached'.

Sources:
  1. XposedOrNot breach-analytics (keyless) — breach names, exposed fields, record counts
  2. EmailRep.io (keyless) — breach flag, profiles, activity
  3. BreachDirectory (keyless free tier) — breach list
"""
from __future__ import annotations

import re
from urllib.parse import quote

from ..http import Client
from ..models import Finding, ModuleResult


async def breach_exposure_intel(client: Client, seed: str) -> ModuleResult:
    email = seed.strip().lower()
    if "@" not in email:
        return ModuleResult(skipped="breach_exposure_intel: not an email")

    findings: list[Finding] = []

    # 1. XposedOrNot — richest free breach data
    try:
        xon = await client.get(
            f"https://api.xposedornot.com/v1/breach-analytics?Email={quote(email)}",
            headers={"User-Agent": "thousand-eyes-osint/1.0"},
        )
        if xon.status_code == 200:
            data = xon.json() if callable(xon.json) else {}
            try:
                data = xon.json()
            except Exception:
                data = {}
            exposed = data.get("ExposedBreaches", {})
            details = exposed.get("breaches_details", [])
            for b in details[:8]:
                name = b.get("breach", "unknown")
                fields = b.get("xposed_data", "")
                records = b.get("xposed_records", 0)
                domain = b.get("domain", "")
                title = f"BREACH: {name} — leaked: {fields}"
                findings.append(Finding(
                    kind="exposure", source="breach_exposure_intel",
                    title=title,
                    url=f"https://xposedornot.com/xposed/{name.lower().replace(' ', '')}",
                    snippet=f"Breach '{name}' exposed [{fields}] — {records:,} records. Domain: {domain}",
                    evidence="email_keyed", tier=1,
                    data={"class": "exposure", "breach": name,
                          "fields": fields, "records": records, "domain": domain},
                ))
            # Paste summary
            paste_sum = data.get("PastesSummary", {})
            cnt = paste_sum.get("cnt", 0)
            if cnt and int(cnt) > 0:
                findings.append(Finding(
                    kind="exposure", source="breach_exposure_intel",
                    title=f"PASTES: email found in {cnt} public paste(s)",
                    url=f"https://xposedornot.com/xposed/{quote(email)}",
                    snippet=f"Email appears in {cnt} paste site dumps (Pastebin, Ghostbin, etc.)",
                    evidence="email_keyed", tier=1,
                    data={"class": "exposure", "paste_count": cnt},
                ))
    except Exception:
        pass

    # 2. EmailRep — breach flag + profile list
    try:
        er = await client.get(
            f"https://emailrep.io/{quote(email)}",
            headers={"User-Agent": "thousand-eyes-osint/1.0"},
        )
        if er.status_code == 200:
            try:
                er_data = er.json()
            except Exception:
                er_data = {}
            details = er_data.get("details", {})
            if details.get("breach"):
                findings.append(Finding(
                    kind="exposure", source="breach_exposure_intel",
                    title="EmailRep: address confirmed in breach data",
                    url=f"https://emailrep.io/{quote(email)}",
                    snippet=(
                        f"EmailRep: breach=true  spam={details.get('spam')}  "
                        f"malicious={details.get('malicious_activity')}  "
                        f"profiles={','.join(details.get('profiles', [])[:6])}"
                    ),
                    evidence="email_keyed", tier=1,
                    data={"class": "exposure", "breach": True,
                          "spam": details.get("spam"),
                          "malicious": details.get("malicious_activity"),
                          "profiles": details.get("profiles", [])},
                ))
    except Exception:
        pass

    # 3. BreachDirectory free tier
    try:
        bd = await client.get(
            f"https://breachdirectory.org/api?func=auto&term={quote(email)}",
            headers={"User-Agent": "thousand-eyes-osint/1.0"},
        )
        if bd.status_code == 200:
            try:
                bd_data = bd.json()
            except Exception:
                bd_data = {}
            found = bd_data.get("found", False) or bd_data.get("result", False)
            sources = bd_data.get("sources", [])
            if found or sources:
                src_str = ", ".join(str(s) for s in sources[:6]) if sources else "unknown"
                findings.append(Finding(
                    kind="exposure", source="breach_exposure_intel",
                    title=f"BreachDirectory: address found in {len(sources)} source(s)",
                    url="https://breachdirectory.org",
                    snippet=f"BreachDirectory confirms exposure. Sources: {src_str}",
                    evidence="email_keyed", tier=1,
                    data={"class": "exposure", "sources": sources},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="breach_exposure_intel: no breach data for " + email)
    return ModuleResult(findings=findings)
