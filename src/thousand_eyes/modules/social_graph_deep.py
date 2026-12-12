"""Social graph deep intelligence — following/follower relationships that reveal identity.

The social graph is GOLD for OSINT:
- Who does the target follow? → reveals interests, contacts, real identity
- Who follows them? → reveals their audience and connections
- Mutual follows? → reveals real-world relationships

Sources:
  1. Twitter/X following list (keyless!):
     GET https://api.twitter.com/2/users/{id}/following
     Requires OAuth2 → SKIP for now

     BUT: We can use Nitter (keyless! — alternative Twitter frontend)
     GET https://nitter.net/{handle}/following
     Scrape: "Follows X accounts" and first few names

  2. GitHub following (keyless!):
     GET https://api.github.com/users/{handle}/following?per_page=10
     Returns: list of users they follow — each has: login, type, public repos

  3. GitHub followers (keyless!):
     GET https://api.github.com/users/{handle}/followers?per_page=5
     Returns: followers list

  4. Bluesky following (keyless!):
     GET https://public.api.bsky.app/xrpc/app.bsky.graph.getFollows?actor={handle}&limit=10
     Returns: follows list with handles and display names!

  5. Bluesky followers (keyless!):
     GET https://public.api.bsky.app/xrpc/app.bsky.graph.getFollowers?actor={handle}&limit=5
     Returns: followers

  6. Mastodon following (keyless!):
     GET https://mastodon.social/api/v1/accounts/{id}/following
     Requires knowing numeric ID first

  7. GitHub org membership (keyless!):
     GET https://api.github.com/users/{handle}/orgs
     Returns: public org memberships — GOLD for employer discovery!

  8. LinkedIn (requires auth) — SKIP

  9. Reddit friends/karma/awards:
     GET https://www.reddit.com/user/{handle}/about.json
     Returns: karma breakdown, cake_day, gold_credits (awards!)
     Already covered partially in reddit_deep2.py

STRATEGY: GitHub following list (discover collaborators!), GitHub org memberships (employer!), Bluesky graph (identity links!)
"""
from __future__ import annotations

from ..http import Client
from ..models import Finding, ModuleResult


async def social_graph_deep(client: Client, seed: str) -> ModuleResult:
    """Social graph deep: GitHub following (collaborators!), org memberships (employer!), Bluesky graph."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="social_graph_deep: no handle")

    findings: list[Finding] = []

    # 1. GitHub org memberships (PUBLIC — reveals employer/affiliation!)
    try:
        orgs_data = await client.get_json(
            "https://api.github.com/users/" + handle + "/orgs",
            headers={"User-Agent": "Mozilla/5.0",
                     "Accept": "application/vnd.github+json"},
        )
        if isinstance(orgs_data, list) and orgs_data:
            for org in orgs_data[:5]:
                if not isinstance(org, dict):
                    continue
                org_login = org.get("login") or ""
                org_desc = org.get("description") or ""

                if org_login:
                    findings.append(Finding(
                        kind="signal", source="social_graph_deep",
                        title="GitHub org: @" + handle + " member of " + org_login,
                        url="https://github.com/" + org_login,
                        snippet="GitHub org: member=" + handle + " org=" + org_login
                                + (" desc=" + org_desc[:40] if org_desc else ""),
                        evidence="api_check", tier=1,
                        data={"class": "news", "value": "github_org=" + org_login,
                              "platform": "github"},
                    ))
    except Exception:
        pass

    # 2. GitHub following (find collaborators and social circle)
    try:
        following_data = await client.get_json(
            "https://api.github.com/users/" + handle + "/following?per_page=10",
            headers={"User-Agent": "Mozilla/5.0",
                     "Accept": "application/vnd.github+json"},
        )
        if isinstance(following_data, list) and len(following_data) > 0:
            following_logins = []
            for user in following_data[:5]:
                if isinstance(user, dict):
                    login = user.get("login") or ""
                    if login:
                        following_logins.append(login)

            if following_logins:
                findings.append(Finding(
                    kind="signal", source="social_graph_deep",
                    title="GitHub follows: @" + handle + " follows " + str(len(following_data)) + " people",
                    url="https://github.com/" + handle + "?tab=following",
                    snippet="GitHub following: handle=" + handle
                            + " sample=" + ",".join(following_logins[:4]),
                    evidence="api_check", tier=2,
                    data={"class": "news", "value": "github_following=" + str(len(following_data))},
                ))
    except Exception:
        pass

    # 3. Bluesky graph (follows = public, reveals identity links!)
    try:
        bsky_follows = await client.get_json(
            "https://public.api.bsky.app/xrpc/app.bsky.graph.getFollows?actor=" + handle + "&limit=10",
            headers={"Accept": "application/json"},
        )
        if isinstance(bsky_follows, dict):
            follows = bsky_follows.get("follows") or []
            for f in follows[:3]:
                if not isinstance(f, dict):
                    continue
                did = f.get("did") or ""
                handle_followed = f.get("handle") or ""
                display_name = f.get("displayName") or ""

                if handle_followed:
                    findings.append(Finding(
                        kind="signal", source="social_graph_deep",
                        title="Bluesky: @" + handle + " follows @" + handle_followed
                              + (" (" + display_name + ")" if display_name else ""),
                        url="https://bsky.app/profile/" + handle_followed,
                        snippet="Bluesky graph: follower=" + handle
                                + " follows=" + handle_followed
                                + (" display=" + display_name if display_name else ""),
                        evidence="api_check", tier=2,
                        data={"class": "news", "value": "bsky_follows=" + handle_followed},
                    ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="social_graph_deep: no social graph data for @" + handle)
    return ModuleResult(findings=findings)
