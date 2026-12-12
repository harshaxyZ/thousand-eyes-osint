"""BreachDirectory breach intelligence — email → leaked passwords and hashes.

Sources:
  - breachdirectory.org public API (free tier)
  - api.breachdirectory.org alternative endpoint
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


async def breachdirectory_intel(client: Client, seed: str) -> ModuleResult:
    """BreachDirectory: check email for leaked passwords and breach sources."""
    email = seed.strip().lower()
    if "@" not in email:
        return ModuleResult(skipped="breachdirectory_intel: not an email")

    findings: list[Finding] = []
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                      "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Accept": "application/json, text/html",
        "Origin": "https://breachdirectory.org",
        "Referer": "https://breachdirectory.org/",
    }

    # 1. BreachDirectory main API
    try:
        resp = await client.get(
            f"https://breachdirectory.org/api?func=auto&term={email}",
            headers=headers,
        )
        if resp.status_code == 200:
            try:
                data = resp.json()
                if isinstance(data, dict):
                    success = data.get("success", False)
                    result = data.get("result") or []
                    found = data.get("found", 0) or len(result)

                    if found or result:
                        findings.append(Finding(
                            kind="exposure", source="breachdirectory_intel",
                            title=f"BreachDirectory: {email} — {found} leaked record(s)",
                            url=f"https://breachdirectory.org/?query={email}",
                            snippet=f"BreachDirectory: {found} record(s) found for {email}",
                            evidence="body_named", tier=1,
                            data={"class": "exposure", "found": found},
                        ))

                    for entry in (result if isinstance(result, list) else [])[:5]:
                        if not isinstance(entry, dict):
                            continue
                        source = entry.get("sources", entry.get("source", ""))
                        password = entry.get("password", "")
                        sha1 = entry.get("sha1", "")
                        hash_val = entry.get("hash", "")
                        hash_type = entry.get("hash_type", entry.get("type", ""))
                        has_pass = entry.get("has_password", False)

                        snippet_parts = []
                        if source:
                            if isinstance(source, list):
                                snippet_parts.append("sources=" + ", ".join(source[:3]))
                            else:
                                snippet_parts.append(f"source={source}")
                        if password:
                            snippet_parts.append(f"password={password[:4]}****")
                        elif sha1:
                            snippet_parts.append(f"sha1={sha1[:20]}…")
                        elif hash_val:
                            snippet_parts.append(f"hash={hash_val[:20]}… ({hash_type})")
                        elif has_pass:
                            snippet_parts.append("password=<hidden>")

                        if snippet_parts:
                            src_name = (source[0] if isinstance(source, list) else source) or "unknown"
                            findings.append(Finding(
                                kind="breach", source="breachdirectory_intel",
                                title=f"BreachDirectory: {src_name} — {email}",
                                url=f"https://breachdirectory.org/?query={email}",
                                snippet=" | ".join(snippet_parts),
                                evidence="body_named", tier=1,
                                data={"class": "breach", "source": src_name,
                                      "has_password": bool(password or has_pass),
                                      "hash_type": hash_type},
                            ))
            except Exception:
                pass
    except Exception:
        pass

    # 2. Alternative API endpoint
    try:
        alt_resp = await client.get(
            f"https://api.breachdirectory.org/?func=auto&term={email}",
            headers=headers,
        )
        if alt_resp.status_code == 200:
            try:
                alt_data = alt_resp.json()
                if isinstance(alt_data, dict) and alt_data.get("found", 0) and not findings:
                    found = alt_data.get("found", 0)
                    findings.append(Finding(
                        kind="exposure", source="breachdirectory_intel",
                        title=f"BreachDirectory API: {email} — {found} record(s)",
                        url=f"https://breachdirectory.org/?query={email}",
                        snippet=f"BreachDirectory alt API: {found} record(s) found",
                        evidence="body_named", tier=1,
                        data={"class": "exposure", "found": found},
                    ))
            except Exception:
                pass
    except Exception:
        pass

    # 3. Web page probe — parse HTML for result indicators
    try:
        web_resp = await client.get(
            f"https://breachdirectory.org/?query={email}",
            headers={**headers, "Accept": "text/html"},
        )
        if web_resp.status_code == 200 and not findings:
            html = web_resp.text or ""
            count_m = re.search(r'(\d+)\s+(?:results?|records?|breaches?)', html, re.IGNORECASE)
            if count_m:
                count = count_m.group(1)
                findings.append(Finding(
                    kind="exposure", source="breachdirectory_intel",
                    title=f"BreachDirectory web: {count} result(s) for {email}",
                    url=f"https://breachdirectory.org/?query={email}",
                    snippet=f"BreachDirectory web found ~{count} records for {email}",
                    evidence="body_named", tier=2,
                    data={"class": "exposure", "count": count},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error=f"breachdirectory_intel: no results for {email}")
    return ModuleResult(findings=findings)
