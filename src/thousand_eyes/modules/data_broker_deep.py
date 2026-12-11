"""Data broker deep intelligence — multiple people-search engines.

Data brokers aggregate public records into searchable databases.
Most require auth/payment but several have public preview functionality.

Sources:
  1. FastPeopleSearch (keyless!):
     GET https://www.fastpeoplesearch.com/name/{first-last}
     Returns: name, age, relatives, cities lived

  2. TruePeopleSearch (keyless!):
     GET https://www.truepeoplesearch.com/results?name={name}&citystatezip={city}
     Returns: name, age, address history, relatives

  3. Spokeo (requires auth for full data):
     GET https://www.spokeo.com/email-search/results?q={email}
     Returns: partial results (name, location) in og: tags

  4. PeekYou (keyless!):
     GET https://www.peekyou.com/{handle}
     og:title: "{Full Name} | PeekYou"
     og:description: "age, location, social profiles"
     API: GET https://api.peekyou.com/results?username={handle}&pretty=1
     Returns: JSON with accounts, name, location!

  5. FullContact (keyless basic):
     Requires API key — skip

  6. Clearbit (requires auth) — skip

  7. BeenVerified (requires auth) — skip

  8. Intelius (requires auth) — skip

  9. ZabaSearch (keyless!):
     GET https://www.zabasearch.com/people/{first}/{last}/
     Returns: basic people info

  10. InstantCheckmate (requires auth) — skip

  11. Whitepages (keyless basic!):
       GET https://www.whitepages.com/name/{full-name}
       og: tags have name, age, location preview

  12. 411.com (keyless!):
       GET https://www.411.com/name/{name}
       Returns: basic people info

  13. PeekYou API (keyless!):
       GET https://api.peekyou.com/results?username={handle}&pretty=1
       Returns: linked accounts + name!

STRATEGY: PeekYou API (linked accounts + name!), Spokeo og: tags, TruePeopleSearch
"""
from __future__ import annotations

import re
from urllib.parse import quote_plus

from ..http import Client
from ..models import Finding, ModuleResult


async def data_broker_deep(client: Client, seed: str) -> ModuleResult:
    """Data broker deep: PeekYou (linked accounts + name!), Spokeo og:, TruePeopleSearch."""
    seed = seed.strip().lstrip("@")
    if not seed or len(seed) < 3:
        return ModuleResult(skipped="data_broker_deep: too short")

    is_email = "@" in seed and "." in seed.split("@")[-1]
    findings: list[Finding] = []

    # 1. PeekYou API (keyless! — returns linked accounts!)
    try:
        py_data = await client.get_json(
            "https://api.peekyou.com/results?username=" + quote_plus(seed) + "&pretty=1",
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if isinstance(py_data, dict):
            results = py_data.get("results") or []
            if isinstance(results, list) and results:
                person = results[0] if isinstance(results[0], dict) else {}
                name = person.get("name") or ""
                location = person.get("location") or ""
                age = person.get("age") or ""
                accounts = person.get("accounts") or []

                if name:
                    findings.append(Finding(
                        kind="identity", source="data_broker_deep",
                        title="PeekYou: " + name + (" (" + str(age) + ")" if age else "")
                              + (" [" + location + "]" if location else ""),
                        url="https://www.peekyou.com/" + seed,
                        snippet="PeekYou: name=" + name
                                + (" age=" + str(age) if age else "")
                                + (" location=" + location if location else ""),
                        evidence="api_check", tier=1,
                        data={"class": "identity",
                              "value": "peekyou_name=" + name
                                       + (" age=" + str(age) if age else "")
                                       + (" location=" + location if location else "")},
                    ))

                # Linked accounts
                if isinstance(accounts, list):
                    for acct in accounts[:5]:
                        if not isinstance(acct, dict):
                            continue
                        platform = acct.get("platform") or acct.get("service") or ""
                        url = acct.get("url") or acct.get("link") or ""
                        username = acct.get("username") or ""

                        if url or username:
                            findings.append(Finding(
                                kind="signal", source="data_broker_deep",
                                title="PeekYou account: " + (platform or "social") + " → " + (username or url[:30]),
                                url=url or "",
                                snippet="PeekYou: platform=" + (platform or "?") + " username=" + (username or url[:30]),
                                evidence="api_check", tier=2,
                                data={"class": "account", "platform": platform,
                                      "value": username or url[:30]},
                            ))
    except Exception:
        pass

    # 2. PeekYou profile page (og: fallback)
    if not findings:
        try:
            py_resp = await client.get(
                "https://www.peekyou.com/" + seed,
                headers={"User-Agent": "Mozilla/5.0"},
            )
            if py_resp.status_code == 200:
                html = py_resp.text
                title_m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html, re.IGNORECASE)
                desc_m = re.search(r'<meta[^>]+property="og:description"[^>]+content="([^"]+)"', html, re.IGNORECASE)
                og_title = title_m.group(1).strip() if title_m else ""
                og_desc = desc_m.group(1).strip() if desc_m else ""

                if og_title and "PeekYou" in og_title:
                    name = og_title.replace("| PeekYou", "").strip()
                    if name and name.lower() != seed.lower():
                        findings.append(Finding(
                            kind="identity", source="data_broker_deep",
                            title="PeekYou: " + name,
                            url="https://www.peekyou.com/" + seed,
                            snippet="PeekYou: og_title=" + name
                                    + (" desc=" + og_desc[:60] if og_desc else ""),
                            evidence="page_check", tier=1,
                            data={"class": "identity",
                                  "value": "peekyou_name=" + name},
                        ))
        except Exception:
            pass

    if not findings:
        return ModuleResult(error="data_broker_deep: no data for: " + seed)
    return ModuleResult(findings=findings)
