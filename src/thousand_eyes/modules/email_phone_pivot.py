"""Email → phone pivot — extract phone numbers from public profiles found via email."""
from __future__ import annotations

import re
import urllib.parse

from ..http import Client
from ..models import Finding, ModuleResult

_PHONE_RE = re.compile(
    r'(?<!\d)(\+?(?:91|1|44|49|33|81|86|7|55|61|34|39|31|46|47|45|60|63|66|84|62|92|880|94|27|20)?'
    r'[-.\s]?(?:\(0?\d{1,4}\)[-.\s]?)?\d{3,5}[-.\s]?\d{3,5}[-.\s]?\d{3,5})(?!\d)',
    re.ASCII,
)

_INDIA_PHONE_RE = re.compile(r'(?<!\d)(?:\+?91[-.\s]?)?[6-9]\d{9}(?!\d)')


def _extract_phones(text: str) -> list[str]:
    hits = _INDIA_PHONE_RE.findall(text)
    generic = _PHONE_RE.findall(text)
    all_hits = list(hits) + [h if isinstance(h, str) else ''.join(h) for h in generic]
    cleaned = []
    seen_digits = set()
    for h in all_hits:
        digits = re.sub(r'\D', '', h)
        if len(digits) >= 7 and digits not in seen_digits:
            seen_digits.add(digits)
            cleaned.append(h.strip())
    return cleaned[:5]


async def email_phone_pivot(client: Client, seed: str) -> ModuleResult:
    """Pivot from email to phone number via public profile scraping and dork searches."""
    email = seed.strip()
    if '@' not in email:
        return ModuleResult(skipped="email_phone_pivot: not an email")

    findings: list[Finding] = []
    all_phones: list[str] = []

    # 1. GitHub public profile — bio often has phone/contact
    local = email.split('@')[0]
    try:
        resp = await client.get(
            f"https://api.github.com/users/{urllib.parse.quote(local)}",
            headers={"User-Agent": "thousand-eyes-osint", "Accept": "application/vnd.github+json"},
        )
        if resp.status_code == 200:
            try:
                gh = resp.json()
            except Exception:
                gh = {}
            bio = gh.get("bio") or ""
            blog = gh.get("blog") or ""
            company = gh.get("company") or ""
            location = gh.get("location") or ""
            combined = f"{bio} {blog} {company} {location}"
            phones = _extract_phones(combined)
            all_phones.extend(phones)
            if phones:
                findings.append(Finding(
                    kind="phone",
                    source="email_phone_pivot",
                    title=f"GitHub bio phone: {phones[0]}",
                    url=f"https://github.com/{local}",
                    snippet=f"email_phone_pivot: GitHub bio for {local} contains phone {phones[0]}",
                    evidence="body_named",
                    tier=1,
                    data={"class": "phone", "value": phones[0], "source": "github_bio",
                          "source_email": email},
                ))
    except Exception:
        pass

    # 2. DuckDuckGo dork for email + phone/mobile
    try:
        q = urllib.parse.quote_plus(f'"{email}" "+91" OR "phone" OR "mobile" OR "contact"')
        resp2 = await client.get(
            f"https://api.duckduckgo.com/?q={q}&format=json&no_redirect=1&no_html=1",
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if resp2.status_code == 200:
            text2 = resp2.text
            phones2 = _extract_phones(text2)
            new = [p for p in phones2 if p not in all_phones]
            all_phones.extend(new)
            for ph in new:
                findings.append(Finding(
                    kind="phone",
                    source="email_phone_pivot",
                    title=f"DDG dork: {email} → phone {ph}",
                    url=f"https://duckduckgo.com/?q={q}",
                    snippet=f"email_phone_pivot: DuckDuckGo found phone {ph} near {email}",
                    evidence="body_named",
                    tier=2,
                    data={"class": "phone", "value": ph, "source": "duckduckgo_dork",
                          "source_email": email},
                ))
    except Exception:
        pass

    # 3. Gravatar extended profile — often has phone/social links
    try:
        import hashlib
        md5 = hashlib.md5(email.lower().encode()).hexdigest()
        resp3 = await client.get(
            f"https://www.gravatar.com/{md5}.json",
            headers={"User-Agent": "thousand-eyes-osint"},
        )
        if resp3.status_code == 200:
            try:
                gdata = resp3.json()
            except Exception:
                gdata = {}
            entries = (gdata.get("entry") or [])
            for entry in entries:
                phone_numbers = entry.get("phoneNumbers") or []
                for pn in phone_numbers:
                    pval = pn.get("value") or ""
                    if pval and pval not in all_phones:
                        all_phones.append(pval)
                        findings.append(Finding(
                            kind="phone",
                            source="email_phone_pivot",
                            title=f"Gravatar profile phone: {pval}",
                            url=f"https://www.gravatar.com/{md5}",
                            snippet=f"email_phone_pivot: Gravatar profile for {email} lists phone {pval}",
                            evidence="page_check",
                            tier=1,
                            data={"class": "phone", "value": pval, "source": "gravatar",
                                  "source_email": email},
                        ))
                # Also check URLs in profile for phone patterns
                urls_arr = entry.get("urls") or []
                for u in urls_arr:
                    uval = u.get("value") or ""
                    phones_in_url = _extract_phones(uval)
                    for ph in phones_in_url:
                        if ph not in all_phones:
                            all_phones.append(ph)
                            findings.append(Finding(
                                kind="phone",
                                source="email_phone_pivot",
                                title=f"Gravatar URL phone: {ph}",
                                url=f"https://www.gravatar.com/{md5}",
                                snippet=f"email_phone_pivot: Gravatar URL for {email} contains phone {ph}",
                                evidence="body_named",
                                tier=2,
                                data={"class": "phone", "value": ph, "source": "gravatar_url",
                                      "source_email": email},
                            ))
    except Exception:
        pass

    # 4. Keybase profile — sometimes lists phone-linked accounts
    try:
        resp4 = await client.get(
            f"https://keybase.io/_/api/1.0/user/lookup.json?email={urllib.parse.quote(email)}",
            headers={"User-Agent": "thousand-eyes-osint"},
        )
        if resp4.status_code == 200:
            try:
                kdata = resp4.json()
            except Exception:
                kdata = {}
            them = (kdata.get("them") or [{}])
            if isinstance(them, list) and them:
                profile = them[0].get("profile") or {}
                bio = profile.get("bio") or ""
                phones_kb = _extract_phones(bio)
                for ph in phones_kb:
                    if ph not in all_phones:
                        all_phones.append(ph)
                        findings.append(Finding(
                            kind="phone",
                            source="email_phone_pivot",
                            title=f"Keybase profile phone: {ph}",
                            url=f"https://keybase.io/{them[0].get('basics', {}).get('username', '')}",
                            snippet=f"email_phone_pivot: Keybase bio for {email} contains {ph}",
                            evidence="body_named",
                            tier=2,
                            data={"class": "phone", "value": ph, "source": "keybase",
                                  "source_email": email},
                        ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error=f"email_phone_pivot: no phone found for {email}")
    return ModuleResult(findings=findings)
