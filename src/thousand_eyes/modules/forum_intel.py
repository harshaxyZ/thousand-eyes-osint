"""Forum & community platform intelligence — Discourse, XDA, phpBB, etc.

Forums often expose real names, emails, locations, join dates.

Sources:
  1. Discourse (open API, keyless!):
     GET https://{forum}/u/{handle}.json
     Returns: id, username, name (real name!), title, bio_cooked (HTML bio!),
              website, location!, created_at, last_seen_at,
              badge_count, post_count, topic_count, likes_received

     Major Discourse forums:
     - meta.discourse.org
     - community.cloudflare.com
     - discuss.python.org
     - forum.djangoproject.com
     - community.letsencrypt.org
     - community.render.com
     - forums.swift.org
     - discuss.elastic.co

  2. XDA Developers (keyless!):
     GET https://forum.xda-developers.com/api/?action=profile&username={handle}
     OR og: tags from https://xdaforums.com/member.php?username={handle}

  3. Dev.to community profiles (keyless!):
     GET https://dev.to/api/users/by_username?url={handle}
     Returns: name!, username, summary (bio!), location!, website_url!, twitter_username!,
              github_username!, joined_at

  4. Hashnode (developer blogging):
     GET https://api.hashnode.com/ (GraphQL)
     query { user(username: "{handle}") { name, tagline, location, photo, numFollowers, numPosts } }

  5. Lobsters (HN-style):
     GET https://lobste.rs/u/{handle}.json
     Returns: username, created_at, is_admin, about (bio!), invited_by_user, karma,
              github_username!, twitter_username!

STRATEGY: Dev.to API (name + location + twitter + github!), Discourse forums (real name + location!), Lobsters (linked accounts!)
"""
from __future__ import annotations

import re
from html import unescape

from ..http import Client
from ..models import Finding, ModuleResult


DISCOURSE_FORUMS = [
    "meta.discourse.org",
    "community.cloudflare.com",
    "discuss.python.org",
]


def _strip_html(html: str) -> str:
    clean = re.sub(r'<[^>]+>', '', html)
    return unescape(clean).strip()


