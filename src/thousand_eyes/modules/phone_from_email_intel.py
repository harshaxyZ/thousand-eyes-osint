from __future__ import annotations
import re

from ..http import Client
from ..models import Finding, ModuleResult

_PHONE_RE = re.compile(r'\(?\d{3}\)?[\s.\-]\d{3}[\s.\-]\d{4}')
_INTL_PHONE_RE = re.compile(r'\+\d{1,3}[\s\-]?\(?\d{1,4}\)?[\s\-]?\d{3,4}[\s\-]?\d{4}')


def _extract_phones(text: str) -> list[str]:
    phones = set()
    for m in _PHONE_RE.findall(text):
        normalized = re.sub(r'[\s.\-()]', '', m)
        phones.add(normalized)
    for m in _INTL_PHONE_RE.findall(text):
        normalized = re.sub(r'[\s\-()]', '', m)
        phones.add(normalized)
    return list(phones)


async def phone_from_email_intel(client: Client, seed: str) -> ModuleResult:
    email = seed.strip().lower()
    if "@" not in email:
        return ModuleResult(skipped="phone_from_email_intel: not an email")
    findings: list[Finding] = []
    seen_phones: set[str] = set()

    def add_phone(phone: str, source: str, name: str = "") -> None:
        if phone in seen_phones:
            return
        seen_phones.add(phone)
        snippet = f"Phone {phone} linked to {email}"
        if name:
            snippet += f" (name: {name})"
        snippet += f" via {source}"
        findings.append(Finding(
            kind="phone",
            source="phone_from_email_intel",
            title=f"PHONE FOUND: {phone}",
            url="",
            snippet=snippet,
            evidence="email_keyed",
            tier=1,
            data={"class": "phone", "value": phone, "source": source},
            emit_lead={"kind": "phone", "value": phone},
        ))

    # EmailRep — sometimes returns phone numbers
    try:
        r = await client.get(
            f"https://emailrep.io/{email}",
            headers={"User-Agent": "Mozilla/5.0", "Accept": "application/json"},
        )
        if r and r.status_code == 200:
            data = r.json() if hasattr(r, "json") else {}
            if isinstance(data, dict):
                details = data.get("details", {})
                for phone in details.get("phone_numbers", []):
                    if phone:
                        add_phone(str(phone), "emailrep")
    except Exception:
        pass

    # FastPeopleSearch by email
    try:
        r = await client.get(
            f"https://www.fastpeoplesearch.com/email/{email}",
            headers={"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36"},
        )
        if r and r.status_code == 200:
            html = r.text if hasattr(r, "text") else ""
            # Extract name from h2/h3 tags
            name_m = re.search(r'<h[23][^>]*>([A-Z][a-z]+ [A-Z][a-z]+)</h[23]>', html)
            name = name_m.group(1) if name_m else ""
            for phone in _extract_phones(html):
                add_phone(phone, "fastpeoplesearch", name)
    except Exception:
        pass

    # TruePeopleSearch by email
    try:
        r = await client.get(
            f"https://www.truepeoplesearch.com/results?name=&citystatezip=&email={email}",
            headers={"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36"},
        )
        if r and r.status_code == 200:
            html = r.text if hasattr(r, "text") else ""
            name_m = re.search(r'<span[^>]*class="[^"]*name[^"]*"[^>]*>([^<]+)</span>', html, re.IGNORECASE)
            name = name_m.group(1).strip() if name_m else ""
            for phone in _extract_phones(html):
                add_phone(phone, "truepeoplesearch", name)
    except Exception:
        pass

    # DuckDuckGo dork — email + phone
    try:
        import urllib.parse
        query = urllib.parse.quote(f'"{email}" phone')
        r = await client.get(
            f"https://api.duckduckgo.com/?q={query}&format=json&no_html=1",
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if r and r.status_code == 200:
            data = r.json() if hasattr(r, "json") else {}
            if isinstance(data, dict):
                abstract = data.get("AbstractText", "")
                for phone in _extract_phones(abstract):
                    add_phone(phone, "duckduckgo_dork")
                for topic in data.get("RelatedTopics", [])[:5]:
                    text = topic.get("Text", "") if isinstance(topic, dict) else ""
                    for phone in _extract_phones(text):
                        add_phone(phone, "duckduckgo_dork")
    except Exception:
        pass

    if not findings:
        return ModuleResult(error=f"phone_from_email_intel: no phones found for {email}")
    return ModuleResult(findings=findings)
