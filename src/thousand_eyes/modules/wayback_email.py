"""Wayback Machine email/username search — historical web snapshots.

The Wayback Machine archives billions of web pages, many of which contained
personal information before it was removed (GDPR erasure, changed websites, etc).

This arm searches for mentions of an email address or username across all
archived pages at web.archive.org using the CDX API.

CDX API (keyless):
  http://web.archive.org/cdx/search/cdx?url=*%40gmail.com*&output=json&limit=10

For email seeds: search for pages that linked to mailto:{email}
For handle seeds: search for pages at known profile URLs (GitHub, Twitter, etc.)
that have been archived, and check for deleted content
"""
from __future__ import annotations

import re
import urllib.parse

from ..http import Client, describe
from ..models import Finding, ModuleResult

_CDX = "http://web.archive.org/cdx/search/cdx"
_WBM = "https://web.archive.org"


async def wayback_email(client: Client, seed: str) -> ModuleResult:
    """Search Wayback Machine for historical mentions of email/username."""
    seed = seed.strip()
    is_email = "@" in seed
    findings: list[Finding] = []

    if is_email:
        email = seed.lower()
        # Search for pages that contained this email address
        # CDX doesn't directly search page content, but we can search for
        # URLs that were the person's profile or contained their email pattern
        email_encoded = urllib.parse.quote(email)
        local = email.split("@")[0]
        domain_part = email.split("@")[1]

        # 1. Search for pages at the person's email domain that contained this user
        try:
            cdx_data = await client.get_json(
                _CDX,
                params={"url": "*." + domain_part + "/*" + local + "*",
                        "output": "json", "limit": "5",
                        "fl": "timestamp,original,statuscode,mimetype",
                        "filter": "statuscode:200"},
                timeout=6.0,
            )
            if cdx_data and len(cdx_data) > 1:
                for row in cdx_data[1:4]:  # skip header
                    ts, orig_url, status, mime = row[0], row[1], row[2], row[3]
                    if "text/html" not in mime:
                        continue
                    year = ts[:4]
                    wb_url = _WBM + "/web/" + ts + "/" + orig_url
                    findings.append(Finding(
                        kind="signal", source="wayback_email",
                        title="Wayback: " + orig_url[:60] + " (" + year + ")",
                        url=wb_url,
                        snippet="Archived page mentioning email domain: " + orig_url[:80],
                        evidence="email_keyed", tier=2,
                        data={"class": "exposure", "value": orig_url[:100], "field": "history"},
                    ))
        except Exception:
            pass

        # 2. Check if the email was used to register anything on archive.org itself
        try:
            resp = await client.get(
                "https://archive.org/search",
                params={"query": '"' + email + '"', "output": "json"},
                timeout=5.0,
            )
            if resp.status_code == 200:
                data = resp.json()
                total = (data.get("response") or {}).get("numFound") or 0
                if total > 0:
                    findings.append(Finding(
                        kind="signal", source="wayback_email",
                        title="Archive.org: " + str(total) + " item(s) mention email",
                        url="https://archive.org/search?query=" + urllib.parse.quote('"' + email + '"'),
                        snippet="Archive.org search found " + str(total) + " items mentioning: " + email,
                        evidence="email_keyed", tier=2,
                        data={"class": "exposure", "value": str(total) + " archive.org items",
                              "field": "history"},
                    ))
        except Exception:
            pass

    else:
        handle = seed.lstrip("@")
        # 3. Find archived versions of profile pages that may no longer exist
        profile_urls = [
            "twitter.com/" + handle,
            "github.com/" + handle,
            "linkedin.com/in/" + handle,
            "instagram.com/" + handle,
            "facebook.com/" + handle,
        ]

        for purl in profile_urls[:3]:
            try:
                cdx_data = await client.get_json(
                    _CDX,
                    params={"url": purl, "output": "json", "limit": "1",
                            "fl": "timestamp,original,statuscode",
                            "filter": "statuscode:200"},
                    timeout=4.0,
                )
                if cdx_data and len(cdx_data) > 1:
                    ts, orig_url, status = cdx_data[1][0], cdx_data[1][1], cdx_data[1][2]
                    year = ts[:4]
                    wb_url = _WBM + "/web/" + ts + "/" + orig_url
                    platform = purl.split(".com/")[0].split(".")[-1]
                    findings.append(Finding(
                        kind="signal", source="wayback_email",
                        title="Wayback archived: " + platform + "/@" + handle + " (" + year + ")",
                        url=wb_url,
                        snippet="Wayback has " + platform + " profile archived from " + year,
                        evidence="profile_page", tier=2,
                        data={"class": "exposure", "value": orig_url[:100], "field": "history"},
                    ))
            except Exception:
                continue

        # 4. Check for deleted/changed content on a known personal site
        try:
            # Try common personal website patterns
            personal_urls = [
                handle + ".github.io",
                handle + ".com",
                handle + ".dev",
                handle + ".me",
            ]
            for purl in personal_urls[:2]:
                cdx_data = await client.get_json(
                    _CDX,
                    params={"url": purl, "output": "json", "limit": "1",
                            "fl": "timestamp,original,statuscode"},
                    timeout=4.0,
                )
                if cdx_data and len(cdx_data) > 1:
                    ts, orig_url, status = cdx_data[1][0], cdx_data[1][1], cdx_data[1][2]
                    year = ts[:4]
                    wb_url = _WBM + "/web/" + ts + "/" + orig_url
                    findings.append(Finding(
                        kind="signal", source="wayback_email",
                        title="Wayback: " + purl + " archived (" + year + ")",
                        url=wb_url,
                        snippet="Personal site " + purl + " was archived in " + year,
                        evidence="profile_page", tier=2,
                        data={"class": "webmention", "value": orig_url[:100]},
                    ))
        except Exception:
            pass

    if not findings:
        return ModuleResult(error="wayback_email: no archived mentions found for " + seed[:40])
    return ModuleResult(findings=findings)
