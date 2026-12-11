"""IndieHackers + Lobste.rs + Hacker News deep — startup/tech community OSINT.

Tech community platforms have concentrated developer identity:
  1. IndieHackers: founders, bootstrappers, indie creators
     - Profile shows: name, company, revenue (if shared), website, Twitter, GitHub
     - Posts and products reveal business context
     API: https://www.indiehackers.com/api/v2/users/{handle} (no key)
  2. Lobste.rs: invite-only tech community (curation signal)
     - Public JSON API: username, karma, about (bio often has email/links)
     - KEY: invited_by_user → social graph, trust chain
     GET https://lobste.rs/u/{handle}.json
  3. Hacker News deep (beyond basic):
     - about field: many HN users put FULL contact info here
     - GET https://hacker-news.firebaseio.com/v0/user/{handle}.json
     - Also: Algolia HN API for submission history
  4. dev.to extended profile:
     - Already covered but github_username + twitter_username explicit fields
     - Use to cross-verify

The about field on HN and Lobste.rs is a goldmine — users put their
email, LinkedIn, GitHub, Twitter, blog URL all in one place for networking.
"""
from __future__ import annotations

import re
import html as html_unescape

from ..http import Client, describe
from ..models import Finding, ModuleResult


async def indiehackers_lobsters(client: Client, seed: str) -> ModuleResult:
    """IndieHackers + Lobste.rs + HN about field OSINT."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="indiehackers_lobsters: no handle")

    findings: list[Finding] = []

    # 1. IndieHackers API
    try:
        ih_data = await client.get_json(
            "https://www.indiehackers.com/api/v2/users/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
            timeout=5.0,
        )
        if isinstance(ih_data, dict) and ih_data.get("id"):
            ih_name = ih_data.get("displayName") or handle
            bio = ih_data.get("bio") or ""
            website = ih_data.get("website") or ""
            twitter = ih_data.get("twitter") or ""
            github = ih_data.get("github") or ""
            company = ih_data.get("company") or ""
            revenue_ok = ih_data.get("revenueVerified") or False

            findings.append(Finding(
                kind="account", source="indiehackers_lobsters",
                title="IndieHackers: " + ih_name + (
                    " [" + company + "]" if company else ""),
                url="https://www.indiehackers.com/" + handle,
                snippet="IH user=" + ih_name + " company=" + company + " bio=" + bio[:60],
                evidence="profile_page", tier=2,
                data={"class": "account", "platform": "indiehackers"},
            ))

            if ih_name and ih_name.lower() != handle.lower():
                findings.append(Finding(
                    kind="identity", source="indiehackers_lobsters",
                    title="IndieHackers name: " + ih_name,
                    url="https://www.indiehackers.com/" + handle,
                    snippet="IH displayName=" + ih_name,
                    evidence="profile_page", tier=1,
                    data={"class": "name", "value": ih_name},
                ))

            if company:
                findings.append(Finding(
                    kind="identity", source="indiehackers_lobsters",
                    title="IH company: " + company + (" [revenue verified]" if revenue_ok else ""),
                    url="https://www.indiehackers.com/" + handle,
                    snippet="company=" + company,
                    evidence="profile_page", tier=1,
                    data={"class": "employer", "value": company},
                ))

            if website:
                findings.append(Finding(
                    kind="signal", source="indiehackers_lobsters",
                    title="IH website: " + website[:60],
                    url=website,
                    snippet="IndieHackers website=" + website,
                    evidence="profile_page", tier=2,
                    data={"class": "webmention", "value": website},
                ))

            for platform, val, pkey in [
                ("Twitter", twitter, "twitter"), ("GitHub", github, "github")
            ]:
                if val:
                    p_handle = val.lstrip("@")
                    findings.append(Finding(
                        kind="signal", source="indiehackers_lobsters",
                        title="IH → " + platform + ": @" + p_handle,
                        url=("https://twitter.com/" if platform == "Twitter"
                             else "https://github.com/") + p_handle,
                        snippet="IH explicit " + platform + ": " + val,
                        evidence="profile_page", tier=1,
                        data={"class": "account", "platform": pkey, "value": p_handle},
                    ))
    except Exception:
        pass

    # 2. Lobste.rs JSON API
    try:
        lob_data = await client.get_json(
            "https://lobste.rs/u/" + handle + ".json",
            headers={"User-Agent": "Mozilla/5.0"},
            timeout=4.0,
        )
        if isinstance(lob_data, dict) and lob_data.get("username"):
            lob_about = lob_data.get("about") or ""
            lob_karma = lob_data.get("karma") or 0
            invited_by = lob_data.get("invited_by_user") or ""
            created = lob_data.get("created_at") or ""
            is_banned = lob_data.get("is_banned") or False

            findings.append(Finding(
                kind="account", source="indiehackers_lobsters",
                title="Lobste.rs: @" + handle + " karma=" + str(lob_karma)
                      + (" (invited by " + invited_by + ")" if invited_by else ""),
                url="https://lobste.rs/u/" + handle,
                snippet="Lobste.rs karma=" + str(lob_karma) + " invited_by=" + invited_by,
                evidence="profile_page", tier=2,
                data={"class": "account", "platform": "lobsters"},
            ))

            if invited_by:
                findings.append(Finding(
                    kind="signal", source="indiehackers_lobsters",
                    title="Lobste.rs invited by: @" + invited_by,
                    url="https://lobste.rs/u/" + invited_by,
                    snippet="Social graph: " + handle + " was invited by " + invited_by,
                    evidence="profile_page", tier=2,
                    data={"class": "account", "platform": "lobsters",
                          "value": invited_by},
                ))

            # About field: HN-style often has email/links
            if lob_about:
                lob_about_clean = html_unescape.unescape(re.sub(r'<[^>]+>', ' ', lob_about))
                emails = re.findall(
                    r'[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z]{2,}', lob_about_clean)
                for em in emails[:2]:
                    findings.append(Finding(
                        kind="identity", source="indiehackers_lobsters",
                        title="Email on Lobste.rs: " + em,
                        url="https://lobste.rs/u/" + handle,
                        snippet="Email from Lobste.rs about: " + em,
                        evidence="profile_page", tier=1,
                        data={"class": "email", "value": em},
                        emit_lead={"kind": "email", "value": em},
                    ))
                urls = re.findall(r'https?://[^\s<>)"]{5,100}', lob_about_clean)
                for url in urls[:2]:
                    findings.append(Finding(
                        kind="signal", source="indiehackers_lobsters",
                        title="Lobste.rs bio link: " + url[:60],
                        url=url,
                        snippet="Link in Lobste.rs about: " + url,
                        evidence="profile_page", tier=2,
                        data={"class": "webmention", "value": url},
                    ))
    except Exception:
        pass

    # 3. Hacker News about field (the goldmine)
    try:
        hn_data = await client.get_json(
            "https://hacker-news.firebaseio.com/v0/user/" + handle + ".json",
            timeout=4.0,
        )
        if isinstance(hn_data, dict) and hn_data.get("id"):
            hn_about = hn_data.get("about") or ""
            hn_karma = hn_data.get("karma") or 0
            hn_created = hn_data.get("created") or 0

            if hn_about:
                # HN about is HTML, strip tags
                hn_text = html_unescape.unescape(re.sub(r'<[^>]+>', ' ', hn_about))
                emails = re.findall(
                    r'[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z]{2,}', hn_text)
                for em in emails[:2]:
                    findings.append(Finding(
                        kind="identity", source="indiehackers_lobsters",
                        title="Email on HN about: " + em,
                        url="https://news.ycombinator.com/user?id=" + handle,
                        snippet="Email from HN about field: " + em,
                        evidence="profile_page", tier=1,
                        data={"class": "email", "value": em},
                        emit_lead={"kind": "email", "value": em},
                    ))
                urls = re.findall(r'https?://[^\s<>)"]{5,100}', hn_text)
                for url in urls[:2]:
                    findings.append(Finding(
                        kind="signal", source="indiehackers_lobsters",
                        title="HN bio link: " + url[:60],
                        url=url,
                        snippet="Link in HN about: " + url,
                        evidence="profile_page", tier=2,
                        data={"class": "webmention", "value": url},
                    ))

                findings.append(Finding(
                    kind="account", source="indiehackers_lobsters",
                    title="Hacker News: @" + handle + " karma=" + str(hn_karma),
                    url="https://news.ycombinator.com/user?id=" + handle,
                    snippet="HN account karma=" + str(hn_karma)
                            + " about=" + hn_text[:100],
                    evidence="profile_page", tier=2,
                    data={"class": "account", "platform": "hackernews"},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="indiehackers_lobsters: not found on IndieHackers, Lobste.rs, or HN")
    return ModuleResult(findings=findings)
