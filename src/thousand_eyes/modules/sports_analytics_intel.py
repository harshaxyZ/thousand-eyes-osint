"""Sports analytics and fitness tracking platform intelligence.

Covers performance-focused platforms where athletes and competitors
share segment data, training logs, power metrics, and results:
  Strava Segments, VeloViewer, Zwift, TrainingPeaks, FinalSurge,
  Garmin Connect, Suunto Movescount, Sports Tracker, Golf Genius,
  Chess.com tournaments, Lichess JSON, ESPN Fan Profile.
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


async def sports_analytics_intel(client: Client, seed: str) -> ModuleResult:
    """Sports analytics intel: Strava segments, VeloViewer, Zwift, TrainingPeaks,
    FinalSurge, Garmin Connect, Suunto Movescount, Sports Tracker,
    Golf Genius, Chess.com tournaments, Lichess, ESPN fan profile."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="sports_analytics_intel: no handle")

    findings: list[Finding] = []
    UA = {"User-Agent": "Mozilla/5.0"}

    # 1. Strava Segments / athlete profile
    try:
        url = f"https://www.strava.com/athletes/{handle}"
        r = await client.get(url, headers=UA)
        if r.status_code == 200:
            html = r.text
            m = re.search(r'<meta property="og:title" content="([^"]+)"', html)
            title = m.group(1) if m else ""
            if title and handle.lower() not in title.lower()[:6]:
                findings.append(Finding(
                    kind="account", source="sports_analytics_intel",
                    title=f"Strava athlete: {title}",
                    url=url,
                    snippet=f"Strava profile og:title={title[:80]}",
                    evidence="profile_page", tier=1,
                    data={"class": "account", "platform": "strava_athlete",
                          "value": handle, "url": url},
                ))
    except Exception:
        pass

    # 2. VeloViewer cycling power analytics
    try:
        url = f"https://www.veloviewer.com/athletes/{handle}"
        r = await client.get(url, headers=UA)
        if r.status_code == 200:
            html = r.text
            m = re.search(r'<meta property="og:title" content="([^"]+)"', html)
            title = m.group(1) if m else ""
            if title and "VeloViewer" in html:
                findings.append(Finding(
                    kind="account", source="sports_analytics_intel",
                    title=f"VeloViewer: {title or handle}",
                    url=url,
                    snippet=f"VeloViewer cycling analytics profile",
                    evidence="profile_page", tier=1,
                    data={"class": "account", "platform": "veloviewer",
                          "value": handle, "url": url},
                ))
    except Exception:
        pass

    # 3. Zwift cycling/running
    try:
        url = f"https://www.zwift.com/athlete/{handle}"
        r = await client.get(url, headers=UA)
        if r.status_code == 200:
            html = r.text
            m = re.search(r'<meta property="og:title" content="([^"]+)"', html)
            title = m.group(1) if m else ""
            if title and ("zwift" in html.lower()):
                findings.append(Finding(
                    kind="account", source="sports_analytics_intel",
                    title=f"Zwift: {title or handle}",
                    url=url,
                    snippet=f"Zwift athlete profile og:title={title[:80]}",
                    evidence="profile_page", tier=1,
                    data={"class": "account", "platform": "zwift",
                          "value": handle, "url": url},
                ))
    except Exception:
        pass

    # 4. TrainingPeaks
    try:
        url = f"https://www.trainingpeaks.com/athlete/{handle}"
        r = await client.get(url, headers=UA)
        if r.status_code == 200:
            html = r.text
            m = re.search(r'<meta property="og:title" content="([^"]+)"', html)
            title = m.group(1) if m else ""
            if title and "trainingpeaks" in html.lower():
                findings.append(Finding(
                    kind="account", source="sports_analytics_intel",
                    title=f"TrainingPeaks: {title or handle}",
                    url=url,
                    snippet=f"TrainingPeaks athlete og:title={title[:80]}",
                    evidence="profile_page", tier=1,
                    data={"class": "account", "platform": "trainingpeaks",
                          "value": handle, "url": url},
                ))
    except Exception:
        pass

    # 5. FinalSurge
    try:
        url = f"https://www.finalsurge.com/u/{handle}"
        r = await client.get(url, headers=UA)
        if r.status_code == 200:
            html = r.text
            m = re.search(r'<meta property="og:title" content="([^"]+)"', html)
            title = m.group(1) if m else ""
            if title and "finalsurge" in html.lower():
                findings.append(Finding(
                    kind="account", source="sports_analytics_intel",
                    title=f"FinalSurge: {title or handle}",
                    url=url,
                    snippet=f"FinalSurge training log profile",
                    evidence="profile_page", tier=1,
                    data={"class": "account", "platform": "finalsurge",
                          "value": handle, "url": url},
                ))
    except Exception:
        pass

    # 6. Garmin Connect
    try:
        url = f"https://connect.garmin.com/modern/profile/{handle}"
        r = await client.get(url, headers=UA)
        if r.status_code == 200:
            html = r.text
            m = re.search(r'<meta property="og:title" content="([^"]+)"', html)
            title = m.group(1) if m else ""
            if title and "garmin" in html.lower():
                findings.append(Finding(
                    kind="account", source="sports_analytics_intel",
                    title=f"Garmin Connect: {title or handle}",
                    url=url,
                    snippet=f"Garmin Connect activity profile",
                    evidence="profile_page", tier=1,
                    data={"class": "account", "platform": "garmin_connect",
                          "value": handle, "url": url},
                ))
    except Exception:
        pass

    # 7. Suunto Movescount
    try:
        url = f"https://www.movescount.com/members/{handle}"
        r = await client.get(url, headers=UA)
        if r.status_code == 200:
            html = r.text
            m = re.search(r'<meta property="og:title" content="([^"]+)"', html)
            title = m.group(1) if m else ""
            if title and "movescount" in html.lower():
                findings.append(Finding(
                    kind="account", source="sports_analytics_intel",
                    title=f"Suunto Movescount: {title or handle}",
                    url=url,
                    snippet=f"Suunto Movescount sports log",
                    evidence="profile_page", tier=1,
                    data={"class": "account", "platform": "suunto_movescount",
                          "value": handle, "url": url},
                ))
    except Exception:
        pass

    # 8. Sports Tracker
    try:
        url = f"https://www.sports-tracker.com/athlete/{handle}"
        r = await client.get(url, headers=UA)
        if r.status_code == 200:
            html = r.text
            m = re.search(r'<meta property="og:title" content="([^"]+)"', html)
            title = m.group(1) if m else ""
            if title and "sports-tracker" in html.lower():
                findings.append(Finding(
                    kind="account", source="sports_analytics_intel",
                    title=f"Sports Tracker: {title or handle}",
                    url=url,
                    snippet=f"Sports Tracker athlete profile",
                    evidence="profile_page", tier=1,
                    data={"class": "account", "platform": "sports_tracker",
                          "value": handle, "url": url},
                ))
    except Exception:
        pass

    # 9. Golf Genius (golfgenius.com)
    try:
        url = f"https://app.golfgenius.com/pages/{handle}"
        r = await client.get(url, headers=UA)
        if r.status_code == 200:
            html = r.text
            m = re.search(r'<meta property="og:title" content="([^"]+)"', html)
            title = m.group(1) if m else ""
            if title and "golf" in html.lower():
                findings.append(Finding(
                    kind="account", source="sports_analytics_intel",
                    title=f"Golf Genius: {title or handle}",
                    url=url,
                    snippet=f"Golf Genius tournament profile",
                    evidence="profile_page", tier=1,
                    data={"class": "account", "platform": "golf_genius",
                          "value": handle, "url": url},
                ))
    except Exception:
        pass

    # 10. Chess.com tournaments page
    try:
        url = f"https://www.chess.com/member/{handle}/tournaments"
        r = await client.get(url, headers=UA)
        if r.status_code == 200:
            html = r.text
            m = re.search(r'<meta property="og:title" content="([^"]+)"', html)
            title = m.group(1) if m else ""
            if title and "chess.com" in html.lower():
                findings.append(Finding(
                    kind="account", source="sports_analytics_intel",
                    title=f"Chess.com tournaments: {title or handle}",
                    url=url,
                    snippet=f"Chess.com tournament history og:title={title[:80]}",
                    evidence="profile_page", tier=1,
                    data={"class": "account", "platform": "chess_com_tournaments",
                          "value": handle, "url": url},
                ))
    except Exception:
        pass

    # 11. Lichess.org via JSON API
    try:
        api_url = f"https://lichess.org/api/user/{handle}"
        r = await client.get(api_url, headers={**UA, "Accept": "application/json"})
        if r.status_code == 200:
            try:
                data = r.json()
                username = data.get("username", "")
                profile = data.get("profile", {})
                realname = profile.get("realName", "")
                country = profile.get("country", "")
                bio = profile.get("bio", "")
                perfs = data.get("perfs", {})
                # Get highest rated discipline
                best_perf = ""
                best_rating = 0
                for discipline, perf_data in perfs.items():
                    rating = perf_data.get("rating", 0)
                    if rating > best_rating:
                        best_rating = rating
                        best_perf = discipline
                profile_url = f"https://lichess.org/@/{handle}"
                if username:
                    findings.append(Finding(
                        kind="account", source="sports_analytics_intel",
                        title=f"Lichess: {username}" + (f" | {realname}" if realname else "")
                              + (f" | {best_perf} {best_rating}" if best_perf else ""),
                        url=profile_url,
                        snippet=f"Lichess username={username} realname={realname} country={country} bio={bio[:60]}",
                        evidence="api_check", tier=1,
                        data={"class": "account", "platform": "lichess",
                              "value": username, "url": profile_url},
                    ))
                    if realname:
                        findings.append(Finding(
                            kind="identity", source="sports_analytics_intel",
                            title=f"Lichess real name: {realname}",
                            url=profile_url,
                            snippet=f"Lichess profile realname={realname}",
                            evidence="api_check", tier=1,
                            data={"class": "name", "value": realname},
                        ))
            except Exception:
                pass
    except Exception:
        pass

    # 12. ESPN Fan Profile
    try:
        url = f"https://www.espn.com/fan/{handle}"
        r = await client.get(url, headers=UA)
        if r.status_code == 200:
            html = r.text
            m = re.search(r'<meta property="og:title" content="([^"]+)"', html)
            title = m.group(1) if m else ""
            if title and "espn" in html.lower():
                findings.append(Finding(
                    kind="account", source="sports_analytics_intel",
                    title=f"ESPN Fan: {title or handle}",
                    url=url,
                    snippet=f"ESPN fan profile og:title={title[:80]}",
                    evidence="profile_page", tier=1,
                    data={"class": "account", "platform": "espn_fan",
                          "value": handle, "url": url},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(skipped="sports_analytics_intel: no profiles found")
    return ModuleResult(findings=findings)
