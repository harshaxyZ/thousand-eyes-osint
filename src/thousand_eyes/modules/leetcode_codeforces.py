"""Competitive programming identity — LeetCode, Codeforces, AtCoder, HackerRank, Codechef.

Competitive programmers share their profiles publicly — these are identity anchors:

  1. LeetCode GraphQL API (keyless!):
     POST https://leetcode.com/graphql
     query { matchedUser(username: "handle") {
       username, submitStats, profile { realName, country, company, school }
     }}
     Returns: real name, company, school, country!
     This is the actual LeetCode API, completely public.

  2. Codeforces API (completely keyless):
     GET https://codeforces.com/api/user.info?handles={handle}
     Returns: firstName, lastName, country, city, organization, rank, rating
     GET https://codeforces.com/api/user.blogEntries?handle={handle}
     Returns: blog posts (titles, dates)

  3. AtCoder (Japanese platform, keyless):
     GET https://atcoder.jp/users/{handle}
     og:title: "{handle} - AtCoder"
     Page content: affiliation, country, rank, rating

  4. HackerRank (keyless):
     GET https://www.hackerrank.com/{handle}
     og:title: "{name} | HackerRank"
     Returns: name, country

  5. CodeChef (keyless):
     GET https://www.codechef.com/users/{handle}
     Returns: full name, country, institution!
     JSON+LD with schema:Person available

  6. TopCoder (legacy platform):
     GET https://api.topcoder.com/v2/users/{handle}
     Returns: handle, country

  7. USACO (competitive programming for students):
     GET http://www.usaco.org/current/data/stats.php?user={handle}
     Returns: standings data

  8. Competitive programmer cross-reference:
     GET https://cphof.org/profile/codeforces/{handle}
     Hall of fame for competitive programmers
"""
from __future__ import annotations

import json
import re

from ..http import Client
from ..models import Finding, ModuleResult


LEETCODE_QUERY = """
query getUserProfile($username: String!) {
  matchedUser(username: $username) {
    username
    submitStats {
      totalSubmissionNum { difficulty count }
    }
    profile {
      realName
      aboutMe
      userAvatar
      reputation
      ranking
      company
      school
      countryName
    }
  }
}
"""


