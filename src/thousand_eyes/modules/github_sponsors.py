"""GitHub Sponsors and open source funding — who sponsors whom.

GitHub Sponsors publicly shows who is sponsoring and being sponsored.
This reveals:
  - People who financially support open source (high net worth signal)
  - Company affiliations (companies sponsoring via their account)
  - Linked PayPal/Open Collective/Patreon (from sponsorship tiers)
  - Maintainer of important projects (influence signal)

Also:
  - Open Collective: search by username → real name, member list, budget
  - Patreon: creator profile → real name, bio, social links
  - Ko-fi: profile → real name and goals
"""
from __future__ import annotations

import re

from ..http import Client, describe
from ..models import Finding, ModuleResult

_GH_API = "https://api.github.com"


async def github_sponsors(client: Client, seed: str) -> ModuleResult:
    """Find GitHub Sponsors and Open Collective/Patreon profiles."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="github_sponsors: no handle")

    findings: list[Finding] = []
    headers = {"Accept": "application/vnd.github+json",
               "X-GitHub-Api-Version": "2022-11-28"}

    # 1. GitHub GraphQL — sponsors + sponsoring + funding links
    try:
        gql_query = """
        query UserFunding($login: String!) {
          user(login: $login) {
            isSponsoringViewer
            viewerIsSponsoring
            sponsors(first: 5) {
              totalCount
              nodes { ... on User { login name } ... on Organization { login name } }
            }
            sponsoring(first: 5) {
              totalCount
              nodes { ... on User { login name } ... on Organization { login name } }
            }
            sponsorsListing {
              fullDescription
              shortDescription
              activeGoal { title percentComplete description }
              tiers(first: 3) {
                nodes { name monthlyPriceInDollars description }
              }
            }
          }
        }
        """
        gql_resp = await client.post_json(
            "https://api.github.com/graphql",
            json={"query": gql_query, "variables": {"login": handle}},
            headers={**headers, "Authorization": ""},  # graceful without token
            timeout=6.0,
        )
        user = ((gql_resp or {}).get("data") or {}).get("user") or {}
        if user:
            sponsors_obj = user.get("sponsors") or {}
            sponsoring_obj = user.get("sponsoring") or {}
            sponsors_total = sponsors_obj.get("totalCount") or 0
            sponsoring_total = sponsoring_obj.get("totalCount") or 0
            sponsors_listing = user.get("sponsorsListing") or {}

            if sponsors_total > 0:
                findings.append(Finding(
                    kind="signal", source="github_sponsors",
                    title="GitHub Sponsors: " + str(sponsors_total) + " sponsors",
                    url="https://github.com/sponsors/" + handle,
                    snippet=handle + " has " + str(sponsors_total) + " GitHub sponsors",
                    evidence="profile_page", tier=2,
                    data={"class": "metric", "value": str(sponsors_total) + " GitHub sponsors",
                          "field": "history"},
                ))

                # First few sponsors
                for sp in (sponsors_obj.get("nodes") or [])[:3]:
                    sp_login = sp.get("login") or ""
                    sp_name = sp.get("name") or ""
                    if sp_login:
                        findings.append(Finding(
                            kind="signal", source="github_sponsors",
                            title="Sponsor: @" + sp_login + ((" (" + sp_name + ")") if sp_name else ""),
                            url="https://github.com/" + sp_login,
                            snippet="GitHub sponsor: @" + sp_login,
                            evidence="profile_page", tier=3,
                            data={"class": "exposure", "value": sp_login, "field": "history"},
                        ))

            if sponsoring_total > 0:
                findings.append(Finding(
                    kind="signal", source="github_sponsors",
                    title="Sponsoring: " + str(sponsoring_total) + " projects",
                    url="https://github.com/" + handle + "?tab=sponsoring",
                    snippet=handle + " sponsors " + str(sponsoring_total) + " open source projects",
                    evidence="profile_page", tier=3,
                    data={"class": "metric", "value": "sponsors " + str(sponsoring_total) + " projects",
                          "field": "history"},
                ))

            if sponsors_listing:
                short_desc = sponsors_listing.get("shortDescription") or ""
                if short_desc:
                    findings.append(Finding(
                        kind="identity", source="github_sponsors",
                        title="GitHub Sponsors bio: " + short_desc[:80],
                        url="https://github.com/sponsors/" + handle,
                        snippet="Sponsors description: " + short_desc[:200],
                        evidence="profile_page", tier=2,
                        data={"class": "bio", "value": short_desc[:300]},
                    ))
    except Exception:
        pass

    # 2. Open Collective profile
    try:
        oc_data = await client.get_json(
            "https://opencollective.com/" + handle + "/",
            headers={"Accept": "application/json"},
            timeout=5.0,
        )
        if isinstance(oc_data, dict) and oc_data.get("slug"):
            oc_name = oc_data.get("name") or ""
            oc_desc = oc_data.get("description") or ""
            oc_location = oc_data.get("location") or ""
            oc_url_v = oc_data.get("website") or ""
            oc_members = oc_data.get("membersCount") or 0

            findings.append(Finding(
                kind="account", source="github_sponsors",
                title="Open Collective: " + oc_name,
                url="https://opencollective.com/" + handle,
                snippet="OC: " + oc_name + " members=" + str(oc_members),
                evidence="profile_page", tier=2,
                data={"class": "account", "platform": "opencollective"},
            ))
            if oc_location:
                findings.append(Finding(
                    kind="identity", source="github_sponsors",
                    title="OC location: " + oc_location,
                    url="https://opencollective.com/" + handle,
                    snippet="Open Collective location=" + oc_location,
                    evidence="profile_page", tier=2,
                    data={"class": "geo", "value": oc_location},
                ))
    except Exception:
        pass

    # 3. Ko-fi profile
    try:
        kofi_resp = await client.get(
            "https://ko-fi.com/" + handle,
            timeout=5.0,
            follow_redirects=True,
        )
        if kofi_resp.status_code == 200 and "ko-fi.com" in kofi_resp.url:
            kofi_text = kofi_resp.text
            # Title: "Support X on Ko-fi"
            title_m = re.search(r"Support\s+([^<]{2,60})\s+on Ko-fi", kofi_text)
            bio_m = re.search(r'"description"\s*:\s*"([^"]{5,200})"', kofi_text)
            if title_m:
                kofi_name = title_m.group(1).strip()
                findings.append(Finding(
                    kind="account", source="github_sponsors",
                    title="Ko-fi: " + kofi_name,
                    url="https://ko-fi.com/" + handle,
                    snippet="Ko-fi profile: " + kofi_name,
                    evidence="profile_page", tier=2,
                    data={"class": "account", "platform": "kofi"},
                ))
                if kofi_name.lower() != handle.lower():
                    findings.append(Finding(
                        kind="identity", source="github_sponsors",
                        title="Ko-fi name: " + kofi_name,
                        url="https://ko-fi.com/" + handle,
                        snippet="Ko-fi display name=" + kofi_name,
                        evidence="profile_page", tier=2,
                        data={"class": "name", "value": kofi_name},
                    ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="github_sponsors: no funding profiles found for @" + handle)
    return ModuleResult(findings=findings)
