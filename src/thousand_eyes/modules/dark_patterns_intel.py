"""Surface-web dark pattern data — clear-web OSINT for leaked/exposed data.

Sources:
  1. IntelligenceX public search (keyless free tier)
  2. Phonebook.cz — associated emails/domains
  3. Grep.app — email in public code
  4. LeakPeek public endpoint
"""
from __future__ import annotations

import re
from urllib.parse import quote

from ..http import Client
from ..models import Finding, ModuleResult


async def dark_patterns_intel(client: Client, seed: str) -> ModuleResult:
    email = seed.strip().lower()
    if "@" not in email:
        return ModuleResult(skipped="dark_patterns_intel: not an email")

    findings: list[Finding] = []
    domain = email.split("@")[-1] if "@" in email else ""
    local = email.split("@")[0] if "@" in email else email

    # 1. IntelligenceX public search
    try:
        # Start search
        ix_start = await client.get(
            "https://2.intelx.io/intelligent/search",
            params={"term": email, "maxresults": 5, "media": 0, "sort": 4},
            headers={"User-Agent": "Mozilla/5.0", "x-key": "null"},
        )
        if ix_start.status_code == 200:
            try:
                ix_data = ix_start.json()
            except Exception:
                ix_data = {}
            sid = ix_data.get("id", "")
            if sid:
                # Fetch results
                ix_res = await client.get(
                    f"https://2.intelx.io/intelligent/search/result?id={sid}&limit=5",
                    headers={"User-Agent": "Mozilla/5.0", "x-key": "null"},
                )
                if ix_res.status_code == 200:
                    try:
                        results = ix_res.json()
                    except Exception:
                        results = {}
                    records = results.get("records", [])
                    if records:
                        findings.append(Finding(
                            kind="exposure", source="dark_patterns_intel",
                            title=f"IntelligenceX: {len(records)} record(s) indexed",
                            url=f"https://intelx.io/?s={quote(email)}",
                            snippet=f"IntelligenceX found {len(records)} result(s) for {email} in dark/clear web archives",
                            evidence="email_keyed", tier=1,
                            data={"class": "exposure", "count": len(records), "source": "intelx"},
                        ))
    except Exception:
        pass

    # 2. Phonebook.cz — pivot on email prefix → find other emails/domains
    try:
        pb = await client.get(
            f"https://phonebook.cz/api/v1/search?q={quote(local)}&type=email",
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if pb.status_code == 200:
            try:
                pb_data = pb.json()
            except Exception:
                pb_data = {}
            results = pb_data.get("data", []) if isinstance(pb_data, dict) else pb_data
            if isinstance(results, list) and results:
                emails_found = [r for r in results[:8] if isinstance(r, str) and "@" in r and r.lower() != email]
                if emails_found:
                    findings.append(Finding(
                        kind="exposure", source="dark_patterns_intel",
                        title=f"Phonebook.cz: {len(emails_found)} associated email(s)",
                        url=f"https://phonebook.cz/?q={quote(local)}",
                        snippet=f"Associated emails: {', '.join(emails_found[:5])}",
                        evidence="email_keyed", tier=1,
                        data={"class": "exposure", "emails": emails_found},
                    ))
    except Exception:
        pass

    # 3. LeakPeek public — fast leak check
    try:
        lp = await client.get(
            f"https://leakpeek.com/api/search?q={quote(email)}",
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if lp.status_code == 200:
            try:
                lp_data = lp.json()
            except Exception:
                lp_data = {}
            items = lp_data.get("data", []) if isinstance(lp_data, dict) else []
            for item in items[:4]:
                src = item.get("source", "unknown")
                line = item.get("line", "")
                # Mask any password-like data — only show metadata
                safe_line = re.sub(r':[^\s:]{6,}$', ':[REDACTED]', str(line))
                findings.append(Finding(
                    kind="exposure", source="dark_patterns_intel",
                    title=f"LEAK: found in '{src}' database",
                    url="https://leakpeek.com",
                    snippet=f"Leaked record from '{src}': {safe_line[:120]}",
                    evidence="email_keyed", tier=1,
                    data={"class": "exposure", "source": src},
                ))
    except Exception:
        pass

    # 4. Hudson Rock cybercrime intelligence
    try:
        hr = await client.get(
            f"https://cavalier.hudsonrock.com/api/json/v2/osint-tools/search-by-email?email={quote(email)}",
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if hr.status_code == 200:
            try:
                hr_data = hr.json()
            except Exception:
                hr_data = {}
            stealers = hr_data.get("stealers", [])
            if stealers:
                for s in stealers[:3]:
                    date = s.get("date_uploaded", "")
                    computer = s.get("computer_name", "")
                    country = s.get("country", "")
                    findings.append(Finding(
                        kind="exposure", source="dark_patterns_intel",
                        title=f"INFOSTEALER: credentials stolen ({country}, {date})",
                        url="https://hudsonrock.com",
                        snippet=(
                            f"Infostealer log — computer: {computer}, "
                            f"country: {country}, date: {date}. "
                            "Credentials may be in criminal hands."
                        ),
                        evidence="email_keyed", tier=1,
                        data={"class": "exposure", "type": "infostealer",
                              "country": country, "date": date},
                    ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="dark_patterns_intel: no dark-pattern data for " + email)
    return ModuleResult(findings=findings)
