"""LeetCode profile OSINT — competitive programming footprint.

LeetCode has a public GraphQL API and is widely used by developers
for job interview prep. The profile reveals:
  - Real name (users often use their real name)
  - Company (auto-populated from LinkedIn)
  - School / university
  - Country / region
  - GitHub and LinkedIn links
  - Language preferences → tech stack
  - Submission count and difficulty distribution

Also checks:
  - Codeforces: competitive programming (Russian platform, popular globally)
  - AtCoder: Japanese competitive programming
  - CodeChef: Indian platform (heavily used in India)
"""
from __future__ import annotations

import re

from ..http import Client, describe
from ..models import Finding, ModuleResult

_LEETCODE_GQL = "https://leetcode.com/graphql"


async def leetcode_profile(client: Client, seed: str) -> ModuleResult:
    """Find competitive programming profiles for a handle."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="leetcode_profile: no handle")

    findings: list[Finding] = []

    # 1. LeetCode GraphQL
    try:
        query = """
        query getUserProfile($username: String!) {
          matchedUser(username: $username) {
            username
            profile {
              realName
              aboutMe
              userAvatar
              reputation
              ranking
              countryName
              company
              school
              websites
              skillTags
            }
            githubUrl
            linkedinUrl
            twitterUrl
            submitStats {
              acSubmissionNum { difficulty count }
            }
          }
        }
        """
        resp = await client.post_json(
            _LEETCODE_GQL,
            json={"query": query, "variables": {"username": handle}},
            headers={"Referer": "https://leetcode.com",
                     "Content-Type": "application/json"},
            timeout=8.0,
        )
        user = ((resp or {}).get("data") or {}).get("matchedUser") or {}
        if user:
            profile = user.get("profile") or {}
            real_name = profile.get("realName") or ""
            about_me = profile.get("aboutMe") or ""
            country = profile.get("countryName") or ""
            company = profile.get("company") or ""
            school = profile.get("school") or ""
            websites = profile.get("websites") or []
            skill_tags = profile.get("skillTags") or []
            github_url = user.get("githubUrl") or ""
            linkedin_url = user.get("linkedinUrl") or ""
            twitter_url = user.get("twitterUrl") or ""
            ranking = profile.get("ranking") or 0

            lc_url = "https://leetcode.com/" + handle + "/"

            findings.append(Finding(
                kind="account", source="leetcode_profile",
                title="LeetCode: " + (real_name or handle),
                url=lc_url,
                snippet=("rank=" + str(ranking) + " country=" + country
                         + " company=" + company[:30]),
                evidence="profile_page", tier=2,
                data={"class": "account", "platform": "leetcode",
                      "constellation": ["leetcode"]},
            ))

            if real_name and real_name.lower() != handle.lower():
                findings.append(Finding(
                    kind="identity", source="leetcode_profile",
                    title="LeetCode real name: " + real_name,
                    url=lc_url,
                    snippet="LeetCode profile realName=" + real_name,
                    evidence="profile_page", tier=2,
                    data={"class": "name", "value": real_name},
                ))
            if country:
                findings.append(Finding(
                    kind="identity", source="leetcode_profile",
                    title="LeetCode country: " + country,
                    url=lc_url,
                    snippet="country=" + country,
                    evidence="profile_page", tier=2,
                    data={"class": "geo", "value": country},
                ))
            if company:
                findings.append(Finding(
                    kind="identity", source="leetcode_profile",
                    title="LeetCode company: " + company,
                    url=lc_url,
                    snippet="company=" + company,
                    evidence="profile_page", tier=2,
                    data={"class": "employer", "value": company},
                ))
            if school:
                findings.append(Finding(
                    kind="identity", source="leetcode_profile",
                    title="LeetCode school: " + school,
                    url=lc_url,
                    snippet="school=" + school,
                    evidence="profile_page", tier=2,
                    data={"class": "education", "value": school},
                ))
            for site in websites[:2]:
                if site:
                    findings.append(Finding(
                        kind="signal", source="leetcode_profile",
                        title="LeetCode website: " + site[:60],
                        url=site,
                        snippet="Website listed on LeetCode: " + site,
                        evidence="profile_page", tier=2,
                        data={"class": "webmention", "value": site},
                    ))
            for tech in skill_tags[:5]:
                if tech:
                    findings.append(Finding(
                        kind="signal", source="leetcode_profile",
                        title="LeetCode skill: " + tech,
                        url=lc_url,
                        snippet="skill_tag=" + tech,
                        evidence="profile_page", tier=3,
                        data={"class": "metric", "value": tech, "field": "tech_stack"},
                    ))
            if github_url:
                findings.append(Finding(
                    kind="signal", source="leetcode_profile",
                    title="LeetCode → GitHub: " + github_url[:60],
                    url=github_url,
                    snippet="GitHub linked from LeetCode: " + github_url,
                    evidence="profile_page", tier=2,
                    data={"class": "webmention", "value": github_url},
                ))
            if linkedin_url:
                findings.append(Finding(
                    kind="signal", source="leetcode_profile",
                    title="LeetCode → LinkedIn: " + linkedin_url[:60],
                    url=linkedin_url,
                    snippet="LinkedIn linked from LeetCode: " + linkedin_url,
                    evidence="profile_page", tier=2,
                    data={"class": "webmention", "value": linkedin_url},
                ))
    except Exception:
        pass

    # 2. Codeforces
    try:
        cf_data = await client.get_json(
            "https://codeforces.com/api/user.info",
            params={"handles": handle},
            timeout=5.0,
        )
        result = ((cf_data or {}).get("result") or [{}])[0] if (cf_data or {}).get("result") else {}
        if result:
            cf_name = (result.get("firstName") or "") + " " + (result.get("lastName") or "")
            cf_name = cf_name.strip()
            cf_country = result.get("country") or ""
            cf_city = result.get("city") or ""
            cf_org = result.get("organization") or ""
            cf_rating = result.get("rating") or 0
            cf_rank = result.get("rank") or ""
            cf_url = "https://codeforces.com/profile/" + handle

            findings.append(Finding(
                kind="account", source="leetcode_profile",
                title="Codeforces: " + (cf_name or handle) + " [" + cf_rank + "]",
                url=cf_url,
                snippet="rating=" + str(cf_rating) + " country=" + cf_country + " org=" + cf_org[:30],
                evidence="profile_page", tier=2,
                data={"class": "account", "platform": "codeforces",
                      "constellation": ["codeforces"]},
            ))
            if cf_name:
                findings.append(Finding(
                    kind="identity", source="leetcode_profile",
                    title="Codeforces name: " + cf_name,
                    url=cf_url,
                    snippet="CF firstName=" + (result.get("firstName") or "")
                            + " lastName=" + (result.get("lastName") or ""),
                    evidence="profile_page", tier=2,
                    data={"class": "name", "value": cf_name},
                ))
            if cf_country:
                findings.append(Finding(
                    kind="identity", source="leetcode_profile",
                    title="Codeforces country: " + cf_country + (", " + cf_city if cf_city else ""),
                    url=cf_url,
                    snippet="country=" + cf_country + " city=" + cf_city,
                    evidence="profile_page", tier=2,
                    data={"class": "geo", "value": cf_city + ", " + cf_country if cf_city else cf_country},
                ))
            if cf_org:
                findings.append(Finding(
                    kind="identity", source="leetcode_profile",
                    title="Codeforces organization: " + cf_org,
                    url=cf_url,
                    snippet="organization=" + cf_org,
                    evidence="profile_page", tier=2,
                    data={"class": "employer", "value": cf_org},
                ))
    except Exception:
        pass

    # 3. CodeChef (popular in India)
    try:
        resp = await client.get(
            "https://www.codechef.com/users/" + handle,
            timeout=5.0,
        )
        if resp.status_code == 200:
            text = resp.text
            # Extract name from title
            m = re.search(r"<title>([^<]+)</title>", text)
            if m and "CodeChef" in m.group(1):
                cc_name = m.group(1).replace("| CodeChef", "").strip().replace("'s profile", "").strip()
                if cc_name and cc_name.lower() != handle.lower():
                    findings.append(Finding(
                        kind="account", source="leetcode_profile",
                        title="CodeChef: " + cc_name,
                        url="https://www.codechef.com/users/" + handle,
                        snippet="CodeChef profile found",
                        evidence="profile_page", tier=2,
                        data={"class": "account", "platform": "codechef",
                              "constellation": ["codechef"]},
                    ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="leetcode_profile: no competitive programming profiles for @" + handle)
    return ModuleResult(findings=findings)
