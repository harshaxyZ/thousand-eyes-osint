"""Advanced OSINT dorking — structured Google/Bing/DuckDuckGo dorks for identity pivot.

OSINT dorking goes beyond basic searches:

1. Email dorks:
   site:linkedin.com "john.doe@company.com"
   "john.doe@company.com" filetype:pdf
   "john.doe@company.com" site:github.com
   "@company.com" "john doe" site:twitter.com

2. Phone dorks:
   "+1-555-867-5309" site:linkedin.com
   "555-867-5309" -site:yellowpages.com

3. Username dorks:
   "@handle" site:twitter.com OR site:instagram.com
   "handle" site:github.com
   site:reddit.com/user/handle

4. Resume/CV dorks:
   "{name}" filetype:pdf resume OR cv
   "{name}" site:linkedin.com/in
   "{name}" "curriculum vitae"

5. Contact page dorks:
   "{name}" "email" site:{company domain}
   site:{domain} "contact" "{name}"

6. Document dorks:
   "{email}" filetype:pdf
   "{email}" filetype:doc OR filetype:docx
   "{email}" ext:sql OR ext:csv

7. Code dorks:
   "{email}" site:github.com
   "{email}" site:gist.github.com

8. Video dorks:
   "{name}" site:youtube.com
   "{handle}" site:tiktok.com

9. Photo dorks:
   "{handle}" site:flickr.com
   "{name}" site:pinterest.com

10. Forum dorks:
    "{email}" site:stackoverflow.com
    "{handle}" site:reddit.com

This arm uses the Brave Search API (keyless basic endpoint) or
DuckDuckGo HTML scraping. No Google API needed.

BRAVE SEARCH API (keyless!):
  GET https://search.brave.com/api/web?q={query}&count=5&source=web
  Limited daily requests but completely keyless!

APPROACH: Generate targeted dorks → check each → emit findings
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


def _make_dorks(seed: str, seed_type: str) -> list[tuple[str, str]]:
    """Generate targeted dorks from seed. Returns [(query, description)]."""
    dorks = []

    if seed_type == "email":
        dorks.extend([
            ('"' + seed + '" site:github.com', "GitHub email mentions"),
            ('"' + seed + '" site:linkedin.com', "LinkedIn email mentions"),
            ('"' + seed + '" filetype:pdf', "PDF documents with email"),
        ])
    elif seed_type == "handle":
        dorks.extend([
            ('"@' + seed + '" site:twitter.com OR site:x.com', "Twitter mentions"),
            (seed + ' site:github.com', "GitHub presence"),
            ('"' + seed + '" resume OR cv site:linkedin.com', "LinkedIn/Resume"),
        ])
    elif seed_type == "name":
        dorks.extend([
            ('"' + seed + '" site:linkedin.com/in', "LinkedIn profile"),
            ('"' + seed + '" "email" contact', "Contact pages"),
            ('"' + seed + '" resume OR "curriculum vitae" filetype:pdf', "CV documents"),
        ])
    elif seed_type == "domain":
        dorks.extend([
            ('site:' + seed + ' email contact', "Contact pages"),
            ('"@' + seed + '"', "Email addresses on domain"),
            ('site:' + seed + ' team', "Team pages"),
        ])

    return dorks[:3]


def _detect_seed_type(seed: str) -> str:
    if "@" in seed and "." in seed:
        return "email"
    elif "." in seed and not " " in seed:
        return "domain"
    elif " " in seed:
        return "name"
    else:
        return "handle"


async def osint_dorker(client: Client, seed: str) -> ModuleResult:
    """Advanced OSINT dorking: Brave Search API for targeted email/name/handle pivots."""
    seed_clean = seed.strip()
    if not seed_clean:
        return ModuleResult(skipped="osint_dorker: no seed")

    seed_type = _detect_seed_type(seed_clean)
    dorks = _make_dorks(seed_clean, seed_type)

    if not dorks:
        return ModuleResult(skipped="osint_dorker: no dorks generated")

    findings: list[Finding] = []

    # Try the first dork via Brave Search (keyless basic)
    for dork_query, dork_desc in dorks[:2]:
        try:
            brave_resp = await client.get(
                "https://search.brave.com/api/web",
                params={
                    "q": dork_query,
                    "count": "5",
                    "source": "web",
                },
                headers={
                    "User-Agent": "Mozilla/5.0",
                    "Accept": "application/json",
                },
            )
            if brave_resp.status_code == 200:
                brave_data = brave_resp.json()
                web_results = (brave_data.get("web") or {}).get("results") or []

                if web_results:
                    urls = [r.get("url") or "" for r in web_results[:3] if r.get("url")]
                    titles = [r.get("title") or "" for r in web_results[:3] if r.get("title")]

                    findings.append(Finding(
                        kind="signal", source="osint_dorker",
                        title="Dork: " + dork_desc + " → " + str(len(web_results)) + " results",
                        url="https://search.brave.com/search?q=" + dork_query.replace(" ", "+"),
                        snippet="Dork: " + dork_query[:60] + " → " + ", ".join(titles[:2]),
                        evidence="api_check", tier=2,
                        data={"class": "news",
                              "value": "dork_hits=" + str(len(web_results))},
                    ))

                    # If LinkedIn URL found, emit as lead
                    for url in urls:
                        if "linkedin.com/in/" in url:
                            li_m = re.search(r'linkedin\.com/in/([A-Za-z0-9_-]+)', url)
                            if li_m:
                                li_handle = li_m.group(1)
                                findings.append(Finding(
                                    kind="account", source="osint_dorker",
                                    title="Dork → LinkedIn: /in/" + li_handle,
                                    url=url,
                                    snippet="Dork found LinkedIn: " + url[:60],
                                    evidence="api_check", tier=1,
                                    data={"class": "account", "platform": "linkedin",
                                          "value": li_handle},
                                    emit_lead={"kind": "handle", "value": li_handle},
                                ))
                        elif "github.com/" in url and "/issues" not in url and "/blob" not in url:
                            gh_m = re.search(r'github\.com/([A-Za-z0-9_-]+)(?:/|$)', url)
                            if gh_m:
                                gh_handle = gh_m.group(1)
                                if gh_handle not in ("topics", "search", "features", "about"):
                                    findings.append(Finding(
                                        kind="account", source="osint_dorker",
                                        title="Dork → GitHub: @" + gh_handle,
                                        url=url,
                                        snippet="Dork found GitHub: " + url[:60],
                                        evidence="api_check", tier=1,
                                        data={"class": "account", "platform": "github",
                                              "value": gh_handle},
                                        emit_lead={"kind": "handle", "value": gh_handle},
                                    ))
        except Exception:
            continue

    if not findings:
        return ModuleResult(error="osint_dorker: no dork results for: " + seed_clean[:40])
    return ModuleResult(findings=findings)
