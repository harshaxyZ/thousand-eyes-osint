"""Localized social networks and region-specific platform intelligence.

Region-specific social networks expose real identities in non-English markets.

Sources:
  1. VKontakte / VK (keyless! — real name!):
     GET https://vk.com/{handle}
     og:title: "{Full Name} - VKontakte" ← REAL NAME!
     Shows: Russian social network, photos, posts
  2. OK.ru (keyless! — real name!):
     GET https://ok.ru/{handle}
     og:title: "{Full Name} - OK" ← REAL NAME!
     Shows: Russian social network
  3. Naver (keyless!):
     Not profile-based by standard username
  4. KakaoStory (keyless!):
     Not profile-based by standard username
  5. Weibo (keyless! — real name!):
     GET https://weibo.com/{handle}
     og:title: "{Full Name} - 微博" ← REAL NAME!
     Shows: Chinese microblog, fans, posts
  6. Cyworld (defunct) — SKIP
  7. Mixi (keyless!):
     Not publicly browsable
  8. XING (already in realworld_identity_intel.py) — SKIP
  9. Viadeo (keyless! — real name!):
     GET https://fr.viadeo.com/fr/profile/{handle}
     og:title: "{Full Name} - Viadeo" ← REAL NAME!
     Shows: French professional network
  10. Taringa! (keyless! — real name!):
       GET https://www.taringa.net/{handle}
       og:title: "{Full Name} - Taringa!" ← REAL NAME!
       Shows: Spanish social network
  11. Filmaffinity (keyless! — real name!):
       GET https://www.filmaffinity.com/en/user/profile/{handle}
  12. Fotolog (defunct) — SKIP
  13. MeinVZ (defunct) — SKIP
  14. Odnoklassniki (same as ok.ru) — SKIP

STRATEGY: VK (real name!), Taringa! (real name!), Viadeo (real name!)
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


async def localized_social_intel(client: Client, seed: str) -> ModuleResult:
    """Localized social intel: VK (real name!), Taringa! (real name!), Viadeo (real name!)."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="localized_social_intel: no handle")

    findings: list[Finding] = []

    # 1. VKontakte / VK (real name!)
    try:
        vk_resp = await client.get(
            "https://vk.com/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if vk_resp.status_code == 200:
            html = vk_resp.text
            og_title_m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html, re.IGNORECASE)
            og_title = og_title_m.group(1).strip() if og_title_m else ""
            vk_name = re.sub(r'\s*[-–]\s*VKontakte.*$', '', og_title, flags=re.IGNORECASE).strip()
            vk_name = re.sub(r'\s*[-–]\s*ВКонтакте.*$', '', vk_name, flags=re.IGNORECASE).strip()

            if vk_name and vk_name.lower() != handle.lower() and len(vk_name) > 2:
                findings.append(Finding(
                    kind="identity", source="localized_social_intel",
                    title="VKontakte: @" + handle + " → " + vk_name,
                    url="https://vk.com/" + handle,
                    snippet="VKontakte: handle=" + handle + " name=" + vk_name + " [Russian social network]",
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "vkontakte",
                          "value": handle, "real_name": vk_name},
                ))
    except Exception:
        pass

    # 2. Taringa! (Spanish — real name!)
    try:
        tg_resp = await client.get(
            "https://www.taringa.net/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if tg_resp.status_code == 200:
            html2 = tg_resp.text
            og_title_m2 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html2, re.IGNORECASE)
            og_title2 = og_title_m2.group(1).strip() if og_title_m2 else ""
            tg_name = re.sub(r'\s*[-–]\s*Taringa!.*$', '', og_title2, flags=re.IGNORECASE).strip()

            if tg_name and tg_name.lower() != handle.lower() and "taringa" not in tg_name.lower():
                findings.append(Finding(
                    kind="identity", source="localized_social_intel",
                    title="Taringa!: @" + handle + " → " + tg_name,
                    url="https://www.taringa.net/" + handle,
                    snippet="Taringa!: handle=" + handle + " name=" + tg_name + " [Spanish social network]",
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "taringa",
                          "value": handle, "real_name": tg_name},
                ))
    except Exception:
        pass

    # 3. Viadeo (French professional network — real name!)
    try:
        vd_resp = await client.get(
            "https://fr.viadeo.com/fr/profile/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if vd_resp.status_code == 200:
            html3 = vd_resp.text
            og_title_m3 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html3, re.IGNORECASE)
            og_title3 = og_title_m3.group(1).strip() if og_title_m3 else ""
            vd_name = re.sub(r'\s*[-–]\s*Viadeo.*$', '', og_title3, flags=re.IGNORECASE).strip()

            if vd_name and vd_name.lower() != handle.lower() and "viadeo" not in vd_name.lower():
                findings.append(Finding(
                    kind="identity", source="localized_social_intel",
                    title="Viadeo: @" + handle + " → " + vd_name,
                    url="https://fr.viadeo.com/fr/profile/" + handle,
                    snippet="Viadeo: handle=" + handle + " name=" + vd_name + " [French professional network]",
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "viadeo",
                          "value": handle, "real_name": vd_name},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="localized_social_intel: no data for @" + handle)
    return ModuleResult(findings=findings)
