"""Automotive and car enthusiast platform intelligence.

Covers platforms for car dealers, enthusiasts, collectors, and journalists:
  CarGurus, Autotrader, Bring a Trailer, Hemmings,
  Jalopnik, Motor1, DriveTribe, Classic Cars.
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


async def car_automotive_intel(client: Client, seed: str) -> ModuleResult:
    """Car/automotive intel: CarGurus, Autotrader, Bring a Trailer, Hemmings,
    Jalopnik, Motor1, DriveTribe, Classic Cars."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="car_automotive_intel: no handle")

    findings: list[Finding] = []
    UA = {"User-Agent": "Mozilla/5.0"}

    # 1. CarGurus dealer profile
    try:
        url = f"https://www.cargurus.com/Cars/pr/profileReviewsPage.action?dealerId={handle}"
        r = await client.get(url, headers=UA)
        if r.status_code == 200:
            html = r.text
            m = re.search(r'<meta property="og:title" content="([^"]+)"', html)
            title = m.group(1) if m else ""
            if title and "cargurus" in html.lower():
                findings.append(Finding(
                    kind="account", source="car_automotive_intel",
                    title=f"CarGurus: {title or handle}",
                    url=url,
                    snippet=f"CarGurus dealer profile og:title={title[:80]}",
                    evidence="profile_page", tier=1,
                    data={"class": "account", "platform": "cargurus",
                          "value": handle, "url": url},
                ))
    except Exception:
        pass

    # 2. Autotrader dealer
    try:
        url = f"https://www.autotrader.com/car-dealers/{handle}"
        r = await client.get(url, headers=UA)
        if r.status_code == 200:
            html = r.text
            m = re.search(r'<meta property="og:title" content="([^"]+)"', html)
            title = m.group(1) if m else ""
            if title and "autotrader" in html.lower():
                findings.append(Finding(
                    kind="account", source="car_automotive_intel",
                    title=f"Autotrader: {title or handle}",
                    url=url,
                    snippet=f"Autotrader dealer profile og:title={title[:80]}",
                    evidence="profile_page", tier=1,
                    data={"class": "account", "platform": "autotrader",
                          "value": handle, "url": url},
                ))
    except Exception:
        pass

    # 3. Bring a Trailer (auction site)
    try:
        url = f"https://bringatrailer.com/member/{handle}/"
        r = await client.get(url, headers=UA)
        if r.status_code == 200:
            html = r.text
            m = re.search(r'<meta property="og:title" content="([^"]+)"', html)
            title = m.group(1) if m else ""
            if title and "bringatrailer" in html.lower():
                findings.append(Finding(
                    kind="account", source="car_automotive_intel",
                    title=f"Bring a Trailer: {title or handle}",
                    url=url,
                    snippet=f"BaT auction member profile og:title={title[:80]}",
                    evidence="profile_page", tier=1,
                    data={"class": "account", "platform": "bring_a_trailer",
                          "value": handle, "url": url},
                ))
    except Exception:
        pass

    # 4. Hemmings (classic car marketplace)
    try:
        url = f"https://www.hemmings.com/members/{handle}"
        r = await client.get(url, headers=UA)
        if r.status_code == 200:
            html = r.text
            m = re.search(r'<meta property="og:title" content="([^"]+)"', html)
            title = m.group(1) if m else ""
            if title and "hemmings" in html.lower():
                findings.append(Finding(
                    kind="account", source="car_automotive_intel",
                    title=f"Hemmings: {title or handle}",
                    url=url,
                    snippet=f"Hemmings classic car member profile",
                    evidence="profile_page", tier=1,
                    data={"class": "account", "platform": "hemmings",
                          "value": handle, "url": url},
                ))
    except Exception:
        pass

    # 5. Jalopnik author
    try:
        url = f"https://jalopnik.com/author/{handle}"
        r = await client.get(url, headers=UA)
        if r.status_code == 200:
            html = r.text
            m = re.search(r'<meta property="og:title" content="([^"]+)"', html)
            title = m.group(1) if m else ""
            if title and "jalopnik" in html.lower():
                findings.append(Finding(
                    kind="account", source="car_automotive_intel",
                    title=f"Jalopnik author: {title or handle}",
                    url=url,
                    snippet=f"Jalopnik automotive journalist og:title={title[:80]}",
                    evidence="profile_page", tier=1,
                    data={"class": "account", "platform": "jalopnik",
                          "value": handle, "url": url},
                ))
    except Exception:
        pass

    # 6. Motor1 contributor
    try:
        url = f"https://www.motor1.com/contributors/{handle}/"
        r = await client.get(url, headers=UA)
        if r.status_code == 200:
            html = r.text
            m = re.search(r'<meta property="og:title" content="([^"]+)"', html)
            title = m.group(1) if m else ""
            if title and "motor1" in html.lower():
                findings.append(Finding(
                    kind="account", source="car_automotive_intel",
                    title=f"Motor1: {title or handle}",
                    url=url,
                    snippet=f"Motor1 contributor profile og:title={title[:80]}",
                    evidence="profile_page", tier=1,
                    data={"class": "account", "platform": "motor1",
                          "value": handle, "url": url},
                ))
    except Exception:
        pass

    # 7. DriveTribe
    try:
        url = f"https://drivetribe.com/p/{handle}"
        r = await client.get(url, headers=UA)
        if r.status_code == 200:
            html = r.text
            m = re.search(r'<meta property="og:title" content="([^"]+)"', html)
            title = m.group(1) if m else ""
            if title and "drivetribe" in html.lower():
                findings.append(Finding(
                    kind="account", source="car_automotive_intel",
                    title=f"DriveTribe: {title or handle}",
                    url=url,
                    snippet=f"DriveTribe profile og:title={title[:80]}",
                    evidence="profile_page", tier=1,
                    data={"class": "account", "platform": "drivetribe",
                          "value": handle, "url": url},
                ))
    except Exception:
        pass

    # 8. Classic Cars
    try:
        url = f"https://www.classiccars.com/member/{handle}"
        r = await client.get(url, headers=UA)
        if r.status_code == 200:
            html = r.text
            m = re.search(r'<meta property="og:title" content="([^"]+)"', html)
            title = m.group(1) if m else ""
            if title and "classiccars" in html.lower():
                findings.append(Finding(
                    kind="account", source="car_automotive_intel",
                    title=f"Classic Cars: {title or handle}",
                    url=url,
                    snippet=f"ClassicCars.com member profile",
                    evidence="profile_page", tier=1,
                    data={"class": "account", "platform": "classiccars",
                          "value": handle, "url": url},
                ))
    except Exception:
        pass

    # 9. The Truth About Cars author (bonus)
    try:
        url = f"https://www.thetruthaboutcars.com/author/{handle}/"
        r = await client.get(url, headers=UA)
        if r.status_code == 200:
            html = r.text
            m = re.search(r'<meta property="og:title" content="([^"]+)"', html)
            title = m.group(1) if m else ""
            if title and "thetruthaboutcars" in html.lower():
                findings.append(Finding(
                    kind="account", source="car_automotive_intel",
                    title=f"The Truth About Cars: {title or handle}",
                    url=url,
                    snippet=f"TTAC author profile",
                    evidence="profile_page", tier=1,
                    data={"class": "account", "platform": "ttac",
                          "value": handle, "url": url},
                ))
    except Exception:
        pass

    # 10. Car and Driver author (bonus)
    try:
        url = f"https://www.caranddriver.com/author/{handle}"
        r = await client.get(url, headers=UA)
        if r.status_code == 200:
            html = r.text
            m = re.search(r'<meta property="og:title" content="([^"]+)"', html)
            title = m.group(1) if m else ""
            if title and "caranddriver" in html.lower():
                findings.append(Finding(
                    kind="account", source="car_automotive_intel",
                    title=f"Car and Driver: {title or handle}",
                    url=url,
                    snippet=f"Car and Driver author profile og:title={title[:80]}",
                    evidence="profile_page", tier=1,
                    data={"class": "account", "platform": "car_and_driver",
                          "value": handle, "url": url},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(skipped="car_automotive_intel: no profiles found")
    return ModuleResult(findings=findings)
