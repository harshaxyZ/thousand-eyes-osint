"""Health, nutrition, and fitness tracking platform intelligence.

Fitness and nutrition platforms often carry real names, activity data, and community profiles:

  1. MyFitnessPal (keyless!):
     GET https://www.myfitnesspal.com/profile/{handle}
     og:title: "{Full Name} | MyFitnessPal"

  2. Cronometer (keyless!):
     GET https://cronometer.com/user/{handle}
     og:title: "{Full Name}"

  3. Lose It! (keyless!):
     GET https://www.loseit.com/members/{handle}/
     og:title: "{Full Name}"

  4. Fitbit community (keyless!):
     GET https://community.fitbit.com/t5/user/viewprofilepage/user-id/{handle}
     og:title: "{Full Name} | Fitbit"

  5. Garmin Connect (keyless!):
     GET https://connect.garmin.com/modern/profile/{handle}
     og:title: "{Full Name} | Garmin Connect"

  6. Polar Flow (keyless!):
     GET https://flow.polar.com/{handle}
     og:title: "{Full Name} - Polar Flow"

  7. Wahoo SYSTM community (Discourse JSON keyless!):
     GET https://community.wahoofitness.com/u/{handle}.json
     Returns: user.name / user.username / user.post_count

  8. TrainerRoad (keyless!):
     GET https://www.trainerroad.com/app/athlete/{handle}/career
     og:title: "{Full Name}"

  9. Zwift forums (Discourse JSON keyless!):
     GET https://forums.zwift.com/u/{handle}.json
     Returns: user.name / user.username / user.post_count

  10. Peloton community (keyless!):
      GET https://members.onepeloton.com/members/{handle}/overview
      og:title: "{Full Name} | Peloton"

  11. CrossFit Games (keyless!):
      GET https://games.crossfit.com/athlete/{handle}
      og:title: "{Full Name} | CrossFit Games"

  12. Wodify (keyless!):
      GET https://app.wodify.com/WodifyAthletesProfile/Index/{handle}
      og:title: "{Full Name}"

  13. Runkeeper (keyless!):
      GET https://runkeeper.com/user/{handle}/profile
      og:title: "{Full Name} | Runkeeper"

  14. MapMyFitness (keyless!):
      GET https://www.mapmyfitness.com/profile/{handle}/
      og:title: "{Full Name} | MapMyFitness"

  15. Strava (deep, keyless!):
      GET https://www.strava.com/athletes/{handle}
      og:title: "{Full Name} | Strava"
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult

_UA = {"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36"}


def _h(seed: str) -> str:
    return seed.split("@")[0].lower() if "@" in seed else seed.lower()


def _og(html: str) -> str:
    m = re.search(
        r'<meta[^>]+(?:property=["\']og:title["\'][^>]+content=["\']([^"\']+)["\']'
        r'|content=["\']([^"\']+)["\'][^>]+property=["\']og:title["\'])',
        html, re.I,
    )
    return (m.group(1) or m.group(2) or "").strip() if m else ""


def _strip(title: str, *suffixes: str) -> str:
    for suf in suffixes:
        title = re.sub(re.escape(suf) + r"$", "", title, flags=re.I).strip()
    return title


async def myfitnesspal_intel(client: Client, seed: str) -> ModuleResult:
    """MyFitnessPal user profile: og:title."""
    h = _h(seed)
    if not h:
        return ModuleResult(skipped="myfitnesspal_intel: no handle")
    findings: list[Finding] = []
    try:
        r = await client.get("https://www.myfitnesspal.com/profile/" + h, headers=_UA)
        if r.status_code == 200:
            title = _strip(_og(r.text), " | MyFitnessPal")
            if title and title.lower() != h.lower():
                findings.append(Finding(
                    kind="account", source="myfitnesspal_intel",
                    title="MyFitnessPal: " + title,
                    url="https://www.myfitnesspal.com/profile/" + h,
                    snippet="MyFitnessPal user: " + title,
                    evidence="profile_page", tier=2,
                    data={"class": "account", "platform": "myfitnesspal", "value": h},
                ))
    except Exception:
        pass
    if not findings:
        return ModuleResult(error="myfitnesspal_intel: no data for " + h)
    return ModuleResult(findings=findings)


async def cronometer_intel(client: Client, seed: str) -> ModuleResult:
    """Cronometer nutrition tracker profile: og:title."""
    h = _h(seed)
    if not h:
        return ModuleResult(skipped="cronometer_intel: no handle")
    findings: list[Finding] = []
    try:
        r = await client.get("https://cronometer.com/user/" + h, headers=_UA)
        if r.status_code == 200:
            title = _og(r.text)
            if title and title.lower() != h.lower():
                findings.append(Finding(
                    kind="account", source="cronometer_intel",
                    title="Cronometer: " + title,
                    url="https://cronometer.com/user/" + h,
                    snippet="Cronometer nutrition profile: " + title,
                    evidence="profile_page", tier=2,
                    data={"class": "account", "platform": "cronometer", "value": h},
                ))
    except Exception:
        pass
    if not findings:
        return ModuleResult(error="cronometer_intel: no data for " + h)
    return ModuleResult(findings=findings)


async def loseit_intel(client: Client, seed: str) -> ModuleResult:
    """Lose It! calorie tracker member profile: og:title."""
    h = _h(seed)
    if not h:
        return ModuleResult(skipped="loseit_intel: no handle")
    findings: list[Finding] = []
    try:
        r = await client.get("https://www.loseit.com/members/" + h + "/", headers=_UA)
        if r.status_code == 200:
            title = _og(r.text)
            if title and title.lower() != h.lower():
                findings.append(Finding(
                    kind="account", source="loseit_intel",
                    title="Lose It!: " + title,
                    url="https://www.loseit.com/members/" + h + "/",
                    snippet="Lose It! member: " + title,
                    evidence="profile_page", tier=2,
                    data={"class": "account", "platform": "loseit", "value": h},
                ))
    except Exception:
        pass
    if not findings:
        return ModuleResult(error="loseit_intel: no data for " + h)
    return ModuleResult(findings=findings)


async def fitbit_intel(client: Client, seed: str) -> ModuleResult:
    """Fitbit community user profile: og:title."""
    h = _h(seed)
    if not h:
        return ModuleResult(skipped="fitbit_intel: no handle")
    findings: list[Finding] = []
    try:
        r = await client.get(
            "https://community.fitbit.com/t5/user/viewprofilepage/user-id/" + h,
            headers=_UA,
        )
        if r.status_code == 200:
            title = _strip(_og(r.text), " | Fitbit")
            if title and title.lower() != h.lower():
                findings.append(Finding(
                    kind="account", source="fitbit_intel",
                    title="Fitbit: " + title,
                    url="https://community.fitbit.com/t5/user/viewprofilepage/user-id/" + h,
                    snippet="Fitbit community member: " + title,
                    evidence="profile_page", tier=2,
                    data={"class": "account", "platform": "fitbit", "value": h},
                ))
    except Exception:
        pass
    if not findings:
        return ModuleResult(error="fitbit_intel: no data for " + h)
    return ModuleResult(findings=findings)


async def garmin_connect_intel(client: Client, seed: str) -> ModuleResult:
    """Garmin Connect athlete profile: og:title."""
    h = _h(seed)
    if not h:
        return ModuleResult(skipped="garmin_connect_intel: no handle")
    findings: list[Finding] = []
    try:
        r = await client.get("https://connect.garmin.com/modern/profile/" + h, headers=_UA)
        if r.status_code == 200:
            title = _strip(_og(r.text), " | Garmin Connect")
            if title and title.lower() != h.lower():
                findings.append(Finding(
                    kind="account", source="garmin_connect_intel",
                    title="Garmin Connect: " + title,
                    url="https://connect.garmin.com/modern/profile/" + h,
                    snippet="Garmin Connect athlete: " + title,
                    evidence="profile_page", tier=2,
                    data={"class": "account", "platform": "garmin_connect", "value": h},
                ))
    except Exception:
        pass
    if not findings:
        return ModuleResult(error="garmin_connect_intel: no data for " + h)
    return ModuleResult(findings=findings)


async def polar_intel(client: Client, seed: str) -> ModuleResult:
    """Polar Flow athlete profile: og:title."""
    h = _h(seed)
    if not h:
        return ModuleResult(skipped="polar_intel: no handle")
    findings: list[Finding] = []
    try:
        r = await client.get("https://flow.polar.com/" + h, headers=_UA)
        if r.status_code == 200:
            title = _strip(_og(r.text), " - Polar Flow")
            if title and title.lower() != h.lower():
                findings.append(Finding(
                    kind="account", source="polar_intel",
                    title="Polar Flow: " + title,
                    url="https://flow.polar.com/" + h,
                    snippet="Polar Flow athlete: " + title,
                    evidence="profile_page", tier=2,
                    data={"class": "account", "platform": "polar_flow", "value": h},
                ))
    except Exception:
        pass
    if not findings:
        return ModuleResult(error="polar_intel: no data for " + h)
    return ModuleResult(findings=findings)


async def wahoo_intel(client: Client, seed: str) -> ModuleResult:
    """Wahoo SYSTM community (Discourse JSON) user profile: name/username/post_count."""
    h = _h(seed)
    if not h:
        return ModuleResult(skipped="wahoo_intel: no handle")
    findings: list[Finding] = []
    try:
        r = await client.get(
            "https://community.wahoofitness.com/u/" + h + ".json",
            headers={"Accept": "application/json", **_UA},
        )
        if r.status_code == 200:
            d = r.json() or {}
            user = d.get("user") or {}
            username = user.get("username") or h
            name = user.get("name") or ""
            post_count = user.get("post_count") or 0
            if username:
                snippet = "Wahoo community: " + username
                if name:
                    snippet += " (" + name + ")"
                if post_count:
                    snippet += " — " + str(post_count) + " posts"
                findings.append(Finding(
                    kind="account", source="wahoo_intel",
                    title="Wahoo SYSTM: " + (name or username),
                    url="https://community.wahoofitness.com/u/" + username,
                    snippet=snippet,
                    evidence="profile_page", tier=1,
                    data={"class": "account", "platform": "wahoo_community",
                          "value": h, "display_name": username,
                          "real_name": name, "post_count": post_count},
                ))
    except Exception:
        pass
    if not findings:
        return ModuleResult(error="wahoo_intel: no data for " + h)
    return ModuleResult(findings=findings)


async def trainerroad_intel(client: Client, seed: str) -> ModuleResult:
    """TrainerRoad cycling athlete career profile: og:title."""
    h = _h(seed)
    if not h:
        return ModuleResult(skipped="trainerroad_intel: no handle")
    findings: list[Finding] = []
    try:
        r = await client.get(
            "https://www.trainerroad.com/app/athlete/" + h + "/career",
            headers=_UA,
        )
        if r.status_code == 200:
            title = _og(r.text)
            if title and title.lower() != h.lower():
                findings.append(Finding(
                    kind="account", source="trainerroad_intel",
                    title="TrainerRoad: " + title,
                    url="https://www.trainerroad.com/app/athlete/" + h + "/career",
                    snippet="TrainerRoad cyclist: " + title,
                    evidence="profile_page", tier=2,
                    data={"class": "account", "platform": "trainerroad", "value": h},
                ))
    except Exception:
        pass
    if not findings:
        return ModuleResult(error="trainerroad_intel: no data for " + h)
    return ModuleResult(findings=findings)


async def zwift_intel(client: Client, seed: str) -> ModuleResult:
    """Zwift forums (Discourse JSON) user profile: name/username/post_count."""
    h = _h(seed)
    if not h:
        return ModuleResult(skipped="zwift_intel: no handle")
    findings: list[Finding] = []
    try:
        r = await client.get(
            "https://forums.zwift.com/u/" + h + ".json",
            headers={"Accept": "application/json", **_UA},
        )
        if r.status_code == 200:
            d = r.json() or {}
            user = d.get("user") or {}
            username = user.get("username") or h
            name = user.get("name") or ""
            post_count = user.get("post_count") or 0
            if username:
                snippet = "Zwift forums: " + username
                if name:
                    snippet += " (" + name + ")"
                if post_count:
                    snippet += " — " + str(post_count) + " posts"
                findings.append(Finding(
                    kind="account", source="zwift_intel",
                    title="Zwift: " + (name or username),
                    url="https://forums.zwift.com/u/" + username,
                    snippet=snippet,
                    evidence="profile_page", tier=1,
                    data={"class": "account", "platform": "zwift_forums",
                          "value": h, "display_name": username,
                          "real_name": name, "post_count": post_count},
                ))
    except Exception:
        pass
    if not findings:
        return ModuleResult(error="zwift_intel: no data for " + h)
    return ModuleResult(findings=findings)


async def peloton_intel(client: Client, seed: str) -> ModuleResult:
    """Peloton community member profile: og:title."""
    h = _h(seed)
    if not h:
        return ModuleResult(skipped="peloton_intel: no handle")
    findings: list[Finding] = []
    try:
        r = await client.get(
            "https://members.onepeloton.com/members/" + h + "/overview",
            headers=_UA,
        )
        if r.status_code == 200:
            title = _strip(_og(r.text), " | Peloton")
            if title and title.lower() != h.lower():
                findings.append(Finding(
                    kind="account", source="peloton_intel",
                    title="Peloton: " + title,
                    url="https://members.onepeloton.com/members/" + h + "/overview",
                    snippet="Peloton member: " + title,
                    evidence="profile_page", tier=2,
                    data={"class": "account", "platform": "peloton", "value": h},
                ))
    except Exception:
        pass
    if not findings:
        return ModuleResult(error="peloton_intel: no data for " + h)
    return ModuleResult(findings=findings)


async def crossfit_intel(client: Client, seed: str) -> ModuleResult:
    """CrossFit Games athlete profile: og:title."""
    h = _h(seed)
    if not h:
        return ModuleResult(skipped="crossfit_intel: no handle")
    findings: list[Finding] = []
    try:
        r = await client.get("https://games.crossfit.com/athlete/" + h, headers=_UA)
        if r.status_code == 200:
            title = _strip(_og(r.text), " | CrossFit Games")
            if title and title.lower() != h.lower():
                findings.append(Finding(
                    kind="account", source="crossfit_intel",
                    title="CrossFit Games: " + title,
                    url="https://games.crossfit.com/athlete/" + h,
                    snippet="CrossFit Games athlete: " + title,
                    evidence="profile_page", tier=2,
                    data={"class": "account", "platform": "crossfit_games", "value": h},
                ))
    except Exception:
        pass
    if not findings:
        return ModuleResult(error="crossfit_intel: no data for " + h)
    return ModuleResult(findings=findings)


async def wodify_intel(client: Client, seed: str) -> ModuleResult:
    """Wodify CrossFit community athlete profile: og:title."""
    h = _h(seed)
    if not h:
        return ModuleResult(skipped="wodify_intel: no handle")
    findings: list[Finding] = []
    try:
        r = await client.get(
            "https://app.wodify.com/WodifyAthletesProfile/Index/" + h,
            headers=_UA,
        )
        if r.status_code == 200:
            title = _og(r.text)
            if title and title.lower() != h.lower():
                findings.append(Finding(
                    kind="account", source="wodify_intel",
                    title="Wodify: " + title,
                    url="https://app.wodify.com/WodifyAthletesProfile/Index/" + h,
                    snippet="Wodify athlete: " + title,
                    evidence="profile_page", tier=2,
                    data={"class": "account", "platform": "wodify", "value": h},
                ))
    except Exception:
        pass
    if not findings:
        return ModuleResult(error="wodify_intel: no data for " + h)
    return ModuleResult(findings=findings)


async def runkeeper_intel(client: Client, seed: str) -> ModuleResult:
    """Runkeeper running tracker user profile: og:title."""
    h = _h(seed)
    if not h:
        return ModuleResult(skipped="runkeeper_intel: no handle")
    findings: list[Finding] = []
    try:
        r = await client.get(
            "https://runkeeper.com/user/" + h + "/profile",
            headers=_UA,
        )
        if r.status_code == 200:
            title = _strip(_og(r.text), " | Runkeeper")
            if title and title.lower() != h.lower():
                findings.append(Finding(
                    kind="account", source="runkeeper_intel",
                    title="Runkeeper: " + title,
                    url="https://runkeeper.com/user/" + h + "/profile",
                    snippet="Runkeeper runner: " + title,
                    evidence="profile_page", tier=2,
                    data={"class": "account", "platform": "runkeeper", "value": h},
                ))
    except Exception:
        pass
    if not findings:
        return ModuleResult(error="runkeeper_intel: no data for " + h)
    return ModuleResult(findings=findings)


async def mapmyfitness_intel(client: Client, seed: str) -> ModuleResult:
    """MapMyFitness (Under Armour) athlete profile: og:title."""
    h = _h(seed)
    if not h:
        return ModuleResult(skipped="mapmyfitness_intel: no handle")
    findings: list[Finding] = []
    try:
        r = await client.get(
            "https://www.mapmyfitness.com/profile/" + h + "/",
            headers=_UA,
        )
        if r.status_code == 200:
            title = _strip(_og(r.text), " | MapMyFitness")
            if title and title.lower() != h.lower():
                findings.append(Finding(
                    kind="account", source="mapmyfitness_intel",
                    title="MapMyFitness: " + title,
                    url="https://www.mapmyfitness.com/profile/" + h + "/",
                    snippet="MapMyFitness athlete: " + title,
                    evidence="profile_page", tier=2,
                    data={"class": "account", "platform": "mapmyfitness", "value": h},
                ))
    except Exception:
        pass
    if not findings:
        return ModuleResult(error="mapmyfitness_intel: no data for " + h)
    return ModuleResult(findings=findings)


async def strava_intel_deep(client: Client, seed: str) -> ModuleResult:
    """Strava athlete profile (deep): og:title."""
    h = _h(seed)
    if not h:
        return ModuleResult(skipped="strava_intel_deep: no handle")
    findings: list[Finding] = []
    try:
        r = await client.get("https://www.strava.com/athletes/" + h, headers=_UA)
        if r.status_code == 200:
            title = _strip(_og(r.text), " | Strava")
            if title and title.lower() != h.lower():
                findings.append(Finding(
                    kind="account", source="strava_intel_deep",
                    title="Strava: " + title,
                    url="https://www.strava.com/athletes/" + h,
                    snippet="Strava athlete: " + title,
                    evidence="profile_page", tier=2,
                    data={"class": "account", "platform": "strava", "value": h},
                ))
    except Exception:
        pass
    if not findings:
        return ModuleResult(error="strava_intel_deep: no data for " + h)
    return ModuleResult(findings=findings)
