"""Competitive coding + developer identity — LeetCode, Codeforces, CodePen, HackerRank."""
from __future__ import annotations
import re

from ..http import Client
from ..models import Finding, ModuleResult


async def coding_platform_intel(client: Client, seed: str) -> ModuleResult:
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="coding_platform_intel: no handle")

    findings: list[Finding] = []

    # LeetCode — API endpoint returns real name, company, school
    try:
        resp = await client.get(
            f"https://leetcode.com/{handle}/",
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if resp.status_code == 200:
            html = resp.text
            # LeetCode Next.js data
            data_m = re.search(r'"realName"\s*:\s*"([^"]+)"', html)
            company_m = re.search(r'"company"\s*:\s*"([^"]+)"', html)
            school_m = re.search(r'"school"\s*:\s*"([^"]+)"', html)
            country_m = re.search(r'"countryName"\s*:\s*"([^"]+)"', html)
            og_title_m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html, re.IGNORECASE)

            real_name = data_m.group(1) if data_m else ""
            company = company_m.group(1) if company_m else ""
            school = school_m.group(1) if school_m else ""
            country = country_m.group(1) if country_m else ""

            if not real_name and og_title_m:
                og = og_title_m.group(1)
                real_name = re.sub(r'\s*[-–|]\s*LeetCode.*$', '', og, flags=re.IGNORECASE).strip()

            if real_name and real_name.lower() != handle.lower():
                snippet_parts = [f"name={real_name}"]
                if company:
                    snippet_parts.append(f"company={company}")
                if school:
                    snippet_parts.append(f"school={school}")
                if country:
                    snippet_parts.append(f"country={country}")

                findings.append(Finding(
                    kind="identity", source="coding_platform_intel",
                    title=f"LeetCode: @{handle} → {real_name}",
                    url=f"https://leetcode.com/{handle}/",
                    snippet="LeetCode: " + " | ".join(snippet_parts),
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "leetcode",
                          "value": handle, "real_name": real_name,
                          "company": company, "school": school, "country": country},
                ))
    except Exception:
        pass

    # Codeforces — real name + country + rating
    try:
        cf_resp = await client.get(
            f"https://codeforces.com/api/user.info?handles={handle}",
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if cf_resp.status_code == 200:
            cf_data = cf_resp.json()
            if cf_data.get("status") == "OK" and cf_data.get("result"):
                user = cf_data["result"][0]
                first_name = user.get("firstName", "")
                last_name = user.get("lastName", "")
                cf_name = f"{first_name} {last_name}".strip()
                cf_country = user.get("country", "")
                cf_city = user.get("city", "")
                cf_rating = user.get("rating", 0)
                cf_rank = user.get("rank", "")
                cf_org = user.get("organization", "")

                if cf_name:
                    findings.append(Finding(
                        kind="identity", source="coding_platform_intel",
                        title=f"Codeforces: @{handle} → {cf_name}",
                        url=f"https://codeforces.com/profile/{handle}",
                        snippet=f"Codeforces: name={cf_name} country={cf_country} city={cf_city} rating={cf_rating} rank={cf_rank} org={cf_org}",
                        evidence="api_keyed", tier=1,
                        data={"class": "identity", "platform": "codeforces",
                              "value": handle, "real_name": cf_name,
                              "country": cf_country, "city": cf_city,
                              "rating": cf_rating, "org": cf_org},
                    ))
    except Exception:
        pass

    # CodePen — real name in og:title
    try:
        cp_resp = await client.get(
            f"https://codepen.io/{handle}",
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if cp_resp.status_code == 200:
            html3 = cp_resp.text
            og_title3_m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html3, re.IGNORECASE)
            og_title3 = og_title3_m.group(1).strip() if og_title3_m else ""
            cp_name = re.sub(r'\s*[-–|]\s*CodePen.*$', '', og_title3, flags=re.IGNORECASE).strip()

            if cp_name and "codepen" not in cp_name.lower() and len(cp_name) > 2:
                findings.append(Finding(
                    kind="identity", source="coding_platform_intel",
                    title=f"CodePen: @{handle} → {cp_name}",
                    url=f"https://codepen.io/{handle}",
                    snippet=f"CodePen: name={cp_name}",
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "codepen",
                          "value": handle, "real_name": cp_name},
                ))
    except Exception:
        pass

    # HackerRank — real name in page title
    try:
        hr_resp = await client.get(
            f"https://www.hackerrank.com/profile/{handle}",
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if hr_resp.status_code == 200:
            html4 = hr_resp.text
            og_title4_m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html4, re.IGNORECASE)
            og_title4 = og_title4_m.group(1).strip() if og_title4_m else ""
            hr_name = re.sub(r'\s*[-–|]\s*HackerRank.*$', '', og_title4, flags=re.IGNORECASE).strip()

            if hr_name and "hackerrank" not in hr_name.lower() and len(hr_name) > 2:
                findings.append(Finding(
                    kind="identity", source="coding_platform_intel",
                    title=f"HackerRank: @{handle} → {hr_name}",
                    url=f"https://www.hackerrank.com/profile/{handle}",
                    snippet=f"HackerRank: name={hr_name}",
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "hackerrank",
                          "value": handle, "real_name": hr_name},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error=f"coding_platform_intel: no data for @{handle}")
    return ModuleResult(findings=findings)
