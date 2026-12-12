"""Gig economy & freelance platforms — Fiverr, TaskRabbit, Contra, PeoplePerHour."""
from __future__ import annotations
import re

from ..http import Client
from ..models import Finding, ModuleResult


async def gig_economy_intel(client: Client, seed: str) -> ModuleResult:
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="gig_economy_intel: no handle")

    findings: list[Finding] = []

    # Fiverr — real name in og:title
    try:
        resp = await client.get(
            f"https://www.fiverr.com/{handle}",
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if resp.status_code == 200:
            html = resp.text
            og_title_m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html, re.IGNORECASE)
            og_title = og_title_m.group(1).strip() if og_title_m else ""
            name = re.sub(r'\s*[-–|]\s*Fiverr.*$', '', og_title, flags=re.IGNORECASE).strip()

            if name and "fiverr" not in name.lower() and len(name) > 2:
                # Also try to get description
                og_desc_m = re.search(r'<meta[^>]+property="og:description"[^>]+content="([^"]+)"', html, re.IGNORECASE)
                og_desc = og_desc_m.group(1).strip() if og_desc_m else ""
                findings.append(Finding(
                    kind="identity", source="gig_economy_intel",
                    title=f"Fiverr: @{handle} → {name}",
                    url=f"https://www.fiverr.com/{handle}",
                    snippet=f"Fiverr: name={name}" + (f" desc={og_desc[:60]}" if og_desc else ""),
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "fiverr",
                          "value": handle, "real_name": name},
                ))
    except Exception:
        pass

    # Contra
    try:
        contra_resp = await client.get(
            f"https://contra.com/{handle}",
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if contra_resp.status_code == 200:
            html2 = contra_resp.text
            og_title2_m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html2, re.IGNORECASE)
            og_title2 = og_title2_m.group(1).strip() if og_title2_m else ""
            contra_name = re.sub(r'\s*[-–|]\s*Contra.*$', '', og_title2, flags=re.IGNORECASE).strip()

            if contra_name and "contra" not in contra_name.lower() and len(contra_name) > 2:
                findings.append(Finding(
                    kind="identity", source="gig_economy_intel",
                    title=f"Contra: @{handle} → {contra_name}",
                    url=f"https://contra.com/{handle}",
                    snippet=f"Contra: name={contra_name}",
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "contra",
                          "value": handle, "real_name": contra_name},
                ))
    except Exception:
        pass

    # PeoplePerHour
    try:
        pph_resp = await client.get(
            f"https://www.peopleperhour.com/freelancer/{handle}",
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if pph_resp.status_code == 200:
            html3 = pph_resp.text
            og_title3_m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html3, re.IGNORECASE)
            og_title3 = og_title3_m.group(1).strip() if og_title3_m else ""
            pph_name = re.sub(r'\s*[-–|]\s*PeoplePerHour.*$', '', og_title3, flags=re.IGNORECASE).strip()

            if pph_name and "peopleperhour" not in pph_name.lower() and len(pph_name) > 2:
                findings.append(Finding(
                    kind="identity", source="gig_economy_intel",
                    title=f"PeoplePerHour: @{handle} → {pph_name}",
                    url=f"https://www.peopleperhour.com/freelancer/{handle}",
                    snippet=f"PeoplePerHour: name={pph_name}",
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "peopleperhour",
                          "value": handle, "real_name": pph_name},
                ))
    except Exception:
        pass

    # Guru.com
    try:
        guru_resp = await client.get(
            f"https://www.guru.com/freelancers/{handle}",
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if guru_resp.status_code == 200:
            html4 = guru_resp.text
            og_title4_m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html4, re.IGNORECASE)
            og_title4 = og_title4_m.group(1).strip() if og_title4_m else ""
            guru_name = re.sub(r'\s*[-–|]\s*Guru.*$', '', og_title4, flags=re.IGNORECASE).strip()

            if guru_name and "guru" not in guru_name.lower() and len(guru_name) > 2:
                findings.append(Finding(
                    kind="identity", source="gig_economy_intel",
                    title=f"Guru.com: @{handle} → {guru_name}",
                    url=f"https://www.guru.com/freelancers/{handle}",
                    snippet=f"Guru: name={guru_name}",
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "guru",
                          "value": handle, "real_name": guru_name},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error=f"gig_economy_intel: no data for @{handle}")
    return ModuleResult(findings=findings)
