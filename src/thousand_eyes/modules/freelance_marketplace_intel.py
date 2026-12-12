"""Freelance marketplace platform intelligence."""
from __future__ import annotations
import re
from ..http import Client
from ..models import Finding, ModuleResult


def _og(html: str) -> str:
    m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html, re.I)
    return m.group(1).strip() if m else ""


def _og_desc(html: str) -> str:
    m = re.search(r'<meta[^>]+(?:name|property)="(?:og:)?description"[^>]+content="([^"]+)"', html, re.I)
    return m.group(1).strip() if m else ""


async def freelance_marketplace_intel(client: Client, seed: str) -> ModuleResult:
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="freelance_marketplace_intel: no handle")
    findings: list[Finding] = []

    checks = [
        ("https://www.fiverr.com/" + handle, r"\s*-\s*Fiverr.*$", "fiverr", "Fiverr"),
        ("https://www.upwork.com/freelancers/~" + handle, r"\s*-\s*Upwork.*$", "upwork", "Upwork"),
        ("https://contra.com/" + handle, r"\s*-\s*Contra.*$", "contra", "Contra"),
        ("https://www.codementor.io/@" + handle, r"\s*-\s*Codementor.*$", "codementor", "Codementor"),
    ]
    for url, pattern, platform, label in checks:
        try:
            r = await client.get(url, headers={"User-Agent": "Mozilla/5.0"})
            if r.status_code == 200:
                name = re.sub(pattern, "", _og(r.text), flags=re.I).strip()
                if name and name.lower() != handle.lower() and platform not in name.lower():
                    desc = _og_desc(r.text)
                    rate_m = re.search(r'\$[\d,]+\s*/\s*hr', desc, re.I)
                    rate = rate_m.group(0) if rate_m else ""
                    snippet = label + ": handle=" + handle + " name=" + name
                    if rate:
                        snippet += " rate=" + rate
                    findings.append(Finding(
                        kind="identity", source="freelance_marketplace_intel",
                        title=label + ": @" + handle + " → " + name,
                        url=url,
                        snippet=snippet,
                        evidence="page_check", tier=1,
                        data={"class": "identity", "platform": platform, "value": handle, "real_name": name},
                    ))
        except Exception:
            pass

    if not findings:
        return ModuleResult(error="freelance_marketplace_intel: no data for @" + handle)
    return ModuleResult(findings=findings)
