"""DeHashed breach intelligence — scrape/probe for leaked records tied to an email.

Sources:
  - api.dehashed.com (free tier — limited results, no auth)
  - dehashed.com HTML search — parse breach names and field types from page
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult

_BREACH_NAME_RE = re.compile(r'(?:database|source|breach)["\s:>]+([A-Za-z0-9 _\-\.]+)', re.IGNORECASE)
_FIELD_RE = re.compile(r'(?:fields?|exposed)["\s:>]+([a-z,\s]+)', re.IGNORECASE)


async def dehashed_intel(client: Client, seed: str) -> ModuleResult:
    """DeHashed: query for breached records linked to an email address."""
    email = seed.strip().lower()
    if "@" not in email:
        return ModuleResult(skipped="dehashed_intel: not an email")

    findings: list[Finding] = []
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                      "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Accept": "application/json, text/html, */*",
        "Referer": "https://www.dehashed.com/",
    }

    # 1. DeHashed free API probe (unauthenticated — may return 401 but sometimes leaks count)
    try:
        resp = await client.get(
            f"https://api.dehashed.com/search?query=email%3A{email}&size=5",
            headers={**headers, "Accept": "application/json"},
        )
        if resp.status_code == 200:
            try:
                data = resp.json()
                if isinstance(data, dict):
                    total = data.get("total", 0) or 0
                    entries = data.get("entries") or []
                    if total:
                        findings.append(Finding(
                            kind="exposure", source="dehashed_intel",
                            title=f"DeHashed: {email} — {total} leaked record(s)",
                            url=f"https://www.dehashed.com/search?query={email}",
                            snippet=f"DeHashed API: {total} records found for {email}",
                            evidence="body_named", tier=1,
                            data={"class": "exposure", "total": total, "field": "email"},
                        ))
                    for entry in entries[:5]:
                        if not isinstance(entry, dict):
                            continue
                        db = entry.get("database_name", "")
                        passwd = entry.get("password", "")
                        hashed_p = entry.get("hashed_password", "")
                        username = entry.get("username", "")
                        snippet_parts = []
                        if db:
                            snippet_parts.append(f"db={db}")
                        if username:
                            snippet_parts.append(f"user={username}")
                        if passwd:
                            snippet_parts.append(f"password={passwd[:6]}***")
                        elif hashed_p:
                            snippet_parts.append(f"hash={hashed_p[:20]}…")
                        if snippet_parts:
                            findings.append(Finding(
                                kind="breach", source="dehashed_intel",
                                title=f"DeHashed record: {db or 'unknown db'} — {email}",
                                url=f"https://www.dehashed.com/search?query={email}",
                                snippet=" | ".join(snippet_parts),
                                evidence="body_named", tier=1,
                                data={"class": "breach", "database": db,
                                      "username": username, "has_password": bool(passwd or hashed_p)},
                            ))
            except Exception:
                pass
        elif resp.status_code == 401:
            # Auth required but we know the endpoint exists — note it
            findings.append(Finding(
                kind="exposure", source="dehashed_intel",
                title=f"DeHashed: {email} — API requires auth (records may exist)",
                url=f"https://www.dehashed.com/search?query={email}",
                snippet="DeHashed API returned 401 — email indexed but API key required",
                evidence="handle_only", tier=2,
                data={"class": "exposure", "note": "auth_required"},
            ))
    except Exception:
        pass

    # 2. DeHashed web scrape — HTML search page, parse breach names
    try:
        web_resp = await client.get(
            f"https://www.dehashed.com/search?query={email}",
            headers=headers,
        )
        if web_resp.status_code == 200:
            html = web_resp.text or ""
            # Look for breach/database names in HTML
            breach_names = list(dict.fromkeys(_BREACH_NAME_RE.findall(html)))[:8]
            field_matches = _FIELD_RE.findall(html)

            # Extract count from common patterns
            count_m = re.search(r'(\d[\d,]+)\s+(?:results?|records?|entries?)', html, re.IGNORECASE)
            count_str = count_m.group(1).replace(",", "") if count_m else ""

            if breach_names or count_str:
                snippet = ""
                if count_str:
                    snippet += f"~{count_str} results. "
                if breach_names:
                    snippet += "Sources: " + ", ".join(breach_names[:5])
                findings.append(Finding(
                    kind="exposure", source="dehashed_intel",
                    title=f"DeHashed web: {email} — breach sources found",
                    url=f"https://www.dehashed.com/search?query={email}",
                    snippet=snippet.strip() or "DeHashed: records indexed for this email",
                    evidence="body_named", tier=1,
                    data={"class": "exposure", "breach_names": breach_names,
                          "count": count_str},
                ))
    except Exception:
        pass

    # 3. DeHashed alternative endpoint probe
    try:
        alt_resp = await client.get(
            f"https://dehashed.com/search?query={email}&size=5",
            headers={**headers, "Accept": "application/json"},
        )
        if alt_resp.status_code == 200:
            try:
                alt_data = alt_resp.json()
                if isinstance(alt_data, dict) and alt_data.get("total", 0):
                    total = alt_data.get("total", 0)
                    if not any(f.data.get("total") == total for f in findings):
                        findings.append(Finding(
                            kind="exposure", source="dehashed_intel",
                            title=f"DeHashed alt: {email} — {total} records",
                            url=f"https://www.dehashed.com/search?query={email}",
                            snippet=f"DeHashed alternative endpoint: {total} record(s)",
                            evidence="body_named", tier=1,
                            data={"class": "exposure", "total": total},
                        ))
            except Exception:
                pass
    except Exception:
        pass

    if not findings:
        return ModuleResult(error=f"dehashed_intel: no results for {email}")
    return ModuleResult(findings=findings)
