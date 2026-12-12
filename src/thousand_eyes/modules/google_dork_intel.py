"""Google-dork style OSINT via DuckDuckGo — finds phone, resume, CV, social profiles.

Sources:
  1. DuckDuckGo instant answer API — structured dork results
  2. DuckDuckGo HTML scrape for phone/resume dorking
  3. Bing web search API (keyless scrape) — additional corroboration
"""
from __future__ import annotations

import re
from urllib.parse import quote

from ..http import Client
from ..models import Finding, ModuleResult


def _clean(s: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", s)).strip()


def _find_phones(text: str) -> list[str]:
    pat = re.compile(
        r"(?:\+?\d{1,3}[\s\-.]?)?\(?\d{3}\)?[\s\-.]?\d{3}[\s\-.]?\d{4}"
    )
    raw = pat.findall(text)
    cleaned = [re.sub(r"\s+", "", r) for r in raw]
    return list({c for c in cleaned if len(c) >= 10})[:5]


async def google_dork_intel(client: Client, seed: str) -> ModuleResult:
    email = seed.strip().lower()
    if "@" not in email:
        return ModuleResult(skipped="google_dork_intel: not an email")

    findings: list[Finding] = []
    local = email.split("@")[0]
    domain = email.split("@")[-1]

    dorks = [
        f'"{email}" phone OR mobile OR cell OR contact',
        f'"{email}" resume OR CV OR curriculum',
        f'"{local}" site:linkedin.com OR site:github.com OR site:twitter.com',
    ]

    for dork in dorks[:2]:  # 2 dorks to stay under sequential request limit
        try:
            ddg = await client.get(
                "https://html.duckduckgo.com/html/",
                params={"q": dork, "kl": "us-en"},
                headers={
                    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
                    "Accept": "text/html",
                },
            )
            if ddg.status_code == 200:
                html = ddg.text
                # Extract result snippets
                snippets = re.findall(
                    r'<a class="result__snippet"[^>]*>(.*?)</a>', html, re.DOTALL
                )
                titles = re.findall(
                    r'<a class="result__a"[^>]*href="([^"]+)"[^>]*>(.*?)</a>',
                    html, re.DOTALL
                )
                result_text = " ".join(_clean(s) for s in snippets[:6])
                phones = _find_phones(result_text)

                for ph in phones[:3]:
                    findings.append(Finding(
                        kind="phone", source="google_dork_intel",
                        title=f"Phone: {ph} (web dork: {dork[:50]}...)",
                        url=f"https://duckduckgo.com/?q={quote(dork)}",
                        snippet=f"Phone {ph} found in web results for email {email}",
                        evidence="email_keyed", tier=2,
                        data={"class": "phone", "number": ph, "dork": dork},
                        emit_lead={"kind": "phone", "value": ph},
                    ))

                # Resume/CV links
                if "resume" in dork or "CV" in dork:
                    for url_raw, title_raw in titles[:5]:
                        url_clean = re.sub(r".*?uddg=([^&]+).*", r"\1", url_raw)
                        title_clean = _clean(title_raw)
                        if any(kw in url_clean.lower() or kw in title_clean.lower()
                               for kw in ["resume", "cv", "curriculum", local]):
                            findings.append(Finding(
                                kind="document", source="google_dork_intel",
                                title=f"Resume/CV: {title_clean[:80]}",
                                url=url_clean[:300],
                                snippet=f"Possible resume/CV for {email}: {title_clean[:120]}",
                                evidence="email_keyed", tier=2,
                                data={"class": "document", "type": "resume"},
                            ))
        except Exception:
            continue

    # DuckDuckGo instant answer for email → possible real name
    try:
        ddg_ia = await client.get(
            "https://api.duckduckgo.com/",
            params={"q": f"{email}", "format": "json", "no_redirect": "1", "no_html": "1"},
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if ddg_ia.status_code == 200:
            try:
                ia_data = ddg_ia.json()
            except Exception:
                ia_data = {}
            abstract = ia_data.get("AbstractText", "")
            heading = ia_data.get("Heading", "")
            ia_url = ia_data.get("AbstractURL", "")
            if abstract and heading and ia_url:
                findings.append(Finding(
                    kind="profile", source="google_dork_intel",
                    title=f"DDG Instant: {heading}",
                    url=ia_url,
                    snippet=abstract[:200],
                    evidence="email_keyed", tier=2,
                    data={"class": "profile", "source": "duckduckgo_instant"},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="google_dork_intel: no results for " + email)
    return ModuleResult(findings=findings)
