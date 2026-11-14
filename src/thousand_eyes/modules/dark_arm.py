"""Dark-web breach arm - ransomware leak-site index (keyless).

Answers one question a person with a company or a domain actually cares about:
is my organisation published on a ransomware group's leak site, by which group,
and when. Mention-index only: nothing is downloaded.
"""

from __future__ import annotations

from ..http import Client, describe
from ..models import Finding, ModuleResult

API = "https://api.ransomware.live/v2"

# Searching a public mail provider's domain returns other people's incidents.
# A leak-site hit for "gmail" is not a fact about the person who owns the inbox.
PUBLIC_MAIL = {"gmail", "googlemail", "outlook", "hotmail", "live", "yahoo", "icloud",
               "me", "proton", "protonmail", "aol", "gmx", "yandex", "mail", "zoho",
               "qq", "163", "126"}


async def ransomware(client: Client, seed: str) -> ModuleResult:
    keyword = seed.split("@")[-1] if "@" in seed else seed
    keyword = keyword.split(".")[0] if "." in keyword else keyword
    if len(keyword) < 4:
        return ModuleResult(skipped="ransomware: keyword too short")
    if keyword.lower() in PUBLIC_MAIL:
        return ModuleResult(skipped="ransomware: '" + keyword + "' is a public mail provider, not an organisation")
    url = API + "/searchvictims/" + keyword
    try:
        resp = await client.get(url, timeout=25.0)
    except Exception as exc:
        return ModuleResult(error="ransomware: " + describe(exc))
    if resp.status_code == 404:
        return ModuleResult()  # API says: no victims for this keyword
    if resp.status_code != 200:
        return ModuleResult(error="ransomware: status " + str(resp.status_code))
    try:
        rows = resp.json()
    except Exception:
        return ModuleResult(error="ransomware: non-JSON response")
    if isinstance(rows, dict):
        rows = rows.get("data") or rows.get("victims") or []
    out = []
    for r in (rows or [])[:10]:
        if not isinstance(r, dict):
            continue
        group = r.get("group") or r.get("group_name") or "unknown"
        victim = r.get("post_title") or r.get("victim") or keyword
        date = r.get("published") or r.get("attackdate") or ""
        out.append(Finding(
            kind="breach", source="ransomware", title="leak-site listing: " + str(victim)[:70],
            url=str(r.get("claim_url") or r.get("url") or "https://www.ransomware.live/"),
            snippet="group=" + str(group) + " published=" + str(date)[:32],
            tier=1, data={"breach": str(group), "class": "ransomware", "value": str(victim)}))
    return ModuleResult(findings=out, checked=max(1, len(rows or [])))
