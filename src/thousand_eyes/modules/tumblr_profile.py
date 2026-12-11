"""Tumblr blog profile OSINT.

Tumblr's public API v2 (no key for reads):
  - Blog info: title, description, followers, posts count
  - Avatar URL (can be reverse image searched)
  - Theme color (identity signal)
  - Posts: extract tags (content/interest signals)
  - Ask/submission links → contact methods

Tumblr is widely used by:
  - Artists / fan communities
  - Writers (long-form text blogs)
  - LGBTQ+ communities
  - Pop culture fans

The blog description often has social links and real names.
"""
from __future__ import annotations

import re

from ..http import Client, describe
from ..models import Finding, ModuleResult

_TUMBLR = "https://api.tumblr.com/v2"


async def tumblr_profile(client: Client, seed: str) -> ModuleResult:
    """Tumblr blog profile OSINT."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="tumblr_profile: no handle")

    findings: list[Finding] = []
    blog_url = "https://" + handle + ".tumblr.com"

    # 1. Blog info
    try:
        # API key for Tumblr isn't required for public endpoints with client_id
        # Using the public consumer key (read-only, can be shared)
        PUBLIC_KEY = "FpXGBoLqSmEMnEsySmFRCBCmfiiiVjCdCg6BKwXrJ3DIeHOMfh"
        blog_data = await client.get_json(
            _TUMBLR + "/blog/" + handle + ".tumblr.com/info",
            params={"api_key": PUBLIC_KEY},
            timeout=5.0,
        )
        if not isinstance(blog_data, dict) or blog_data.get("meta", {}).get("status") != 200:
            return ModuleResult(error="tumblr_profile: blog not found on Tumblr")

        blog = (blog_data.get("response") or {}).get("blog") or {}
        title = blog.get("title") or ""
        description = blog.get("description") or ""
        followers = blog.get("followers") or 0
        posts = blog.get("posts") or 0
        avatar = blog.get("avatar") or []

        findings.append(Finding(
            kind="account", source="tumblr_profile",
            title="Tumblr: " + (title or handle) + ".tumblr.com",
            url=blog_url,
            snippet="title=" + title[:40] + " posts=" + str(posts),
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "tumblr"},
        ))

        if title and title.lower() != handle.lower():
            findings.append(Finding(
                kind="identity", source="tumblr_profile",
                title="Tumblr blog title: " + title,
                url=blog_url,
                snippet="blog title=" + title,
                evidence="profile_page", tier=2,
                data={"class": "name", "value": title},
            ))

        if description:
            # Strip HTML
            desc_clean = re.sub(r"<[^>]+>", " ", description)
            desc_clean = re.sub(r"\s+", " ", desc_clean).strip()
            if len(desc_clean) > 5:
                findings.append(Finding(
                    kind="identity", source="tumblr_profile",
                    title="Tumblr bio: " + desc_clean[:80],
                    url=blog_url,
                    snippet="description=" + desc_clean[:200],
                    evidence="profile_page", tier=2,
                    data={"class": "bio", "value": desc_clean[:300]},
                ))
                # Extract links from description
                for link in re.findall(r'href="(https?://[^"]{5,100})"', description):
                    if "tumblr.com" not in link:
                        findings.append(Finding(
                            kind="signal", source="tumblr_profile",
                            title="Tumblr bio link: " + link[:60],
                            url=link,
                            snippet="Link in Tumblr bio: " + link,
                            evidence="profile_page", tier=2,
                            data={"class": "webmention", "value": link},
                        ))

        # 2. Recent posts for tag extraction
        try:
            posts_data = await client.get_json(
                _TUMBLR + "/blog/" + handle + ".tumblr.com/posts",
                params={"api_key": PUBLIC_KEY, "limit": "5"},
                timeout=5.0,
            )
            if isinstance(posts_data, dict):
                post_items = (posts_data.get("response") or {}).get("posts") or []
                all_tags = []
                for post in post_items:
                    all_tags.extend(post.get("tags") or [])
                # Top unique tags
                seen = set()
                for tag in all_tags[:15]:
                    if tag not in seen and len(tag) < 30:
                        seen.add(tag)
                        findings.append(Finding(
                            kind="signal", source="tumblr_profile",
                            title="Tumblr tag: " + tag,
                            url=blog_url + "/tagged/" + tag.replace(" ", "-"),
                            snippet="Tumblr content tag: " + tag,
                            evidence="profile_page", tier=3,
                            data={"class": "metric", "value": tag, "field": "tech_stack"},
                        ))
                    if len(seen) >= 5:
                        break
        except Exception:
            pass

    except Exception as exc:
        return ModuleResult(error="tumblr_profile: " + describe(exc))

    if not findings:
        return ModuleResult(error="tumblr_profile: no data for @" + handle)
    return ModuleResult(findings=findings)
