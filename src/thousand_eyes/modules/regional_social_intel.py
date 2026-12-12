from __future__ import annotations
import re
from ..http import Client
from ..models import Finding, ModuleResult


async def regional_social_intel(client: Client, seed: str) -> ModuleResult:
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="regional_social_intel: no handle")
    findings: list[Finding] = []

    # VK (Russia/Eastern Europe)
    try:
        resp = await client.get(
            f"https://vk.com/{handle}",
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if resp.status_code == 200:
            html = resp.text
            m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html, re.IGNORECASE)
            if m:
                name = re.sub(r'\s*[-–|]\s*VK.*$', '', m.group(1), flags=re.IGNORECASE).strip()
                if name and len(name) > 2 and name.lower() not in ("vk", "вконтакте"):
                    findings.append(Finding(
                        kind="identity", source="regional_social_intel",
                        title=f"VK: @{handle} → {name}",
                        url=f"https://vk.com/{handle}",
                        snippet=f"VK (Russia): name={name}",
                        evidence="page_check", tier=1,
                        data={"class": "identity", "platform": "vk", "value": handle, "real_name": name},
                    ))
    except Exception:
        pass

    # Weibo (China) — open profile
    try:
        wb_resp = await client.get(
            f"https://weibo.com/n/{handle}",
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if wb_resp.status_code == 200:
            html2 = wb_resp.text
            m2 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html2, re.IGNORECASE)
            if m2:
                wb_name = re.sub(r'\s*[-–|]\s*微博.*$', '', m2.group(1), flags=re.IGNORECASE).strip()
                if wb_name and len(wb_name) > 1:
                    findings.append(Finding(
                        kind="identity", source="regional_social_intel",
                        title=f"Weibo: @{handle} → {wb_name}",
                        url=f"https://weibo.com/n/{handle}",
                        snippet=f"Weibo (China): name={wb_name}",
                        evidence="page_check", tier=1,
                        data={"class": "identity", "platform": "weibo", "value": handle, "real_name": wb_name},
                    ))
    except Exception:
        pass

    # Naver (Korea) blog
    try:
        nv_resp = await client.get(
            f"https://blog.naver.com/{handle}",
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if nv_resp.status_code == 200:
            html3 = nv_resp.text
            m3 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html3, re.IGNORECASE)
            if m3:
                nv_name = re.sub(r'\s*[-–|]\s*(Naver|네이버).*$', '', m3.group(1), flags=re.IGNORECASE).strip()
                if nv_name and len(nv_name) > 1 and "naver" not in nv_name.lower():
                    findings.append(Finding(
                        kind="identity", source="regional_social_intel",
                        title=f"Naver Blog: @{handle} → {nv_name}",
                        url=f"https://blog.naver.com/{handle}",
                        snippet=f"Naver Blog (Korea): name={nv_name}",
                        evidence="page_check", tier=1,
                        data={"class": "identity", "platform": "naver_blog", "value": handle, "real_name": nv_name},
                    ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error=f"regional_social_intel: no data for @{handle}")
    return ModuleResult(findings=findings)
