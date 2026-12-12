from __future__ import annotations
import re

from ..http import Client
from ..models import Finding, ModuleResult


async def darkweb_surface_intel(client: Client, seed: str) -> ModuleResult:
    email = seed.strip().lower()
    if "@" not in email:
        return ModuleResult(skipped="darkweb_surface_intel: not an email")
    findings: list[Finding] = []

    # IntelligenceX free tier search
    try:
        r = await client.get(
            f"https://2.intelx.io/poseidon/search?term={email}&maxresults=5&timeout=5",
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if r and r.status_code == 200:
            data = r.json() if hasattr(r, "json") else {}
            if isinstance(data, dict):
                records = data.get("records", data.get("results", []))
                if records:
                    count = len(records)
                    findings.append(Finding(
                        kind="exposure",
                        source="darkweb_surface_intel",
                        title=f"DARK WEB INDICATOR: IntelligenceX — {count} record(s)",
                        url=f"https://intelx.io/?s={email}",
                        snippet=f"IntelligenceX found {count} record(s) for {email}",
                        evidence="email_keyed",
                        tier=1,
                        data={"class": "exposure", "source": "intelx", "count": count},
                    ))
    except Exception:
        pass

    # BreachDirectory public search
    try:
        r = await client.get(
            f"https://breachdirectory.org/?query={email}",
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if r and r.status_code == 200:
            html = r.text if hasattr(r, "text") else ""
            # Look for result count indicators
            m = re.search(r"(\d+)\s+result", html, re.IGNORECASE)
            if m:
                count = int(m.group(1))
                findings.append(Finding(
                    kind="exposure",
                    source="darkweb_surface_intel",
                    title=f"DARK WEB INDICATOR: BreachDirectory — {count} result(s)",
                    url=f"https://breachdirectory.org/?query={email}",
                    snippet=f"BreachDirectory found {count} result(s) for {email}",
                    evidence="email_keyed",
                    tier=1,
                    data={"class": "exposure", "source": "breachdirectory", "count": count},
                ))
            elif "found" in html.lower() and "breach" in html.lower():
                findings.append(Finding(
                    kind="exposure",
                    source="darkweb_surface_intel",
                    title="DARK WEB INDICATOR: BreachDirectory — exposure detected",
                    url=f"https://breachdirectory.org/?query={email}",
                    snippet=f"BreachDirectory shows exposure indicators for {email}",
                    evidence="email_keyed",
                    tier=1,
                    data={"class": "exposure", "source": "breachdirectory"},
                ))
    except Exception:
        pass

    # DeHashed public preview (scrape, no key)
    try:
        r = await client.get(
            f"https://dehashed.com/search?query={email}&size=1",
            headers={"User-Agent": "Mozilla/5.0", "Accept": "application/json"},
        )
        if r and r.status_code == 200:
            html = r.text if hasattr(r, "text") else ""
            m = re.search(r"(\d[\d,]+)\s+result", html, re.IGNORECASE)
            count_str = m.group(1).replace(",", "") if m else None
            if count_str:
                count = int(count_str)
                findings.append(Finding(
                    kind="exposure",
                    source="darkweb_surface_intel",
                    title=f"DARK WEB INDICATOR: DeHashed — {count:,} record(s)",
                    url=f"https://dehashed.com/search?query={email}",
                    snippet=f"DeHashed found {count:,} records for {email} in breach databases",
                    evidence="email_keyed",
                    tier=1,
                    data={"class": "exposure", "source": "dehashed", "count": count},
                ))
    except Exception:
        pass

    # LeakCheck public API (keyless limited)
    try:
        r = await client.get(
            f"https://leakcheck.io/api/public?check={email}",
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if r and r.status_code == 200:
            data = r.json() if hasattr(r, "json") else {}
            if isinstance(data, dict) and data.get("found"):
                sources = data.get("sources", [])
                count = len(sources)
                findings.append(Finding(
                    kind="exposure",
                    source="darkweb_surface_intel",
                    title=f"DARK WEB INDICATOR: LeakCheck — {count} source(s)",
                    url=f"https://leakcheck.io/?query={email}",
                    snippet=f"LeakCheck found {email} in {count} breach source(s): {', '.join(str(s) for s in sources[:5])}",
                    evidence="email_keyed",
                    tier=1,
                    data={"class": "exposure", "source": "leakcheck", "count": count, "sources": sources},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error=f"darkweb_surface_intel: no dark web indicators for {email}")
    return ModuleResult(findings=findings)
