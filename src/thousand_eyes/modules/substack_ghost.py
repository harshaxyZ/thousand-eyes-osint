"""Substack + Ghost + Hashnode + Beehiiv — newsletter/blog identity mining.

Newsletter platforms require real identity for subscriber trust:
  1. Substack: full name, bio, website, Twitter, photo. Newsletter title.
     API: https://substack.com/api/v1/user/{handle}/public_profile
  2. Ghost: self-hosted blogs at {handle}.ghost.io — author page
  3. Hashnode: developer blog platform, full profile API
     API: https://api.hashnode.com (GraphQL, public, no key)
  4. Beehiiv: newsletter platform, public author pages

Substack is gold:
  - Real name required for professional newsletter credibility
  - Bio often includes employer, location
  - Explicit Twitter/website links
  - Subscriber count → influence level
  - Published posts → expertise, writing timeline

Hashnode has an open GraphQL API (no auth) with:
  - username → name, tagline, location, bio, website
  - Explicit GitHub/Twitter/LinkedIn links
  - Publications list (blogs they run)
"""
from __future__ import annotations

import re

from ..http import Client, describe
from ..models import Finding, ModuleResult


async def substack_ghost(client: Client, seed: str) -> ModuleResult:
    """Substack + Hashnode newsletter/blog identity OSINT."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="substack_ghost: no handle")

    findings: list[Finding] = []

    # 1. Substack public profile API
    try:
        ss_data = await client.get_json(
            "https://substack.com/api/v1/user/" + handle + "/public_profile",
            headers={"User-Agent": "Mozilla/5.0"},
            timeout=5.0,
        )
        if isinstance(ss_data, dict) and ss_data.get("id"):
            name = ss_data.get("name") or ""
            bio = ss_data.get("bio") or ""
            photo = ss_data.get("photo_url") or ""
            twitter = ss_data.get("twitter_screen_name") or ""
            website = ss_data.get("website") or ""
            profile_url = "https://substack.com/@" + handle

            findings.append(Finding(
                kind="account", source="substack_ghost",
                title="Substack: " + (name or handle),
                url=profile_url,
                snippet="Substack author=" + name + " bio=" + bio[:80],
                evidence="profile_page", tier=2,
                data={"class": "account", "platform": "substack"},
            ))

            if name and name.lower() not in (handle.lower(),):
                findings.append(Finding(
                    kind="identity", source="substack_ghost",
                    title="Substack name: " + name,
                    url=profile_url,
                    snippet="Substack real name=" + name,
                    evidence="profile_page", tier=1,
                    data={"class": "name", "value": name},
                ))

            if bio:
                findings.append(Finding(
                    kind="identity", source="substack_ghost",
                    title="Substack bio: " + bio[:80],
                    url=profile_url,
                    snippet="bio=" + bio[:200],
                    evidence="profile_page", tier=2,
                    data={"class": "bio", "value": bio[:300]},
                ))

            if twitter:
                findings.append(Finding(
                    kind="signal", source="substack_ghost",
                    title="Substack → Twitter: @" + twitter,
                    url="https://twitter.com/" + twitter,
                    snippet="Substack explicit Twitter: @" + twitter,
                    evidence="profile_page", tier=1,
                    data={"class": "account", "platform": "twitter", "value": twitter},
                ))

            if website:
                findings.append(Finding(
                    kind="signal", source="substack_ghost",
                    title="Substack website: " + website[:60],
                    url=website,
                    snippet="Substack website=" + website,
                    evidence="profile_page", tier=2,
                    data={"class": "webmention", "value": website},
                ))
    except Exception:
        pass

    # 2. Substack newsletter (different from user profile)
    try:
        pub_data = await client.get_json(
            "https://" + handle + ".substack.com/api/v1/publication",
            timeout=4.0,
        )
        if isinstance(pub_data, dict) and pub_data.get("id"):
            pub_name = pub_data.get("name") or ""
            pub_desc = pub_data.get("description") or ""
            author_name = (pub_data.get("author_handle") or {}).get("name") or ""
            subs = pub_data.get("subscriber_count") or 0

            if pub_name:
                findings.append(Finding(
                    kind="signal", source="substack_ghost",
                    title="Substack newsletter: " + pub_name + (
                        " (" + str(subs) + " subs)" if subs else ""),
                    url="https://" + handle + ".substack.com",
                    snippet="Newsletter: " + pub_name + " " + pub_desc[:80],
                    evidence="profile_page", tier=2,
                    data={"class": "account", "platform": "substack_newsletter"},
                ))
    except Exception:
        pass

    # 3. Hashnode GraphQL API (public, no auth)
    try:
        hashnode_data = await client.post_json(
            "https://api.hashnode.com",
            json_body={
                "query": """
                query {
                  user(username: "%s") {
                    name
                    tagline
                    location
                    bio { text }
                    website
                    socialLinks { twitter github linkedin }
                    numFollowers
                    numPosts
                  }
                }
                """ % handle,
            },
            headers={"Content-Type": "application/json"},
            timeout=5.0,
        )
        if isinstance(hashnode_data, dict):
            user = (hashnode_data.get("data") or {}).get("user") or {}
            if user and user.get("name"):
                hn_name = user.get("name") or ""
                hn_bio = (user.get("bio") or {}).get("text") or ""
                hn_location = user.get("location") or ""
                hn_website = user.get("website") or ""
                social = user.get("socialLinks") or {}
                hn_twitter = social.get("twitter") or ""
                hn_github = social.get("github") or ""
                hn_linkedin = social.get("linkedin") or ""
                followers = user.get("numFollowers") or 0

                findings.append(Finding(
                    kind="account", source="substack_ghost",
                    title="Hashnode: " + hn_name,
                    url="https://hashnode.com/@" + handle,
                    snippet="Hashnode=" + hn_name + " " + (user.get("tagline") or "")[:80],
                    evidence="profile_page", tier=2,
                    data={"class": "account", "platform": "hashnode"},
                ))

                if hn_name and hn_name.lower() != handle.lower():
                    findings.append(Finding(
                        kind="identity", source="substack_ghost",
                        title="Hashnode name: " + hn_name,
                        url="https://hashnode.com/@" + handle,
                        snippet="Hashnode real name=" + hn_name,
                        evidence="profile_page", tier=1,
                        data={"class": "name", "value": hn_name},
                    ))

                if hn_location:
                    findings.append(Finding(
                        kind="identity", source="substack_ghost",
                        title="Hashnode location: " + hn_location,
                        url="https://hashnode.com/@" + handle,
                        snippet="location=" + hn_location,
                        evidence="profile_page", tier=2,
                        data={"class": "geo", "value": hn_location},
                    ))

                for platform, link, pkey in [
                    ("Twitter", hn_twitter, "twitter"),
                    ("GitHub", hn_github, "github"),
                    ("LinkedIn", hn_linkedin, "linkedin"),
                ]:
                    if link:
                        p_handle = link.rstrip("/").split("/")[-1]
                        findings.append(Finding(
                            kind="signal", source="substack_ghost",
                            title="Hashnode → " + platform + ": " + p_handle,
                            url=link if link.startswith("http") else "https://" + link,
                            snippet="Hashnode explicit " + platform + ": " + p_handle,
                            evidence="profile_page", tier=1,
                            data={"class": "account", "platform": pkey, "value": p_handle},
                        ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="substack_ghost: not found on Substack or Hashnode")
    return ModuleResult(findings=findings)
