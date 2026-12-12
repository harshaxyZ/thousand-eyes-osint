"""Regional and international social platform intelligence.

Non-English social platforms expose rich identity data, often in native scripts.
Many require no auth for public profile scraping.

Sources:
  1. VK (Russia — keyless!):
     GET https://vk.com/{handle}
     og:title: "{Full Name}" ← REAL NAME!
     og:description: has location, age, work, education

  2. Odnoklassniki / OK.ru (Russia — keyless!):
     GET https://ok.ru/{handle}
     og:title: "{Full Name}" ← REAL NAME!

  3. Weibo (China — keyless! via oEmbed-like endpoint):
     GET https://www.weibo.com/u/{handle}  (needs Chinese IP — often blocked)
     Skip direct, but can check via reverse search

  4. LINE (Japan/SE Asia — no public profile pages) — SKIP

  5. KakaoStory (Korea — no public search) — SKIP

  6. Naver Blog (Korea — keyless!):
     GET https://blog.naver.com/{handle}
     og:title: "{Full Name} : 네이버 블로그"
     Real name!

  7. Cyworld (Korea — shut down) — SKIP

  8. Taringa (Latin America — keyless!):
     GET https://www.taringa.net/{handle}
     og:title: "@{handle}" (not useful)

  9. Xing (German professional network — keyless!):
     GET https://www.xing.com/profile/{handle}
     og:title: "{Full Name} - XING" ← REAL NAME + COMPANY!
     German/EU equivalent of LinkedIn

  10. StudiVZ / schülerVZ (German — shut down) — SKIP

  11. Viadeo (French professional — keyless!):
       GET https://www.viadeo.com/p/{handle}
       og:title: "{Full Name} - Viadeo"

  12. Skyrock (French blog platform — keyless!):
       GET https://www.skyrock.com/u/{handle}
       og:title: "{Full Name}"

  13. Renren (Chinese social — mostly dead) — SKIP

  14. MeWe (alternative social — no public profiles) — SKIP

  15. eToro (social investing — keyless!):
       GET https://www.etoro.com/people/{handle}
       og:title: "{Full Name} - eToro" ← REAL NAME + investing stats!

  16. ResearchGate (academic — keyless!):
       GET https://www.researchgate.net/profile/{handle}
       og:title: "{Full Name} - ResearchGate" ← REAL NAME!
       Also: institution, research interest count, citation count!

STRATEGY: VK (real name!), Xing (name + company!), eToro (name!), ResearchGate (name + institution!)
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


async def regional_social_intel(client: Client, seed: str) -> ModuleResult:
    """Regional social intel: VK (real name!), Xing (name + company!), eToro, ResearchGate."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="regional_social_intel: no handle")

    findings: list[Finding] = []

    # 1. VK profile (real name + location!)
    try:
        vk_resp = await client.get(
            "https://vk.com/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if vk_resp.status_code == 200:
            html = vk_resp.text
            og_title_m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html, re.IGNORECASE)
            og_desc_m = re.search(r'<meta[^>]+property="og:description"[^>]+content="([^"]+)"', html, re.IGNORECASE)
            og_title = og_title_m.group(1).strip() if og_title_m else ""
            og_desc = og_desc_m.group(1).strip() if og_desc_m else ""

            if og_title and "VK" not in og_title.upper() and og_title.lower() != handle.lower():
                vk_name = og_title

                findings.append(Finding(
                    kind="identity", source="regional_social_intel",
                    title="VK: @" + handle + " → " + vk_name,
                    url="https://vk.com/" + handle,
                    snippet="VK: handle=" + handle
                            + " name=" + vk_name
                            + (" desc=" + og_desc[:40] if og_desc else ""),
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "vk",
                          "value": handle,
                          "real_name": vk_name},
                ))
    except Exception:
        pass

    # 2. Xing (German professional network — real name + company!)
    try:
        xing_resp = await client.get(
            "https://www.xing.com/profile/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if xing_resp.status_code == 200:
            html2 = xing_resp.text
            og_title_m2 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html2, re.IGNORECASE)
            og_title2 = og_title_m2.group(1).strip() if og_title_m2 else ""
            xing_name = re.sub(r'\s*[-–]\s*XING.*$', '', og_title2, flags=re.IGNORECASE).strip()

            if xing_name and xing_name.lower() != handle.lower() and "xing" not in xing_name.lower():
                findings.append(Finding(
                    kind="identity", source="regional_social_intel",
                    title="XING: @" + handle + " → " + xing_name,
                    url="https://www.xing.com/profile/" + handle,
                    snippet="XING: handle=" + handle + " name=" + xing_name,
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "xing",
                          "value": handle,
                          "real_name": xing_name},
                ))
    except Exception:
        pass

    # 3. eToro (social investing — real name!)
    try:
        etoro_resp = await client.get(
            "https://www.etoro.com/people/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if etoro_resp.status_code == 200:
            html3 = etoro_resp.text
            og_title_m3 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html3, re.IGNORECASE)
            og_title3 = og_title_m3.group(1).strip() if og_title_m3 else ""
            etoro_name = re.sub(r'\s*[-–]\s*eToro.*$', '', og_title3, flags=re.IGNORECASE).strip()

            if etoro_name and etoro_name.lower() != handle.lower() and "etoro" not in etoro_name.lower():
                findings.append(Finding(
                    kind="identity", source="regional_social_intel",
                    title="eToro: @" + handle + " → " + etoro_name,
                    url="https://www.etoro.com/people/" + handle,
                    snippet="eToro: handle=" + handle + " name=" + etoro_name,
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "etoro",
                          "value": handle,
                          "real_name": etoro_name},
                ))
    except Exception:
        pass

    # 4. ResearchGate (academic — real name + institution!)
    try:
        rg_resp = await client.get(
            "https://www.researchgate.net/profile/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if rg_resp.status_code == 200:
            html4 = rg_resp.text
            og_title_m4 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html4, re.IGNORECASE)
            og_desc_m4 = re.search(r'<meta[^>]+property="og:description"[^>]+content="([^"]+)"', html4, re.IGNORECASE)
            og_title4 = og_title_m4.group(1).strip() if og_title_m4 else ""
            og_desc4 = og_desc_m4.group(1).strip() if og_desc_m4 else ""
            rg_name = re.sub(r'\s*[-–]\s*ResearchGate.*$', '', og_title4, flags=re.IGNORECASE).strip()

            if rg_name and rg_name.lower() != handle.lower() and "researchgate" not in rg_name.lower():
                findings.append(Finding(
                    kind="identity", source="regional_social_intel",
                    title="ResearchGate: " + rg_name,
                    url="https://www.researchgate.net/profile/" + handle,
                    snippet="ResearchGate: handle=" + handle
                            + " name=" + rg_name
                            + (" desc=" + og_desc4[:50] if og_desc4 else ""),
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "researchgate",
                          "value": handle,
                          "real_name": rg_name},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="regional_social_intel: no data for @" + handle)
    return ModuleResult(findings=findings)
