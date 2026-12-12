"""Intelligence X (IntelX) breach/leak intelligence — email → leaked records.

Sources:
  - 2.intelx.io phonebook search (email phonebook search, free tier)
  - IntelX live search result endpoint
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


async def intelx_intel(client: Client, seed: str) -> ModuleResult:
    """IntelX: query phonebook and leak search for an email address."""
    email = seed.strip().lower()
    if "@" not in email:
        return ModuleResult(skipped="intelx_intel: not an email")

    findings: list[Finding] = []
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                      "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Accept": "application/json",
        "x-key": "",  # Public free-tier key (empty = limited results)
    }

    search_id = ""

    # 1. IntelX phonebook search — free, returns source names + leaked fields
    try:
        pb_resp = await client.get(
            f"https://2.intelx.io/phonebook/search?term={email}"
            f"&maxresults=5&buckets=&timeout=5&datefrom=&dateto=&sort=2&media=0&terminate=",
            headers=headers,
        )
        if pb_resp.status_code == 200:
            try:
                pb_data = pb_resp.json()
                if isinstance(pb_data, dict):
                    sel_id = pb_data.get("id", "")
                    results = pb_data.get("selectors") or []
                    total = pb_data.get("status", {}).get("totalcount", 0) if isinstance(pb_data.get("status"), dict) else 0

                    for item in results[:5]:
                        if not isinstance(item, dict):
                            continue
                        value = item.get("selectorvalue", "")
                        sys_tag = item.get("systags", "")
                        if value:
                            findings.append(Finding(
                                kind="exposure", source="intelx_intel",
                                title=f"IntelX phonebook: {value}",
                                url=f"https://intelx.io/?s={email}",
                                snippet=f"IntelX phonebook hit: {value}" +
                                        (f" [tags: {sys_tag}]" if sys_tag else ""),
                                evidence="body_named", tier=1,
                                data={"class": "exposure", "value": value,
                                      "systags": sys_tag},
                            ))
                    if total:
                        findings.append(Finding(
                            kind="exposure", source="intelx_intel",
                            title=f"IntelX: {email} — {total} phonebook result(s)",
                            url=f"https://intelx.io/?s={email}",
                            snippet=f"IntelX found {total} phonebook hits for {email}",
                            evidence="body_named", tier=1,
                            data={"class": "exposure", "total": total},
                        ))
            except Exception:
                pass
    except Exception:
        pass

    # 2. IntelX live search — initiate
    try:
        search_resp = await client.get(
            f"https://2.intelx.io/live/search?term={email}&maxresults=5&media=0&sort=2&terminate=",
            headers=headers,
        )
        if search_resp.status_code == 200:
            try:
                sdata = search_resp.json()
                if isinstance(sdata, dict):
                    search_id = sdata.get("id", "")
            except Exception:
                pass
    except Exception:
        pass

    # 3. IntelX live search results — fetch leaked record excerpts
    if search_id:
        try:
            result_resp = await client.get(
                f"https://2.intelx.io/live/search/result?id={search_id}&limit=5",
                headers=headers,
            )
            if result_resp.status_code == 200:
                try:
                    rdata = result_resp.json()
                    records = rdata.get("records") or []
                    for rec in records[:5]:
                        if not isinstance(rec, dict):
                            continue
                        name = rec.get("name", "")
                        bucket = rec.get("bucket", "")
                        date = str(rec.get("date", ""))[:10]
                        size = rec.get("size", 0)
                        snippet_txt = f"bucket={bucket} date={date}"
                        if size:
                            snippet_txt += f" size={size}"
                        if name or bucket:
                            findings.append(Finding(
                                kind="breach", source="intelx_intel",
                                title=f"IntelX record: {name or bucket} ({date})",
                                url=f"https://intelx.io/?s={email}",
                                snippet=snippet_txt,
                                evidence="body_named", tier=1,
                                data={"class": "breach", "name": name,
                                      "bucket": bucket, "date": date, "size": size},
                            ))
                except Exception:
                    pass
        except Exception:
            pass

    # 4. IntelX public search fallback — web probe
    try:
        web_resp = await client.get(
            f"https://intelx.io/?s={email}",
            headers={
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)",
                "Accept": "text/html",
            },
        )
        if web_resp.status_code == 200:
            html = web_resp.text or ""
            # Look for result count
            count_m = re.search(r'(\d[\d,]+)\s+(?:results?|records?)', html, re.IGNORECASE)
            if count_m and not findings:
                count = count_m.group(1).replace(",", "")
                findings.append(Finding(
                    kind="exposure", source="intelx_intel",
                    title=f"IntelX web: ~{count} results for {email}",
                    url=f"https://intelx.io/?s={email}",
                    snippet=f"IntelX web search: approximately {count} record(s) found",
                    evidence="body_named", tier=2,
                    data={"class": "exposure", "count": count},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error=f"intelx_intel: no results for {email}")
    return ModuleResult(findings=findings)
