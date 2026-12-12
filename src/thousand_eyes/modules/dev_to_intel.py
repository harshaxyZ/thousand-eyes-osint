"""DEV Community (dev.to) profile OSINT — high signal, keyless API.

  1. GET https://dev.to/api/users/by_username?url={handle}
     Returns JSON: name, username, twitter_username, github_username,
     website_url, location, summary, joined_at, profile_image
  2. GET https://dev.to/{handle}
     og:title: "{Name} - DEV Community"
  3. GET https://dev.to/api/articles?username={handle}&per_page=5
     Returns article list: title, tags, reactions_count
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


async def dev_to_intel(client: Client, seed: str) -> ModuleResult:
    """DEV Community (dev.to) profile OSINT via keyless API."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="dev_to_intel: empty handle")

    findings: list[Finding] = []
    headers = {
        "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                      "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Safari/537.36",
        "Accept": "application/json",
    }

    # 1. DEV.to public API (keyless!)
    api_url = "https://dev.to/api/users/by_username"
    try:
        resp = await client.get(
            api_url,
            params={"url": handle},
            headers=headers,
            follow_redirects=True,
        )
        if resp.status_code == 200:
            try:
                data = resp.json()
            except Exception:
                data = {}
            if isinstance(data, dict) and data.get("name"):
                name = data.get("name") or ""
                username = data.get("username") or handle
                twitter = data.get("twitter_username") or ""
                github = data.get("github_username") or ""
                website = data.get("website_url") or ""
                location = data.get("location") or ""
                summary = data.get("summary") or ""
                joined = data.get("joined_at") or ""
                profile_url = "https://dev.to/" + username

                # Real name (high value — DEV requires real names)
                if name and len(name) > 1:
                    findings.append(Finding(
                        kind="identity", source="dev_to_intel",
                        title="DEV Community: " + name,
                        url=profile_url,
                        snippet="dev.to API: " + name +
                                (", " + location if location else "") +
                                (", joined " + joined[:10] if joined else ""),
                        evidence="profile_page", tier=1,
                        data={"class": "real_name", "value": name,
                              "username": username, "joined": joined[:10] if joined else ""},
                    ))

                if location:
                    findings.append(Finding(
                        kind="identity", source="dev_to_intel",
                        title="DEV Community location: " + location,
                        url=profile_url,
                        snippet="Location from dev.to profile",
                        evidence="profile_page", tier=2,
                        data={"class": "geo", "value": location},
                    ))

                if twitter:
                    findings.append(Finding(
                        kind="signal", source="dev_to_intel",
                        title="Twitter: @" + twitter,
                        url="https://twitter.com/" + twitter,
                        snippet="Twitter linked on dev.to profile",
                        evidence="bio_link", tier=1,
                        data={"class": "account", "platform": "twitter", "value": twitter},
                        emit_lead={"kind": "handle", "value": twitter},
                    ))

                if github:
                    findings.append(Finding(
                        kind="signal", source="dev_to_intel",
                        title="GitHub: " + github,
                        url="https://github.com/" + github,
                        snippet="GitHub linked on dev.to profile",
                        evidence="bio_link", tier=1,
                        data={"class": "account", "platform": "github", "value": github},
                        emit_lead={"kind": "handle", "value": github},
                    ))

                if website and website.startswith("http"):
                    findings.append(Finding(
                        kind="signal", source="dev_to_intel",
                        title="Website: " + website,
                        url=website,
                        snippet="Website linked on dev.to profile",
                        evidence="bio_link", tier=2,
                        data={"class": "url", "value": website},
                    ))

                if summary and len(summary) > 5:
                    # Extract email from summary
                    email_m = re.search(r'[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z]{2,}', summary)
                    if email_m:
                        findings.append(Finding(
                            kind="identity", source="dev_to_intel",
                            title="Email in DEV bio: " + email_m.group(0),
                            url=profile_url,
                            snippet="Email found in dev.to bio: " + summary[:200],
                            evidence="bio_link", tier=1,
                            data={"class": "email", "value": email_m.group(0)},
                            emit_lead={"kind": "email", "value": email_m.group(0)},
                        ))
    except Exception:
        pass

    # 2. DEV.to profile page og:title (fallback if API fails)
    if not findings:
        profile_url = "https://dev.to/" + handle
        try:
            resp = await client.get(
                profile_url,
                headers={**headers, "Accept": "text/html"},
                follow_redirects=True,
            )
            if resp.status_code == 200:
                html = resp.text
                m = re.search(r'<meta[^>]+property=["\']og:title["\'][^>]+content=["\']([^"\']+)["\']', html)
                if not m:
                    m = re.search(r'<meta[^>]+content=["\']([^"\']+)["\'][^>]+property=["\']og:title["\']', html)
                if m:
                    og_title = m.group(1)
                    if "dev community" in og_title.lower() or " - DEV" in og_title:
                        name = re.sub(r'\s*[-|]\s*DEV.*$', '', og_title, flags=re.I).strip()
                        if name and len(name) > 1:
                            findings.append(Finding(
                                kind="account", source="dev_to_intel",
                                title="DEV Community: " + name,
                                url=profile_url,
                                snippet="og:title: " + og_title,
                                evidence="profile_page", tier=2,
                                data={"class": "real_name", "value": name},
                            ))
        except Exception:
            pass

    # 3. DEV.to articles API — get tech tags (expertise signal)
    articles_url = "https://dev.to/api/articles"
    try:
        resp = await client.get(
            articles_url,
            params={"username": handle, "per_page": "5"},
            headers=headers,
            follow_redirects=True,
        )
        if resp.status_code == 200:
            try:
                articles = resp.json()
            except Exception:
                articles = []
            if isinstance(articles, list) and articles:
                all_tags = []
                for art in articles[:5]:
                    tags = art.get("tag_list") or []
                    all_tags.extend(tags)
                top_tags = list(dict.fromkeys(all_tags))[:8]
                if top_tags:
                    findings.append(Finding(
                        kind="signal", source="dev_to_intel",
                        title="DEV.to tech tags: " + ", ".join(top_tags),
                        url="https://dev.to/" + handle,
                        snippet=str(len(articles)) + " articles, tags: " + ", ".join(top_tags),
                        evidence="profile_page", tier=2,
                        data={"class": "skills", "value": ", ".join(top_tags),
                              "article_count": len(articles)},
                    ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="dev_to_intel: no profile found for: " + handle)
    return ModuleResult(findings=findings)
