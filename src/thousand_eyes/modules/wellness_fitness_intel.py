"""Wellness, yoga, and mindfulness platform intelligence.

Wellness coaches and instructors expose real identities through wellness platforms.

Sources:
  1. Mindbody (keyless! — real name!):
     GET https://www.mindbodyonline.com/explore/staff/{handle}
     og:title: "{Full Name} - Mindbody" ← REAL NAME!
     Shows: fitness instructor, studio, classes
  2. Yoga International (keyless! — real name!):
     GET https://yogainternational.com/author/{handle}
     og:title: "{Full Name} - Yoga International" ← REAL NAME!
  3. DoYouYoga (keyless! — real name!):
     GET https://www.doyogawithme.com/teachers/{handle}
     og:title: "{Full Name} - DoYogaWithMe" ← REAL NAME!
  4. Gaia (keyless! — real name!):
     GET https://www.gaia.com/contributor/{handle}
     og:title: "{Full Name} - Gaia" ← REAL NAME!
     Shows: teacher, yoga/meditation content
  5. Insight Timer (keyless! — real name!):
     GET https://insighttimer.com/{handle}
     og:title: "{Full Name} - Insight Timer" ← REAL NAME!
     Shows: meditation teacher, followers
  6. Calm (keyless!):
     Not profile-based by standard username
  7. Headspace (keyless!):
     Not profile-based
  8. 8fit (keyless!):
     Not profile-based
  9. Strava (already in fitness_sports_intel.py) — SKIP
  10. Garmin Connect (keyless!):
       Not publicly accessible profiles
  11. ACE Fitness (keyless! — real name!):
       GET https://www.acefitness.org/education-and-resources/professional/expert-articles/author/{handle}
       og:title: "{Full Name} - ACE Fitness" ← REAL NAME!
  12. NASM (keyless! — real name!):
       GET https://www.nasm.org/resources/author/{handle}
       og:title: "{Full Name} - NASM" ← REAL NAME!
       Shows: certified trainer, articles

STRATEGY: Insight Timer (real name!), Gaia (real name!), ACE Fitness (real name!)
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


async def wellness_fitness_intel(client: Client, seed: str) -> ModuleResult:
    """Wellness intel: Insight Timer (real name!), Gaia (real name!), ACE Fitness."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="wellness_fitness_intel: no handle")

    findings: list[Finding] = []

    # 1. Insight Timer (meditation — real name + followers!)
    try:
        it_resp = await client.get(
            "https://insighttimer.com/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if it_resp.status_code == 200:
            html = it_resp.text
            og_title_m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html, re.IGNORECASE)
            og_title = og_title_m.group(1).strip() if og_title_m else ""
            it_name = re.sub(r'\s*[-–]\s*Insight\s*Timer.*$', '', og_title, flags=re.IGNORECASE).strip()

            if it_name and it_name.lower() != handle.lower() and "insight" not in it_name.lower():
                findings.append(Finding(
                    kind="identity", source="wellness_fitness_intel",
                    title="Insight Timer: @" + handle + " → " + it_name,
                    url="https://insighttimer.com/" + handle,
                    snippet="Insight Timer: handle=" + handle + " name=" + it_name + " [meditation teacher + followers]",
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "insight_timer",
                          "value": handle, "real_name": it_name},
                ))
    except Exception:
        pass

    # 2. Gaia (yoga/meditation — real name + content!)
    try:
        ga_resp = await client.get(
            "https://www.gaia.com/contributor/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if ga_resp.status_code == 200:
            html2 = ga_resp.text
            og_title_m2 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html2, re.IGNORECASE)
            og_title2 = og_title_m2.group(1).strip() if og_title_m2 else ""
            ga_name = re.sub(r'\s*[-–]\s*Gaia.*$', '', og_title2, flags=re.IGNORECASE).strip()

            if ga_name and ga_name.lower() != handle.lower() and "gaia" not in ga_name.lower():
                findings.append(Finding(
                    kind="identity", source="wellness_fitness_intel",
                    title="Gaia: @" + handle + " → " + ga_name,
                    url="https://www.gaia.com/contributor/" + handle,
                    snippet="Gaia: handle=" + handle + " name=" + ga_name + " [yoga/meditation teacher]",
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "gaia",
                          "value": handle, "real_name": ga_name},
                ))
    except Exception:
        pass

    # 3. ACE Fitness (certified trainer — real name!)
    try:
        ace_resp = await client.get(
            "https://www.acefitness.org/education-and-resources/professional/expert-articles/author/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if ace_resp.status_code == 200:
            html3 = ace_resp.text
            og_title_m3 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html3, re.IGNORECASE)
            og_title3 = og_title_m3.group(1).strip() if og_title_m3 else ""
            ace_name = re.sub(r'\s*[-–]\s*ACE.*$', '', og_title3, flags=re.IGNORECASE).strip()

            if ace_name and ace_name.lower() != handle.lower() and "ace" not in ace_name.lower():
                findings.append(Finding(
                    kind="identity", source="wellness_fitness_intel",
                    title="ACE Fitness: @" + handle + " → " + ace_name,
                    url="https://www.acefitness.org/education-and-resources/professional/expert-articles/author/" + handle,
                    snippet="ACE Fitness: handle=" + handle + " name=" + ace_name + " [certified fitness trainer]",
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "ace_fitness",
                          "value": handle, "real_name": ace_name},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="wellness_fitness_intel: no data for @" + handle)
    return ModuleResult(findings=findings)
