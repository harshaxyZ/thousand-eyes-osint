"""Regional and country-specific social platform intelligence.

Many people use country-specific platforms heavily. These reveal location
and sometimes full identity details.

Sources:
  ASIA:
  1. Weibo (Chinese Twitter — 500M+ users, keyless!):
     GET https://weibo.com/{handle}
     og:title: "{Full Name}" ← sometimes REAL NAME!
     GET https://weibo.com/u/{id} (numeric ID)
     API: GET https://m.weibo.cn/n/{handle} → sometimes redirects to show user info

  2. Naver (Korean — keyless!):
     GET https://blog.naver.com/{handle}
     og: profile

  3. KakaoStory (Korean):
     Requires auth

  4. LINE (Japanese/Asian):
     Official account: GET https://page.line.me/{handle}

  5. Baidu Tieba (Chinese Reddit):
     GET https://tieba.baidu.com/home/main/?id={handle}

  EUROPE:
  6. Xing (German LinkedIn — 15M+ users, keyless!):
     GET https://www.xing.com/profile/{handle}
     og:title: "{Full Name} | XING" ← REAL NAME!

  7. VK (Russian Facebook — already in social_sharing_intel)

  8. Odnoklassniki (Russian platform):
     GET https://ok.ru/{handle}
     og:title: "{Full Name} - Odnoklassniki" ← REAL NAME!

  INDIA:
  9. ShareChat (Indian platform — 400M+ users):
     Not publicly crawlable

  LATIN AMERICA:
  10. Taringa! (Argentine Reddit):
       GET https://www.taringa.net/{handle}
       og: profile

  MIDDLE EAST:
  11. Snapchat Story (keyless!):
       GET https://story.snapchat.com/@{handle}
       og:title: "{handle} on Snapchat"
       og:description: "{display_name}'s Snapchat story"

STRATEGY: Xing (German LinkedIn — REAL NAME!), Odnoklassniki (Russian REAL NAME!), WeChat Search
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


async def regional_social_intel(client: Client, seed: str) -> ModuleResult:
    """Regional social intel: Xing (German - real name!), OK.ru (Russian - real name!), LINE, Taringa."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="regional_social_intel: no handle")

    findings: list[Finding] = []

    # 1. Xing (German LinkedIn — REAL NAME!)
    try:
        xing_resp = await client.get(
            "https://www.xing.com/profile/" + handle,
            headers={"User-Agent": "Mozilla/5.0",
                     "Accept-Language": "de-DE,de;q=0.9,en;q=0.8"},
        )
        if xing_resp.status_code == 200:
            html = xing_resp.text
            title_m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html, re.IGNORECASE)
            desc_m = re.search(r'<meta[^>]+property="og:description"[^>]+content="([^"]+)"', html, re.IGNORECASE)
            og_title = title_m.group(1).strip() if title_m else ""
            og_desc = desc_m.group(1).strip() if desc_m else ""

            if og_title and "XING" in og_title:
                # Format: "{Full Name} | XING"
                xing_name = og_title.replace("| XING", "").strip()
                if xing_name and xing_name.lower() != handle.lower():
                    findings.append(Finding(
                        kind="identity", source="regional_social_intel",
                        title="Xing (German LinkedIn): " + xing_name + " (@" + handle + ")",
                        url="https://www.xing.com/profile/" + handle,
                        snippet="Xing: name=" + xing_name
                                + (" headline=" + og_desc[:40] if og_desc else ""),
                        evidence="page_check", tier=1,
                        data={"class": "identity", "platform": "xing",
                              "value": handle,
                              "real_name": xing_name},
                    ))
    except Exception:
        pass

    # 2. Odnoklassniki OK.ru (Russian platform — REAL NAME!)
    try:
        ok_resp = await client.get(
            "https://ok.ru/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if ok_resp.status_code == 200:
            html2 = ok_resp.text
            title_m2 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html2, re.IGNORECASE)
            og_title2 = title_m2.group(1).strip() if title_m2 else ""

            if og_title2 and len(og_title2) > 3:
                # Strip common suffixes
                ok_name = og_title2.replace("- Odnoklassniki", "").replace("| OK", "").strip()
                if ok_name and ok_name.lower() != handle.lower():
                    findings.append(Finding(
                        kind="identity", source="regional_social_intel",
                        title="Odnoklassniki (OK.ru): " + ok_name,
                        url="https://ok.ru/" + handle,
                        snippet="OK.ru: handle=" + handle + " name=" + ok_name,
                        evidence="page_check", tier=1,
                        data={"class": "identity", "platform": "ok_ru",
                              "value": handle,
                              "real_name": ok_name},
                    ))
    except Exception:
        pass

    # 3. VK check (via og: — real name!)
    # Already covered in social_sharing_intel.py but here we also try mobile endpoint
    try:
        vk_resp = await client.get(
            "https://vk.com/" + handle,
            headers={"User-Agent": "Mozilla/5.0",
                     "Accept-Language": "ru-RU,ru;q=0.9"},
        )
        if vk_resp.status_code == 200:
            html3 = vk_resp.text
            title_m3 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html3, re.IGNORECASE)
            og_title3 = title_m3.group(1).strip() if title_m3 else ""

            if og_title3 and og_title3.lower() not in ("вконтакте", "vk", "vkontakte") and og_title3.lower() != handle.lower():
                # Try to extract location from meta description
                desc_m3 = re.search(r'<meta[^>]+name="description"[^>]+content="([^"]+)"', html3, re.IGNORECASE)
                desc3 = desc_m3.group(1).strip() if desc_m3 else ""

                findings.append(Finding(
                    kind="identity", source="regional_social_intel",
                    title="VK: " + og_title3 + " (@" + handle + ")",
                    url="https://vk.com/" + handle,
                    snippet="VK: name=" + og_title3
                            + (" info=" + desc3[:40] if desc3 else ""),
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "vk",
                          "value": handle,
                          "real_name": og_title3},
                ))
    except Exception:
        pass

    # 4. Taringa! (Argentine Reddit)
    try:
        tar_resp = await client.get(
            "https://www.taringa.net/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if tar_resp.status_code == 200:
            html4 = tar_resp.text
            title_m4 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html4, re.IGNORECASE)
            og_title4 = title_m4.group(1).strip() if title_m4 else ""

            if og_title4 and "Taringa" in og_title4:
                tar_name = og_title4.replace("- Taringa!", "").replace("| Taringa", "").strip()
                if tar_name:
                    findings.append(Finding(
                        kind="signal", source="regional_social_intel",
                        title="Taringa: @" + handle,
                        url="https://www.taringa.net/" + handle,
                        snippet="Taringa: handle=" + handle + " og=" + tar_name[:40],
                        evidence="page_check", tier=2,
                        data={"class": "account", "platform": "taringa", "value": handle},
                    ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="regional_social_intel: no regional social data for @" + handle)
    return ModuleResult(findings=findings)
