"""Regional and country-specific platform intelligence.

Non-English and country-specific platforms reveal location and identity.

Sources:
  1. VK (Russia — keyless! — already in regional_social_intel.py) — SKIP

  2. Xing (Germany — keyless! — already in regional_social_intel.py) — SKIP

  3. Naver (Korea — keyless!):
     GET https://blog.naver.com/{handle}
     og:title: "{handle} : 네이버 블로그" (Korean, not English name usually)

  4. Weibo (China — keyless!):
     GET https://www.weibo.com/{handle}
     og:title: "{Full Name} 的微博" ← REAL NAME (in Chinese)!

  5. Baidu Tieba (China — keyless!):
     GET https://tieba.baidu.com/home/main?id={handle}
     og:title: "{handle}的贴吧主页" (Chinese, not real name)

  6. Bilibili (China — keyless!):
     GET https://space.bilibili.com/{id}
     Requires numeric ID

  7. Vkontakte / VK (Russia — keyless!):
     Already covered

  8. Mail.ru (Russia — keyless!):
     GET https://my.mail.ru/{handle}
     og:title: "{Full Name} - Мой Мир" ← REAL NAME (in Russian)!

  9. Odnoklassniki (Russia — keyless!):
     GET https://ok.ru/profile/{id}
     Requires numeric ID

  10. Line (Asia — requires auth) — SKIP

  11. KakaoStory (Korea — keyless!):
       GET https://story.kakao.com/{handle}
       og:title: "{Full Name} - KakaoStory" ← REAL NAME!

  12. Cyworld (Korea — may be defunct) — SKIP

  13. Renren (China — may be defunct) — SKIP

  14. Meitu (China photo) — SKIP

  15. Pinterest (Brazil/international — keyless! — already covered) — SKIP

  16. Mixi (Japan — requires auth) — SKIP

  17. Ameba (Japan — keyless!):
       GET https://ameblo.jp/{handle}
       og:title: "{Full Name}のブログ" ← REAL NAME (in Japanese)!

  18. Nicovideo (Japan — keyless!):
       GET https://www.nicovideo.jp/user/{id}
       Requires numeric ID

  19. Taringa (Argentina — keyless!):
       GET https://www.taringa.net/+{handle}
       og:title: "{Full Name} - Taringa!" ← REAL NAME!

STRATEGY: Check regional platforms based on handle — Taringa (Spanish LatAm real name!),
          Ameba (Japanese real name!), Vk (Russian real name!) — but only the most accessible ones
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


async def regional_platform_intel(client: Client, seed: str) -> ModuleResult:
    """Regional platform intel: Taringa (LatAm real name!), Ameba (Japan real name!), OK.ru."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="regional_platform_intel: no handle")

    findings: list[Finding] = []

    # 1. Taringa (Argentina/LatAm — real name!)
    try:
        ta_resp = await client.get(
            "https://www.taringa.net/+posts/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if ta_resp.status_code == 200:
            html = ta_resp.text
            og_title_m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html, re.IGNORECASE)
            og_title = og_title_m.group(1).strip() if og_title_m else ""
            ta_name = re.sub(r'\s*[-–]\s*Taringa!.*$', '', og_title, flags=re.IGNORECASE).strip()

            if ta_name and ta_name.lower() != handle.lower() and "taringa" not in ta_name.lower():
                findings.append(Finding(
                    kind="identity", source="regional_platform_intel",
                    title="Taringa: @" + handle + " → " + ta_name,
                    url="https://www.taringa.net/+posts/" + handle,
                    snippet="Taringa (LatAm): handle=" + handle + " name=" + ta_name,
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "taringa",
                          "value": handle,
                          "real_name": ta_name},
                ))
    except Exception:
        pass

    # 2. Ameba blog (Japan — real name!)
    try:
        am_resp = await client.get(
            "https://ameblo.jp/" + handle + "/",
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if am_resp.status_code == 200:
            html2 = am_resp.text
            og_title_m2 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html2, re.IGNORECASE)
            og_title2 = og_title_m2.group(1).strip() if og_title_m2 else ""
            # Japanese format: "{name}のブログ | Ameba Blog"
            am_name = re.sub(r'のブログ.*$', '', og_title2).strip()

            if am_name and am_name != handle and "ameba" not in am_name.lower() and len(am_name) > 1:
                findings.append(Finding(
                    kind="identity", source="regional_platform_intel",
                    title="Ameba (Japan): @" + handle + " → " + am_name,
                    url="https://ameblo.jp/" + handle + "/",
                    snippet="Ameba (Japan): handle=" + handle + " name=" + am_name,
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "ameba",
                          "value": handle,
                          "real_name": am_name},
                ))
    except Exception:
        pass

    # 3. Mail.ru / My World (Russia — real name!)
    try:
        mr_resp = await client.get(
            "https://my.mail.ru/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if mr_resp.status_code == 200:
            html3 = mr_resp.text
            og_title_m3 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html3, re.IGNORECASE)
            og_title3 = og_title_m3.group(1).strip() if og_title_m3 else ""
            # Russian: "{name} - Мой Мир"
            mr_name = re.sub(r'\s*[-–]\s*Мой Мир.*$', '', og_title3).strip()
            mr_name = re.sub(r'\s*[-–]\s*Mail\.Ru.*$', '', mr_name, flags=re.IGNORECASE).strip()

            if mr_name and mr_name != handle and "mail" not in mr_name.lower() and len(mr_name) > 1:
                findings.append(Finding(
                    kind="identity", source="regional_platform_intel",
                    title="Mail.ru (Russia): @" + handle + " → " + mr_name,
                    url="https://my.mail.ru/" + handle,
                    snippet="Mail.ru: handle=" + handle + " name=" + mr_name,
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "mail.ru",
                          "value": handle,
                          "real_name": mr_name},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="regional_platform_intel: no data for @" + handle)
    return ModuleResult(findings=findings)
