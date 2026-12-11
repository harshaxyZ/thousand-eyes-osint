"""Product Hunt profile OSINT — startup / product builder identity.

Product Hunt has a public GraphQL API (no auth for read-only public data):
  - User profile: name, headline, about, website, twitter_username
  - Products made: reveals what they built (startup signals)
  - Following/followers: community standing

Product Hunt users are almost always:
  - Startup founders (high value targets in business OSINT)
  - Product managers
  - Tech early adopters

The 'headline' field is often their job title / company.
"""
from __future__ import annotations

import re

from ..http import Client, describe
from ..models import Finding, ModuleResult

_PH_GQL = "https://www.producthunt.com/frontend/graphql"

_USER_QUERY = """
query UserProfile($username: String!) {
  user(username: $username) {
    id
    name
    username
    headline
    about: description
    websiteUrl
    twitterUsername
    followedBy { totalCount }
    following { totalCount }
    madePosts(first: 5) {
      nodes { id name tagline url }
    }
  }
}
"""


async def product_hunt(client: Client, seed: str) -> ModuleResult:
    """Product Hunt profile and products OSINT."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="product_hunt: no handle")

    findings: list[Finding] = []
    profile_url = "https://www.producthunt.com/@" + handle

    try:
        gql_resp = await client.post_json(
            _PH_GQL,
            json={"query": _USER_QUERY, "variables": {"username": handle}},
            headers={
                "Content-Type": "application/json",
                "Accept": "application/json",
            },
            timeout=6.0,
        )
        user = ((gql_resp or {}).get("data") or {}).get("user") or {}
        if not user or not user.get("id"):
            return ModuleResult(error="product_hunt: not found on Product Hunt")

        name = user.get("name") or ""
        username = user.get("username") or handle
        headline = user.get("headline") or ""
        about = user.get("about") or ""
        website = user.get("websiteUrl") or ""
        twitter = user.get("twitterUsername") or ""
        followers = (user.get("followedBy") or {}).get("totalCount") or 0
        products = (user.get("madePosts") or {}).get("nodes") or []

        findings.append(Finding(
            kind="account", source="product_hunt",
            title="Product Hunt: " + (name or username),
            url=profile_url,
            snippet="headline=" + headline[:50] + " followers=" + str(followers),
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "producthunt"},
        ))

        if name and name.lower() != handle.lower():
            findings.append(Finding(
                kind="identity", source="product_hunt",
                title="PH name: " + name,
                url=profile_url,
                snippet="Product Hunt name=" + name,
                evidence="profile_page", tier=1,
                data={"class": "name", "value": name},
            ))

        if headline:
            # Headline is often "Job Title at Company"
            findings.append(Finding(
                kind="identity", source="product_hunt",
                title="PH headline: " + headline[:80],
                url=profile_url,
                snippet="headline=" + headline,
                evidence="profile_page", tier=1,
                data={"class": "occupation", "value": headline},
            ))
            # Extract employer from "at Company"
            at_m = re.search(r"\bat\s+([A-Z][^\n,|@]{2,40})", headline)
            if at_m:
                employer = at_m.group(1).strip()
                findings.append(Finding(
                    kind="identity", source="product_hunt",
                    title="PH employer: " + employer,
                    url=profile_url,
                    snippet="PH headline employer: " + employer,
                    evidence="profile_page", tier=1,
                    data={"class": "employer", "value": employer},
                ))

        if about:
            findings.append(Finding(
                kind="identity", source="product_hunt",
                title="PH about: " + about[:80],
                url=profile_url,
                snippet="about=" + about[:200],
                evidence="profile_page", tier=2,
                data={"class": "bio", "value": about[:300]},
            ))

        if website:
            findings.append(Finding(
                kind="signal", source="product_hunt",
                title="PH website: " + website[:60],
                url=website,
                snippet="website=" + website,
                evidence="profile_page", tier=2,
                data={"class": "webmention", "value": website},
            ))

        if twitter:
            findings.append(Finding(
                kind="signal", source="product_hunt",
                title="PH → Twitter: @" + twitter,
                url="https://twitter.com/" + twitter,
                snippet="Product Hunt links to Twitter: @" + twitter,
                evidence="profile_page", tier=1,
                data={"class": "account", "platform": "twitter", "value": twitter},
            ))

        # Products they built
        for prod in products[:3]:
            prod_name = prod.get("name") or ""
            prod_tagline = prod.get("tagline") or ""
            prod_url = prod.get("url") or ""
            if prod_name:
                findings.append(Finding(
                    kind="signal", source="product_hunt",
                    title="PH product: " + prod_name + " — " + prod_tagline[:40],
                    url=prod_url or profile_url,
                    snippet="Built: " + prod_name + " — " + prod_tagline[:80],
                    evidence="profile_page", tier=2,
                    data={"class": "metric", "value": "Built: " + prod_name,
                          "field": "employer"},
                ))

    except Exception as exc:
        return ModuleResult(error="product_hunt: " + describe(exc))

    if not findings:
        return ModuleResult(error="product_hunt: no data for @" + handle)
    return ModuleResult(findings=findings)
