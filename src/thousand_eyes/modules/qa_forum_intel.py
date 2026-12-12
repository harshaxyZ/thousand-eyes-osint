"""Q&A and specialized forum intelligence.

Experts answer questions using their real identities for credibility.

Sources:
  1. Stack Overflow (keyless! — already in community_intel.py via StackExchange API) — SKIP

  2. Stack Exchange network (other sites — keyless!):
     GET https://api.stackexchange.com/2.3/users?inname={handle}&site={site}&filter=default
     Sites: serverfault, superuser, askubuntu, datascience, ai, etc.

  3. Quora (keyless! — already in quora_intel.py) — SKIP

  4. Reddit (keyless! — already in multiple arms) — SKIP

  5. Answers.com (keyless!):
     GET https://www.answers.com/user/{handle}
     Real name in profile

  6. Yahoo Answers (shutdown) — SKIP

  7. Physics Forums (keyless!):
     GET https://www.physicsforums.com/members/{handle}.{id}/
     Requires member ID

  8. ResearchGate (keyless! — already in regional_social_intel.py) — SKIP

  9. CrossValidated (stats SE — keyless! via SE API):
     GET https://api.stackexchange.com/2.3/users?inname={handle}&site=stats&filter=default

  10. MathOverflow (keyless! via SE API):
       GET https://api.stackexchange.com/2.3/users?inname={handle}&site=mathoverflow&filter=default

  11. Super User (keyless! via SE API):
       GET https://api.stackexchange.com/2.3/users?inname={handle}&site=superuser&filter=default

  12. Ask Ubuntu (keyless! via SE API):
       GET https://api.stackexchange.com/2.3/users?inname={handle}&site=askubuntu&filter=default

  13. GitHub Discussions (keyless! via GitHub API):
       Already in github arms

  14. Lobste.rs (keyless!):
       GET https://lobste.rs/u/{handle}.json
       Returns: { username, created_at, is_admin, about, karma, github, twitter, homepage }
       Real links!

  15. The Practical Dev / DEV.to (keyless!):
       Already in forum_intel.py

  16. Hackernoon (keyless!):
       GET https://hackernoon.com/u/{handle}
       og:title: "{Full Name} - HackerNoon" ← REAL NAME!

  17. DZone (developer articles — keyless!):
       GET https://dzone.com/users/{handle}
       og:title: "{Full Name} | DZone" ← REAL NAME!

STRATEGY: Lobste.rs JSON API (GitHub + Twitter + homepage links!), Hackernoon, DZone
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


async def qa_forum_intel(client: Client, seed: str) -> ModuleResult:
    """Q&A/forum intel: Lobste.rs API (GitHub + Twitter + homepage!), Hackernoon, DZone."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="qa_forum_intel: no handle")

    findings: list[Finding] = []

    # 1. Lobste.rs JSON API (GitHub + Twitter + homepage + about!)
    try:
        lb_data = await client.get_json(
            "https://lobste.rs/u/" + handle + ".json",
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if isinstance(lb_data, dict) and lb_data.get("username"):
            lb_about = lb_data.get("about") or ""
            lb_github = lb_data.get("github") or ""
            lb_twitter = lb_data.get("twitter") or ""
            lb_homepage = lb_data.get("homepage") or ""
            lb_karma = lb_data.get("karma") or 0

            # Strip HTML
            lb_about_clean = re.sub(r'<[^>]+>', ' ', lb_about).strip()

            emit = None
            if lb_github:
                emit = {"kind": "handle", "value": lb_github}
            elif lb_twitter:
                emit = {"kind": "handle", "value": lb_twitter}
            elif lb_homepage:
                dm = re.search(r'https?://([^/?#]+)', lb_homepage)
                if dm:
                    emit = {"kind": "domain", "value": dm.group(1)}

            findings.append(Finding(
                kind="identity" if (lb_github or lb_twitter or lb_homepage) else "signal",
                source="qa_forum_intel",
                title="Lobste.rs: @" + handle
                      + (" [" + str(lb_karma) + " karma]" if lb_karma else ""),
                url="https://lobste.rs/u/" + handle,
                snippet="Lobste.rs: handle=" + handle
                        + (" github=" + lb_github if lb_github else "")
                        + (" twitter=" + lb_twitter if lb_twitter else "")
                        + (" homepage=" + lb_homepage[:30] if lb_homepage else "")
                        + (" about=" + lb_about_clean[:30] if lb_about_clean else ""),
                evidence="api_check", tier=1 if (lb_github or lb_twitter) else 2,
                data={"class": "identity", "platform": "lobsters",
                      "value": handle,
                      "github": lb_github,
                      "twitter": lb_twitter,
                      "homepage": lb_homepage},
                emit_lead=emit,
            ))
    except Exception:
        pass

    # 2. Hackernoon (real name!)
    try:
        hn_resp = await client.get(
            "https://hackernoon.com/u/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if hn_resp.status_code == 200:
            html2 = hn_resp.text
            og_title_m2 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html2, re.IGNORECASE)
            og_title2 = og_title_m2.group(1).strip() if og_title_m2 else ""
            hn2_name = re.sub(r'\s*[-–]\s*HackerNoon.*$', '', og_title2, flags=re.IGNORECASE).strip()

            if hn2_name and hn2_name.lower() != handle.lower() and "hackernoon" not in hn2_name.lower():
                findings.append(Finding(
                    kind="identity", source="qa_forum_intel",
                    title="HackerNoon: @" + handle + " → " + hn2_name,
                    url="https://hackernoon.com/u/" + handle,
                    snippet="HackerNoon: handle=" + handle + " name=" + hn2_name,
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "hackernoon",
                          "value": handle,
                          "real_name": hn2_name},
                ))
    except Exception:
        pass

    # 3. DZone (developer articles — real name!)
    try:
        dz_resp = await client.get(
            "https://dzone.com/users/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if dz_resp.status_code == 200:
            html3 = dz_resp.text
            og_title_m3 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html3, re.IGNORECASE)
            og_title3 = og_title_m3.group(1).strip() if og_title_m3 else ""
            dz_name = re.sub(r'\s*\|\s*DZone.*$', '', og_title3, flags=re.IGNORECASE).strip()

            if dz_name and dz_name.lower() != handle.lower() and "dzone" not in dz_name.lower():
                findings.append(Finding(
                    kind="identity", source="qa_forum_intel",
                    title="DZone: @" + handle + " → " + dz_name,
                    url="https://dzone.com/users/" + handle,
                    snippet="DZone: handle=" + handle + " name=" + dz_name,
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "dzone",
                          "value": handle,
                          "real_name": dz_name},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="qa_forum_intel: no data for @" + handle)
    return ModuleResult(findings=findings)
