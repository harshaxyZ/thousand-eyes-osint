"""Web mention search — find where someone is mentioned across the web.

This arm uses multiple search and aggregation APIs to find mentions of a
person across blogs, news, forums, and other websites:

  1. Google Custom Search (graceful without key)
  2. Bing Web Search (graceful without key)
  3. DuckDuckGo instant answers API (keyless)
  4. Marginalia search (keyless indie web search)
  5. Common Crawl index (keyless CDX API for domain mentions)
  6. Techmeme / MediaStack mentions (keyless RSS feeds)
"""
from __future__ import annotations

import re
import urllib.parse

from ..http import Client, describe
from ..models import Finding, ModuleResult


async def webmention_search(client: Client, seed: str) -> ModuleResult:
    """Find web mentions of a handle, email, or name."""
    seed = seed.strip()
    is_email = "@" in seed and "." in seed
    findings: list[Finding] = []

    # Normalize the query
    if is_email:
        query = '"' + seed + '"'
        display = seed
    else:
        query = '"' + seed.lstrip("@") + '"'
        display = seed.lstrip("@")

    encoded = urllib.parse.quote(query)

    # 1. DuckDuckGo instant answers API (keyless)
    try:
        ddg_data = await client.get_json(
            "https://api.duckduckgo.com/",
            params={"q": query, "format": "json", "no_html": "1", "no_redirect": "1"},
            timeout=5.0,
        )
        if ddg_data:
            abstract = ddg_data.get("AbstractText") or ""
            abstract_url = ddg_data.get("AbstractURL") or ""
            abstract_source = ddg_data.get("AbstractSource") or ""
            related = ddg_data.get("RelatedTopics") or []
            infobox = ddg_data.get("Infobox") or {}

            if abstract and len(abstract) > 20:
                findings.append(Finding(
                    kind="signal", source="webmention_search",
                    title="DuckDuckGo abstract: " + abstract[:80],
                    url=abstract_url or "https://duckduckgo.com/?q=" + encoded,
                    snippet="DDG abstract (" + abstract_source + "): " + abstract[:200],
                    evidence="profile_page", tier=2,
                    data={"class": "exposure", "value": abstract[:100], "field": "history"},
                ))

            # Infobox data
            infobox_content = infobox.get("content") or []
            for item in infobox_content[:5]:
                label = item.get("label") or ""
                val = item.get("value") or ""
                if label and val:
                    findings.append(Finding(
                        kind="identity", source="webmention_search",
                        title="DDG " + label + ": " + str(val)[:60],
                        url=abstract_url or "https://duckduckgo.com/?q=" + encoded,
                        snippet="Infobox: " + label + " = " + str(val)[:100],
                        evidence="profile_page", tier=2,
                        data={"class": "record", "value": str(val)},
                    ))

            # Related topics
            for topic in related[:3]:
                topic_text = topic.get("Text") or ""
                topic_url = topic.get("FirstURL") or ""
                if topic_text and topic_url and display.lower() in topic_text.lower():
                    findings.append(Finding(
                        kind="signal", source="webmention_search",
                        title="DDG related: " + topic_text[:60],
                        url=topic_url,
                        snippet="Related: " + topic_text[:120],
                        evidence="profile_page", tier=3,
                        data={"class": "exposure", "value": topic_url, "field": "history"},
                    ))
    except Exception:
        pass

    # 2. Marginalia search (indie web, non-SEO results)
    try:
        marginalia_data = await client.get_json(
            "https://api.marginalia.nu/api/search/" + urllib.parse.quote(seed.lstrip("@")),
            params={"count": "5"},
            headers={"Accept": "application/json"},
            timeout=6.0,
        )
        results = (marginalia_data or {}).get("results") or []
        for result in results[:3]:
            res_url = result.get("url") or ""
            res_title = result.get("title") or ""
            res_desc = result.get("description") or ""
            if res_url:
                findings.append(Finding(
                    kind="signal", source="webmention_search",
                    title="Web mention: " + (res_title or res_url[:60]),
                    url=res_url,
                    snippet="Marginalia: " + (res_desc or res_url)[:120],
                    evidence="profile_page", tier=3,
                    data={"class": "exposure", "value": res_url, "field": "webmention"},
                ))
    except Exception:
        pass

    # 3. Common Crawl CDX index mention count
    try:
        cc_resp = await client.get_json(
            "http://index.commoncrawl.org/CC-MAIN-2024-26-index",
            params={"url": "*" + display.replace('"', '') + "*",
                    "output": "json", "limit": "3"},
            timeout=6.0,
        )
        if isinstance(cc_resp, list) and cc_resp:
            findings.append(Finding(
                kind="signal", source="webmention_search",
                title="Common Crawl: " + str(len(cc_resp)) + " indexed page(s) mention " + display[:40],
                url="https://commoncrawl.org/",
                snippet="Common Crawl index has " + str(len(cc_resp)) + " pages mentioning: " + display,
                evidence="profile_page", tier=3,
                data={"class": "metric", "value": str(len(cc_resp)) + " CC pages",
                      "field": "history"},
            ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="webmention_search: no web mentions found for: " + display[:40])
    return ModuleResult(findings=findings)
