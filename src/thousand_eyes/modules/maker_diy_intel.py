"""Maker / DIY and hardware community platform intelligence.

Covers platforms where makers, hobbyists, and hardware hackers share
projects, schematics, and builds:
  Instructables, Thingiverse, Hackster.io, Hackaday.io,
  Make:Projects, Arduino Project Hub, Raspberry Pi Forums,
  DIYHub, SparkFun, Adafruit, OSH Park, PCBWay.
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


async def maker_diy_intel(client: Client, seed: str) -> ModuleResult:
    """Maker/DIY intel: Instructables, Thingiverse, Hackster, Hackaday,
    Make:Projects, Arduino Project Hub, Raspberry Pi Forums,
    DIYHub, SparkFun, Adafruit, OSH Park, PCBWay."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="maker_diy_intel: no handle")

    findings: list[Finding] = []
    UA = {"User-Agent": "Mozilla/5.0"}

    # 1. Instructables
    try:
        url = f"https://www.instructables.com/member/{handle}/"
        r = await client.get(url, headers=UA)
        if r.status_code == 200:
            html = r.text
            m = re.search(r'<meta property="og:title" content="([^"]+)"', html)
            title = m.group(1) if m else ""
            if title and "instructables" in html.lower():
                findings.append(Finding(
                    kind="account", source="maker_diy_intel",
                    title=f"Instructables: {title or handle}",
                    url=url,
                    snippet=f"Instructables maker profile og:title={title[:80]}",
                    evidence="profile_page", tier=1,
                    data={"class": "account", "platform": "instructables",
                          "value": handle, "url": url},
                ))
    except Exception:
        pass

    # 2. Thingiverse
    try:
        url = f"https://www.thingiverse.com/{handle}"
        r = await client.get(url, headers=UA)
        if r.status_code == 200:
            html = r.text
            m = re.search(r'<meta property="og:title" content="([^"]+)"', html)
            title = m.group(1) if m else ""
            if title and "thingiverse" in html.lower():
                findings.append(Finding(
                    kind="account", source="maker_diy_intel",
                    title=f"Thingiverse: {title or handle}",
                    url=url,
                    snippet=f"Thingiverse 3D print profile og:title={title[:80]}",
                    evidence="profile_page", tier=1,
                    data={"class": "account", "platform": "thingiverse",
                          "value": handle, "url": url},
                ))
    except Exception:
        pass

    # 3. Hackster.io
    try:
        url = f"https://www.hackster.io/{handle}"
        r = await client.get(url, headers=UA)
        if r.status_code == 200:
            html = r.text
            m = re.search(r'<meta property="og:title" content="([^"]+)"', html)
            title = m.group(1) if m else ""
            if title and "hackster" in html.lower():
                findings.append(Finding(
                    kind="account", source="maker_diy_intel",
                    title=f"Hackster.io: {title or handle}",
                    url=url,
                    snippet=f"Hackster maker profile og:title={title[:80]}",
                    evidence="profile_page", tier=1,
                    data={"class": "account", "platform": "hackster_io",
                          "value": handle, "url": url},
                ))
    except Exception:
        pass

    # 4. Hackaday.io
    try:
        url = f"https://hackaday.io/{handle}"
        r = await client.get(url, headers=UA)
        if r.status_code == 200:
            html = r.text
            m = re.search(r'<meta property="og:title" content="([^"]+)"', html)
            title = m.group(1) if m else ""
            if title and "hackaday" in html.lower():
                findings.append(Finding(
                    kind="account", source="maker_diy_intel",
                    title=f"Hackaday.io: {title or handle}",
                    url=url,
                    snippet=f"Hackaday.io project profile og:title={title[:80]}",
                    evidence="profile_page", tier=1,
                    data={"class": "account", "platform": "hackaday_io",
                          "value": handle, "url": url},
                ))
    except Exception:
        pass

    # 5. Make:Projects
    try:
        url = f"https://makeprojects.com/Profile/Index/{handle}"
        r = await client.get(url, headers=UA)
        if r.status_code == 200:
            html = r.text
            m = re.search(r'<meta property="og:title" content="([^"]+)"', html)
            title = m.group(1) if m else ""
            if title and "makeprojects" in html.lower():
                findings.append(Finding(
                    kind="account", source="maker_diy_intel",
                    title=f"Make:Projects: {title or handle}",
                    url=url,
                    snippet=f"Make:Projects profile",
                    evidence="profile_page", tier=1,
                    data={"class": "account", "platform": "make_projects",
                          "value": handle, "url": url},
                ))
    except Exception:
        pass

    # 6. Arduino Project Hub
    try:
        url = f"https://create.arduino.cc/projecthub/{handle}"
        r = await client.get(url, headers=UA)
        if r.status_code == 200:
            html = r.text
            m = re.search(r'<meta property="og:title" content="([^"]+)"', html)
            title = m.group(1) if m else ""
            if title and "arduino" in html.lower():
                findings.append(Finding(
                    kind="account", source="maker_diy_intel",
                    title=f"Arduino Project Hub: {title or handle}",
                    url=url,
                    snippet=f"Arduino Project Hub profile og:title={title[:80]}",
                    evidence="profile_page", tier=1,
                    data={"class": "account", "platform": "arduino_project_hub",
                          "value": handle, "url": url},
                ))
    except Exception:
        pass

    # 7. Raspberry Pi Forums
    try:
        url = f"https://forums.raspberrypi.com/memberlist.php?mode=viewprofile&u={handle}"
        r = await client.get(url, headers=UA)
        if r.status_code == 200:
            html = r.text
            m = re.search(r'<meta property="og:title" content="([^"]+)"', html)
            title = m.group(1) if m else ""
            if title and "raspberrypi" in html.lower():
                findings.append(Finding(
                    kind="account", source="maker_diy_intel",
                    title=f"Raspberry Pi Forums: {title or handle}",
                    url=url,
                    snippet=f"Raspberry Pi Forums member profile",
                    evidence="profile_page", tier=1,
                    data={"class": "account", "platform": "raspberrypi_forums",
                          "value": handle, "url": url},
                ))
    except Exception:
        pass

    # 8. SparkFun
    try:
        url = f"https://www.sparkfun.com/users/{handle}"
        r = await client.get(url, headers=UA)
        if r.status_code == 200:
            html = r.text
            m = re.search(r'<meta property="og:title" content="([^"]+)"', html)
            title = m.group(1) if m else ""
            if title and "sparkfun" in html.lower():
                findings.append(Finding(
                    kind="account", source="maker_diy_intel",
                    title=f"SparkFun: {title or handle}",
                    url=url,
                    snippet=f"SparkFun electronics profile og:title={title[:80]}",
                    evidence="profile_page", tier=1,
                    data={"class": "account", "platform": "sparkfun",
                          "value": handle, "url": url},
                ))
    except Exception:
        pass

    # 9. Adafruit
    try:
        url = f"https://www.adafruit.com/users/{handle}/"
        r = await client.get(url, headers=UA)
        if r.status_code == 200:
            html = r.text
            m = re.search(r'<meta property="og:title" content="([^"]+)"', html)
            title = m.group(1) if m else ""
            if title and "adafruit" in html.lower():
                findings.append(Finding(
                    kind="account", source="maker_diy_intel",
                    title=f"Adafruit: {title or handle}",
                    url=url,
                    snippet=f"Adafruit maker profile og:title={title[:80]}",
                    evidence="profile_page", tier=1,
                    data={"class": "account", "platform": "adafruit",
                          "value": handle, "url": url},
                ))
    except Exception:
        pass

    # 10. OSH Park PCB
    try:
        url = f"https://oshpark.com/profiles/{handle}"
        r = await client.get(url, headers=UA)
        if r.status_code == 200:
            html = r.text
            m = re.search(r'<meta property="og:title" content="([^"]+)"', html)
            title = m.group(1) if m else ""
            if title and "oshpark" in html.lower():
                findings.append(Finding(
                    kind="account", source="maker_diy_intel",
                    title=f"OSH Park: {title or handle}",
                    url=url,
                    snippet=f"OSH Park PCB designer profile",
                    evidence="profile_page", tier=1,
                    data={"class": "account", "platform": "osh_park",
                          "value": handle, "url": url},
                ))
    except Exception:
        pass

    # 11. PCBWay
    try:
        url = f"https://www.pcbway.com/member/{handle}/"
        r = await client.get(url, headers=UA)
        if r.status_code == 200:
            html = r.text
            m = re.search(r'<meta property="og:title" content="([^"]+)"', html)
            title = m.group(1) if m else ""
            if title and "pcbway" in html.lower():
                findings.append(Finding(
                    kind="account", source="maker_diy_intel",
                    title=f"PCBWay: {title or handle}",
                    url=url,
                    snippet=f"PCBWay PCB service profile",
                    evidence="profile_page", tier=1,
                    data={"class": "account", "platform": "pcbway",
                          "value": handle, "url": url},
                ))
    except Exception:
        pass

    # 12. DIYHub
    try:
        url = f"https://www.diyhub.net/{handle}"
        r = await client.get(url, headers=UA)
        if r.status_code == 200:
            html = r.text
            m = re.search(r'<meta property="og:title" content="([^"]+)"', html)
            title = m.group(1) if m else ""
            if title and "diy" in html.lower():
                findings.append(Finding(
                    kind="account", source="maker_diy_intel",
                    title=f"DIYHub: {title or handle}",
                    url=url,
                    snippet=f"DIYHub community profile",
                    evidence="profile_page", tier=1,
                    data={"class": "account", "platform": "diyhub",
                          "value": handle, "url": url},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(skipped="maker_diy_intel: no profiles found")
    return ModuleResult(findings=findings)
