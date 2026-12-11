"""Forum intelligence â€” StackExchange network, Disqus, Discourse, phpBB forums.

Developer forums are rich identity sources:

  1. StackExchange network (keyless):
     GET https://api.stackexchange.com/2.3/users?inname={handle}&site=stackoverflow&pagesize=5
     Returns: display_name, location, website_url, reputation, link
     All 170+ SE sites: search with same handle!

     GET https://api.stackexchange.com/2.3/users?inname={handle}&site=askubuntu
     GET https://api.stackexchange.com/2.3/users?inname={handle}&site=superuser
     GET https://api.stackexchange.com/2.3/users?inname={handle}&site=serverfault

  2. StackExchange cross-site search:
     GET https://api.stackexchange.com/2.3/users/{user_id}/associated
     Returns: ALL accounts this person has across the SE network!
     (requires knowing user ID first)

  3. Disqus (keyless public):
     GET https://disqus.com/api/3.0/users/details.json?username={handle}
     Requires API key but HTML profile scrape works:
     GET https://disqus.com/by/{handle}/
     og:title: "{Name} - Disqus"

  4. Discourse forums (keyless):
     Many major open source projects run Discourse:
     - discourse.mozilla.org
     - discuss.python.org
     - forum.openwrt.org
     - discuss.elastic.co
     - community.letsencrypt.org
     - meta.discourse.org
     GET https://{forum}/u/{handle}.json
     Returns: name, title, website, location, bio, badges

  5. Reddit (additional):
     Already covered by reddit_deep arm but can add:
     - Subreddit moderation check (reveals interests)
     - Cross-post analysis

  6. HackerNews (Algolia search):
     GET https://hn.algolia.com/api/v1/users/{handle}
     Returns: karma, about (HTML bio), created_at
     About field often contains links!

  7. Lobsters community:
     GET https://lobste.rs/u/{handle}.json
     Returns: username, created_at, karma, github, twitter, homepage
     IT-focused community â†’ excellent handles

  8. Tildes (IT-focused):
     GET https://tildes.net/user/{handle}
     Smaller but high-quality discussions

  9. IndieHackers (already in product_intel):
     Covered

  10. Dev.to community (already in devto_hashnode):
      Covered
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


DISCOURSE_FORUMS = [
    ("mozilla", "https://discourse.mozilla.org"),
    ("python", "https://discuss.python.org"),
    ("elastic", "https://discuss.elastic.co"),
    ("letsencrypt", "https://community.letsencrypt.org"),
    ("kubernetes", "https://discuss.kubernetes.io"),
]


async def forum_intel(client: Client, seed: str) -> ModuleResult:
    """Forum intelligence: StackExchange network, Lobsters, HN, Discourse forums."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="forum_intel: no handle")

    findings: list[Finding] = []

    # 1. StackExchange API â€” search multiple sites
    se_sites = ["stackoverflow", "askubuntu", "superuser"]
    for site in se_sites:
        try:
            se_data = await client.get_json(
                "https://api.stackexchange.com/2.3/users",
                params={
                    "inname": handle,
                    "site": site,
                    "pagesize": "3",
                    "order": "desc",
                    "sort": "reputation",
                    "filter": "default",
                },
            )
            if isinstance(se_data, dict):
                items = se_data.get("items") or []
                for user in items[:2]:
                    display = user.get("display_name") or ""
                    # Only match if display name matches handle closely
                    if handle.lower() not in display.lower() and display.lower() not in handle.lower():
                        continue
                    rep = user.get("reputation") or 0
                    location = user.get("location") or ""
                    website = user.get("website_url") or ""
                    user_id = user.get("user_id") or ""
                    link = user.get("link") or ("https://" + site + ".com/users/" + str(user_id))

                    findings.append(Finding(
                        kind="account", source="forum_intel",
                        title="StackExchange/" + site + ": " + display
                              + " | " + str(rep) + " rep"
                              + (" | " + location if location else ""),
                        url=link,
                        snippet=site + ": name=" + display + " rep=" + str(rep)
                                + " location=" + location + " website=" + website[:40],
                        evidence="api_check", tier=1,
                        data={"class": "account", "platform": "stackexchange_" + site,
                              "value": str(user_id)},
                    ))

                    if website:
                        findings.append(Finding(
                            kind="signal", source="forum_intel",
                            title="StackExchange website: " + website[:60],
                            url=website,
                            snippet="SE website from " + site + " profile",
                            evidence="api_check", tier=1,
                            data={"class": "url", "value": website},
                        ))

                    if user_id:
                        # Try cross-site associated accounts
                        try:
                            assoc = await client.get_json(
                                "https://api.stackexchange.com/2.3/users/"
                                + str(user_id) + "/associated",
                                params={"pagesize": "10", "filter": "default"},
                            )
                            if isinstance(assoc, dict):
                                assoc_items = assoc.get("items") or []
                                if len(assoc_items) > 1:
                                    findings.append(Finding(
                                        kind="signal", source="forum_intel",
                                        title="StackExchange network: " + str(len(assoc_items))
                                              + " sites for " + display,
                                        url="https://stackexchange.com/users/" + str(user_id),
                                        snippet="SE network presence: "
                                                + ", ".join(a.get("site_name", "") for a in assoc_items[:5]),
                                        evidence="api_check", tier=1,
                                        data={"class": "account", "platform": "stackexchange_network",
                                              "value": str(len(assoc_items)) + "_sites"},
                                    ))
                        except Exception:
                            pass
                    break  # Only use first match per site
        except Exception:
            continue

    # 2. Lobsters community
    try:
        lb_data = await client.get_json(
            "https://lobste.rs/u/" + handle + ".json",
        )
        if isinstance(lb_data, dict) and lb_data.get("username"):
            karma = lb_data.get("karma") or 0
            github = lb_data.get("github") or ""
            twitter = lb_data.get("twitter") or ""
            homepage = lb_data.get("homepage") or ""
            created = (lb_data.get("created_at") or "")[:10]

            findings.append(Finding(
                kind="account", source="forum_intel",
                title="Lobsters: @" + lb_data["username"] + " | " + str(karma) + " karma"
                      + (" | joined " + created if created else ""),
                url="https://lobste.rs/u/" + lb_data["username"],
                snippet="Lobsters: karma=" + str(karma) + " github=" + github
                        + " twitter=" + twitter + " homepage=" + homepage[:40],
                evidence="api_check", tier=1,
                data={"class": "account", "platform": "lobsters"},
            ))

            if github:
                findings.append(Finding(
                    kind="signal", source="forum_intel",
                    title="Lobsters â†’ GitHub: @" + github,
                    url="https://github.com/" + github,
                    snippet="Lobsters links to GitHub: " + github,
                    evidence="api_check", tier=1,
                    data={"class": "account", "platform": "github", "value": github},
                    emit_lead={"kind": "handle", "value": github},
                ))
    except Exception:
        pass

    # 3. HackerNews via Algolia
    try:
        hn_data = await client.get_json(
            "https://hn.algolia.com/api/v1/users/" + handle,
        )
        if isinstance(hn_data, dict) and hn_data.get("username"):
            karma = hn_data.get("karma") or 0
            about_raw = hn_data.get("about") or ""
            created = (hn_data.get("created_at") or "")[:10]

            # Strip HTML from about
            about = re.sub(r'<[^>]+>', ' ', about_raw).strip()[:100]

            # Extract URLs from about
            urls = re.findall(r'https?://[^\s<>"]{4,60}', about_raw)

            findings.append(Finding(
                kind="account", source="forum_intel",
                title="HackerNews: @" + handle + " | " + str(karma) + " karma"
                      + (" | " + created if created else ""),
                url="https://news.ycombinator.com/user?id=" + handle,
                snippet="HN: karma=" + str(karma) + " bio=" + about[:60],
                evidence="api_check", tier=1,
                data={"class": "account", "platform": "hackernews"},
            ))

            for url in urls[:2]:
                findings.append(Finding(
                    kind="signal", source="forum_intel",
                    title="HN bio URL: " + url[:60],
                    url=url,
                    snippet="HackerNews bio links to: " + url,
                    evidence="api_check", tier=1,
                    data={"class": "url", "value": url},
                ))
    except Exception:
        pass

    # 4. Discourse forums
    for forum_name, forum_base in DISCOURSE_FORUMS[:2]:
        try:
            disc_data = await client.get_json(
                forum_base + "/u/" + handle + ".json",
            )
            if isinstance(disc_data, dict):
                user_obj = disc_data.get("user") or {}
                if user_obj.get("username"):
                    real_name = user_obj.get("name") or ""
                    location = user_obj.get("location") or ""
                    website = user_obj.get("website") or ""
                    bio = user_obj.get("bio_raw") or ""
                    post_count = user_obj.get("post_count") or 0

                    findings.append(Finding(
                        kind="account", source="forum_intel",
                        title="Discourse/" + forum_name + ": "
                              + (real_name or handle)
                              + (" | " + location if location else ""),
                        url=forum_base + "/u/" + handle,
                        snippet="Discourse: forum=" + forum_name + " name=" + real_name
                                + " location=" + location + " posts=" + str(post_count),
                        evidence="api_check", tier=1,
                        data={"class": "account", "platform": "discourse_" + forum_name},
                    ))

                    if website:
                        findings.append(Finding(
                            kind="signal", source="forum_intel",
                            title="Discourse/" + forum_name + " website: " + website[:60],
                            url=website,
                            snippet="Discourse " + forum_name + " website: " + website,
                            evidence="api_check", tier=1,
                            data={"class": "url", "value": website},
                        ))
        except Exception:
            continue

    if not findings:
        return ModuleResult(error="forum_intel: no forum presence for: " + handle)
    return ModuleResult(findings=findings)
