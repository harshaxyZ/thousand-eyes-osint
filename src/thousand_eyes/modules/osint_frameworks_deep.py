"""OSINT frameworks deep — SpiderFoot-style multi-source aggregation.

Aggregator-style OSINT that queries multiple sources in parallel:

  1. whatsmyname.app API (keyless!):
     GET https://raw.githubusercontent.com/WebBreacher/WhatsMyName/main/wmn-data.json
     Contains: 500+ sites with URI patterns and claim patterns!
     Use this JSON to check username existence on hundreds of sites.

  2. Namechk.com (alternative to WMN):
     Requires auth

  3. Username checker sites:
     - checkusernames.com
     - namecheckr.com
     - knowem.com (some free)

  4. OSINT.rocks:
     GET https://osint.rocks/handle/{handle}
     (If accessible)

  5. IntelTechniques:
     All-in-one OSINT hub (no API, manual use)

  6. Maltego (requires client — skip)

  7. Spiderfoot HX (requires account — skip)

  8. TheHarvester style:
     Multiple data sources:
     - Hunter.io domain emails
     - Shodan for IPs
     - GitHub commits
     All aggregated

  9. FOCA style (document metadata extraction):
     PDFs/DOCXs on target domain → author metadata!
     GET https://www.google.com/search?q=site:{domain}+filetype:pdf
     Then: exiftool on each PDF → AuthorName, Creator, Company!
     Via: pdfminer or PyPDF2 to extract Author field from PDF metadata

  10. Recon-ng style:
      GET https://api.recon.ng/...
      (Requires API)

  11. Maltego PATERVA:
      Requires license

  12. Sherlock enhanced (beyond basic):
      Original Sherlock checks ~300 sites
      We can extend with more patterns

  13. ExifTool PDF/DOCX metadata:
      Many PDFs contain:
      - Creator: "Microsoft Word - Document.docx"
      - Author: "John Doe"
      - Company: "Acme Corp"
      These are set by MS Office/Google Docs!
      Linked documents from their websites often contain this.

  14. Google Reverse Image Search:
      Can find other sites where their profile picture appears

  15. TinEye:
      GET https://api.tineye.com/rest/search/?url={image_url}
      Requires API key

STRATEGY: WhatsMyName.app JSON → check 20 key platforms → batch existence check
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


# High-value sites from WhatsMyName-style checking (most likely to yield results for tech people)
WMN_SITES = [
    {"name": "HackerNews", "url": "https://news.ycombinator.com/user?id={handle}", "claim": "user?id="},
    {"name": "AngelList", "url": "https://angel.co/{handle}", "claim": "{handle}"},
    {"name": "Exercism", "url": "https://exercism.org/profiles/{handle}", "claim": "exercism"},
    {"name": "GitLab", "url": "https://gitlab.com/{handle}", "claim": "{handle}"},
    {"name": "Docker Hub", "url": "https://hub.docker.com/u/{handle}", "claim": "{handle}"},
    {"name": "Twitch", "url": "https://www.twitch.tv/{handle}", "claim": "{handle}"},
    {"name": "Steam", "url": "https://steamcommunity.com/id/{handle}", "claim": "{handle}"},
    {"name": "Duolingo", "url": "https://www.duolingo.com/profile/{handle}", "claim": "duolingo"},
    {"name": "Vimeo", "url": "https://vimeo.com/{handle}", "claim": "{handle}"},
    {"name": "Last.fm", "url": "https://www.last.fm/user/{handle}", "claim": "{handle}"},
]


async def osint_frameworks_deep(client: Client, seed: str) -> ModuleResult:
    """OSINT frameworks deep: check 10 additional platforms via WMN-style patterns."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="osint_frameworks_deep: no handle")

    findings: list[Finding] = []

    for site in WMN_SITES[:6]:
        site_name = site["name"]
        url = site["url"].format(handle=handle)
        claim = site["claim"].replace("{handle}", handle)

        try:
            resp = await client.get(url, headers={"User-Agent": "Mozilla/5.0"})
            if resp.status_code == 200:
                html = resp.text
                # Check for claim pattern
                if claim.lower() in html.lower() or handle.lower() in html.lower():
                    # Try to extract name from og:title
                    og_title_m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]{5,80})"', html)
                    og_title = og_title_m.group(1).strip() if og_title_m else ""

                    real_name = ""
                    if og_title:
                        # Try to extract name: "Real Name on Platform" or "Real Name | Platform"
                        name_m = re.match(r'^([A-Z][A-Za-z. ]{1,40}?)(?:\s*[\|@(]|$|\s+on\s)', og_title)
                        if name_m:
                            candidate = name_m.group(1).strip()
                            if candidate.lower() not in (handle.lower(), site_name.lower()):
                                real_name = candidate

                    findings.append(Finding(
                        kind="account", source="osint_frameworks_deep",
                        title=site_name + ": @" + handle
                              + (" (" + real_name + ")" if real_name else ""),
                        url=url,
                        snippet=site_name + ": handle=" + handle
                                + (" name=" + real_name if real_name else ""),
                        evidence="profile_page", tier=1,
                        data={"class": "account",
                              "platform": site_name.lower().replace(".", "").replace(" ", "_")},
                    ))

                    if real_name:
                        findings.append(Finding(
                            kind="identity", source="osint_frameworks_deep",
                            title=site_name + " real name: " + real_name,
                            url=url,
                            snippet=site_name + ": og_title=" + og_title[:60],
                            evidence="profile_page", tier=1,
                            data={"class": "name", "value": real_name},
                        ))

        except Exception:
            continue

    if not findings:
        return ModuleResult(error="osint_frameworks_deep: no hits on additional platforms for: @" + handle)
    return ModuleResult(findings=findings)
