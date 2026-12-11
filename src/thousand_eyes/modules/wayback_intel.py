"""Wayback Machine deep intelligence — archive history, deleted content, old profiles.

The Wayback Machine is an OSINT goldmine:
  - Find deleted profile pages (Instagram, Twitter, LinkedIn)
  - See who someone was before they changed their username
  - Find email addresses in old "About" pages
  - Discover old company affiliations
  - See old LinkedIn profiles, Twitter bios
  - Find old GitHub profiles before name change

Wayback APIs (all completely keyless):

  1. Wayback Availability API:
     GET https://archive.org/wayback/available?url={url}
     Returns: closest snapshot URL + timestamp

  2. Wayback CDX API (most powerful!):
     GET https://web.archive.org/cdx/search/cdx?url={url}&output=json&limit=10&fl=timestamp,statuscode,original
     Returns: all snapshots of a URL!
     Can search: twitter.com/{handle}, linkedin.com/in/{handle}, etc.

  3. Wayback CDX for email mentions:
     GET https://web.archive.org/cdx/search/cdx?url=*.com&output=json&fl=original&filter=original:.*{email}.*
     (Too broad — use specific site searches instead)

  4. GitHub username history via Wayback:
     GET https://web.archive.org/cdx/search/cdx?url=github.com/{handle}*&output=json&limit=5
     If original URL = github.com/oldhandle → reveals old username!

  5. Twitter bio history:
     GET https://web.archive.org/cdx/search/cdx?url=twitter.com/{handle}&output=json&limit=10
     Multiple snapshots → fetch each to see bio changes!

  6. LinkedIn profile history:
     GET https://web.archive.org/cdx/search/cdx?url=linkedin.com/in/{handle}&output=json

  7. Personal website history:
     Wayback + their domain → see old About/Contact pages

  8. Instagram history:
     GET https://web.archive.org/cdx/search/cdx?url=instagram.com/{handle}&output=json

  9. Wayback CDX for subdomains:
     GET https://web.archive.org/cdx/search/cdx?url=*.{domain}&output=json&collapse=urlkey&limit=20
     Finds ALL subdomains ever crawled!

  10. Archive.today (alternative):
      GET https://archive.ph/{url}
      Independent archive, different coverage

STRATEGY: CDX for profile history → fetch old bio snapshots → extract info
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


async def wayback_intel(client: Client, seed: str) -> ModuleResult:
    """Wayback Intel: CDX history for Twitter/Instagram/LinkedIn profiles."""
    seed_clean = seed.strip().lstrip("@")
    if not seed_clean:
        return ModuleResult(skipped="wayback_intel: no seed")

    findings: list[Finding] = []

    # Determine if handle or domain
    is_domain = "." in seed_clean and " " not in seed_clean and "@" not in seed_clean

    if is_domain:
        target_urls = [
            "https://" + seed_clean,
            "http://" + seed_clean,
        ]
    else:
        handle = seed_clean
        target_urls = [
            "twitter.com/" + handle,
            "instagram.com/" + handle,
            "linkedin.com/in/" + handle,
        ]

    for target_url in target_urls[:2]:
        try:
            cdx_data = await client.get_json(
                "https://web.archive.org/cdx/search/cdx",
                params={
                    "url": target_url,
                    "output": "json",
                    "limit": "10",
                    "fl": "timestamp,statuscode,original",
                    "filter": "statuscode:200",
                },
            )
            if isinstance(cdx_data, list) and len(cdx_data) > 1:
                # First row is headers, rest are results
                rows = cdx_data[1:]
                if rows:
                    # Determine platform from URL
                    platform = "web"
                    if "twitter.com" in target_url:
                        platform = "twitter"
                    elif "instagram.com" in target_url:
                        platform = "instagram"
                    elif "linkedin.com" in target_url:
                        platform = "linkedin"
                    elif is_domain:
                        platform = "domain"

                    earliest = rows[-1] if rows else None
                    latest = rows[0] if rows else None

                    earliest_ts = earliest[0] if earliest else ""
                    latest_ts = latest[0] if latest else ""

                    # Format timestamps: 20120415123456 → 2012-04-15
                    def fmt_ts(ts):
                        if len(ts) >= 8:
                            return ts[:4] + "-" + ts[4:6] + "-" + ts[6:8]
                        return ts

                    snapshot_count = len(rows)
                    earliest_date = fmt_ts(earliest_ts)
                    latest_date = fmt_ts(latest_ts)

                    findings.append(Finding(
                        kind="signal", source="wayback_intel",
                        title="Wayback: " + platform + " history " + earliest_date + " → " + latest_date
                              + " (" + str(snapshot_count) + " snaps)",
                        url="https://web.archive.org/web/*/" + target_url,
                        snippet="Wayback CDX: platform=" + platform + " earliest=" + earliest_date
                                + " latest=" + latest_date + " count=" + str(snapshot_count),
                        evidence="api_check", tier=2,
                        data={"class": "news",
                              "value": "wayback_history=" + platform + " first=" + earliest_date},
                    ))

                    # Fetch oldest snapshot to get old bio
                    if earliest and platform in ("twitter", "instagram", "linkedin"):
                        oldest_ts = earliest[0]
                        oldest_url = earliest[2] if len(earliest) > 2 else target_url
                        archive_url = "https://web.archive.org/web/" + oldest_ts + "/" + oldest_url
                        try:
                            snap_resp = await client.get(archive_url, headers={"User-Agent": "Mozilla/5.0"})
                            if snap_resp.status_code == 200:
                                snap_html = snap_resp.text
                                # Extract email from old pages
                                email_m = re.search(r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}', snap_html)
                                if email_m:
                                    old_email = email_m.group(0).lower()
                                    if "noreply" not in old_email and "wayback" not in old_email:
                                        findings.append(Finding(
                                            kind="identity", source="wayback_intel",
                                            title="Wayback " + platform + " old email: " + old_email,
                                            url=archive_url,
                                            snippet="Wayback: old " + platform + " snapshot contains " + old_email,
                                            evidence="profile_page", tier=1,
                                            data={"class": "email", "value": old_email},
                                            emit_lead={"kind": "email", "value": old_email},
                                        ))
                        except Exception:
                            pass

        except Exception:
            continue

    if not findings:
        return ModuleResult(error="wayback_intel: no archive history for: " + seed_clean[:40])
    return ModuleResult(findings=findings)
