"""Wayback Machine CDX deep mining — historical data extraction.

The Internet Archive Wayback Machine has snapshots of billions of pages.
The CDX API lets us query what was captured — keyless!

What we can find:
  1. All URLs captured for a domain → find old profiles, paths
  2. Snapshots of a specific URL over time → what changed?
  3. Emails in page snapshots → old email addresses!
  4. Social links in snapshots → old social profiles!

CDX API (keyless!):
  GET https://web.archive.org/cdx/search/cdx?url={domain}*&output=json&fl=timestamp,original,mimetype,statuscode&collapse=urlkey&limit=100

Returns: list of [timestamp, url, mimetype, statuscode]

Useful queries:
  - Domain wildcard: url={domain}* → all pages for domain
  - Specific URL: url={url} → all snapshots of one URL
  - Text search: not supported in CDX (must fetch actual snapshots)

For handle/email: search for pages linking to their profiles
  - url=twitter.com/{handle}* → all Twitter profile snapshots!
  - url=github.com/{handle}* → all GitHub pages for handle!

Key insight: If we find the OLDEST snapshot of their Twitter/GitHub,
we know when they registered! That's the registration date!

Also: CDX gives us REDIRECT targets → find where profiles moved
"""
from __future__ import annotations

import re
from urllib.parse import quote_plus

from ..http import Client
from ..models import Finding, ModuleResult


async def wayback_deep(client: Client, seed: str) -> ModuleResult:
    """Wayback CDX deep: account registration dates, old URLs, historical data."""
    seed = seed.strip().lstrip("@")
    if not seed:
        return ModuleResult(skipped="wayback_deep: no seed")

    findings: list[Finding] = []
    is_email = "@" in seed and "." in seed.split("@")[-1]
    is_domain = "." in seed and " " not in seed and "@" not in seed

    if is_email:
        # Mine wayback for email mentions in old pages
        try:
            cdx_resp = await client.get_json(
                "https://web.archive.org/cdx/search/cdx?url=*&output=json"
                + "&fl=timestamp,original&limit=5&filter=original:.*" + quote_plus(seed.replace("@", "%40")),
            )
            if isinstance(cdx_resp, list) and len(cdx_resp) > 1:
                rows = cdx_resp[1:]  # Skip header
                if rows:
                    oldest = rows[0]
                    ts = oldest[0] if oldest else ""
                    year = ts[:4] if ts else ""
                    findings.append(Finding(
                        kind="signal", source="wayback_deep",
                        title="Wayback: email found in " + str(len(rows)) + " archived page(s)",
                        url="https://web.archive.org/web/*/" + quote_plus(seed),
                        snippet="Wayback CDX: email=" + seed + " oldest=" + year,
                        evidence="api_check", tier=2,
                        data={"class": "exposure",
                              "value": "wayback_hits=" + str(len(rows))},
                    ))
        except Exception:
            pass

    elif is_domain:
        # Mine wayback for domain history
        try:
            cdx_resp = await client.get_json(
                "https://web.archive.org/cdx/search/cdx?url=" + seed + "*&output=json"
                + "&fl=timestamp,original,statuscode&collapse=urlkey&limit=10",
            )
            if isinstance(cdx_resp, list) and len(cdx_resp) > 1:
                rows = cdx_resp[1:]
                if rows:
                    # Find oldest snapshot
                    oldest = min(rows, key=lambda r: r[0] if r else "99")
                    ts = oldest[0][:8] if oldest else ""
                    year = ts[:4] if ts else ""
                    month = ts[4:6] if len(ts) >= 6 else ""

                    findings.append(Finding(
                        kind="signal", source="wayback_deep",
                        title="Wayback: domain " + seed + " — " + str(len(rows)) + " page(s), oldest " + year + "-" + month,
                        url="https://web.archive.org/web/*/" + seed,
                        snippet="Wayback CDX: domain=" + seed + " oldest=" + year + "-" + month,
                        evidence="api_check", tier=2,
                        data={"class": "news",
                              "value": "domain_wayback_hits=" + str(len(rows)) + " oldest=" + year},
                    ))
        except Exception:
            pass

    else:
        # Handle — check registration date on major platforms via Wayback
        for platform, url_template in [
            ("twitter", "twitter.com/" + seed),
            ("github", "github.com/" + seed),
            ("reddit", "reddit.com/user/" + seed),
        ]:
            try:
                cdx_resp = await client.get_json(
                    "https://web.archive.org/cdx/search/cdx?url=" + url_template
                    + "&output=json&fl=timestamp,statuscode&limit=5&filter=statuscode:200",
                )
                if isinstance(cdx_resp, list) and len(cdx_resp) > 1:
                    rows = cdx_resp[1:]
                    if rows:
                        oldest = min(rows, key=lambda r: r[0] if r else "99")
                        ts = oldest[0] if oldest else ""
                        year = ts[:4] if len(ts) >= 4 else ""
                        month = ts[4:6] if len(ts) >= 6 else ""
                        day = ts[6:8] if len(ts) >= 8 else ""

                        findings.append(Finding(
                            kind="signal", source="wayback_deep",
                            title="Wayback " + platform + ": @" + seed + " first seen " + year + "-" + month + "-" + day,
                            url="https://web.archive.org/web/" + ts + "/" + url_template,
                            snippet="Wayback CDX: platform=" + platform + " handle=" + seed
                                    + " first_seen=" + year + "-" + month + "-" + day,
                            evidence="api_check", tier=2,
                            data={"class": "account",
                                  "value": platform + "_handle=" + seed
                                           + " first_wayback=" + year + "-" + month + "-" + day},
                        ))
            except Exception:
                pass

    if not findings:
        return ModuleResult(error="wayback_deep: no wayback data for: " + seed)
    return ModuleResult(findings=findings)
