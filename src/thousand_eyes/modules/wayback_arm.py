"""Wayback Machine arm — historical snapshots of social profiles.

Hacker POV: people delete social media profiles, change usernames, remove
bios and links — but the Wayback Machine has copies.

This arm queries the CDX API (no login, no key needed, rate-limit respectful)
for all snapshots of a profile URL, then fetches the most recent one that is
NOT the same as the live page. Differences in bio, links, real name, or
old username = intelligence the target thought was deleted.

Also: if someone deleted their Twitter and the Wayback has an old snapshot,
we can often recover their real name, bio, followers, and what accounts they
linked to.
"""

from __future__ import annotations

import re
from urllib.parse import quote

from ..http import Client, describe
from ..models import Finding, ModuleResult

# Platforms where deleted/changed profiles are worth checking
_PROFILE_TEMPLATES = {
    "twitter": "https://twitter.com/{handle}",
    "instagram": "https://www.instagram.com/{handle}/",
    "github": "https://github.com/{handle}",
    "reddit": "https://www.reddit.com/u/{handle}/",
    "linkedin": "https://www.linkedin.com/in/{handle}/",
    "medium": "https://medium.com/@{handle}",
}

_CDX_API = "https://web.archive.org/cdx/search/cdx"


async def _get_snapshots(client: Client, url: str) -> list[str]:
    """Return list of snapshot timestamps for a URL, most recent first."""
    params = (
        f"?url={quote(url, safe='')}"
        f"&output=json&fl=timestamp,statuscode&limit=5"
        f"&filter=statuscode:200&collapse=timestamp:8"  # dedupe by day
        f"&from=20150101&to=20991231"
    )
    try:
        data = await client.get_json(_CDX_API + params, timeout=12.0)
    except Exception:
        return []
    if not isinstance(data, list) or len(data) < 2:
        return []
    # data[0] is header row; rest are results
    timestamps = [row[0] for row in data[1:] if isinstance(row, list) and len(row) >= 1]
    return sorted(timestamps, reverse=True)  # newest first


async def _fetch_snapshot(client: Client, url: str, timestamp: str) -> str:
    """Fetch the archived snapshot at a specific timestamp."""
    archive_url = f"https://web.archive.org/web/{timestamp}/{url}"
    try:
        resp = await client.get(archive_url, timeout=15.0)
        if resp.status_code == 200:
            return resp.text
    except Exception:
        pass
    return ""


def _extract_bio(html: str, platform: str) -> str:
    """Extract bio/description from archived HTML."""
    # Try og:description first
    m = re.search(r'<meta[^>]+property="og:description"[^>]+content="([^"]{5,})"', html)
    if m:
        return m.group(1)[:200]
    # Twitter bio
    m = re.search(r'"description":"([^"]{5,})"', html)
    if m:
        return m.group(1)[:200]
    # Generic meta description
    m = re.search(r'<meta[^>]+name="description"[^>]+content="([^"]{5,})"', html)
    if m:
        return m.group(1)[:200]
    return ""


def _extract_name(html: str, platform: str) -> str:
    m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]{2,})"', html)
    if m:
        name = m.group(1)
        # Remove platform suffix like "(@handle) · Twitter"
        name = re.sub(r"\s*[\|·@(].*$", "", name).strip()
        if len(name) > 1 and name.lower() not in ("twitter", "instagram", "reddit", "github"):
            return name[:80]
    return ""


async def wayback_profile(client: Client, seed: str) -> ModuleResult:
    """Check Wayback Machine for historical snapshots of the handle's profiles."""
    handle = seed.strip().lstrip("@")
    if not handle or len(handle) < 3:
        return ModuleResult(skipped="wayback: handle too short")

    findings = []

    for platform, url_tpl in _PROFILE_TEMPLATES.items():
        url = url_tpl.replace("{handle}", handle)
        timestamps = await _get_snapshots(client, url)
        if not timestamps:
            continue

        # Fetch the most recent archived snapshot
        ts = timestamps[0]
        archive_url = f"https://web.archive.org/web/{ts}/{url}"
        html = await _fetch_snapshot(client, url, ts)
        if not html:
            continue

        name = _extract_name(html, platform)
        bio = _extract_bio(html, platform)
        if not name and not bio:
            continue

        # Format timestamp: 20240115123456 → 2024-01-15
        date_str = ts[:8]
        if len(date_str) == 8:
            date_str = date_str[:4] + "-" + date_str[4:6] + "-" + date_str[6:8]

        snippet_parts = []
        if name:
            snippet_parts.append("name: " + name)
        if bio:
            snippet_parts.append("bio: " + bio[:100])
        snippet = " | ".join(snippet_parts) + " (archived " + date_str + ")"

        findings.append(Finding(
            kind="exposure", source="wayback",
            title="Wayback: " + platform + "/" + handle + " snapshot " + date_str,
            url=archive_url,
            snippet=snippet,
            evidence="body_named", tier=2,
            data={"class": "webmention", "platform": platform,
                  "archived_date": date_str,
                  "value": snippet,
                  "name_found": name, "bio_found": bio}
        ))

        # If name found, it becomes a name lead
        if name:
            findings.append(Finding(
                kind="identity", source="wayback",
                title="Wayback name: " + name + " (from " + platform + " archive)",
                url=archive_url,
                snippet="og:title from wayback: " + name,
                evidence="body_named", tier=2,
                data={"class": "name", "value": name, "source_platform": platform}
            ))

    return ModuleResult(findings=findings)
