"""Phone number discovery from email — search public sources for linked phone numbers."""
from __future__ import annotations

import re
import urllib.parse

from ..http import Client
from ..models import Finding, ModuleResult

_PHONE_RE = re.compile(
    r'(?<!\d)(\+?(?:91|1|44|49|33|81|86|7|55|61|34|39|31|46|47|45|358|420|48|36|40|30|90|82|886|852|65|60|63|66|84|62|92|880|94|977|251|234|20|27|254)'
    r'[-.\s]?)?'
    r'(?:\(0?\d{1,4}\)[-.\s]?)?\d{3,5}[-.\s]?\d{3,5}[-.\s]?\d{0,5}'
    r'(?!\d)',
    re.ASCII,
)
_MIN_DIGITS = re.compile(r'\d{7,}')


def _clean_phones(raw: list[str]) -> list[str]:
    out = []
    for p in raw:
        digits = re.sub(r'\D', '', p)
        if len(digits) >= 7:
            out.append(p.strip())
    return list(dict.fromkeys(out))[:5]


async def phone_discovery_intel(client: Client, seed: str) -> ModuleResult:
    """Search public endpoints for phone numbers associated with an email address."""
    email = seed.strip()
    if '@' not in email:
        return ModuleResult(skipped="phone_discovery_intel: not an email")

    findings: list[Finding] = []
    phones_found: list[str] = []

    # 1. DuckDuckGo instant answer search for email + phone
    try:
        q = urllib.parse.quote_plus(f'"{email}" phone OR mobile OR contact')
        resp = await client.get(
            f"https://api.duckduckgo.com/?q={q}&format=json&no_redirect=1&no_html=1",
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if resp.status_code == 200:
            text = resp.text
            phones = _PHONE_RE.findall(text)
            phones_found.extend([m if isinstance(m, str) else ''.join(m) for m in phones])
    except Exception:
        pass

    # 2. EmailRep — check if phone is in the profile data
    try:
        resp2 = await client.get(
            f"https://emailrep.io/{urllib.parse.quote(email)}",
            headers={"User-Agent": "thousand-eyes-osint", "Accept": "application/json"},
        )
        if resp2.status_code == 200:
            data = resp2.json() if hasattr(resp2, 'json') else {}
            if isinstance(data, dict):
                # Check references/profiles for phone numbers
                details = data.get("details", {})
                profiles = details.get("profiles", [])
                for profile in profiles:
                    phones = _PHONE_RE.findall(str(profile))
                    phones_found.extend([m if isinstance(m, str) else ''.join(m) for m in phones])
    except Exception:
        pass

    # 3. Pastebin search via DuckDuckGo
    try:
        q3 = urllib.parse.quote_plus(f'site:pastebin.com "{email}"')
        resp3 = await client.get(
            f"https://api.duckduckgo.com/?q={q3}&format=json&no_redirect=1&no_html=1",
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if resp3.status_code == 200:
            text3 = resp3.text
            phones3 = _PHONE_RE.findall(text3)
            phones_found.extend([m if isinstance(m, str) else ''.join(m) for m in phones3])
    except Exception:
        pass

    # 4. Fast people search
    try:
        resp4 = await client.get(
            f"https://www.fastpeoplesearch.com/email/{urllib.parse.quote(email)}",
            headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"},
        )
        if resp4.status_code == 200:
            phones4 = _PHONE_RE.findall(resp4.text)
            phones_found.extend([m if isinstance(m, str) else ''.join(m) for m in phones4])
    except Exception:
        pass

    unique_phones = _clean_phones([m if isinstance(m, str) else ''.join(filter(None, m)) for m in phones_found])

    for ph in unique_phones:
        digits = re.sub(r'\D', '', ph)
        if len(digits) < 7:
            continue
        findings.append(Finding(
            kind="phone",
            source="phone_discovery_intel",
            title=f"Phone linked to {email}: {ph}",
            url="",
            snippet=f"phone_discovery_intel: email={email} phone={ph} [from public record search]",
            evidence="body_named",
            tier=1,
            data={"class": "phone", "value": ph, "digits": digits, "source_email": email},
        ))

    if not findings:
        return ModuleResult(error=f"phone_discovery_intel: no phone found for {email}")
    return ModuleResult(findings=findings)
