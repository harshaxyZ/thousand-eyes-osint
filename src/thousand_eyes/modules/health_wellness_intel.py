"""Health and wellness platform intelligence.

Fitness enthusiasts and wellness users expose real names through these platforms.

Sources:
  1.  Strava health profile
  2.  Fitbit community profile
  3.  Garmin Connect athlete profile
  4.  Samsung Health (no public profile; skip)
  5.  Apple Health (no public profile; skip)
  6.  MyFitnessPal public food diary
  7.  Cronometer food diary
  8.  Noom community profile
  9.  Headspace community profile
  10. Calm community profile
  11. Peloton JSON API
  12. Zwift athlete profile
  13. Fitocracy fitness community
  14. DailyMile running community
  15. SparkPeople fitness community
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _h(seed: str) -> str:
    """Return lowercase handle, stripping email domain if present."""
    s = seed.strip()
    return (s.split("@")[0] if "@" in s else s).lower()


def _og(html: str) -> str:
    """Extract og:title value from HTML."""
    m = re.search(
        r'<meta[^>]+property=["\']og:title["\'][^>]+content=["\']([^"\']+)["\']',
        html,
        re.IGNORECASE,
    )
    if not m:
        m = re.search(
            r'<meta[^>]+content=["\']([^"\']+)["\'][^>]+property=["\']og:title["\']',
            html,
            re.IGNORECASE,
        )
    return m.group(1).strip() if m else ""


def _strip(text: str, *suffixes: str) -> str:
    """Remove known platform suffixes from a title string."""
    out = text
    for suffix in suffixes:
        if out.lower().endswith(suffix.lower()):
            out = out[: -len(suffix)].strip()
    # Also strip common separators at the end
    return re.sub(r'[\s|–-]+$', '', out).strip()


# ---------------------------------------------------------------------------
# Arms
# ---------------------------------------------------------------------------

async def strava_health_intel(client: Client, seed: str) -> ModuleResult:
    """Strava fitness profile: real name + location."""
    h = _h(seed)
    if not h:
        return ModuleResult(skipped="strava_health_intel: no handle")

    findings: list[Finding] = []
    url = f"https://www.strava.com/athletes/{h}"
    try:
        r = await client.get(url, headers={"User-Agent": "Mozilla/5.0"})
        if r.status_code == 200 and len(r.text) > 500:
            title = _og(r.text)
            name = _strip(title, " | Strava", " - Strava")
            if name and name.lower() not in ("strava", ""):
                findings.append(Finding(
                    kind="identity", source="strava_health_intel",
                    title=f"Strava: @{h} → {name}",
                    url=url,
                    snippet=f"Strava fitness profile: {name}",
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "strava",
                          "value": h, "real_name": name, "url": url},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error=f"strava_health_intel: no data for @{h}")
    return ModuleResult(findings=findings)


async def fitbit_intel(client: Client, seed: str) -> ModuleResult:
    """Fitbit community profile."""
    h = _h(seed)
    if not h:
        return ModuleResult(skipped="fitbit_intel: no handle")

    findings: list[Finding] = []
    url = f"https://www.fitbit.com/user/{h}"
    try:
        r = await client.get(url, headers={"User-Agent": "Mozilla/5.0"})
        if r.status_code == 200 and len(r.text) > 500:
            title = _og(r.text)
            name = _strip(title, " | Fitbit", " - Fitbit")
            if name and name.lower() not in ("fitbit", ""):
                findings.append(Finding(
                    kind="identity", source="fitbit_intel",
                    title=f"Fitbit: @{h} → {name}",
                    url=url,
                    snippet=f"Fitbit community profile: {name}",
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "fitbit",
                          "value": h, "real_name": name, "url": url},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error=f"fitbit_intel: no data for @{h}")
    return ModuleResult(findings=findings)


async def garmin_connect_intel(client: Client, seed: str) -> ModuleResult:
    """Garmin Connect athlete profile (public)."""
    h = _h(seed)
    if not h:
        return ModuleResult(skipped="garmin_connect_intel: no handle")

    findings: list[Finding] = []
    url = f"https://connect.garmin.com/modern/profile/{h}"
    try:
        r = await client.get(url, headers={"User-Agent": "Mozilla/5.0"})
        if r.status_code == 200 and len(r.text) > 500:
            title = _og(r.text)
            name = _strip(title, " | Garmin Connect", " - Garmin Connect", " – Garmin Connect")
            if not name:
                # Try JSON embed
                m = re.search(r'"displayName"\s*:\s*"([^"]+)"', r.text)
                if m:
                    name = m.group(1).strip()
            if name and "garmin" not in name.lower():
                findings.append(Finding(
                    kind="identity", source="garmin_connect_intel",
                    title=f"Garmin Connect: @{h} → {name}",
                    url=url,
                    snippet=f"Garmin Connect athlete profile: {name}",
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "garmin_connect",
                          "value": h, "real_name": name, "url": url},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error=f"garmin_connect_intel: no data for @{h}")
    return ModuleResult(findings=findings)


async def myfitnesspal_deep_intel(client: Client, seed: str) -> ModuleResult:
    """MyFitnessPal public food diary and profile."""
    h = _h(seed)
    if not h:
        return ModuleResult(skipped="myfitnesspal_deep_intel: no handle")

    findings: list[Finding] = []

    # Try the food diary first
    diary_url = f"https://www.myfitnesspal.com/food/diary/{h}"
    try:
        r = await client.get(diary_url, headers={"User-Agent": "Mozilla/5.0"})
        if r.status_code == 200 and len(r.text) > 500:
            title = _og(r.text)
            name = _strip(title, "'s Food Diary - MyFitnessPal", " - MyFitnessPal", " | MyFitnessPal")
            name = re.sub(r"'s Food Diary$", "", name, flags=re.IGNORECASE).strip()
            if name and "myfitnesspal" not in name.lower():
                findings.append(Finding(
                    kind="identity", source="myfitnesspal_deep_intel",
                    title=f"MyFitnessPal: @{h} → {name}",
                    url=diary_url,
                    snippet=f"MyFitnessPal food diary: {name}",
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "myfitnesspal",
                          "value": h, "real_name": name, "url": diary_url},
                ))
    except Exception:
        pass

    # Try the profile page
    profile_url = f"https://www.myfitnesspal.com/profile/{h}"
    try:
        rp = await client.get(profile_url, headers={"User-Agent": "Mozilla/5.0"})
        if rp.status_code == 200 and len(rp.text) > 500:
            pt = _og(rp.text)
            pname = _strip(pt, " - MyFitnessPal", " | MyFitnessPal")
            if pname and "myfitnesspal" not in pname.lower() and not any(
                f.data.get("real_name", "").lower() == pname.lower() for f in findings
            ):
                findings.append(Finding(
                    kind="account", source="myfitnesspal_deep_intel",
                    title=f"MyFitnessPal profile: {h}",
                    url=profile_url,
                    snippet=f"MyFitnessPal: {pname}",
                    evidence="page_check", tier=1,
                    data={"class": "account", "platform": "myfitnesspal",
                          "value": h, "display_name": pname, "url": profile_url},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error=f"myfitnesspal_deep_intel: no data for @{h}")
    return ModuleResult(findings=findings)


async def cronometer_deep_intel(client: Client, seed: str) -> ModuleResult:
    """Cronometer food diary profile."""
    h = _h(seed)
    if not h:
        return ModuleResult(skipped="cronometer_deep_intel: no handle")

    findings: list[Finding] = []
    url = f"https://cronometer.com/user/{h}"
    try:
        r = await client.get(url, headers={"User-Agent": "Mozilla/5.0"})
        if r.status_code == 200 and len(r.text) > 500:
            title = _og(r.text)
            name = _strip(title, " | Cronometer", " - Cronometer")
            if name and "cronometer" not in name.lower():
                findings.append(Finding(
                    kind="account", source="cronometer_deep_intel",
                    title=f"Cronometer: @{h}",
                    url=url,
                    snippet=f"Cronometer food diary: {name}",
                    evidence="page_check", tier=1,
                    data={"class": "account", "platform": "cronometer",
                          "value": h, "display_name": name, "url": url},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error=f"cronometer_deep_intel: no data for @{h}")
    return ModuleResult(findings=findings)


async def noom_intel(client: Client, seed: str) -> ModuleResult:
    """Noom wellness community profile."""
    h = _h(seed)
    if not h:
        return ModuleResult(skipped="noom_intel: no handle")

    findings: list[Finding] = []
    url = f"https://www.noom.com/members/{h}"
    try:
        r = await client.get(url, headers={"User-Agent": "Mozilla/5.0"})
        if r.status_code == 200 and len(r.text) > 500:
            title = _og(r.text)
            name = _strip(title, " | Noom", " - Noom")
            if name and "noom" not in name.lower() and h in r.text.lower():
                findings.append(Finding(
                    kind="account", source="noom_intel",
                    title=f"Noom: @{h}",
                    url=url,
                    snippet=f"Noom wellness profile: {name}",
                    evidence="page_check", tier=2,
                    data={"class": "account", "platform": "noom",
                          "value": h, "display_name": name, "url": url},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error=f"noom_intel: no data for @{h}")
    return ModuleResult(findings=findings)


async def headspace_intel(client: Client, seed: str) -> ModuleResult:
    """Headspace community / meditation profile."""
    h = _h(seed)
    if not h:
        return ModuleResult(skipped="headspace_intel: no handle")

    findings: list[Finding] = []
    url = f"https://www.headspace.com/profiles/{h}"
    try:
        r = await client.get(url, headers={"User-Agent": "Mozilla/5.0"})
        if r.status_code == 200 and len(r.text) > 500:
            title = _og(r.text)
            name = _strip(title, " | Headspace", " - Headspace")
            if name and "headspace" not in name.lower():
                findings.append(Finding(
                    kind="account", source="headspace_intel",
                    title=f"Headspace: @{h}",
                    url=url,
                    snippet=f"Headspace mindfulness profile: {name}",
                    evidence="page_check", tier=2,
                    data={"class": "account", "platform": "headspace",
                          "value": h, "display_name": name, "url": url},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error=f"headspace_intel: no data for @{h}")
    return ModuleResult(findings=findings)


async def calm_intel(client: Client, seed: str) -> ModuleResult:
    """Calm wellness community profile."""
    h = _h(seed)
    if not h:
        return ModuleResult(skipped="calm_intel: no handle")

    findings: list[Finding] = []
    url = f"https://www.calm.com/profile/{h}"
    try:
        r = await client.get(url, headers={"User-Agent": "Mozilla/5.0"})
        if r.status_code == 200 and len(r.text) > 500:
            title = _og(r.text)
            name = _strip(title, " | Calm", " - Calm")
            if name and "calm" not in name.lower():
                findings.append(Finding(
                    kind="account", source="calm_intel",
                    title=f"Calm: @{h}",
                    url=url,
                    snippet=f"Calm meditation profile: {name}",
                    evidence="page_check", tier=2,
                    data={"class": "account", "platform": "calm",
                          "value": h, "display_name": name, "url": url},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error=f"calm_intel: no data for @{h}")
    return ModuleResult(findings=findings)


async def peloton_intel(client: Client, seed: str) -> ModuleResult:
    """Peloton leaderboard / member profile via JSON API."""
    h = _h(seed)
    if not h:
        return ModuleResult(skipped="peloton_intel: no handle")

    findings: list[Finding] = []
    api_url = f"https://api.onepeloton.com/api/user/{h}/overview"
    try:
        r = await client.get(api_url, headers={
            "User-Agent": "Mozilla/5.0",
            "Accept": "application/json",
        })
        if r.status_code == 200:
            try:
                data = r.json()
            except Exception:
                data = {}
            profile_url = f"https://www.onepeloton.com/profile/{h}"
            user = data.get("profile") or data.get("user") or data
            username = (user.get("username") or user.get("display_name") or
                        user.get("name") or "")
            location = user.get("location") or ""
            if username:
                snippet = f"Peloton: username={username}"
                if location:
                    snippet += f", location={location}"
                findings.append(Finding(
                    kind="identity", source="peloton_intel",
                    title=f"Peloton: @{h} → {username}",
                    url=profile_url,
                    snippet=snippet,
                    evidence="api_keyed", tier=1,
                    data={"class": "identity", "platform": "peloton",
                          "value": h, "display_name": username,
                          "location": location, "url": profile_url},
                ))
    except Exception:
        pass

    # Fallback: scrape profile page
    if not findings:
        try:
            profile_url = f"https://www.onepeloton.com/profile/{h}"
            r2 = await client.get(profile_url, headers={"User-Agent": "Mozilla/5.0"})
            if r2.status_code == 200 and len(r2.text) > 500:
                title = _og(r2.text)
                name = _strip(title, " | Peloton", " - Peloton")
                if name and "peloton" not in name.lower():
                    findings.append(Finding(
                        kind="account", source="peloton_intel",
                        title=f"Peloton: @{h}",
                        url=profile_url,
                        snippet=f"Peloton profile: {name}",
                        evidence="page_check", tier=1,
                        data={"class": "account", "platform": "peloton",
                              "value": h, "display_name": name, "url": profile_url},
                    ))
        except Exception:
            pass

    if not findings:
        return ModuleResult(error=f"peloton_intel: no data for @{h}")
    return ModuleResult(findings=findings)


async def zwift_intel(client: Client, seed: str) -> ModuleResult:
    """Zwift virtual cycling athlete profile."""
    h = _h(seed)
    if not h:
        return ModuleResult(skipped="zwift_intel: no handle")

    findings: list[Finding] = []
    url = f"https://www.zwift.com/athlete/{h}"
    try:
        r = await client.get(url, headers={"User-Agent": "Mozilla/5.0"})
        if r.status_code == 200 and len(r.text) > 500:
            title = _og(r.text)
            name = _strip(title, " | Zwift", " - Zwift", " – Zwift")
            if name and "zwift" not in name.lower():
                findings.append(Finding(
                    kind="identity", source="zwift_intel",
                    title=f"Zwift: @{h} → {name}",
                    url=url,
                    snippet=f"Zwift athlete profile: {name}",
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "zwift",
                          "value": h, "real_name": name, "url": url},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error=f"zwift_intel: no data for @{h}")
    return ModuleResult(findings=findings)


async def fitocracy_intel(client: Client, seed: str) -> ModuleResult:
    """Fitocracy fitness community profile."""
    h = _h(seed)
    if not h:
        return ModuleResult(skipped="fitocracy_intel: no handle")

    findings: list[Finding] = []
    url = f"https://www.fitocracy.com/profile/{h}/"
    try:
        r = await client.get(url, headers={"User-Agent": "Mozilla/5.0"})
        if r.status_code == 200 and len(r.text) > 500:
            title = _og(r.text)
            name = _strip(title, " | Fitocracy", " - Fitocracy")
            if not name:
                m = re.search(r'<title>([^<]+)</title>', r.text, re.IGNORECASE)
                if m:
                    name = _strip(m.group(1).strip(), " | Fitocracy", " - Fitocracy")
            if name and "fitocracy" not in name.lower() and h in r.text.lower():
                findings.append(Finding(
                    kind="account", source="fitocracy_intel",
                    title=f"Fitocracy: @{h}",
                    url=url,
                    snippet=f"Fitocracy fitness community: {name}",
                    evidence="page_check", tier=2,
                    data={"class": "account", "platform": "fitocracy",
                          "value": h, "display_name": name, "url": url},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error=f"fitocracy_intel: no data for @{h}")
    return ModuleResult(findings=findings)


async def dailymile_intel(client: Client, seed: str) -> ModuleResult:
    """DailyMile running/exercise community profile."""
    h = _h(seed)
    if not h:
        return ModuleResult(skipped="dailymile_intel: no handle")

    findings: list[Finding] = []
    url = f"https://www.dailymile.com/people/{h}"
    try:
        r = await client.get(url, headers={"User-Agent": "Mozilla/5.0"})
        if r.status_code == 200 and len(r.text) > 500:
            title = _og(r.text)
            name = _strip(title, " | DailyMile", " - DailyMile", " on DailyMile")
            if not name:
                m = re.search(r'<title>([^<]+)</title>', r.text, re.IGNORECASE)
                if m:
                    name = _strip(m.group(1).strip(), " | DailyMile", " - DailyMile",
                                  " on DailyMile")
            if name and "dailymile" not in name.lower():
                findings.append(Finding(
                    kind="identity", source="dailymile_intel",
                    title=f"DailyMile: @{h} → {name}",
                    url=url,
                    snippet=f"DailyMile running community: {name}",
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "dailymile",
                          "value": h, "real_name": name, "url": url},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error=f"dailymile_intel: no data for @{h}")
    return ModuleResult(findings=findings)


async def sparkpeople_intel(client: Client, seed: str) -> ModuleResult:
    """SparkPeople fitness/diet community profile."""
    h = _h(seed)
    if not h:
        return ModuleResult(skipped="sparkpeople_intel: no handle")

    findings: list[Finding] = []
    url = f"https://www.sparkpeople.com/mypage.asp?id={h}"
    try:
        r = await client.get(url, headers={"User-Agent": "Mozilla/5.0"})
        if r.status_code == 200 and len(r.text) > 500:
            title = _og(r.text)
            name = _strip(title, "'s SparkPage", " | SparkPeople", " - SparkPeople")
            name = re.sub(r"'s SparkPage$", "", name, flags=re.IGNORECASE).strip()
            if name and "sparkpeople" not in name.lower():
                findings.append(Finding(
                    kind="identity", source="sparkpeople_intel",
                    title=f"SparkPeople: @{h} → {name}",
                    url=url,
                    snippet=f"SparkPeople fitness community: {name}",
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "sparkpeople",
                          "value": h, "real_name": name, "url": url},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error=f"sparkpeople_intel: no data for @{h}")
    return ModuleResult(findings=findings)


async def health_wellness_intel(client: Client, seed: str) -> ModuleResult:
    """Health & wellness platform sweep: Strava, Fitbit, Garmin, MFP, Peloton, Zwift, etc."""
    h = _h(seed)
    if not h:
        return ModuleResult(skipped="health_wellness_intel: no handle")

    findings: list[Finding] = []

    # Run all sub-arms and aggregate
    for arm_fn in (
        strava_health_intel,
        fitbit_intel,
        garmin_connect_intel,
        myfitnesspal_deep_intel,
        cronometer_deep_intel,
        peloton_intel,
        zwift_intel,
        dailymile_intel,
        sparkpeople_intel,
    ):
        try:
            result = await arm_fn(client, seed)
            if result.findings:
                findings.extend(result.findings)
        except Exception:
            pass

    if not findings:
        return ModuleResult(error=f"health_wellness_intel: no data for @{h}")
    return ModuleResult(findings=findings)
