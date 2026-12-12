"""Substack intelligence — newsletter author lookup.

Sources:
  1. {handle}.substack.com/api/v1/homepage?limit=5
     Returns JSON: publication.name, author.name, author.bio, author.id
  2. substack.com/@{handle} — og:title for real name fallback
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


async def substack_intel(client: Client, seed: str) -> ModuleResult:
    """Substack: publication API (author name + bio) + profile og:title."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="substack_intel: no handle")

    findings: list[Finding] = []

    # 1. Substack publication homepage API (keyless!)
    try:
        resp = await client.get(
            "https://" + handle + ".substack.com/api/v1/homepage?limit=5",
            headers={"User-Agent": "Mozilla/5.0", "Accept": "application/json"},
        )
        if resp.status_code == 200:
            data = resp.json()
            pub = data.get("publication") or {}
            pub_name = str(pub.get("name") or "").strip()
            pub_description = str(pub.get("description") or "").strip()[:100]

            # Author info is nested differently depending on API version
            author = data.get("author") or {}
            author_posts = (data.get("posts") or [{}])[0]
            author_name = (str(author.get("name") or "").strip()
                          or str(author.get("display_name") or "").strip()
                          or str((author_posts.get("publishedBylines") or [{}])[0].get("name") or "").strip())
            author_id = str(author.get("id") or author.get("user_id") or "").strip()
            bio = str(author.get("bio") or "").strip()[:100]

            if pub_name or author_name:
                snippet_parts = ["handle=" + handle]
                if pub_name:
                    snippet_parts.append("publication=" + pub_name[:60])
                if author_name:
                    snippet_parts.append("author=" + author_name)
                if author_id:
                    snippet_parts.append("author_id=" + author_id)

                findings.append(Finding(
                    kind="identity", source="substack_intel",
                    title="Substack: " + handle
                          + (" — " + pub_name if pub_name else "")
                          + (" by " + author_name if author_name else ""),
                    url="https://" + handle + ".substack.com",
                    snippet="Substack: " + " ".join(snippet_parts),
                    evidence="api_check", tier=1,
                    data={"class": "identity", "platform": "substack",
                          "value": handle, "pub_name": pub_name,
                          "real_name": author_name, "author_id": author_id,
                          "bio": bio},
                ))
    except Exception:
        pass

    # 2. Substack profile page og:title
    try:
        resp2 = await client.get(
            "https://substack.com/@" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if resp2.status_code == 200:
            html = resp2.text
            og_m = re.search(
                r'<meta[^>]+property=["\']og:title["\'][^>]+content=["\']([^"\']{1,200})["\']',
                html, re.IGNORECASE)
            if not og_m:
                og_m = re.search(
                    r'<meta[^>]+content=["\']([^"\']{1,200})["\'][^>]+property=["\']og:title["\']',
                    html, re.IGNORECASE)
            if og_m:
                raw = og_m.group(1).strip()
                raw = re.sub(r'\s*[-–|]\s*Substack.*$', '', raw, flags=re.IGNORECASE).strip()
                if raw and raw.lower() != handle.lower() and "substack" not in raw.lower():
                    # Only add if not already found above
                    already = any(raw in f.title or raw in f.snippet for f in findings)
                    if not already:
                        findings.append(Finding(
                            kind="identity", source="substack_intel",
                            title="Substack profile: @" + handle + " → " + raw,
                            url="https://substack.com/@" + handle,
                            snippet="Substack og:title=" + raw + " handle=" + handle,
                            evidence="page_check", tier=1,
                            data={"class": "identity", "platform": "substack",
                                  "value": handle, "real_name": raw},
                        ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="substack_intel: no data for " + handle)
    return ModuleResult(findings=findings)
