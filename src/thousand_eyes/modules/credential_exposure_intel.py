"""Credential exposure intel — multi-source breach and infostealer check.

Checks four public/free-tier sources for credential exposure:
  1. LeakCheck.io free public API — breach count + field types
  2. LeakCheck.net alternative endpoint — sometimes returns different results
  3. Enzoic public exposure endpoint — exposure metadata
  4. Hudson Rock (www) infostealer DB — infostealer logs with saved credentials (VERY HIGH signal)

No paid API keys required. All endpoints are either free-tier or open.
"""

from __future__ import annotations

from urllib.parse import quote

from ..http import Client, describe
from ..models import Finding, ModuleResult


async def _leakcheck_io(client: Client, email: str) -> list[Finding]:
    """LeakCheck.io free public tier — breach count + field types."""
    url = "https://leakcheck.io/api/public"
    try:
        resp = await client.get(url, params={"check": email},
                                headers={"User-Agent": "Mozilla/5.0"})
    except Exception as exc:
        return []
    if resp.status_code not in (200, 201):
        return []
    try:
        data = resp.json()
    except Exception:
        return []
    if not data or not data.get("found"):
        return []
    fields = [str(x) for x in (data.get("fields") or [])]
    has_pw = any("password" in f.lower() or "hash" in f.lower() for f in fields)
    classes = "; ".join(fields)[:200]
    out = []
    for s in (data.get("sources") or [])[:8]:
        if isinstance(s, dict):
            name = s.get("name") or s.get("domain") or "unknown"
            year = str(s.get("date") or s.get("breach_date") or "")[:10]
        else:
            name, year = str(s), ""
        d = {"breach": str(name), "class": "breach", "data_classes": classes, "has_password": has_pw}
        if year:
            d["year"] = year
        title = "Breach: " + str(name) + ((" (" + year + ")") if year else "")
        out.append(Finding(
            kind="breach", source="credential_exposure_intel",
            title=title, url="https://leakcheck.io/",
            snippet="leakcheck.io fields=" + (classes or str(name)),
            evidence="email_keyed", tier=1, data=d,
        ))
    return out


async def _leakcheck_net(client: Client, email: str) -> list[Finding]:
    """LeakCheck.net alternative endpoint — sometimes returns different datasets."""
    url = "https://leakcheck.net/api/public"
    try:
        resp = await client.get(url, params={"check": email},
                                headers={"User-Agent": "Mozilla/5.0"})
    except Exception:
        return []
    if resp.status_code not in (200, 201):
        return []
    try:
        data = resp.json()
    except Exception:
        return []
    if not data or not data.get("found"):
        return []
    fields = [str(x) for x in (data.get("fields") or [])]
    has_pw = any("password" in f.lower() or "hash" in f.lower() for f in fields)
    classes = "; ".join(fields)[:200]
    out = []
    for s in (data.get("sources") or [])[:5]:
        name = (s.get("name") or s.get("domain") or "unknown") if isinstance(s, dict) else str(s)
        out.append(Finding(
            kind="breach", source="credential_exposure_intel",
            title="Breach (leakcheck.net): " + str(name)[:60],
            url="https://leakcheck.net/",
            snippet="leakcheck.net fields=" + (classes or str(name)),
            evidence="email_keyed", tier=1,
            data={"breach": str(name), "class": "breach", "data_classes": classes, "has_password": has_pw},
        ))
    return out


async def _enzoic(client: Client, email: str) -> list[Finding]:
    """Enzoic public exposure endpoint — may return exposure metadata without a key."""
    url = "https://api.enzoic.com/v1/exposure"
    try:
        resp = await client.get(url, params={"username": email},
                                headers={"User-Agent": "Mozilla/5.0"})
    except Exception:
        return []
    # Enzoic requires auth in most cases; a 401/403 is a soft failure, not a negative
    if resp.status_code not in (200, 201):
        return []
    try:
        data = resp.json()
    except Exception:
        return []
    exposures = data.get("exposures") or data.get("BreachDetails") or []
    if not exposures:
        return []
    out = []
    for e in exposures[:5]:
        if not isinstance(e, dict):
            continue
        name = e.get("title") or e.get("name") or "unknown"
        date = str(e.get("date") or e.get("dateAdded") or "")[:10]
        pwtype = e.get("passwordType") or ""
        has_pw = bool(pwtype and pwtype.lower() not in ("none", "na", ""))
        out.append(Finding(
            kind="breach", source="credential_exposure_intel",
            title="Breach (enzoic): " + str(name)[:60],
            url="https://www.enzoic.com/",
            snippet="enzoic exposure: " + str(name) + (" " + date if date else ""),
            evidence="email_keyed", tier=1,
            data={"breach": str(name), "class": "breach", "has_password": has_pw,
                  "data_classes": str(pwtype)[:80]},
        ))
    return out


