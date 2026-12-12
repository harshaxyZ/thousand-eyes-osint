"""Real identity pivot — find real name, phone, and address from email/username.

Sources:
  1. FastPeopleSearch name/email search
  2. TruePeopleSearch email lookup
  3. Spokeo public profiles
  4. PeopleFinder email search
"""
from __future__ import annotations

import re
from urllib.parse import quote

from ..http import Client
from ..models import Finding, ModuleResult


def _extract_phones(text: str) -> list[str]:
    pat = re.compile(r"\(?\d{3}\)?[\s.\-]?\d{3}[\s.\-]?\d{4}")
    return list(set(pat.findall(text)))[:5]


def _extract_names(text: str) -> list[str]:
    # Simple heuristic: Title Case multi-word sequences near "Name" label
    pat = re.compile(r"(?:name[:\s]+)([A-Z][a-z]+ [A-Z][a-z]+(?:\s[A-Z][a-z]+)?)")
    return list(set(pat.findall(text)))[:4]


async def real_identity_pivot(client: Client, seed: str) -> ModuleResult:
    email = seed.strip().lower()
    if "@" not in email:
        return ModuleResult(skipped="real_identity_pivot: not an email")

    findings: list[Finding] = []
    local = email.split("@")[0]

    # 1. FastPeopleSearch — email → public profile
    try:
        fps = await client.get(
            f"https://www.fastpeoplesearch.com/email/{quote(email)}",
            headers={
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
                "Accept": "text/html,application/xhtml+xml",
            },
        )
        if fps.status_code == 200:
            html = fps.text
            # Extract names from result cards
            names = re.findall(
                r'<h2[^>]*class="[^"]*name[^"]*"[^>]*>([^<]+)</h2>', html, re.IGNORECASE
            )
            phones = _extract_phones(html)
            # Look for profile URLs
            profile_urls = re.findall(
                r'href="(/name/[A-Z][^"]+)"', html, re.IGNORECASE
            )
            if names or phones:
                name_str = ", ".join(names[:3])
                phone_str = ", ".join(phones[:3])
                findings.append(Finding(
                    kind="identity", source="real_identity_pivot",
                    title=f"FastPeopleSearch: {name_str or 'identity found'}",
                    url=f"https://www.fastpeoplesearch.com/email/{quote(email)}",
                    snippet=f"Name(s): {name_str}  Phone(s): {phone_str}",
                    evidence="email_keyed", tier=1,
                    data={"class": "identity", "names": names[:3], "phones": phones[:3]},
                    emit_lead={"kind": "phone", "value": phones[0]} if phones else None,
                ))
                for p in phones[:2]:
                    findings.append(Finding(
                        kind="phone", source="real_identity_pivot",
                        title=f"Phone: {p} (FastPeopleSearch)",
                        url=f"https://www.fastpeoplesearch.com/email/{quote(email)}",
                        snippet=f"Phone number {p} associated with {email}",
                        evidence="email_keyed", tier=1,
                        data={"class": "phone", "number": p},
                        emit_lead={"kind": "phone", "value": p},
                    ))
    except Exception:
        pass

    # 2. TruePeopleSearch email lookup
    try:
        tps = await client.get(
            f"https://www.truepeoplesearch.com/results?email={quote(email)}",
            headers={
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
                "Accept": "text/html,application/xhtml+xml",
            },
        )
        if tps.status_code == 200:
            html = tps.text
            names = re.findall(
                r'<div[^>]*class="[^"]*card-title[^"]*"[^>]*>([^<]+)</div>',
                html, re.IGNORECASE
            )
            phones = _extract_phones(html)
            cities = re.findall(
                r'<span[^>]*class="[^"]*city[^"]*"[^>]*>([^<]+)</span>',
                html, re.IGNORECASE
            )
            if names or phones:
                name_str = ", ".join(n.strip() for n in names[:3])
                phone_str = ", ".join(phones[:3])
                loc_str = ", ".join(c.strip() for c in cities[:2])
                findings.append(Finding(
                    kind="identity", source="real_identity_pivot",
                    title=f"TruePeopleSearch: {name_str or 'identity found'}",
                    url=f"https://www.truepeoplesearch.com/results?email={quote(email)}",
                    snippet=f"Name(s): {name_str}  Phone(s): {phone_str}  Location: {loc_str}",
                    evidence="email_keyed", tier=1,
                    data={"class": "identity", "names": names[:3],
                          "phones": phones[:3], "cities": cities[:2]},
                    emit_lead={"kind": "phone", "value": phones[0]} if phones and not any(
                        f.data.get("number") == phones[0] for f in findings if f.data
                    ) else None,
                ))
    except Exception:
        pass

    # 3. PeopleFinder public search
    try:
        pf = await client.get(
            f"https://www.peoplefinder.com/search/?q={quote(local)}&email={quote(email)}",
            headers={
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
                "Accept": "text/html",
            },
        )
        if pf.status_code == 200:
            html = pf.text
            names = re.findall(
                r'<h3[^>]*class="[^"]*result-name[^"]*"[^>]*>([^<]+)</h3>',
                html, re.IGNORECASE
            )
            phones = _extract_phones(html)
            if names:
                findings.append(Finding(
                    kind="identity", source="real_identity_pivot",
                    title=f"PeopleFinder: {names[0].strip()}",
                    url=f"https://www.peoplefinder.com/search/?email={quote(email)}",
                    snippet=f"Identity match: {', '.join(n.strip() for n in names[:3])}",
                    evidence="email_keyed", tier=1,
                    data={"class": "identity", "names": [n.strip() for n in names[:3]],
                          "phones": phones[:2]},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="real_identity_pivot: no identity data found for " + email)
    return ModuleResult(findings=findings)
