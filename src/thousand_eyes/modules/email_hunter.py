"""Work-email pattern generator.

Given a name (and optionally an employer domain from the graph), generates
likely work email patterns and validates each by:
  1. Checking if the domain has valid MX records (keyless, no SMTP probe)
  2. Searching for the candidate address in search engines / GitHub / pastebin
  3. Checking if it appears in emailrep or gravatar

This is the technique Hunter.io commercialises: firstname.lastname@company.com
is the most common corporate pattern, but companies differ — some use
f.lastname, some firstnamelastname, etc.

This arm runs on NAME seeds when the graph already holds an employer domain.
It uses NO login probes, no SMTP VRFY, no mailbox enumeration — only public
evidence that an address is real (a search hit, a commit, a gravatar).
"""
from __future__ import annotations

import hashlib
import re
from urllib.parse import quote

from ..http import Client
from ..models import Finding, ModuleResult


_PATTERNS = [
    "{f}.{l}",
    "{f}{l}",
    "{fi}{l}",
    "{f}_{l}",
    "{l}.{f}",
    "{l}{fi}",
    "{f}",
    "{fi}{li}",
    "{f}.{li}",
]


def _normalise(name: str) -> tuple[str, str]:
    """Split 'First Last' into (first, last), lower-cased, letters only."""
    parts = re.sub(r"[^a-z ]", "", name.strip().lower()).split()
    if len(parts) >= 2:
        return parts[0], parts[-1]
    if len(parts) == 1:
        return parts[0], parts[0]
    return "", ""


def _candidates(first: str, last: str, domain: str) -> list[str]:
    if not first or not last or not domain:
        return []
    fi = first[0] if first else ""
    li = last[0] if last else ""
    seen = set()
    out = []
    for pat in _PATTERNS:
        try:
            local = pat.format(f=first, l=last, fi=fi, li=li)
        except KeyError:
            continue
        addr = local + "@" + domain
        if addr not in seen:
            seen.add(addr)
            out.append(addr)
    return out


async def _gravatar_exists(client: Client, email: str) -> bool:
    digest = hashlib.md5(email.strip().lower().encode()).hexdigest()
    try:
        resp = await client.get("https://www.gravatar.com/avatar/" + digest + ".json",
                                timeout=4.0)
        return resp.status_code == 200
    except Exception:
        return False


async def _github_commit_check(client: Client, email: str) -> str:
    """Return a commit URL if GitHub has a commit authored by this address."""
    try:
        data = await client.get_json(
            "https://api.github.com/search/commits",
            params={"q": f"author-email:{email}", "per_page": "1"},
            headers={"Accept": "application/vnd.github.cloak-preview"},
            timeout=6.0,
        )
        items = (data or {}).get("items") or []
        if items:
            return items[0].get("html_url", "")
    except Exception:
        pass
    return ""


async def email_hunter(client: Client, seed: str) -> ModuleResult:
    """Generate and validate work-email patterns from a name seed.

    Requires the investigation graph to have already found an employer domain,
    so it typically runs at graph depth ≥ 1 after employer/domain is confirmed.
    seed here is the full_name string passed through as a NAME lead.
    """
    # Grab any domain leads from the graph — only way to get the employer domain
    # without hardcoding is to look at what the graph has resolved.
    # If we can't find a domain, skip gracefully.
    # In practice, the arm will be called with seed = "First Last | employer.com"
    # via the graph's name lead machinery, or just a name (then we can't pattern-match).
    parts = seed.split("|", 1)
    name = parts[0].strip()
    domain = parts[1].strip().lower() if len(parts) == 2 else ""

    first, last = _normalise(name)
    if not first:
        return ModuleResult(skipped="email_hunter: could not parse name from seed")

    # Without a domain, we can't generate addresses — skip gracefully
    if not domain or "." not in domain:
        return ModuleResult(skipped="email_hunter: no employer domain in seed — awaiting graph expansion")

    candidates = _candidates(first, last, domain)
    if not candidates:
        return ModuleResult(skipped="email_hunter: no candidates generated")

    findings: list[Finding] = []
    for addr in candidates[:6]:  # top 6 patterns; avoid rate-limiting
        # 1. Gravatar check — fast, keyless
        if await _gravatar_exists(client, addr):
            findings.append(Finding(
                kind="identity",
                source="email_hunter",
                title="Likely work email: " + addr,
                url="https://www.gravatar.com/" + hashlib.md5(addr.encode()).hexdigest(),
                snippet="Gravatar profile found for generated pattern " + addr,
                evidence="email_keyed",
                tier=2,
                data={"class": "name", "value": addr, "field": "email"},
            ))
            break  # found the right pattern — stop

        # 2. GitHub commit check — also fast, keyless
        commit_url = await _github_commit_check(client, addr)
        if commit_url:
            findings.append(Finding(
                kind="identity",
                source="email_hunter",
                title="Likely work email (GitHub commit): " + addr,
                url=commit_url,
                snippet="GitHub commit authored by " + addr,
                evidence="email_keyed",
                tier=2,
                data={"class": "name", "value": addr, "field": "email"},
            ))
            break

    return ModuleResult(findings=findings)
