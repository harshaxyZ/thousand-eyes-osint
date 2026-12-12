"""News and media mention intelligence — RSS-based public mention discovery.

Checks whether the subject's handle or name appears in public news feeds and
community platforms using keyless RSS/JSON endpoints.

Sources:
  1. Google News RSS: https://news.google.com/rss/search?q="{handle}"&hl=en-US
  2. Hacker News RSS: https://hnrss.org/newest?q={handle}
  3. Reddit search:   https://www.reddit.com/search.json?q={handle}&type=link

All sources are keyless. Only public, indexed mentions are returned.
"""

from __future__ import annotations

import re
import xml.etree.ElementTree as ET

from ..http import Client
from ..models import Finding, ModuleResult

_MAX_PER_SOURCE = 3
_TITLE_RE = re.compile(r"<title[^>]*>([^<]+)</title>")
_LINK_RE = re.compile(r"<link[^>]*/?>([^<]*)</link>|<link[^>]*href=['\"]([^'\"]+)['\"]")


def _parse_rss_items(xml_text: str, limit: int = _MAX_PER_SOURCE) -> list[tuple[str, str]]:
    """Return up to `limit` (title, link) pairs from an RSS/Atom feed."""
    items: list[tuple[str, str]] = []
    try:
        root = ET.fromstring(xml_text)
    except Exception:
        return items
    ns = {"atom": "http://www.w3.org/2005/Atom"}
    # RSS 2.0
    for item in root.iter("item"):
        title_el = item.find("title")
        link_el = item.find("link")
        title = (title_el.text or "").strip() if title_el is not None else ""
        link = (link_el.text or "").strip() if link_el is not None else ""
        if title:
            items.append((title[:120], link))
        if len(items) >= limit:
            break
    # Atom
    if not items:
        for entry in root.findall("atom:entry", ns) or root.findall("entry"):
            title_el = entry.find("atom:title", ns) or entry.find("title")
            link_el = (entry.find("atom:link", ns) or entry.find("link"))
            title = (title_el.text or "").strip() if title_el is not None else ""
            link = ""
            if link_el is not None:
                link = link_el.get("href", "") or (link_el.text or "")
            if title:
                items.append((title[:120], link.strip()))
            if len(items) >= limit:
                break
    return items


async def news_mention_intel(client: Client, seed: str) -> ModuleResult:
    """Check Google News RSS, Hacker News RSS, and Reddit for public mentions."""
    handle = seed.split("@")[0] if "@" in seed else seed
    handle = handle.strip().lstrip("@")
    if not handle or len(handle) < 3:
        return ModuleResult(findings=[])

    findings: list[Finding] = []
    evidence_type = "email_keyed" if "@" in seed else "body_named"

    # --- 1. Google News RSS ---
    try:
        r = await client.get(
            f'https://news.google.com/rss/search?q="{handle}"&hl=en-US&gl=US&ceid=US:en',
            timeout=10.0,
        )
        if r.status_code == 200:
            for title, link in _parse_rss_items(r.text):
                findings.append(Finding(
                    kind="signal",
                    source="news_mention_intel",
                    title=f"News: {title}",
                    url=link,
                    snippet=f'Google News mention for "{handle}"',
                    confidence=0.6,
                    evidence=evidence_type,
                    tier=2,
                    data={
                        "class": "news",
                        "field": "news_mention",
                        "value": title,
                        "platform": "google_news",
                    },
                ))
    except Exception:
        pass

    # --- 2. Hacker News RSS ---
    try:
        r = await client.get(
            f"https://hnrss.org/newest?q={handle}",
            timeout=8.0,
        )
        if r.status_code == 200:
            for title, link in _parse_rss_items(r.text):
                findings.append(Finding(
                    kind="signal",
                    source="news_mention_intel",
                    title=f"HN: {title}",
                    url=link,
                    snippet=f'Hacker News mention for "{handle}"',
                    confidence=0.5,
                    evidence=evidence_type,
                    tier=2,
                    data={
                        "class": "news",
                        "field": "news_mention",
                        "value": title,
                        "platform": "hacker_news",
                    },
                ))
    except Exception:
        pass

    # --- 3. Reddit search ---
    try:
        r = await client.get(
            f"https://www.reddit.com/search.json?q={handle}&type=link&sort=relevance&limit=5",
            timeout=10.0,
            headers={"User-Agent": "thousand-eyes-osint/1.0"},
        )
        if r.status_code == 200:
            data = r.json() or {}
            children = (data.get("data") or {}).get("children") or []
            count = 0
            for child in children:
                post = (child.get("data") or {})
                title = str(post.get("title") or "").strip()
                url = str(post.get("url") or "").strip()
                permalink = "https://www.reddit.com" + str(post.get("permalink") or "")
                if not title:
                    continue
                findings.append(Finding(
                    kind="signal",
                    source="news_mention_intel",
                    title=f"Reddit: {title[:100]}",
                    url=permalink,
                    snippet=f'Reddit post mentioning "{handle}"',
                    confidence=0.5,
                    evidence=evidence_type,
                    tier=2,
                    data={
                        "class": "forum",
                        "field": "forum_mention",
                        "value": title,
                        "platform": "reddit",
                    },
                ))
                count += 1
                if count >= _MAX_PER_SOURCE:
                    break
    except Exception:
        pass

    return ModuleResult(findings=findings)