async def _hudson_rock_cavalier(client: Client, email: str) -> list[Finding]:
    """Hudson Rock Cavalier infostealer DB — HIGHEST VALUE breach source.

    Uses the cavalier.hudsonrock.com endpoint (the correct public OSINT API).
    When an email is in a stealer log it means browser passwords were physically stolen.
    """
    url = "https://cavalier.hudsonrock.com/api/json/v2/osint-tools/search-by-email"
    try:
        resp = await client.get(url, params={"email": email},
                                headers={"User-Agent": "Mozilla/5.0"})
    except Exception as exc:
        return []
    if resp.status_code not in (200, 201):
        return []
    try:
        data = resp.json()
    except Exception:
        return []
    if not data:
        return []

    _PLACEHOLDER = {"not found", "unknown", "n/a", "na", "none", "null", "", "-"}

    def _clean(v):
        t = str(v or "").strip()
        return "" if t.lower() in _PLACEHOLDER else t

    out = []
    stealers = data.get("stealers") or []
    computers = data.get("computers") or []

    for s in stealers[:5]:
        if not isinstance(s, dict):
            continue
        fam = _clean(s.get("stealer_family")) or _clean(s.get("malware_path")) or "unidentified stealer"
        date = _clean(s.get("date_uploaded") or s.get("date_compromised")) or "unknown date"
        computer = _clean(s.get("computer_name")) or "unknown machine"

        # Count credentials for this machine from computers list
        num_creds = 0
        for c in computers:
            if isinstance(c, dict) and c.get("computer_name") == s.get("computer_name"):
                creds = c.get("credentials") or []
                num_creds = len(creds) if isinstance(creds, list) else int(creds or 0)
                break

        out.append(Finding(
            kind="breach", source="credential_exposure_intel",
            title=f"INFOSTEALER: {num_creds} credentials stolen by {fam} on {date}",
            url=url,
            snippet=f"computer={computer} | malware={fam} | date={date}" +
                    (f" | credentials_count={num_creds}" if num_creds else ""),
            evidence="email_keyed", tier=1,
            data={"breach": str(fam), "class": "stealer", "has_password": True,
                  "computer_name": computer, "date": date, "num_credentials": num_creds,
                  "data_classes": "saved passwords; session cookies; autofill"},
        ))

    # Standalone computer findings not covered by stealers
    stealer_computers = {s.get("computer_name") for s in stealers if isinstance(s, dict)}
    for c in computers[:3]:
        if not isinstance(c, dict):
            continue
        name = str(c.get("computer_name") or c.get("ip") or "unknown machine")[:60]
        if name in stealer_computers:
            continue
        creds = c.get("credentials") or []
        num_creds = len(creds) if isinstance(creds, list) else int(creds or 0)
        if num_creds:
            out.append(Finding(
                kind="breach", source="credential_exposure_intel",
                title=f"INFOSTEALER: {num_creds} credentials on {name}",
                url=url,
                snippet=f"computer={name} | credentials_count={num_creds}",
                evidence="email_keyed", tier=1,
                data={"breach": "infostealer", "class": "stealer", "has_password": True,
                      "computer_name": name, "num_credentials": num_creds,
                      "data_classes": "saved passwords; session cookies; autofill"},
            ))

    return out


async def credential_exposure_intel(client: Client, seed: str) -> ModuleResult:
    """Multi-source credential and breach exposure check for an email address."""
    email = seed.strip()
    if "@" not in email:
        return ModuleResult(skipped="credential_exposure_intel: needs an email address")

    findings: list[Finding] = []

    # 1. LeakCheck.io free
    findings.extend(await _leakcheck_io(client, email))

    # 2. LeakCheck.net alternative
    findings.extend(await _leakcheck_net(client, email))

    # 3. Enzoic public
    findings.extend(await _enzoic(client, email))

    # 4. Hudson Rock infostealer DB (cavalier endpoint — HIGHEST VALUE)
    findings.extend(await _hudson_rock_cavalier(client, email))

    return ModuleResult(findings=findings, checked=max(1, len(findings)))
