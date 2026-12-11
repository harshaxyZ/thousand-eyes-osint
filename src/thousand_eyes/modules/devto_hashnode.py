"""Developer blogging platforms — dev.to, Hashnode, Medium, Substack.

Developer blog platforms reveal real identity of technical writers:
  1. dev.to public API (completely keyless!):
     GET https://dev.to/api/articles?username={handle}&per_page=5
     Returns: title, description, tag_list, published_at, positive_reactions_count
     GET https://dev.to/api/users/by_username?url={handle}
     Returns: name, github_username, twitter_username, summary, location,
              website_url, joined_at

  2. Hashnode public GraphQL API (keyless!):
     POST https://gql.hashnode.com/
     Query: { user(username: "{handle}") { name, tagline, location,
              socialMediaLinks { website twitter github linkedin } } }
     Returns full profile including real name, all social links!

  3. Medium public profile:
     GET https://medium.com/@{handle}
     og:title: "Name – Medium"
     JSON-LD: author name, member since date

  4. Substack (newsletter platform):
     GET https://{handle}.substack.com
     Returns: newsletter name, author name (real!), description
     GET https://substack.com/api/v1/authors/{handle}

  5. Ghost (self-hosted blogs):
     GET https://{handle}.ghost.io/author/{author_slug}
     Many Ghost sites have public APIs: /ghost/api/content/authors/

  6. Beehiiv newsletter platform:
     Growing, many tech newsletters
     GET https://www.beehiiv.com/p/{handle}
"""
from __future__ import annotations

import re

from ..http import Client, describe
from ..models import Finding, ModuleResult


