from __future__ import annotations
import re
from ..http import Client
from ..models import Finding, ModuleResult


async def newsletter_intel(client: Client, seed: str) -> ModuleResult:
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="newsletter_intel: no handle")
    findings: list[Finding] = []

    # Substack — dedicated newsletter check (by handle)
    try:
        resp = await client.get(
            f"https://{handle}.substack.com",
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if resp.status_code == 200:
            html = resp.text
            m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html, re.IGNORECASE)
            if m:
                name = m.group(1).strip()
                if name and "substack" not in name.lower() and len(name) > 2:
                    findings.append(Finding(
                        kind="identity", source="newsletter_intel",
                        title=f"Substack newsletter: {handle}.substack.com → {name}",
                        url=f"https://{handle}.substack.com",
                        snippet=f"Substack newsletter: title={name}",
                        evidence="page_check", tier=1,
                        data={"class": "identity", "platform": "substack_subdomain", "value": handle, "newsletter_title": name},
                    ))
    except Exception:
        pass

    # Beehiiv newsletter
    try:
        bh_resp = await client.get(
            f"https://{handle}.beehiiv.com",
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if bh_resp.status_code == 200:
            html2 = bh_resp.text
            m2 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html2, re.IGNORECASE)
            if m2:
                bh_name = m2.group(1).strip()
                if bh_name and "beehiiv" not in bh_name.lower() and len(bh_name) > 2:
                    findings.append(Finding(
                        kind="identity", source="newsletter_intel",
                        title=f"Beehiiv: {handle}.beehiiv.com → {bh_name}",
                        url=f"https://{handle}.beehiiv.com",
                        snippet=f"Beehiiv newsletter: title={bh_name}",
                        evidence="page_check", tier=1,
                        data={"class": "identity", "platform": "beehiiv", "value": handle, "newsletter_title": bh_name},
                    ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error=f"newsletter_intel: no data for @{handle}")
    return ModuleResult(findings=findings)
