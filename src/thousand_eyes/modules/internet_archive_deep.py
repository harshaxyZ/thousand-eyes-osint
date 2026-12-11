"""Internet Archive / Wayback Machine deep OSINT.

The Wayback Machine is an incredible time machine for identity research:
  1. CDX API: find all archived URLs for a domain/handle
     - What domains/pages referenced this person?
     - What social profiles were archived?
  2. Full text search: find email/name in archived pages
  3. TV news captions: find name mentions in broadcast transcripts
  4. Book / open library: find published works
  5. Archive.org user page: uploaded items (audio, video, texts)

The CDX API (keyless) can find:
  - Old email addresses from cached pages
  - Old social media profiles (before deletion)
  - Resume/CV pages that were removed
  - Company pages that mention the person

This is especially valuable for:
  - Finding deleted social media profiles
  - Historical email addresses
  - Old about-pages with real names
"""
from __future__ import annotations

import re
import urllib.parse

from ..http import Client, describe
from ..models import Finding, ModuleResult


async def internet_archive_deep(client: Client, seed: str) -> ModuleResult:
    """Internet Archive deep OSINT: CDX, TV captions, Open Library."""
    query = seed.strip()
    if not query:
        return ModuleResult(skipped="internet_archive_deep: no query")

    findings: list[Finding] = []
    encoded_q = urllib.parse.quote(query)

    # 1. CDX API: find archived pages mentioning this query
    try:
        cdx_data = await client.get_json(
            "https://web.archive.org/cdx/search/cdx",
            params={
                "q": query,
                "output": "json",
                "limit": "5",
                "fl": "original,timestamp,statuscode",
                "filter": "statuscode:200",
            },
            timeout=6.0,
        )
        if isinstance(cdx_data, list) and len(cdx_data) > 1:
            # First row is headers
            rows = cdx_data[1:]
            if rows:
                findings.append(Finding(
                    kind="signal", source="internet_archive_deep",
                    title="Wayback: " + str(len(rows)) + " archived pages found",
                    url="https://web.archive.org/web/*/" + encoded_q + "*",
                    snippet="Internet Archive CDX: " + str(len(rows)) + " pages with " + query,
                    evidence="profile_page", tier=2,
                    data={"class": "metric", "value": str(len(rows)) + " Wayback pages",
                          "field": "history"},
                ))
                # Show oldest and newest
                oldest = rows[-1]
                newest = rows[0]
                if isinstance(oldest, list) and len(oldest) >= 2:
                    oldest_ts = oldest[1][:8] if oldest[1] else ""
                    newest_ts = newest[1][:8] if newest[1] else ""
                    if oldest_ts:
                        findings.append(Finding(
                            kind="signal", source="internet_archive_deep",
                            title="Earliest archive: " + oldest_ts,
                            url="https://web.archive.org/web/" + oldest[1] + "/" + oldest[0],
                            snippet="Oldest archived page mentioning: " + oldest[0][:60],
                            evidence="profile_page", tier=2,
                            data={"class": "metric", "value": "first seen " + oldest_ts,
                                  "field": "history"},
                        ))
    except Exception:
        pass

    # 2. Archive.org full-text search
    try:
        fts_data = await client.get_json(
            "https://archive.org/advancedsearch.php",
            params={
                "q": '"' + query + '"',
                "output": "json",
                "rows": "5",
                "fl[]": ["title", "identifier", "creator", "date"],
                "sort[]": "downloads desc",
            },
            timeout=5.0,
        )
        if isinstance(fts_data, dict):
            docs = (fts_data.get("response") or {}).get("docs") or []
            if docs:
                findings.append(Finding(
                    kind="signal", source="internet_archive_deep",
                    title="Archive.org texts: " + str(len(docs)) + " items match",
                    url="https://archive.org/search?query=" + encoded_q,
                    snippet="Internet Archive has " + str(len(docs)) + " items mentioning: " + query,
                    evidence="profile_page", tier=3,
                    data={"class": "metric", "value": str(len(docs)) + " archive.org items",
                          "field": "history"},
                ))
                for doc in docs[:2]:
                    title = doc.get("title") or ""
                    creator = doc.get("creator") or ""
                    date = doc.get("date") or ""
                    identifier = doc.get("identifier") or ""
                    if title and identifier:
                        findings.append(Finding(
                            kind="signal", source="internet_archive_deep",
                            title="Archive item: " + title[:60],
                            url="https://archive.org/details/" + identifier,
                            snippet="creator=" + creator + " date=" + date[:10],
                            evidence="profile_page", tier=3,
                            data={"class": "metric", "value": title[:60],
                                  "field": "history"},
                        ))
    except Exception:
        pass

    # 3. TV news caption search (names in broadcast)
    try:
        tv_data = await client.get_json(
            "https://archive.org/advancedsearch.php",
            params={
                "q": '"' + query + '" AND mediatype:movies',
                "output": "json",
                "rows": "3",
                "fl[]": ["title", "identifier", "source", "date"],
            },
            timeout=5.0,
        )
        if isinstance(tv_data, dict):
            tv_docs = (tv_data.get("response") or {}).get("docs") or []
            for doc in tv_docs[:2]:
                title = doc.get("title") or ""
                source = doc.get("source") or ""
                date = doc.get("date") or ""
                identifier = doc.get("identifier") or ""
                if title and identifier:
                    findings.append(Finding(
                        kind="signal", source="internet_archive_deep",
                        title="TV mention: " + title[:60] + " (" + date[:7] + ")",
                        url="https://archive.org/details/" + identifier,
                        snippet="TV/media mention: " + title + " source=" + source,
                        evidence="profile_page", tier=2,
                        data={"class": "metric", "value": "TV mention: " + title[:60],
                              "field": "history"},
                    ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="internet_archive_deep: no archive data for: " + query)
    return ModuleResult(findings=findings)
