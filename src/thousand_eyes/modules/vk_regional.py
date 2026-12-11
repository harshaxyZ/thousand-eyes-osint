"""VK (VKontakte) + OK.ru + Naver — regional social platform OSINT.

VK is the largest Russian-language social network (100M+ users).
Its API is unusually open — public data accessible without user auth:
  GET https://api.vk.com/method/users.get
  ?user_ids={handle}&fields=about,city,home_town,universities,occupation,site,photo_max_orig&v=5.131

  Returns (for public profiles):
  - first_name, last_name (actual real name)
  - city.title, home_town (geo)
  - universities[]: name, faculty, graduation → education history
  - occupation{type, name}: "work" → current employer, "university" → current student
  - site: personal website
  - about: bio

  This is incredible — VK returns a full profile with:
  employer, university, city, home town, real name, website
  all in a single keyless API call!

OK.ru (Odnoklassniki) is another major Russian social network:
  Scrape: https://ok.ru/{handle} → structured data

Naver Blog (South Korea):
  https://blog.naver.com/{handle} → blogger name + bio

Weibo (China):
  User info: https://weibo.com/ajax/profile/info?uid={UID}
  Search: https://s.weibo.com/user?q={query}
"""
from __future__ import annotations

import re

from ..http import Client, describe
from ..models import Finding, ModuleResult


async def vk_regional(client: Client, seed: str) -> ModuleResult:
    """VK + OK.ru regional social network OSINT."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="vk_regional: no handle")

    findings: list[Finding] = []

    # 1. VK API (keyless for public user data!)
    try:
        vk_data = await client.get_json(
            "https://api.vk.com/method/users.get",
            params={
                "user_ids": handle,
                "fields": "about,city,home_town,universities,occupation,site,photo_max_orig,followers_count",
                "v": "5.131",
            },
            headers={"User-Agent": "Mozilla/5.0"},
            timeout=5.0,
        )
        if isinstance(vk_data, dict):
            users = vk_data.get("response") or []
            if users and isinstance(users, list) and len(users) > 0:
                user = users[0]
                if user.get("id") and not user.get("deactivated"):
                    first = user.get("first_name") or ""
                    last = user.get("last_name") or ""
                    full_name = (first + " " + last).strip()
                    about = user.get("about") or ""
                    city = (user.get("city") or {}).get("title") or ""
                    home_town = user.get("home_town") or ""
                    site = user.get("site") or ""
                    occupation = user.get("occupation") or {}
                    universities = user.get("universities") or []
                    followers = user.get("followers_count") or 0
                    uid = user.get("id")

                    profile_url = "https://vk.com/id" + str(uid) if uid else "https://vk.com/" + handle

                    if full_name:
                        findings.append(Finding(
                            kind="account", source="vk_regional",
                            title="VK: " + full_name,
                            url=profile_url,
                            snippet="VK user=" + full_name + " city=" + city,
                            evidence="profile_page", tier=1,
                            data={"class": "account", "platform": "vk"},
                        ))
                        findings.append(Finding(
                            kind="identity", source="vk_regional",
                            title="VK real name: " + full_name,
                            url=profile_url,
                            snippet="VK first_name=" + first + " last_name=" + last,
                            evidence="profile_page", tier=1,
                            data={"class": "name", "value": full_name},
                        ))

                    if city:
                        location = city + (", hometown: " + home_town if home_town and home_town != city else "")
                        findings.append(Finding(
                            kind="identity", source="vk_regional",
                            title="VK location: " + location,
                            url=profile_url,
                            snippet="city=" + city + " home_town=" + home_town,
                            evidence="profile_page", tier=1,
                            data={"class": "geo", "value": city},
                        ))

                    # Occupation: current employer or university
                    if occupation:
                        occ_type = occupation.get("type") or ""
                        occ_name = occupation.get("name") or ""
                        if occ_name:
                            findings.append(Finding(
                                kind="identity", source="vk_regional",
                                title="VK " + ("employer: " if occ_type == "work" else "school: ") + occ_name,
                                url=profile_url,
                                snippet="VK occupation type=" + occ_type + " name=" + occ_name,
                                evidence="profile_page", tier=1,
                                data={"class": "employer" if occ_type == "work" else "education",
                                      "value": occ_name},
                            ))

                    # Universities
                    for uni in universities[:2]:
                        uni_name = uni.get("name") or ""
                        faculty = uni.get("faculty_name") or ""
                        grad_year = uni.get("graduation") or ""
                        if uni_name:
                            findings.append(Finding(
                                kind="identity", source="vk_regional",
                                title="VK education: " + uni_name + (" (" + faculty + ")" if faculty else ""),
                                url=profile_url,
                                snippet="university=" + uni_name + " faculty=" + faculty + " grad=" + str(grad_year),
                                evidence="profile_page", tier=1,
                                data={"class": "education", "value": uni_name},
                            ))

                    if site:
                        findings.append(Finding(
                            kind="signal", source="vk_regional",
                            title="VK website: " + site[:60],
                            url=site if site.startswith("http") else "https://" + site,
                            snippet="VK site=" + site,
                            evidence="profile_page", tier=2,
                            data={"class": "webmention", "value": site},
                        ))
    except Exception:
        pass

    # 2. OK.ru scrape
    try:
        ok_resp = await client.get(
            "https://ok.ru/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
            timeout=4.0,
            follow_redirects=True,
        )
        if ok_resp.status_code == 200:
            html = ok_resp.text
            ok_title_m = re.search(r'<meta property="og:title" content="([^"]{3,80})"', html)
            ok_desc_m = re.search(r'<meta property="og:description" content="([^"]{5,300})"', html)
            if ok_title_m:
                ok_name = ok_title_m.group(1).strip()
                if ok_name and len(ok_name) > 2 and ok_name.lower() != handle.lower():
                    findings.append(Finding(
                        kind="account", source="vk_regional",
                        title="OK.ru: " + ok_name,
                        url="https://ok.ru/" + handle,
                        snippet="OK.ru user=" + ok_name,
                        evidence="profile_page", tier=2,
                        data={"class": "account", "platform": "okru"},
                    ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="vk_regional: not found on VK or OK.ru for: " + handle)
    return ModuleResult(findings=findings)
