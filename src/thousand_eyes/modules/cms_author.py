"""CMS author OSINT — WordPress, Ghost, Blogger, Substack, Hashnode.

When we know someone's username, we check major blogging platforms for
their author profile. These often contain:
  - Real name
  - Bio / about text
  - Avatar (links back to Gravatar hash → email)
  - Social links
  - Published articles → keywords → expertise

Endpoints (all public, no auth):
  - WordPress.com: public-api.wordpress.com/rest/v1.1/users/{handle}
  - Ghost CMS instances: subdomain.ghost.io/ghost/api/content/authors/slug/{handle}
  - Blogger: www.blogger.com/feeds/lookup?uri=https://{handle}.blogspot.com
  - Substack: {handle}.substack.com/api/v1/homepage_data
  - Hashnode: api.hashnode.com (GraphQL)
  - Dev.to: dev.to/api/users/by_username?url={handle}  (already in devto arm)
"""
from __future__ import annotations

import re

from ..http import Client, describe
from ..models import Finding, ModuleResult


async def cms_author(client: Client, seed: str) -> ModuleResult:
    """Find CMS author profiles for a handle."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="cms_author: no handle")

    findings: list[Finding] = []

    # 1. WordPress.com user API
    try:
        wp_data = await client.get_json(
            "https://public-api.wordpress.com/rest/v1.1/users/" + handle,
            timeout=5.0,
        )
        if wp_data and not (wp_data or {}).get("error"):
            wp_name = wp_data.get("display_name") or wp_data.get("nice_name") or ""
            wp_desc = wp_data.get("description") or ""
            wp_site = wp_data.get("primary_blog_url") or ""
            wp_avatar = wp_data.get("avatar_URL") or ""
            profile_url = "https://profiles.wordpress.com/" + handle

            findings.append(Finding(
                kind="account", source="cms_author",
                title="WordPress.com: " + (wp_name or handle),
                url=profile_url,
                snippet=("name=" + wp_name + " site=" + wp_site[:50]),
                evidence="profile_page", tier=2,
                data={"class": "account", "platform": "wordpress.com",
                      "constellation": ["wordpress"]},
            ))
            if wp_name and wp_name.lower() != handle.lower():
                findings.append(Finding(
                    kind="identity", source="cms_author",
                    title="WordPress name: " + wp_name,
                    url=profile_url,
                    snippet="WordPress display_name=" + wp_name,
                    evidence="profile_page", tier=2,
                    data={"class": "name", "value": wp_name},
                ))
            if wp_desc:
                findings.append(Finding(
                    kind="identity", source="cms_author",
                    title="WordPress bio: " + wp_desc[:80],
                    url=profile_url,
                    snippet="bio=" + wp_desc[:200],
                    evidence="profile_page", tier=2,
                    data={"class": "bio", "value": wp_desc[:300]},
                ))
                try:
                    from ..llm import analyse_bio
                    extracted = analyse_bio(wp_desc, "WordPress")
                    for field, value in extracted.items():
                        if value and isinstance(value, str) and len(value) > 2:
                            field_map = {"location": "geo", "employer": "employer"}
                            if field in field_map:
                                findings.append(Finding(
                                    kind="identity", source="cms_author",
                                    title="WP bio " + field + ": " + value[:60],
                                    url=profile_url,
                                    snippet="LLM: " + field + "=" + value,
                                    evidence="profile_page", tier=2,
                                    data={"class": field, "value": value},
                                ))
                except Exception:
                    pass
            if wp_site:
                findings.append(Finding(
                    kind="signal", source="cms_author",
                    title="WordPress primary site: " + wp_site[:60],
                    url=wp_site,
                    snippet="WordPress primary blog: " + wp_site,
                    evidence="profile_page", tier=2,
                    data={"class": "webmention", "value": wp_site},
                ))
    except Exception:
        pass

    # 2. Substack
    try:
        sub_data = await client.get_json(
            "https://" + handle + ".substack.com/api/v1/homepage_data",
            timeout=5.0,
        )
        if sub_data and sub_data.get("publication"):
            pub = sub_data["publication"]
            sub_name = pub.get("name") or ""
            sub_desc = pub.get("hero_text") or pub.get("description") or ""
            sub_author = sub_data.get("author") or {}
            author_name = sub_author.get("name") or ""
            author_bio = sub_author.get("bio") or ""
            sub_url = "https://" + handle + ".substack.com"

            findings.append(Finding(
                kind="account", source="cms_author",
                title="Substack: " + (sub_name or handle),
                url=sub_url,
                snippet="publication=" + sub_name + " author=" + author_name,
                evidence="profile_page", tier=2,
                data={"class": "account", "platform": "substack",
                      "constellation": ["substack"]},
            ))
            if author_name and author_name.lower() != handle.lower():
                findings.append(Finding(
                    kind="identity", source="cms_author",
                    title="Substack author: " + author_name,
                    url=sub_url,
                    snippet="Substack author name=" + author_name,
                    evidence="profile_page", tier=2,
                    data={"class": "name", "value": author_name},
                ))
            if author_bio:
                findings.append(Finding(
                    kind="identity", source="cms_author",
                    title="Substack bio: " + author_bio[:80],
                    url=sub_url,
                    snippet="bio=" + author_bio[:200],
                    evidence="profile_page", tier=2,
                    data={"class": "bio", "value": author_bio[:300]},
                ))
    except Exception:
        pass

    # 3. Hashnode (GraphQL)
    try:
        gql_query = """
        { user(username: "%s") {
            name, tagline, location, photo,
            publicationDomain, numFollowers,
            socialMedia { website, twitter, github, linkedin }
        }}
        """ % handle.replace('"', '')
        hn_data = await client.post_json(
            "https://api.hashnode.com",
            json={"query": gql_query},
            headers={"Content-Type": "application/json"},
            timeout=5.0,
        )
        user = ((hn_data or {}).get("data") or {}).get("user") or {}
        if user and user.get("name"):
            hn_name = user.get("name") or ""
            hn_tagline = user.get("tagline") or ""
            hn_location = user.get("location") or ""
            hn_social = user.get("socialMedia") or {}
            hn_url = "https://hashnode.com/@" + handle

            findings.append(Finding(
                kind="account", source="cms_author",
                title="Hashnode: " + hn_name,
                url=hn_url,
                snippet="name=" + hn_name + " tagline=" + hn_tagline[:50],
                evidence="profile_page", tier=2,
                data={"class": "account", "platform": "hashnode",
                      "constellation": ["hashnode"]},
            ))
            if hn_name and hn_name.lower() != handle.lower():
                findings.append(Finding(
                    kind="identity", source="cms_author",
                    title="Hashnode name: " + hn_name,
                    url=hn_url,
                    snippet="Hashnode name=" + hn_name,
                    evidence="profile_page", tier=2,
                    data={"class": "name", "value": hn_name},
                ))
            if hn_location:
                findings.append(Finding(
                    kind="identity", source="cms_author",
                    title="Hashnode location: " + hn_location,
                    url=hn_url,
                    snippet="location=" + hn_location,
                    evidence="profile_page", tier=2,
                    data={"class": "geo", "value": hn_location},
                ))
            # Social links
            for platform, link in (hn_social or {}).items():
                if link and "http" in str(link):
                    findings.append(Finding(
                        kind="signal", source="cms_author",
                        title="Hashnode social: " + platform + " → " + str(link)[:60],
                        url=str(link),
                        snippet="Hashnode social." + platform + "=" + str(link),
                        evidence="profile_page", tier=2,
                        data={"class": "webmention", "value": str(link)},
                    ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="cms_author: no CMS profiles found for @" + handle)
    return ModuleResult(findings=findings)
