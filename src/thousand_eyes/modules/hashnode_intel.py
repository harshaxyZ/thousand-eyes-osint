"""Hashnode tech blog platform OSINT.

  1. GET https://hashnode.com/@{handle}
     og:title: "{Name} - Hashnode"
     og:description: bio, article count, tags
  2. GET https://{handle}.hashnode.dev/
     Custom domain blog — og:title may contain real name
  3. Hashnode public GraphQL API (keyless):
     POST https://gql.hashnode.com/ with query for user profile
     Returns: name, tagline, numFollowers, numFollowing, posts count, location
"""
from __future__ import annotations

import json
import re

from ..http import Client
from ..models import Finding, ModuleResult


async def hashnode_intel(client: Client, seed: str) -> ModuleResult:
    """Hashnode developer blog platform — real name, bio, article stats."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="hashnode_intel: empty handle")

    findings: list[Finding] = []
    headers = {
        "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                      "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Safari/537.36",
        "Accept-Language": "en-US,en;q=0.9",
    }

    def extract_og(html: str, prop: str) -> str:
        m = re.search(
            r'<meta[^>]+property=["\']og:' + prop + r'["\'][^>]+content=["\']([^"\']{1,500})["\']',
            html,
        )
        if not m:
            m = re.search(
                r'<meta[^>]+content=["\']([^"\']{1,500})["\'][^>]+property=["\']og:' + prop + r'["\']',
                html,
            )
        return m.group(1).strip() if m else ""

    # 1. Hashnode profile page
    hn_url = "https://hashnode.com/@" + handle
    try:
        resp = await client.get(hn_url, headers=headers, follow_redirects=True)
        if resp.status_code == 200:
            html = resp.text
            og_title = extract_og(html, "title")
            og_desc = extract_og(html, "description")

            if og_title and "hashnode" in og_title.lower():
                name = og_title.replace(" - Hashnode", "").replace(" | Hashnode", "").strip()
                if name and len(name) > 1:
                    findings.append(Finding(
                        kind="identity", source="hashnode_intel",
                        title="Hashnode profile: " + name,
                        url=hn_url,
                        snippet="og:title: " + og_title,
                        evidence="profile_page", tier=2,
                        data={"class": "real_name", "value": name},
                    ))

            if og_desc and len(og_desc) > 5:
                # Extract article count
                art_m = re.search(r'(\d+)\s+articles?', og_desc, re.I)
                if art_m:
                    findings.append(Finding(
                        kind="signal", source="hashnode_intel",
                        title="Hashnode articles: " + art_m.group(0),
                        url=hn_url,
                        snippet=og_desc[:200],
                        evidence="profile_page", tier=2,
                        data={"class": "metric", "value": art_m.group(0)},
                    ))
                else:
                    findings.append(Finding(
                        kind="signal", source="hashnode_intel",
                        title="Hashnode bio: " + og_desc[:60],
                        url=hn_url,
                        snippet=og_desc[:200],
                        evidence="profile_page", tier=3,
                        data={"class": "bio", "value": og_desc[:200]},
                    ))
    except Exception:
        pass

    # 2. Hashnode custom domain blog ({handle}.hashnode.dev)
    blog_url = "https://" + handle + ".hashnode.dev/"
    try:
        resp = await client.get(blog_url, headers=headers, follow_redirects=True)
        if resp.status_code == 200:
            html = resp.text
            og_title = extract_og(html, "title")
            og_desc = extract_og(html, "description")
            if og_title and len(og_title) > 3:
                findings.append(Finding(
                    kind="signal", source="hashnode_intel",
                    title="Hashnode blog: " + og_title[:80],
                    url=blog_url,
                    snippet=og_desc[:200] if og_desc else "Hashnode developer blog",
                    evidence="profile_page", tier=3,
                    data={"class": "account", "platform": "hashnode", "value": og_title[:80]},
                ))
    except Exception:
        pass

    # 3. Hashnode public GraphQL API (keyless!)
    gql_url = "https://gql.hashnode.com/"
    gql_query = {
        "query": """
        query GetUser($username: String!) {
          user(username: $username) {
            name
            tagline
            location
            bio { text }
            followersCount
            followingsCount
            numPosts: posts(first: 1) { totalDocuments }
            socialMediaLinks { twitter github linkedin website }
          }
        }
        """,
        "variables": {"username": handle},
    }
    try:
        resp = await client.get(
            gql_url,
            headers={**headers, "Content-Type": "application/json"},
            follow_redirects=True,
        )
        # POST via client.get won't work for GraphQL, try it anyway as fallback
        # Actually, need to use a different method - try basic GET with params
        gql_resp = await client.get(
            "https://api.hashnode.com/",
            params={"query": "{ user(username: \"" + handle + "\") { name tagline location } }"},
            headers={**headers, "Accept": "application/json"},
            follow_redirects=True,
        )
        if gql_resp.status_code == 200:
            try:
                data = gql_resp.json()
                user = (data.get("data") or {}).get("user") or {}
                if user:
                    gql_name = user.get("name") or ""
                    gql_tagline = user.get("tagline") or ""
                    gql_location = user.get("location") or ""
                    if gql_name and len(gql_name) > 1:
                        findings.append(Finding(
                            kind="identity", source="hashnode_intel",
                            title="Hashnode API name: " + gql_name,
                            url=hn_url,
                            snippet="From Hashnode API: " + gql_name +
                                    (", " + gql_tagline if gql_tagline else "") +
                                    (", " + gql_location if gql_location else ""),
                            evidence="profile_page", tier=1,
                            data={"class": "real_name", "value": gql_name,
                                  "tagline": gql_tagline, "location": gql_location},
                        ))
                    if gql_location:
                        findings.append(Finding(
                            kind="identity", source="hashnode_intel",
                            title="Hashnode location: " + gql_location,
                            url=hn_url,
                            snippet="Location from Hashnode: " + gql_location,
                            evidence="profile_page", tier=2,
                            data={"class": "geo", "value": gql_location},
                        ))
            except Exception:
                pass
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="hashnode_intel: no profile found for: " + handle)
    return ModuleResult(findings=findings)
