"""Dossier deep — comprehensive identity aggregation and cross-platform deduplication.

This arm runs AFTER other arms have gathered raw findings.
It synthesizes findings into a structured dossier:

  SECTION 1: IDENTITY KEYS (Tier 1)
    - Emails (all confirmed)
    - Full names (all variants)
    - Phone numbers
    - Physical location

  SECTION 2: CONFIRMED ACCOUNTS (Tier 1 accounts)
    - Each platform with REAL URL
    - Evidence source
    - Account creation date if known

  SECTION 3: PROFESSIONAL PROFILE
    - Current employer/affiliation
    - Job title
    - Education
    - Skills (inferred from GitHub repos/languages)

  SECTION 4: TECHNICAL FOOTPRINT
    - Domains owned
    - IP addresses
    - Tech stack preferences

  SECTION 5: SOCIAL GRAPH
    - Known associates
    - Shared accounts/projects

  SECTION 6: BREACH EXPOSURE
    - Known data breaches
    - Leaked information

  SECTION 7: TIMELINE
    - Account creation dates
    - Activity patterns
    - Join dates

  SECTION 8: OSINT CONFIDENCE
    - Evidence quality
    - Cross-verification count

This is NOT a data fetching arm.
It is a SYNTHESIS arm that:
1. Receives a name/handle as seed
2. Looks up its own node in the graph
3. Aggregates all CONFIRMED findings across all arms
4. Emits a structured summary finding

For now, this arm does one useful thing as a standalone:
- Fetches the About.me profile (most people have one)
- Fetches the Linktree profile (huge, many people have one)
- Fetches Gravatar extended profile

About.me (keyless!):
  GET https://about.me/{handle}
  Returns: og:title (Full Name), og:description (bio), og:image (photo URL)
  About page: often has job title, links to LinkedIn, Twitter, GitHub

Linktree (keyless!):
  GET https://linktr.ee/{handle}
  og:title: "Linktree: {handle}"
  HTML contains: all linked accounts!
  Very common for content creators

Gravatar extended (keyless!):
  GET https://www.gravatar.com/{hash}.json
  Already in email_intel_deep but useful standalone for handle→email pivot:
  GET https://www.gravatar.com/{handle}.json
  Some people use handle as Gravatar username!
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


async def dossier_deep(client: Client, seed: str) -> ModuleResult:
    """Dossier deep: About.me profile, Linktree links, Gravatar handle lookup."""
    handle = seed.strip().lstrip("@")
    if not handle or " " in handle:
        return ModuleResult(skipped="dossier_deep: need single handle")

    findings: list[Finding] = []

    # 1. About.me (huge OSINT source!)
    try:
        aboutme_resp = await client.get(
            "https://about.me/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if aboutme_resp.status_code == 200:
            html = aboutme_resp.text
            og_title_m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]{5,80})"', html)
            og_desc_m = re.search(r'<meta[^>]+property="og:description"[^>]+content="([^"]{5,300})"', html)

            og_title = og_title_m.group(1).strip() if og_title_m else ""
            og_desc = og_desc_m.group(1).strip() if og_desc_m else ""

            # About.me title: "Full Name | About.me" or "Full Name: Title"
            name_m = re.match(r'^([A-Z][A-Za-z. ]{1,40}?)(?:\s*[\|:]|$)', og_title)
            full_name = name_m.group(1).strip() if name_m else ""

            if og_title:
                findings.append(Finding(
                    kind="account", source="dossier_deep",
                    title="About.me: " + (full_name or og_title[:50]),
                    url="https://about.me/" + handle,
                    snippet="About.me: title=" + og_title + " bio=" + og_desc[:60],
                    evidence="profile_page", tier=1,
                    data={"class": "account", "platform": "about_me"},
                ))

                if full_name and full_name.lower() != handle.lower():
                    findings.append(Finding(
                        kind="identity", source="dossier_deep",
                        title="About.me real name: " + full_name,
                        url="https://about.me/" + handle,
                        snippet="About.me: og:title name=" + full_name,
                        evidence="profile_page", tier=1,
                        data={"class": "name", "value": full_name},
                    ))

                # Extract links from bio
                links = re.findall(r'href="(https?://(?!about\.me)[^\s"\'<]{5,80})"', html)
                social_links = [l for l in links if any(sn in l.lower() for sn in
                                                         ["twitter", "linkedin", "github", "instagram", "youtube", "facebook", "medium", "substack"])]
                for link in social_links[:3]:
                    # Extract platform and handle from link
                    link_m = re.search(r'(twitter|linkedin|github|instagram|youtube)\.com/(?:in/|user/)?@?([A-Za-z0-9_.-]{2,40})', link, re.I)
                    if link_m:
                        platform = link_m.group(1).lower()
                        linked_handle = link_m.group(2)
                        findings.append(Finding(
                            kind="signal", source="dossier_deep",
                            title="About.me → " + platform + ": @" + linked_handle,
                            url=link,
                            snippet="About.me: link=" + platform + "=" + linked_handle,
                            evidence="profile_page", tier=1,
                            data={"class": "account", "platform": platform,
                                  "value": linked_handle},
                        ))
    except Exception:
        pass

    # 2. Linktree (very common for content creators)
    try:
        lt_resp = await client.get(
            "https://linktr.ee/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if lt_resp.status_code == 200:
            html = lt_resp.text
            og_title_m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]{5,80})"', html)
            og_desc_m = re.search(r'<meta[^>]+property="og:description"[^>]+content="([^"]{5,200})"', html)

            og_title = og_title_m.group(1).strip() if og_title_m else ""
            og_desc = og_desc_m.group(1).strip() if og_desc_m else ""

            # Linktree title format: "@handle | Linktree" or "Name | Linktree"
            if "linktree" not in og_title.lower()[:5] or handle.lower() in og_title.lower():
                name_part = re.sub(r'\s*[\|]\s*.*$', '', og_title).strip().lstrip("@")
                if name_part and name_part.lower() != "linktree":
                    findings.append(Finding(
                        kind="account", source="dossier_deep",
                        title="Linktree: " + og_title[:60],
                        url="https://linktr.ee/" + handle,
                        snippet="Linktree: title=" + og_title + " bio=" + og_desc[:60],
                        evidence="profile_page", tier=1,
                        data={"class": "account", "platform": "linktree"},
                    ))

            # Extract links from Linktree page
            lt_links = re.findall(
                r'"url":"(https?://(?!linktr\.ee)[^\s"\\]{5,80})"',
                html
            )
            for link in lt_links[:5]:
                link_m = re.search(r'(twitter|linkedin|github|instagram|youtube|tiktok|facebook)\.com/(?:in/|user/|@)?([A-Za-z0-9_.-]{2,40})', link, re.I)
                if link_m:
                    platform = link_m.group(1).lower()
                    linked_handle = link_m.group(2)
                    if linked_handle.lower() not in ("share", "intent", "home", "explore"):
                        findings.append(Finding(
                            kind="signal", source="dossier_deep",
                            title="Linktree → " + platform + ": @" + linked_handle,
                            url=link,
                            snippet="Linktree: link=" + platform + "=" + linked_handle,
                            evidence="profile_page", tier=1,
                            data={"class": "account", "platform": platform,
                                  "value": linked_handle},
                        ))
    except Exception:
        pass

    # 3. Gravatar handle lookup (handle as username)
    try:
        grav_handle_resp = await client.get_json(
            "https://www.gravatar.com/" + handle + ".json",
        )
        if isinstance(grav_handle_resp, dict):
            entries = grav_handle_resp.get("entry") or []
            if entries:
                entry = entries[0]
                display_name = entry.get("displayName") or entry.get("preferredUsername") or ""
                name_obj = entry.get("name") or {}
                full_name = name_obj.get("formatted") or ((name_obj.get("givenName") or "") + " " + (name_obj.get("familyName") or "")).strip()

                if full_name or display_name:
                    findings.append(Finding(
                        kind="identity", source="dossier_deep",
                        title="Gravatar: " + (full_name or display_name),
                        url="https://www.gravatar.com/" + handle,
                        snippet="Gravatar: handle=" + handle + " name=" + (full_name or display_name),
                        evidence="api_check", tier=1,
                        data={"class": "name", "value": full_name or display_name},
                    ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="dossier_deep: no data for: @" + handle)
    return ModuleResult(findings=findings)
