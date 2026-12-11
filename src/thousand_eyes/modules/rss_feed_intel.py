"""RSS/Atom feed intelligence — blog posts, newsletters, podcast feeds.

Personal RSS feeds are incredibly rich identity signals:
  1. Direct URL patterns:
     - {domain}/feed
     - {domain}/feed.xml
     - {domain}/rss.xml
     - {domain}/atom.xml
     - {domain}/index.xml (Hugo)
     - {domain}/feeds/posts/default (Blogger)
     - {domain}/blog/feed
     - medium.com/feed/@{handle}
     - substack.com/feed
     - {handle}.substack.com/feed

  2. What feeds reveal:
     - <author><name>Real Name</name><email>author@email.com</email></author>
     - <managingEditor>email@domain.com (Real Name)</managingEditor>
     - <generator>WordPress|Ghost|Jekyll|Hugo</generator>
     - Post titles, dates, categories → interests, timeline
     - First post date → online presence age
     - <copyright>Name © 2023</copyright>

  3. Feed discovery:
     GET {domain}/feed → check if valid XML
     Parse <channel> or <feed> element for author info

  4. Medium feed (keyless):
     GET https://medium.com/feed/@{handle}
     Returns: Atom feed with author name, posts, dates

  5. Substack feed:
     GET https://{handle}.substack.com/feed
     Returns: RSS feed with author name, newsletter description

  6. Ghost blog feed:
     GET https://{domain}/ghost/feed/
     Returns: RSS with author info

  7. WordPress:
     GET {domain}/?feed=rss2
     Returns: managingEditor email + name
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


def _parse_rss_author(xml: str) -> dict:
    """Extract author info from RSS/Atom XML."""
    result = {}

    # <author><name>...</name><email>...</email></author> (Atom)
    atom_author_m = re.search(r'<author>\s*<name>([^<]{1,80})</name>\s*(?:<email>([^<]{1,80})</email>)?', xml, re.S)
    if atom_author_m:
        result["name"] = atom_author_m.group(1).strip()
        if atom_author_m.group(2):
            result["email"] = atom_author_m.group(2).strip()

    # <managingEditor>email (Name)</managingEditor>
    if not result.get("name"):
        managing_m = re.search(r'<managingEditor>([^<]{3,100})</managingEditor>', xml)
        if managing_m:
            raw = managing_m.group(1).strip()
            # Format: "email@domain.com (Full Name)"
            name_m = re.search(r'\(([^)]{2,60})\)', raw)
            email_m = re.match(r'([^\s]+@[^\s]+)', raw)
            if name_m:
                result["name"] = name_m.group(1).strip()
            if email_m and "@" in email_m.group(1):
                result["email"] = email_m.group(1).lower()

    # <dc:creator>Name</dc:creator>
    if not result.get("name"):
        dc_m = re.search(r'<dc:creator><!?\[?CDATA\[?([^\]<]{2,60})', xml)
        if not dc_m:
            dc_m = re.search(r'<dc:creator>([^<]{2,60})</dc:creator>', xml)
        if dc_m:
            result["name"] = dc_m.group(1).strip()

    # <copyright> line
    copyright_m = re.search(r'<copyright>([^<]{2,100})</copyright>', xml, re.I)
    if copyright_m:
        raw = copyright_m.group(1).strip()
        # "© 2024 John Doe" or "John Doe © 2024"
        name_from_copyright = re.sub(r'©.*?\d{4}|copyright.*?\d{4}|\d{4}|©', '', raw, flags=re.I).strip()
        if name_from_copyright and len(name_from_copyright) > 2:
            result["copyright_name"] = name_from_copyright

    # Email anywhere in top-level channel (not in items)
    # Only look in first 2000 chars (channel header)
    header = xml[:3000]
    emails = re.findall(r'[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z]{2,}', header)
    emails = [e for e in emails if not e.endswith(("@example.com", "@w3.org", "@wordpress.org"))]
    if emails and not result.get("email"):
        result["email"] = emails[0].lower()

    # Generator
    gen_m = re.search(r'<generator[^>]*>([^<]{2,50})</generator>', xml, re.I)
    if gen_m:
        result["generator"] = gen_m.group(1).strip()

    return result


async def rss_feed_intel(client: Client, seed: str) -> ModuleResult:
    """RSS/Atom feed intelligence: author name, email from blog/newsletter feeds."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="rss_feed_intel: no handle")

    findings: list[Finding] = []

    # Try feed URLs for this handle
    feed_urls = [
        "https://medium.com/feed/@" + handle,
        "https://" + handle + ".substack.com/feed",
        "https://" + handle + ".github.io/feed.xml",
        "https://" + handle + ".github.io/feed",
        "https://" + handle + ".github.io/atom.xml",
        "https://" + handle + ".hashnode.dev/rss.xml",
        "https://" + handle + ".bearblog.dev/feed/",
    ]

    for feed_url in feed_urls:
        try:
            resp = await client.get(
                feed_url,
                headers={"User-Agent": "Mozilla/5.0"},
                timeout=4.0,
                follow_redirects=True,
            )
            if resp.status_code != 200:
                continue

            content_type = resp.headers.get("content-type", "")
            text = resp.text
            if not text or len(text) < 100:
                continue

            # Check it's actually XML/RSS
            if not any(x in text[:200] for x in ("<rss", "<feed", "<?xml", "<channel", "atom")):
                continue

            # Parse title
            title_m = re.search(r'<title><!?\[?CDATA\[?([^\]<]{2,100})', text)
            if not title_m:
                title_m = re.search(r'<title>([^<]{2,100})</title>', text)
            feed_title = title_m.group(1).strip() if title_m else ""

            # Parse author info
            info = _parse_rss_author(text)

            platform = "rss"
            if "substack.com" in feed_url:
                platform = "substack"
            elif "medium.com" in feed_url:
                platform = "medium"
            elif "github.io" in feed_url:
                platform = "github_pages"
            elif "hashnode" in feed_url:
                platform = "hashnode"

            if feed_title or info.get("name"):
                findings.append(Finding(
                    kind="account", source="rss_feed_intel",
                    title=(platform.capitalize() + " feed: " + feed_title)[:80],
                    url=feed_url,
                    snippet="Feed: title=" + feed_title + " author=" + info.get("name", "?"),
                    evidence="profile_page", tier=1,
                    data={"class": "account", "platform": platform},
                ))

            if info.get("name") and info["name"].lower() != handle.lower():
                findings.append(Finding(
                    kind="identity", source="rss_feed_intel",
                    title="Feed author name: " + info["name"],
                    url=feed_url,
                    snippet="RSS feed author: " + info["name"] + " from " + feed_url,
                    evidence="profile_page", tier=1,
                    data={"class": "name", "value": info["name"]},
                ))

            if info.get("email"):
                em = info["email"]
                findings.append(Finding(
                    kind="identity", source="rss_feed_intel",
                    title="Feed author email: " + em,
                    url=feed_url,
                    snippet="RSS feed email: " + em + " from " + feed_url,
                    evidence="profile_page", tier=1,
                    data={"class": "email", "value": em},
                    emit_lead={"kind": "email", "value": em},
                ))

            if findings:
                break  # Got data from first successful feed
        except Exception:
            continue

    if not findings:
        return ModuleResult(error="rss_feed_intel: no feed found for: " + handle)
    return ModuleResult(findings=findings)
