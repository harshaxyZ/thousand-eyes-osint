from __future__ import annotations
import re
from ..http import Client
from ..models import Finding, ModuleResult


async def elearning_cert_intel(client: Client, seed: str) -> ModuleResult:
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="elearning_cert_intel: no handle")
    findings: list[Finding] = []

    # Credly — badge/certification platform
    try:
        resp = await client.get(
            f"https://www.credly.com/users/{handle}",
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if resp.status_code == 200:
            html = resp.text
            m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html, re.IGNORECASE)
            if m:
                name = re.sub(r'\s*[-–|]\s*(Credly|Acclaim).*$', '', m.group(1), flags=re.IGNORECASE).strip()
                if name and len(name) > 2 and "credly" not in name.lower():
                    findings.append(Finding(
                        kind="identity", source="elearning_cert_intel",
                        title=f"Credly: @{handle} → {name}",
                        url=f"https://www.credly.com/users/{handle}",
                        snippet=f"Credly certifications: name={name}",
                        evidence="page_check", tier=1,
                        data={"class": "identity", "platform": "credly", "value": handle, "real_name": name},
                    ))
    except Exception:
        pass

    # Codecademy
    try:
        cc_resp = await client.get(
            f"https://www.codecademy.com/profiles/{handle}",
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if cc_resp.status_code == 200:
            html2 = cc_resp.text
            m2 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html2, re.IGNORECASE)
            if m2:
                cc_name = re.sub(r'\s*[-–|]\s*Codecademy.*$', '', m2.group(1), flags=re.IGNORECASE).strip()
                if cc_name and len(cc_name) > 2 and "codecademy" not in cc_name.lower():
                    findings.append(Finding(
                        kind="identity", source="elearning_cert_intel",
                        title=f"Codecademy: @{handle} → {cc_name}",
                        url=f"https://www.codecademy.com/profiles/{handle}",
                        snippet=f"Codecademy: name={cc_name}",
                        evidence="page_check", tier=1,
                        data={"class": "identity", "platform": "codecademy", "value": handle, "real_name": cc_name},
                    ))
    except Exception:
        pass

    # freeCodeCamp
    try:
        fcc_resp = await client.get(
            f"https://www.freecodecamp.org/{handle}",
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if fcc_resp.status_code == 200:
            html3 = fcc_resp.text
            m3 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html3, re.IGNORECASE)
            if m3:
                fcc_name = re.sub(r'\s*[-–|]\s*(freeCodeCamp|Free Code Camp).*$', '', m3.group(1), flags=re.IGNORECASE).strip()
                if fcc_name and len(fcc_name) > 2 and "freecodecamp" not in fcc_name.lower():
                    findings.append(Finding(
                        kind="identity", source="elearning_cert_intel",
                        title=f"freeCodeCamp: @{handle} → {fcc_name}",
                        url=f"https://www.freecodecamp.org/{handle}",
                        snippet=f"freeCodeCamp: name={fcc_name}",
                        evidence="page_check", tier=1,
                        data={"class": "identity", "platform": "freecodecamp", "value": handle, "real_name": fcc_name},
                    ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error=f"elearning_cert_intel: no data for @{handle}")
    return ModuleResult(findings=findings)
