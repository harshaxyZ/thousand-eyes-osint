"""Community platform intelligence — Discord servers, Slack communities, forums.

Community participation reveals interests, real identities, and social networks.

Sources:
  1. Discord (not publicly searchable) — SKIP for now

  2. Slack (workspace-based, not public) — SKIP

  3. Discourse forums (keyless! — many major forums use Discourse):
     GET https://{forum}.com/u/{handle}.json
     Returns: { username, name, trust_level, created_at, last_seen_at, website, location, bio_raw }
     Real name + website + location!

     Major Discourse instances:
     - Ruby on Rails: https://discuss.rubyonrails.org
     - Ubuntu: https://discourse.ubuntu.com
     - Rust: https://users.rust-lang.org
     - Python: https://discuss.python.org

  4. Reddit (keyless! — already in multiple arms):
     Already covered

  5. Stack Exchange family (keyless!):
     GET https://api.stackexchange.com/2.3/users?order=desc&sort=reputation&inname={handle}&site=stackoverflow&filter=default&pagesize=5
     Returns: display_name, location, website_url, profile_image, reputation, gold/silver/bronze badges!

  6. Hacker News (keyless! — already covered via OSINT sources):
     GET https://hacker-news.firebaseio.com/v0/user/{handle}.json
     Returns: { about, created, karma }
     "about" field often has bio with real name + link!

  7. Dev.to (keyless! — already in forum_intel.py):
     Already covered

  8. Lobsters (keyless! — already in forum_intel.py):
     Already covered

  9. IndieHackers (already in social_sharing_intel.py):
     Already covered

  10. Product Hunt (already in social_sharing_intel.py):
       Already covered

STRATEGY: HN Firebase API (bio often has real name!), Stack Exchange API (location + website!), Discourse JSON
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


DISCOURSE_INSTANCES = [
    "discuss.rubyonrails.org",
    "discourse.ubuntu.com",
    "users.rust-lang.org",
    "discuss.python.org",
]


async def community_intel(client: Client, seed: str) -> ModuleResult:
    """Community intel: HN Firebase (bio → real name!), Stack Exchange API (location + website!)."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="community_intel: no handle")

    findings: list[Finding] = []

    # 1. Hacker News Firebase API (bio often has name + links!)
    try:
        hn_data = await client.get_json(
            "https://hacker-news.firebaseio.com/v0/user/" + handle + ".json",
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if isinstance(hn_data, dict) and hn_data.get("id"):
            hn_about = hn_data.get("about") or ""
            hn_karma = hn_data.get("karma") or 0

            # Strip HTML from about
            hn_about_clean = re.sub(r'<[^>]+>', ' ', hn_about).strip()

            # Extract URL if present
            url_m = re.search(r'https?://\S+', hn_about_clean)
            extracted_url = url_m.group(0).rstrip('.') if url_m else ""

            if hn_about_clean or hn_karma > 100:
                emit = None
                if extracted_url:
                    domain_m = re.search(r'https?://([^/?#]+)', extracted_url)
                    if domain_m:
                        emit = {"kind": "domain", "value": domain_m.group(1)}

                findings.append(Finding(
                    kind="signal" if not hn_about_clean else "identity",
                    source="community_intel",
                    title="Hacker News: @" + handle
                          + (" (" + str(hn_karma) + " karma)" if hn_karma else ""),
                    url="https://news.ycombinator.com/user?id=" + handle,
                    snippet="HN: handle=" + handle
                            + (" karma=" + str(hn_karma) if hn_karma else "")
                            + (" about=" + hn_about_clean[:50] if hn_about_clean else ""),
                    evidence="api_check", tier=2,
                    data={"class": "account", "platform": "hackernews",
                          "value": handle,
                          "about": hn_about_clean[:100]},
                    emit_lead=emit,
                ))
    except Exception:
        pass

    # 2. Stack Exchange API (location + website + reputation!)
    try:
        se_data = await client.get_json(
            "https://api.stackexchange.com/2.3/users",
            params={"order": "desc", "sort": "reputation",
                    "inname": handle, "site": "stackoverflow",
                    "filter": "default", "pagesize": "3"},
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if isinstance(se_data, dict) and se_data.get("items"):
            items = se_data.get("items") or []
            for user in items[:2]:
                display_name = user.get("display_name") or ""
                location = user.get("location") or ""
                website = user.get("website_url") or ""
                reputation = user.get("reputation") or 0

                if display_name and handle.lower() in display_name.lower():
                    emit = None
                    if website:
                        domain_m = re.search(r'https?://([^/?#]+)', website)
                        if domain_m:
                            emit = {"kind": "domain", "value": domain_m.group(1)}

                    findings.append(Finding(
                        kind="identity", source="community_intel",
                        title="Stack Overflow: " + display_name
                              + (" (" + location + ")" if location else "")
                              + (" — " + str(reputation) + " rep" if reputation else ""),
                        url="https://stackoverflow.com/users/" + str(user.get("user_id", "")),
                        snippet="StackExchange: name=" + display_name
                                + (" location=" + location if location else "")
                                + (" website=" + website[:30] if website else "")
                                + (" reputation=" + str(reputation) if reputation else ""),
                        evidence="api_check", tier=1,
                        data={"class": "identity", "platform": "stackoverflow",
                              "value": display_name,
                              "real_name": display_name,
                              "location": location},
                        emit_lead=emit,
                    ))
                    break
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="community_intel: no data for @" + handle)
    return ModuleResult(findings=findings)
