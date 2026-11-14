"""Web search - keyless, via Bing's HTML SERP.

DuckDuckGo serves a 202 interstitial and Mojeek 403s automated queries, so Bing
is the one engine that still returns parseable results to a plain GET. Results
are treated as AMBIENT mentions only: a SERP hit is never promoted to a lead,
because only a page that still contains the identifier can prove anything.
"""

from __future__ import annotations

import os

GATE = os.environ.get("TE_BING") == "1"


import re

from ..http import Client, describe
from ..models import Finding, ModuleResult

BING = "https://www.bing.com/search"
BLOCK = re.compile(r'<li class="b_algo".*?</li>', re.S)
TITLE = re.compile(r'<h2[^>]*>\s*<a[^>]*href="([^"]+)"[^>]*>(.*?)</a>', re.S)
SNIP = re.compile(r'<p[^>]*>(.*?)</p>', re.S)


def _clean(text: str) -> str:
    return re.sub(r"<[^>]+>", "", text).replace("&amp;", "&").strip()


async def bing(client: Client, seed: str) -> ModuleResult:
    if not GATE:
        return ModuleResult(skipped="bing: disabled - engine ignores the query from this IP and serves "
                                    "unrelated filler (measured: adult spam for a username query). "
                                    "Set TE_BING=1 to experiment; use a self-hosted SearXNG instead.")
    try:
        body = await client.get_text(BING, params={"q": '"' + seed + '"', "count": "20"},
                                     cache=False, timeout=25.0)
    except Exception as exc:
        return ModuleResult(error="bing: " + describe(exc))
    if not body or len(body) < 1000:
        return ModuleResult(error="bing: short response (" + str(len(body or "")) + " bytes)")
    blocks = BLOCK.findall(body)
    if not blocks:
        # No b_algo block can mean "no results" OR a challenge page. Distinguish:
        if "b_results" in body:
            return ModuleResult()          # genuine empty result set
        return ModuleResult(error="bing: page had no result container (challenge or block), not a negative")
    out: list[Finding] = []
    for blk in blocks[:10]:
        m = TITLE.search(blk)
        if not m:
            continue
        url, title = m.group(1), _clean(m.group(2))[:110]
        sn = SNIP.search(blk)
        snippet = _clean(sn.group(1))[:200] if sn else "search result"
        if not url.startswith("http"):
            continue
        # A SERP hit is only a mention if the result itself carries the seed.
        # Without this, Bing's generic filler (adult spam, thesaurus pages)
        # becomes "your mentions" - the worst fabrication in this build.
        blob = (title + " " + snippet + " " + url).lower()
        needle = seed.lower().lstrip("@")
        if len(needle) >= 4 and needle not in blob:
            continue
        if "bing.com/ck/a" in url:
            continue  # redirect wrapper: the destination is not proven
        out.append(Finding(kind="exposure", source="bing", title="mention: " + title,
                           url=url, snippet=snippet, tier=3,
                           data={"class": "webmention", "engine": "bing"}))
    if blocks and not out:
        return ModuleResult(error="bing: " + str(len(blocks)) + " raw results, 0 contained the seed - "
                                  "engine ignored the query (fabrication risk), not a negative")
    return ModuleResult(findings=out, checked=max(1, len(blocks)))


DORKS = [
    'site:pastebin.com "{s}"',
    'site:rentry.co "{s}"',
    'filetype:pdf "{s}"',
    'filetype:xls "{s}"',
    'inurl:profile "{s}"',
    '"{s}" email',
    '"{s}" resume',
]


async def bing_dorks(client: Client, seed: str) -> ModuleResult:
    if not GATE:
        return ModuleResult(skipped="bing_dorks: disabled - no trustworthy keyless SERP from this IP "
                                    "(see bing); set TE_BING=1 to experiment")
    out: list[Finding] = []
    checked = 0
    for dork in DORKS:
        q = dork.format(s=seed)
        try:
            body = await client.get_text(BING, params={"q": q, "count": "20"}, cache=False, timeout=25.0)
        except Exception:
            continue
        checked += 1
        for blk in BLOCK.findall(body)[:4]:
            m = TITLE.search(blk)
            if not m:
                continue
            url, title = m.group(1), _clean(m.group(2))[:90]
            if not url.startswith("http") or "bing.com/ck/a" in url:
                continue
            if seed.lower().lstrip("@") not in (title + " " + url).lower():
                continue
            out.append(Finding(kind="exposure", source="bing_dorks",
                               title="dork hit: " + title, url=url, snippet=q, tier=3,
                               data={"class": "dork", "dork": dork}))
    if not checked:
        return ModuleResult(error="bing_dorks: every dork request failed")
    return ModuleResult(findings=out, checked=checked)
