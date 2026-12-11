"""News and media dork engine — finds the target in journalism, gov, academic records.

Hacker value: news articles and government records are the highest credibility
source for real identity confirmation. A mention in a news article:
  - Confirms the real name vs. handle
  - Gives employer, location, age
  - Links to their social accounts
  - Shows up in background checks

Dork categories:
  1. News sites — Google News, Reuters, AP, BBC
  2. Government portals — .gov domains, court records, voter records
  3. Academic records — university pages, ResearchGate, Academia.edu
  4. Business registries — Companies House, SEC, state registries
  5. Forum mentions — StackOverflow, Reddit, HackerNews named mentions
  6. Conference talks — YouTube talks, Slideshare, Speakerdeck
  7. Press releases — PR Newswire, BusinessWire, GlobeNewswire
"""
from __future__ import annotations

import re
import time

from ..http import Client
from ..models import Finding, ModuleResult
from .search_arm import GATE, serp_rows

_NEWS_DORKS_EMAIL = [
    '"{email}" site:reuters.com OR site:apnews.com OR site:bbc.com',
    '"{email}" site:techcrunch.com OR site:wired.com OR site:theverge.com',
    '"{email}" site:linkedin.com/in',
    '"{email}" filetype:pdf',
    '"{email}" site:businesswire.com OR site:prnewswire.com',
    '"{email}" site:sec.gov OR site:courts.gov OR site:pacer.gov',
]

_NEWS_DORKS_HANDLE = [
    '"{handle}" site:news.ycombinator.com',
    '"{handle}" site:stackoverflow.com',
    '"{handle}" site:dev.to OR site:hashnode.com OR site:medium.com',
    '"{handle}" site:youtube.com inurl:watch',
    '"{handle}" site:slideshare.net OR site:speakerdeck.com',
    '"{handle}" conference OR talk OR presentation',
    '"{handle}" site:businesswire.com OR site:prnewswire.com',
    '"{handle}" site:crunchbase.com OR site:angellist.com',
    '"{handle}" awarded OR winner OR keynote OR speaker',
    '"{handle}" site:scholar.google.com OR site:researchgate.net',
    '"{handle}" site:patents.google.com',
    '"{handle}" interview OR podcast OR guest',
    '"{handle}" site:reddit.com comments',
    '"{handle}" site:leetcode.com OR site:codeforces.com',
]


async def news_dorks(client: Client, seed: str) -> ModuleResult:
    """Search news, government, and media sources for the target."""
    if not GATE:
        return ModuleResult(skipped="news_dorks: search disabled")

    seed = seed.strip()
    is_email = "@" in seed
    templates = _NEWS_DORKS_EMAIL if is_email else _NEWS_DORKS_HANDLE

    findings: list[Finding] = []
    seen: set[str] = set()

    for tmpl in templates[:6]:  # max 6 dorks to stay within budget
        if is_email:
            query = tmpl.format(email=seed)
        else:
            handle = re.sub(r"^https?://[^/]+/", "", seed).split("?")[0].strip("/").split("/")[-1]
            if not handle:
                handle = seed
            query = tmpl.format(handle=handle)

        try:
            rows, available = await serp_rows(client, query, timeout=8.0)
        except Exception:
            continue

        if not available:
            break

        for row in (rows or [])[:4]:
            url = row[0] if isinstance(row, (tuple, list)) and row else ""
            title = row[1] if isinstance(row, (tuple, list)) and len(row) > 1 else ""
            snippet = row[2] if isinstance(row, (tuple, list)) and len(row) > 2 else ""
            if not url or url in seen:
                continue
            seen.add(url)

            # Determine field from URL
            field = "history"
            if any(x in url for x in ["news", "reuters", "bbc", "techcrunch", "wired",
                                        "theverge", "apnews"]):
                field = "history"
            elif any(x in url for x in [".gov", "courts", "pacer", "sec.gov"]):
                field = "history"
            elif any(x in url for x in ["scholar", "researchgate", "academia.edu",
                                          "orcid", "openalex"]):
                field = "education"
            elif any(x in url for x in ["crunchbase", "linkedin", "angellist"]):
                field = "employer"
            elif any(x in url for x in ["youtube", "slideshare", "speakerdeck"]):
                field = "webmention"
            elif any(x in url for x in ["patents.google"]):
                field = "tech_stack"

            findings.append(Finding(
                kind="exposure",
                source="news_dorks",
                title=str(title)[:100] or ("News mention: " + url[:60]),
                url=url,
                snippet=str(snippet)[:160],
                evidence="body_named",
                tier=2,
                data={"class": "exposure", "value": str(title)[:100], "field": field},
            ))

    return ModuleResult(findings=findings)
