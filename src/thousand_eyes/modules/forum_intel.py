"""Forum intelligence — Quora, StackOverflow, dev.to, Hashnode, IndieHackers.

Forums are rich OSINT sources because people answer questions about their work:

  1. Quora profile (keyless!):
     GET https://www.quora.com/profile/{handle}
     og:title: "Full Name - Quora"
     og:description: "Job title at Company. Education. Bio."
     → JOB TITLE + COMPANY + EDUCATION in bio!

  2. StackOverflow (keyless!):
     Already have this. User API + profile page.
     GET https://api.stackexchange.com/2.3/users?site=stackoverflow&inname={handle}

  3. Dev.to profile (keyless!):
     GET https://dev.to/{handle}
     og:title: "{Full Name} 👨‍💻 - DEV Community"
     Contains: location, joined date, links!

  4. Hashnode:
     GET https://hashnode.com/@{handle}
     og:title: "{Full Name} - Hashnode"

  5. Medium (keyless!):
     GET https://medium.com/@{handle}
     og:title: "{Full Name} - Medium"

  6. Lobste.rs:
     GET https://lobste.rs/u/{handle}
     Contains: invited by (!!!), invited others, bans

  7. 4chan/8chan: skip (privacy/illegal content risk)

  8. Hacker News: already in crunchbase_intel.py

  9. StackExchange network:
     GET https://stackexchange.com/users/{id}/{handle}
     (Need ID, not just handle)

     GET https://api.stackexchange.com/2.3/users?site=stackexchange&inname={handle}&pagesize=5
     Returns matches by name!

  10. Voat (defunct), Lemmy (Fediverse):
      GET https://lemmy.world/u/{handle}

  11. Tildes.net:
      GET https://tildes.net/user/{handle}
      Returns: joined date, comment count, tags they use

  12. The Practical Dev (dev.to):
      API: GET https://dev.to/api/users/by_username?url={handle}
      Returns: name, twitter_username, github_username, location, joined_at!

STRATEGY: Quora (job+company+edu!), Dev.to API (location, joined, github!), Hashnode
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


async def forum_intel(client: Client, seed: str) -> ModuleResult:
    """Forum intel: Quora (job+edu!), Dev.to API (location+github!), Hashnode."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="forum_intel: no handle")

    findings: list[Finding] = []

    # 1. Dev.to API (keyless! returns github_username, twitter_username, location!)
    try:
        devto_data = await client.get_json(
            "https://dev.to/api/users/by_username?url=" + handle,
        )
        if isinstance(devto_data, dict) and devto_data.get("id"):
            full_name = devto_data.get("name") or ""
            twitter_username = devto_data.get("twitter_username") or ""
            github_username = devto_data.get("github_username") or ""
            location = devto_data.get("location") or ""
            joined_at = devto_data.get("joined_at") or ""
            website = devto_data.get("website_url") or ""

            findings.append(Finding(
                kind="account", source="forum_intel",
                title="Dev.to: " + (full_name or ("@" + handle)),
                url="https://dev.to/" + handle,
                snippet="dev.to API: name=" + full_name
                        + (" loc=" + location if location else "")
                        + (" joined=" + joined_at[:7] if joined_at else ""),
                evidence="api_check", tier=1,
                data={"class": "account", "platform": "devto"},
            ))

            if full_name and full_name.lower() != handle.lower():
                findings.append(Finding(
                    kind="identity", source="forum_intel",
                    title="Dev.to real name: " + full_name,
                    url="https://dev.to/" + handle,
                    snippet="dev.to API: name=" + full_name,
                    evidence="api_check", tier=1,
                    data={"class": "name", "value": full_name},
                ))

            if location:
                findings.append(Finding(
                    kind="identity", source="forum_intel",
                    title="Dev.to location: " + location,
                    url="https://dev.to/" + handle,
                    snippet="dev.to API: location=" + location,
                    evidence="api_check", tier=1,
                    data={"class": "location", "value": location},
                ))

            if twitter_username:
                findings.append(Finding(
                    kind="signal", source="forum_intel",
                    title="Dev.to → Twitter: @" + twitter_username,
                    url="https://twitter.com/" + twitter_username,
                    snippet="dev.to API: twitter=" + twitter_username,
                    evidence="api_check", tier=1,
                    data={"class": "account", "platform": "twitter",
                          "value": twitter_username},
                ))

            if github_username:
                findings.append(Finding(
                    kind="signal", source="forum_intel",
                    title="Dev.to → GitHub: @" + github_username,
                    url="https://github.com/" + github_username,
                    snippet="dev.to API: github=" + github_username,
                    evidence="api_check", tier=1,
                    data={"class": "account", "platform": "github",
                          "value": github_username},
                ))

            if website:
                domain_m = re.search(r'https?://([^/]+)', website)
                if domain_m:
                    findings.append(Finding(
                        kind="signal", source="forum_intel",
                        title="Dev.to website: " + domain_m.group(1),
                        url=website,
                        snippet="dev.to API: website=" + website,
                        evidence="api_check", tier=1,
                        data={"class": "domain", "value": domain_m.group(1)},
                        emit_lead={"kind": "domain", "value": domain_m.group(1)},
                    ))
    except Exception:
        pass

    # 2. Quora profile (job title + company + education!)
    try:
        quora_resp = await client.get(
            "https://www.quora.com/profile/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if quora_resp.status_code == 200:
            html = quora_resp.text
            og_title_m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]{5,80})"', html)
            og_desc_m = re.search(r'<meta[^>]+property="og:description"[^>]+content="([^"]{5,300})"', html)

            og_title = og_title_m.group(1).strip() if og_title_m else ""
            og_desc = og_desc_m.group(1).strip() if og_desc_m else ""

            # Quora title: "Full Name - Quora"
            quora_name = ""
            qt_m = re.match(r'^(.+?)\s*-\s*Quora\s*$', og_title, re.I)
            if qt_m:
                quora_name = qt_m.group(1).strip()

            if og_title and "quora" in og_title.lower():
                findings.append(Finding(
                    kind="account", source="forum_intel",
                    title="Quora: " + (quora_name or ("@" + handle)),
                    url="https://www.quora.com/profile/" + handle,
                    snippet="Quora: title=" + og_title + (" desc=" + og_desc[:60] if og_desc else ""),
                    evidence="profile_page", tier=1,
                    data={"class": "account", "platform": "quora"},
                ))

                if quora_name and quora_name.lower() not in (handle.lower(), "quora"):
                    findings.append(Finding(
                        kind="identity", source="forum_intel",
                        title="Quora real name: " + quora_name,
                        url="https://www.quora.com/profile/" + handle,
                        snippet="Quora: og_title=" + og_title,
                        evidence="profile_page", tier=1,
                        data={"class": "name", "value": quora_name},
                    ))

                # Quora description often: "Job Title at Company. School. Bio."
                if og_desc:
                    # Job title at Company
                    job_m = re.search(r'^([^.]{5,80})\s+at\s+([^.]{5,80})\.', og_desc, re.I)
                    if job_m:
                        job_title = job_m.group(1).strip()
                        company = job_m.group(2).strip()
                        findings.append(Finding(
                            kind="identity", source="forum_intel",
                            title="Quora: " + job_title + " at " + company,
                            url="https://www.quora.com/profile/" + handle,
                            snippet="Quora desc: " + og_desc[:80],
                            evidence="profile_page", tier=1,
                            data={"class": "job",
                                  "value": "job=" + job_title + " company=" + company},
                        ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="forum_intel: no forum data for: @" + handle)
    return ModuleResult(findings=findings)