async def devto_hashnode(client: Client, seed: str) -> ModuleResult:
    """dev.to, Hashnode, Medium deep profile intelligence."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="devto_hashnode: no handle")

    findings: list[Finding] = []

    # 1. dev.to user API (keyless!)
    try:
        devto_data = await client.get_json(
            "https://dev.to/api/users/by_username",
            params={"url": handle},
            timeout=4.0,
        )
        if isinstance(devto_data, dict) and devto_data.get("name"):
            dt_name = devto_data.get("name") or ""
            dt_github = devto_data.get("github_username") or ""
            dt_twitter = devto_data.get("twitter_username") or ""
            dt_location = devto_data.get("location") or ""
            dt_summary = devto_data.get("summary") or ""
            dt_website = devto_data.get("website_url") or ""
            dt_joined = (devto_data.get("joined_at") or "")[:10]

            if dt_name:
                findings.append(Finding(
                    kind="identity", source="devto_hashnode",
                    title="dev.to: " + dt_name
                          + (" | " + dt_location if dt_location else ""),
                    url="https://dev.to/" + handle,
                    snippet="dev.to: name=" + dt_name + " github=" + dt_github
                            + " twitter=" + dt_twitter + " location=" + dt_location,
                    evidence="profile_page", tier=1,
                    data={"class": "account", "platform": "devto"},
                ))
                if dt_name.lower() != handle.lower():
                    findings.append(Finding(
                        kind="identity", source="devto_hashnode",
                        title="dev.to name: " + dt_name,
                        url="https://dev.to/" + handle,
                        snippet="dev.to real name=" + dt_name,
                        evidence="profile_page", tier=1,
                        data={"class": "name", "value": dt_name},
                    ))
                if dt_location:
                    findings.append(Finding(
                        kind="identity", source="devto_hashnode",
                        title="dev.to location: " + dt_location,
                        url="https://dev.to/" + handle,
                        snippet="dev.to location=" + dt_location,
                        evidence="profile_page", tier=1,
                        data={"class": "geo", "value": dt_location},
                    ))
                if dt_github:
                    findings.append(Finding(
                        kind="signal", source="devto_hashnode",
                        title="dev.to GitHub link: " + dt_github,
                        url="https://github.com/" + dt_github,
                        snippet="dev.to links GitHub=" + dt_github,
                        evidence="profile_page", tier=1,
                        data={"class": "account", "platform": "github"},
                    ))
                if dt_website:
                    findings.append(Finding(
                        kind="signal", source="devto_hashnode",
                        title="dev.to website: " + dt_website[:60],
                        url=dt_website,
                        snippet="dev.to website=" + dt_website,
                        evidence="profile_page", tier=1,
                        data={"class": "webmention", "value": dt_website},
                    ))

            # Fetch articles for tech stack fingerprint
            try:
                articles = await client.get_json(
                    "https://dev.to/api/articles",
                    params={"username": handle, "per_page": "10"},
                    timeout=3.0,
                )
                if isinstance(articles, list) and articles:
                    all_tags = []
                    for art in articles:
                        all_tags.extend(art.get("tag_list") or [])
                    if all_tags:
                        top_tags = sorted(set(all_tags), key=all_tags.count, reverse=True)[:6]
                        findings.append(Finding(
                            kind="signal", source="devto_hashnode",
                            title="dev.to tech tags: " + ", ".join(top_tags),
                            url="https://dev.to/" + handle,
                            snippet="dev.to article tags=" + ",".join(top_tags)
                                    + " articles=" + str(len(articles)),
                            evidence="profile_page", tier=2,
                            data={"class": "metric",
                                  "value": "devto_tags=" + ",".join(top_tags)},
                        ))
            except Exception:
                pass
    except Exception:
        pass

    # 2. Hashnode GraphQL (keyless!)
    try:
        hn_query = """
        query GetUser($username: String!) {
          user(username: $username) {
            name
            tagline
            location
            socialMediaLinks {
              website twitter github linkedin
            }
            publicationDomain
          }
        }
        """
        hn_resp = await client.post(
            "https://gql.hashnode.com/",
            json_data={"query": hn_query, "variables": {"username": handle}},
            headers={"Content-Type": "application/json"},
            timeout=5.0,
        )
        if hn_resp.status_code == 200:
            hn_data = hn_resp.json()
            user = ((hn_data.get("data") or {}).get("user") or {})
            if user.get("name"):
                hn_name = user.get("name") or ""
                hn_tagline = user.get("tagline") or ""
                hn_location = user.get("location") or ""
                hn_links = user.get("socialMediaLinks") or {}

                findings.append(Finding(
                    kind="identity", source="devto_hashnode",
                    title="Hashnode: " + hn_name
                          + (" | " + hn_location if hn_location else ""),
                    url="https://hashnode.com/@" + handle,
                    snippet="Hashnode: name=" + hn_name + " location=" + hn_location
                            + " tagline=" + hn_tagline[:50],
                    evidence="profile_page", tier=1,
                    data={"class": "account", "platform": "hashnode"},
                ))
                for platform, link_val in (hn_links or {}).items():
                    if link_val:
                        findings.append(Finding(
                            kind="signal", source="devto_hashnode",
                            title="Hashnode " + platform + " link: " + str(link_val)[:60],
                            url=str(link_val),
                            snippet="Hashnode links " + platform + "=" + str(link_val),
                            evidence="profile_page", tier=1,
                            data={"class": "account", "platform": platform},
                        ))
    except Exception:
        pass

    # 3. Medium public profile
    try:
        med_resp = await client.get(
            "https://medium.com/@" + handle,
            headers={"User-Agent": "Mozilla/5.0",
                     "Accept": "text/html"},
            timeout=5.0,
            follow_redirects=True,
        )
        if med_resp.status_code == 200:
            html = med_resp.text
            og_title_m = re.search(r'<meta property="og:title" content="([^"]{3,80})"', html)
            if og_title_m:
                raw = og_title_m.group(1)
                # "Name – Medium" or "Name | Medium"
                name_m = re.match(r'^(.+?)\s*[–|-]\s*Medium', raw, re.I)
                med_name = name_m.group(1).strip() if name_m else ""
                if med_name and med_name.lower() not in (handle.lower(), "medium"):
                    findings.append(Finding(
                        kind="identity", source="devto_hashnode",
                        title="Medium name: " + med_name,
                        url="https://medium.com/@" + handle,
                        snippet="Medium og:title name=" + med_name,
                        evidence="profile_page", tier=1,
                        data={"class": "account", "platform": "medium"},
                    ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="devto_hashnode: no developer blog data for: " + handle)
    return ModuleResult(findings=findings)
