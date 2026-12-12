"""Domain registration intelligence — RDAP lookups for handle-derived domain names.

Checks whether the subject's handle is registered as a domain name across common
TLDs. Uses the RDAP protocol (RFC 7483) which is keyless and freely available.

Sources:
  RDAP: https://rdap.org/domain/{domain}
  Returns: registration date, registrar, nameservers (200 = registered, 404 = free)

Up to 4 domains are checked to stay within polite rate limits.
"""

from __future__ import annotations

from ..http import Client
from ..models import Finding, ModuleResult

_TLDS = [".com", ".io", ".me", ".dev", ".net", ".org"]


async def domain_intel(client: Client, seed: str) -> ModuleResult:
    """Check if the subject's handle is registered as a domain name via RDAP."""
    handle = seed.split("@")[0] if "@" in seed else seed
    handle = handle.strip().lower().lstrip("@")
    if not handle or len(handle) < 2:
        return ModuleResult(findings=[])

    domains_to_check = [handle + tld for tld in _TLDS]
    findings = []
    checked = 0

    for domain in domains_to_check:
        if checked >= 4:
            break
        checked += 1
        try:
            r = await client.get(f"https://rdap.org/domain/{domain}",
                                 timeout=8.0)
        except Exception:
            continue

        if r.status_code != 200:
            continue

        try:
            d = r.json() or {}
        except Exception:
            continue

        if not (d.get("ldhName") or d.get("handle")):
            continue

        # Extract registration date from events array
        registered = ""
        for ev in (d.get("events") or []):
            if ev.get("eventAction") == "registration":
                registered = str(ev.get("eventDate") or "")[:10]
                break

        snippet = f"Domain {domain} is registered"
        if registered:
            snippet += f" since {registered}"

        evidence_type = "email_keyed" if "@" in seed else "body_named"

        findings.append(Finding(
            kind="account",
            source="domain_intel",
            title=f"Domain: {domain}",
            url=f"https://{domain}",
            snippet=snippet,
            confidence=0.8,
            evidence=evidence_type,
            tier=1,
            data={
                "class": "domain",
                "platform": "domain_intel",
                "value": domain,
                "url": f"https://{domain}",
                "field": "domain_name",
            },
        ))

    return ModuleResult(findings=findings)
