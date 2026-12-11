"""Podcast RSS feed OSINT — author email, name, and show identity.

Podcast RSS feeds are a goldmine because podcast directories REQUIRE:
  1. Author email (required by Apple Podcasts for submission)
  2. Author name
  3. Show website
  4. Description

The RSS feed standard includes:
  <itunes:email> — required for podcast directory submission
  <itunes:author> — real name of the host
  <itunes:owner><itunes:email> — owner's email (more reliable than author)
  <link> — show website
  <managingEditor> — from RSS 2.0 spec, often email + name

Sources to find podcast RSS feeds:
  1. Spotify podcast search API (requires client credentials but free)
  2. Apple iTunes search API (completely keyless!):
     https://itunes.apple.com/search?term={query}&entity=podcast&limit=5
     Returns: feedUrl, collectionName, artistName
  3. Podchaser search
  4. Listen Notes API (free tier with key)

This arm takes a name or handle and searches for associated podcasts,
then fetches the RSS feed to extract author email and name.
"""
from __future__ import annotations

import re
import urllib.parse
import xml.etree.ElementTree as ET

from ..http import Client, describe
from ..models import Finding, ModuleResult


async def podcast_rss(client: Client, seed: str) -> ModuleResult:
    """Podcast RSS feed author email/name extraction."""
    query = seed.strip()
    if not query:
        return ModuleResult(skipped="podcast_rss: no query")

    findings: list[Finding] = []
    encoded_q = urllib.parse.quote(query)

    # 1. Apple iTunes Search API (keyless!)
    rss_feeds_to_check: list[tuple[str, str, str]] = []
    try:
        itunes_data = await client.get_json(
            "https://itunes.apple.com/search",
            params={"term": query, "entity": "podcast", "limit": "5"},
            timeout=5.0,
        )
        if isinstance(itunes_data, dict):
            podcasts = itunes_data.get("results") or []
            for podcast in podcasts[:3]:
                feed_url = podcast.get("feedUrl") or ""
                show_name = podcast.get("collectionName") or ""
                artist_name = podcast.get("artistName") or ""
                show_url = podcast.get("collectionViewUrl") or ""

                if show_name:
                    findings.append(Finding(
                        kind="signal", source="podcast_rss",
                        title="Podcast: " + show_name + (" by " + artist_name if artist_name else ""),
                        url=show_url or "https://podcasts.apple.com",
                        snippet="iTunes podcast: " + show_name + " artist=" + artist_name,
                        evidence="profile_page", tier=2,
                        data={"class": "metric", "value": "podcast=" + show_name},
                    ))

                if feed_url:
                    rss_feeds_to_check.append((feed_url, show_name, artist_name))
    except Exception:
        pass

    # 2. Parse RSS feeds for author email
    namespaces = {
        "itunes": "http://www.itunes.com/dtds/podcast-1.0.dtd",
        "atom": "http://www.w3.org/2005/Atom",
    }
    for feed_url, show_name, artist_name in rss_feeds_to_check[:2]:
        try:
            rss_resp = await client.get(
                feed_url,
                headers={"User-Agent": "Mozilla/5.0"},
                timeout=5.0,
                follow_redirects=True,
            )
            if rss_resp.status_code == 200:
                rss_text = rss_resp.text
                # Try XML parse
                try:
                    root = ET.fromstring(rss_text)
                    channel = root.find("channel") or root

                    # itunes:owner/itunes:email (most reliable)
                    owner = channel.find(
                        "itunes:owner", namespaces
                    )
                    if owner is not None:
                        owner_email = (owner.findtext("itunes:email", None, namespaces) or "").strip()
                        owner_name = (owner.findtext("itunes:name", None, namespaces) or "").strip()
                        if owner_email:
                            findings.append(Finding(
                                kind="identity", source="podcast_rss",
                                title="Podcast owner email: " + owner_email,
                                url=feed_url,
                                snippet="RSS itunes:owner email=" + owner_email
                                        + " name=" + owner_name + " show=" + show_name,
                                evidence="profile_page", tier=1,
                                data={"class": "email", "value": owner_email},
                                emit_lead={"kind": "email", "value": owner_email},
                            ))
                        if owner_name:
                            findings.append(Finding(
                                kind="identity", source="podcast_rss",
                                title="Podcast owner name: " + owner_name,
                                url=feed_url,
                                snippet="RSS itunes:owner name=" + owner_name,
                                evidence="profile_page", tier=1,
                                data={"class": "name", "value": owner_name},
                            ))

                    # managingEditor (RSS 2.0 format: "email@domain.com (Full Name)")
                    managing_editor = channel.findtext("managingEditor") or ""
                    if managing_editor:
                        em_m = re.match(r'([^\s]+@[^\s]+)\s*\(([^)]+)\)', managing_editor)
                        if em_m:
                            em = em_m.group(1).strip()
                            name = em_m.group(2).strip()
                            findings.append(Finding(
                                kind="identity", source="podcast_rss",
                                title="Podcast managingEditor: " + em,
                                url=feed_url,
                                snippet="managingEditor=" + managing_editor,
                                evidence="profile_page", tier=1,
                                data={"class": "email", "value": em},
                                emit_lead={"kind": "email", "value": em},
                            ))

                    # Show website
                    link = channel.findtext("link") or ""
                    if link and link.startswith("http"):
                        findings.append(Finding(
                            kind="signal", source="podcast_rss",
                            title="Podcast website: " + link[:60],
                            url=link,
                            snippet="RSS podcast website=" + link + " show=" + show_name,
                            evidence="profile_page", tier=2,
                            data={"class": "webmention", "value": link},
                        ))

                except ET.ParseError:
                    # Fallback: regex extraction
                    email_m = re.search(r'<(?:itunes:email|managingEditor)>([^<]{5,100})</(?:itunes:email|managingEditor)>', rss_text)
                    if email_m:
                        em = email_m.group(1).strip()
                        em_clean = re.search(r'[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z]{2,}', em)
                        if em_clean:
                            findings.append(Finding(
                                kind="identity", source="podcast_rss",
                                title="Podcast email: " + em_clean.group(),
                                url=feed_url,
                                snippet="RSS email=" + em_clean.group() + " show=" + show_name,
                                evidence="profile_page", tier=1,
                                data={"class": "email", "value": em_clean.group()},
                                emit_lead={"kind": "email", "value": em_clean.group()},
                            ))
        except Exception:
            continue

    if not findings:
        return ModuleResult(error="podcast_rss: no podcast found for: " + query)
    return ModuleResult(findings=findings)
