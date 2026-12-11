"""RSS/feed intelligence — blog/podcast discovery via feeds.

Personal blogs and podcasts often reveal real identities.

Sources:
  1. Feedly Search (keyless!):
     GET https://cloud.feedly.com/v3/search/feeds?query={handle}&count=5
     Returns: list of RSS feeds matching the query!
     Each feed has: feedId, title, website, description

  2. Listen Notes Podcast Search (keyless basic!):
     GET https://listen-api.listennotes.com/api/v2/search?q={handle}&type=podcast
     Requires auth — skip

  3. Podchaser:
     GET https://www.podchaser.com/search?query={handle}&searchType=podcasts

  4. RSS feed discovery:
     If we know someone's domain, check for /feed, /rss, /atom
     GET {domain}/feed → RSS
     GET {domain}/feed.xml → RSS
     GET {domain}/rss.xml → RSS
     Parse RSS: <managingEditor> or <author> tags contain name + email!

  5. Feedspot (keyless!):
     GET https://www.feedspot.com/infinitescroll/?searchkey={handle}&contenttype=blog
     Returns: blogs matching query

  6. Atom/RSS author fields:
     <author><name>Real Name</name><email>email@domain.com</email></author>
     This is GOLD — blog RSS feeds often have author email right in them!

  7. Ghost blog RSS:
     GET https://{handle}.ghost.io/rss/
     Author name in RSS

  8. Blogger/Blogspot:
     GET https://{handle}.blogspot.com/feeds/posts/default
     Returns: Atom feed with author info!

  9. WordPress.com:
     GET https://{handle}.wordpress.com/feed/
     Returns: RSS with author info!

  10. Medium RSS (keyless!):
      GET https://medium.com/@{handle}/feed
      Returns: RSS with articles and author info!

STRATEGY: Feedly feed search (discovers blogs!), Medium RSS (name in feed!), WP/Blogspot feeds
"""
from __future__ import annotations

import re
import xml.etree.ElementTree as ET

from ..http import Client
from ..models import Finding, ModuleResult


def _parse_rss_author(xml_text: str) -> dict:
    """Extract author name and email from RSS/Atom XML."""
    result = {}
    # Try managingEditor (RSS)
    me = re.search(r'<managingEditor>([^<]+)</managingEditor>', xml_text)
    if me:
        result["managing_editor"] = me.group(1).strip()
        # Format: "email@domain.com (Real Name)"
        em = re.search(r'([a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,})\s*\(([^)]+)\)', me.group(1))
        if em:
            result["email"] = em.group(1)
            result["name"] = em.group(2)

    # Try atom author
    name_m = re.search(r'<author>\s*<name>([^<]+)</name>', xml_text)
    email_m = re.search(r'<author>\s*<name>[^<]+</name>\s*<email>([^<]+)</email>', xml_text)
    if name_m:
        result["atom_name"] = name_m.group(1).strip()
    if email_m:
        result["atom_email"] = email_m.group(1).strip()

    # Also check <author> in item/entry tags
    item_author = re.search(r'<item>.*?<author>([^<]+)</author>', xml_text, re.DOTALL)
    if item_author:
        result["item_author"] = item_author.group(1).strip()

    return result


async def rss_intel(client: Client, seed: str) -> ModuleResult:
    """RSS intel: Feedly feed search (blog discovery!), Medium/WP/Blogspot RSS (name + email!)."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="rss_intel: no handle")

    findings: list[Finding] = []

    # 1. Feedly search API (keyless!)
    try:
        feedly_data = await client.get_json(
            "https://cloud.feedly.com/v3/search/feeds?query=" + handle + "&count=5",
        )
        if isinstance(feedly_data, dict):
            results = feedly_data.get("results") or []
            for feed in results[:3]:
                feed_title = feed.get("title") or ""
                website = feed.get("website") or ""
                feed_id = feed.get("feedId") or ""
                desc = feed.get("description") or ""

                if handle.lower() in (feed_title + " " + website + " " + feed_id).lower():
                    findings.append(Finding(
                        kind="signal", source="rss_intel",
                        title="Feedly feed: " + (feed_title or website or feed_id)[:50],
                        url=website or "",
                        snippet="Feedly: title=" + feed_title[:40]
                                + (" website=" + website[:30] if website else "")
                                + (" desc=" + desc[:30] if desc else ""),
                        evidence="api_check", tier=2,
                        data={"class": "news",
                              "value": "feedly_feed=" + (feed_title or website)[:40]},
                    ))
    except Exception:
        pass

    # 2. Medium RSS feed (extract author name)
    try:
        medium_resp = await client.get(
            "https://medium.com/@" + handle + "/feed",
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if medium_resp.status_code == 200:
            xml_text = medium_resp.text
            if "<rss" in xml_text or "<feed" in xml_text:
                author_data = _parse_rss_author(xml_text)

                if author_data.get("atom_name"):
                    name = author_data["atom_name"]
                    email = author_data.get("atom_email") or author_data.get("email") or ""

                    findings.append(Finding(
                        kind="identity", source="rss_intel",
                        title="Medium RSS author: " + name + " (@" + handle + ")",
                        url="https://medium.com/@" + handle,
                        snippet="Medium RSS: author_name=" + name
                                + (" email=" + email if email else ""),
                        evidence="api_check", tier=1,
                        data={"class": "identity",
                              "value": "medium_name=" + name
                                       + (" email=" + email if email else "")},
                    ))

                    if email:
                        findings.append(Finding(
                            kind="identity", source="rss_intel",
                            title="Medium RSS email: " + email,
                            url="https://medium.com/@" + handle,
                            snippet="Medium RSS: atom_email=" + email,
                            evidence="api_check", tier=1,
                            data={"class": "email", "value": email},
                            emit_lead={"kind": "email", "value": email},
                        ))
    except Exception:
        pass

    # 3. WordPress.com feed
    try:
        wp_resp = await client.get(
            "https://" + handle + ".wordpress.com/feed/",
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if wp_resp.status_code == 200 and ("<rss" in wp_resp.text or "<feed" in wp_resp.text):
            xml_text = wp_resp.text
            author_data = _parse_rss_author(xml_text)
            email = author_data.get("email") or author_data.get("atom_email") or ""
            name = author_data.get("name") or author_data.get("atom_name") or ""

            if email or name:
                findings.append(Finding(
                    kind="identity", source="rss_intel",
                    title="WordPress.com RSS: " + (name or handle)
                          + (" <" + email + ">" if email else ""),
                    url="https://" + handle + ".wordpress.com",
                    snippet="WordPress feed: name=" + (name or handle)
                            + (" email=" + email if email else ""),
                    evidence="api_check", tier=1,
                    data={"class": "identity",
                          "value": "wp_name=" + (name or handle)
                                   + (" email=" + email if email else "")},
                ))

                if email:
                    findings.append(Finding(
                        kind="identity", source="rss_intel",
                        title="WordPress.com feed email: " + email,
                        url="https://" + handle + ".wordpress.com",
                        snippet="WordPress feed: managingEditor=" + email,
                        evidence="api_check", tier=1,
                        data={"class": "email", "value": email},
                        emit_lead={"kind": "email", "value": email},
                    ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="rss_intel: no RSS/feed data for @" + handle)
    return ModuleResult(findings=findings)