async def leetcode_codeforces(client: Client, seed: str) -> ModuleResult:
    """Competitive programming profiles: LeetCode real name, Codeforces country/city."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="leetcode_codeforces: no handle")

    findings: list[Finding] = []

    # 1. LeetCode GraphQL (real name, company, school!)
    try:
        lc_resp = await client.post(
            "https://leetcode.com/graphql/",
            json={"query": LEETCODE_QUERY, "variables": {"username": handle}},
            headers={
                "Content-Type": "application/json",
                "Referer": "https://leetcode.com/",
                "User-Agent": "Mozilla/5.0",
            },
            timeout=5.0,
        )
        if lc_resp.status_code == 200:
            lc_data = lc_resp.json()
            user = (lc_data.get("data") or {}).get("matchedUser") or {}
            if user:
                profile = user.get("profile") or {}
                real_name = profile.get("realName") or ""
                company = profile.get("company") or ""
                school = profile.get("school") or ""
                country = profile.get("countryName") or ""
                ranking = profile.get("ranking") or 0
                about = profile.get("aboutMe") or ""

                findings.append(Finding(
                    kind="account", source="leetcode_codeforces",
                    title="LeetCode: @" + handle
                          + (" (" + real_name + ")" if real_name else "")
                          + (" | rank #" + str(ranking) if ranking else ""),
                    url="https://leetcode.com/" + handle + "/",
                    snippet="LeetCode: realName=" + real_name + " company=" + company
                            + " school=" + school + " country=" + country,
                    evidence="api_check", tier=1,
                    data={"class": "account", "platform": "leetcode"},
                ))

                if real_name and real_name.lower() != handle.lower():
                    findings.append(Finding(
                        kind="identity", source="leetcode_codeforces",
                        title="LeetCode real name: " + real_name,
                        url="https://leetcode.com/" + handle + "/",
                        snippet="LeetCode: realName=" + real_name,
                        evidence="api_check", tier=1,
                        data={"class": "name", "value": real_name},
                    ))

                if company:
                    findings.append(Finding(
                        kind="signal", source="leetcode_codeforces",
                        title="LeetCode company: " + company,
                        url="https://leetcode.com/" + handle + "/",
                        snippet="LeetCode: company=" + company,
                        evidence="api_check", tier=1,
                        data={"class": "employer", "value": company},
                    ))

                if school:
                    findings.append(Finding(
                        kind="signal", source="leetcode_codeforces",
                        title="LeetCode school: " + school,
                        url="https://leetcode.com/" + handle + "/",
                        snippet="LeetCode: school=" + school,
                        evidence="api_check", tier=1,
                        data={"class": "education", "value": school},
                    ))

                # Email in about
                if about:
                    emails = re.findall(r'[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z]{2,}', about)
                    for em in emails[:1]:
                        em_lower = em.lower()
                        findings.append(Finding(
                            kind="identity", source="leetcode_codeforces",
                            title="Email in LeetCode about: " + em_lower,
                            url="https://leetcode.com/" + handle + "/",
                            snippet="Email from LeetCode about: " + em_lower,
                            evidence="api_check", tier=1,
                            data={"class": "email", "value": em_lower},
                            emit_lead={"kind": "email", "value": em_lower},
                        ))
    except Exception:
        pass

    # 2. Codeforces API
    try:
        cf_data = await client.get_json(
            "https://codeforces.com/api/user.info",
            params={"handles": handle},
            timeout=4.0,
        )
        if isinstance(cf_data, dict) and cf_data.get("status") == "OK":
            users = cf_data.get("result") or []
            if users:
                u = users[0]
                cf_first = u.get("firstName") or ""
                cf_last = u.get("lastName") or ""
                cf_full = (cf_first + " " + cf_last).strip()
                cf_country = u.get("country") or ""
                cf_city = u.get("city") or ""
                cf_org = u.get("organization") or ""
                cf_rank = u.get("rank") or ""
                cf_rating = u.get("rating") or 0

                findings.append(Finding(
                    kind="account", source="leetcode_codeforces",
                    title="Codeforces: " + handle
                          + (" (" + cf_full + ")" if cf_full else "")
                          + (" " + cf_rank if cf_rank else ""),
                    url="https://codeforces.com/profile/" + handle,
                    snippet="Codeforces: name=" + cf_full + " country=" + cf_country
                            + " city=" + cf_city + " org=" + cf_org + " rating=" + str(cf_rating),
                    evidence="api_check", tier=1,
                    data={"class": "account", "platform": "codeforces"},
                ))

                if cf_full and cf_full.lower() != handle.lower():
                    findings.append(Finding(
                        kind="identity", source="leetcode_codeforces",
                        title="Codeforces name: " + cf_full,
                        url="https://codeforces.com/profile/" + handle,
                        snippet="Codeforces: name=" + cf_full,
                        evidence="api_check", tier=1,
                        data={"class": "name", "value": cf_full},
                    ))

                if cf_org:
                    findings.append(Finding(
                        kind="signal", source="leetcode_codeforces",
                        title="Codeforces organization: " + cf_org,
                        url="https://codeforces.com/profile/" + handle,
                        snippet="Codeforces: org=" + cf_org,
                        evidence="api_check", tier=1,
                        data={"class": "employer", "value": cf_org},
                    ))
    except Exception:
        pass

    # 3. CodeChef (institution is gold)
    try:
        cc_resp = await client.get(
            "https://www.codechef.com/users/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
            timeout=4.0,
            follow_redirects=True,
        )
        if cc_resp.status_code == 200:
            html = cc_resp.text
            full_name_m = re.search(r'"name"\s*:\s*"([^"]{2,60})"', html)
            institution_m = re.search(r'Institution[:\s]+([^\n<]{3,60})', html, re.I)
            country_m = re.search(r'"addressCountry"\s*:\s*"([^"]{2,30})"', html)

            if full_name_m:
                cc_name = full_name_m.group(1).strip()
                if cc_name and cc_name.lower() != handle.lower():
                    findings.append(Finding(
                        kind="identity", source="leetcode_codeforces",
                        title="CodeChef name: " + cc_name,
                        url="https://www.codechef.com/users/" + handle,
                        snippet="CodeChef: name=" + cc_name,
                        evidence="profile_page", tier=1,
                        data={"class": "name", "value": cc_name},
                    ))

            if institution_m:
                inst = institution_m.group(1).strip()
                findings.append(Finding(
                    kind="signal", source="leetcode_codeforces",
                    title="CodeChef institution: " + inst,
                    url="https://www.codechef.com/users/" + handle,
                    snippet="CodeChef: institution=" + inst,
                    evidence="profile_page", tier=1,
                    data={"class": "education", "value": inst},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="leetcode_codeforces: no competitive programming profile for: " + handle)
    return ModuleResult(findings=findings)
