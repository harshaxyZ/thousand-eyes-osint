"""Data broker presence checker — checks if the person appears on major people-search
and data broker sites.

These are legitimate public-web checks (HEAD request or search query) that show
up in a self-audit as lines the subject should consider removing. The arm does
NOT scrape the actual profiles (many require a login to see full data) — it only
confirms PRESENCE via search-engine indexed pages or public search results.

Sites checked:
  - Spokeo (email/name search)
  - Whitepages (name search)
  - BeenVerified (name/email search)
  - Pipl (email)
  - ZoomInfo (name)
  - Intelius (name/email)
  - PeekYou (handle/name)
  - Peekyou (username)
  - Radaris (name)
  - FastPeopleSearch (name)

All queries are via search engines (site: dork) — no direct API calls to brokers.
"""
from __future__ import annotations

import time

from ..http import Client
from ..models import Finding, ModuleResult
from .search_arm import GATE, serp_rows

_BROKER_DORKS: list[tuple[str, str]] = [
    # (site_name, dork_template)  — {0} = seed
    ("Spokeo",           'site:spokeo.com "{0}"'),
    ("Whitepages",       'site:whitepages.com "{0}"'),
    ("BeenVerified",     'site:beenverified.com "{0}"'),
    ("Intelius",         'site:intelius.com "{0}"'),
    ("PeekYou",          'site:peekyou.com "{0}"'),
    ("Radaris",          'site:radaris.com "{0}"'),
    ("ZoomInfo",         'site:zoominfo.com "{0}"'),
    ("FastPeopleSearch", 'site:fastpeoplesearch.com "{0}"'),
    ("TruePeopleSearch", 'site:truepeoplesearch.com "{0}"'),
    ("411",              'site:411.com "{0}"'),
    ("AnyWho",           'site:anywho.com "{0}"'),
    ("Pipl",             'site:pipl.com "{0}"'),
]


async def data_broker_check(client: Client, seed: str) -> ModuleResult:
    """Check if the seed appears on data broker / people-search sites."""
    if not GATE:
        return ModuleResult(skipped="data_broker: search disabled by TE_NO_SEARCH=1")

    findings: list[Finding] = []
    errors: list[str] = []
    stop = time.monotonic() + 60.0

    for site_name, dork_tpl in _BROKER_DORKS:
        if time.monotonic() >= stop:
            break
        query = dork_tpl.format(seed)
        try:
            rows, available = await serp_rows(client, query, timeout=8.0)
        except Exception as exc:
            errors.append(site_name + ": " + str(exc)[:40])
            continue
        if not available:
            continue
        for row in (rows or [])[:3]:
            url = row[0] if isinstance(row, (tuple, list)) and row else ""
            title = row[1] if isinstance(row, (tuple, list)) and len(row) > 1 else ""
            if not url:
                continue
            # filter: must be an actual profile/people page, not a homepage
            if site_name.lower() in url.lower() and len(url) > 30:
                findings.append(Finding(
                    kind="exposure",
                    source="data_broker",
                    title=site_name + " listing found",
                    url=url,
                    snippet="data broker presence: " + site_name + " indexed " + str(seed)[:60],
                    evidence="body_named",
                    tier=2,
                    data={
                        "class": "exposure",
                        "value": site_name + " listing: " + url[:120],
                        "field": "history",
                    },
                ))
                break  # one entry per broker is enough

    return ModuleResult(
        findings=findings,
        error=("; ".join(errors[:3]) if errors else None),
    )