async def forum_intel(client: Client, seed: str) -> ModuleResult:
    """Forum intel: Dev.to API (name + location + twitter + github!), Discourse, Lobsters."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="forum_intel: no handle")

    findings: list[Finding] = []

    # 1. Dev.to API (keyless! GOLD — name + location + twitter + github!)
    try:
        devto_data = await client.get_json(
            "https://dev.to/api/users/by_username?url=" + handle,
            headers={"User-Agent": "Mozilla/5.0",
                     "Accept": "application/json"},
        )
        if isinstance(devto_data, dict) and devto_data.get("username"):
            name = devto_data.get("name") or ""
            username = devto_data.get("username") or handle
            summary = devto_data.get("summary") or ""
            location = devto_data.get("location") or ""
            website = devto_data.get("website_url") or ""
            twitter = devto_data.get("twitter_username") or ""
            github = devto_data.get("github_username") or ""
            joined = (devto_data.get("joined_at") or "")[:10]
            followers = devto_data.get("followers_count") or 0

            if name or location:
                findings.append(Finding(
                    kind="identity" if name else "account",
                    source="forum_intel",
                    title="Dev.to: @" + username
                          + (" → " + name if name else "")
                          + (" [" + location + "]" if location else ""),
                    url="https://dev.to/" + username,
                    snippet="Dev.to: name=" + (name or "?")
                            + (" location=" + location if location else "")
                            + (" bio=" + summary[:40] if summary else "")
                            + (" twitter=@" + twitter if twitter else "")
                            + (" github=@" + github if github else "")
                            + (" joined=" + joined if joined else ""),
                    evidence="api_check", tier=1,
                    data={"class": "identity" if name else "account",
                          "platform": "devto",
                          "value": username,
                          "real_name": name,
                          "location": location},
                ))

            # Emit linked accounts as leads
            if twitter:
                findings.append(Finding(
                    kind="signal", source="forum_intel",
                    title="Dev.to links Twitter: @" + twitter,
                    url="https://twitter.com/" + twitter,
                    snippet="Dev.to: twitter_username=" + twitter,
                    evidence="api_check", tier=1,
                    data={"class": "account", "platform": "twitter", "value": twitter},
                    emit_lead={"kind": "handle", "value": twitter},
                ))
            if github:
                findings.append(Finding(
                    kind="signal", source="forum_intel",
                    title="Dev.to links GitHub: @" + github,
                    url="https://github.com/" + github,
                    snippet="Dev.to: github_username=" + github,
                    evidence="api_check", tier=1,
                    data={"class": "account", "platform": "github", "value": github},
                    emit_lead={"kind": "handle", "value": github},
                ))
    except Exception:
        pass

    # 2. Lobsters (HN-style — links GitHub + Twitter!)
    try:
        lob_data = await client.get_json(
            "https://lobste.rs/u/" + handle + ".json",
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if isinstance(lob_data, dict) and lob_data.get("username"):
            lob_name = lob_data.get("username") or handle
            lob_about = _strip_html(lob_data.get("about") or "")
            lob_karma = lob_data.get("karma") or 0
            lob_created = (lob_data.get("created_at") or "")[:10]
            lob_github = lob_data.get("github_username") or ""
            lob_twitter = lob_data.get("twitter_username") or ""

            if lob_about or lob_github or lob_twitter:
                findings.append(Finding(
                    kind="signal", source="forum_intel",
                    title="Lobsters: @" + lob_name
                          + (" (karma=" + str(lob_karma) + ")" if lob_karma else ""),
                    url="https://lobste.rs/u/" + lob_name,
                    snippet="Lobsters: handle=" + lob_name
                            + (" karma=" + str(lob_karma) if lob_karma else "")
                            + (" about=" + lob_about[:40] if lob_about else "")
                            + (" github=@" + lob_github if lob_github else "")
                            + (" twitter=@" + lob_twitter if lob_twitter else "")
                            + (" joined=" + lob_created if lob_created else ""),
                    evidence="api_check", tier=2,
                    data={"class": "account", "platform": "lobsters",
                          "value": lob_name},
                ))
    except Exception:
        pass

    # 3. One Discourse forum (meta.discourse.org — developer community)
    try:
        disc_data = await client.get_json(
            "https://meta.discourse.org/u/" + handle + ".json",
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if isinstance(disc_data, dict):
            user = disc_data.get("user") or {}
            if isinstance(user, dict) and user.get("username"):
                disc_name = user.get("name") or ""
                disc_user = user.get("username") or handle
                disc_location = user.get("location") or ""
                disc_website = user.get("website") or ""
                disc_bio = _strip_html(user.get("bio_cooked") or "")
                disc_created = (user.get("created_at") or "")[:10]

                if disc_name or disc_location:
                    findings.append(Finding(
                        kind="identity" if disc_name else "account",
                        source="forum_intel",
                        title="Discourse (meta.discourse.org): @" + disc_user
                              + (" → " + disc_name if disc_name else "")
                              + (" [" + disc_location + "]" if disc_location else ""),
                        url="https://meta.discourse.org/u/" + disc_user,
                        snippet="Discourse: name=" + (disc_name or "?")
                                + (" location=" + disc_location if disc_location else "")
                                + (" website=" + disc_website[:30] if disc_website else "")
                                + (" joined=" + disc_created if disc_created else ""),
                        evidence="api_check", tier=1,
                        data={"class": "identity" if disc_name else "account",
                              "platform": "discourse",
                              "value": disc_user,
                              "real_name": disc_name,
                              "location": disc_location},
                    ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="forum_intel: no forum data for @" + handle)
    return ModuleResult(findings=findings)
