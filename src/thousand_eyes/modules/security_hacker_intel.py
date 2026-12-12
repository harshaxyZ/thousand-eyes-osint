"""Security research and hacker community platform arms.

Covers CTF, bug bounty, security conference, and hacker community profiles.
All passive — public APIs and profile pages only.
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
        html, re.I
    )
    return (m.group(1) or m.group(2) or "").strip() if m else ""


def _strip(title: str, *suffixes) -> str:
    for suf in suffixes:
        title = re.sub(re.escape(suf) + r"$", "", title, flags=re.I).strip()
    return title


async def hackerone_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """HackerOne bug bounty researcher profile (public JSON API)."""
        h = _h(seed)
        r = await client.get(
            f"https://api.hackerone.com/v1/hackers/{h}/profile",
            headers={"Accept": "application/json", **_UA}
        )
        if r.status_code == 404:
            return ModuleResult()
        if r.status_code == 200:
            d = r.json() or {}
            name = d.get("data", {}).get("attributes", {}).get("username") or h
            url = f"https://hackerone.com/{h}"
            return ModuleResult(findings=[Finding(
                kind="account", source="hackerone_intel",
                title=f"HackerOne: {h}",
                url=url,
                snippet=f"HackerOne security researcher: {name}",
                evidence="profile_page", tier=1,
                data={"class": "account", "platform": "hackerone", "value": h,
                      "url": url, "display_name": name},
            )])
        # Fall back to HTML profile page
        r2 = await client.get(f"https://hackerone.com/{h}", headers=_UA)
        if r2.status_code != 200 or len(r2.text) < 500:
            return ModuleResult()
        title = _strip(_og(r2.text), " | HackerOne", " - HackerOne")
        if not title or title.lower() in ("hackerone", ""):
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="hackerone_intel",
            title=f"HackerOne: {h}",
            url=f"https://hackerone.com/{h}",
            snippet=f"HackerOne security researcher: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "hackerone", "value": h,
                  "url": f"https://hackerone.com/{h}", "display_name": title},
        )])
    except Exception:
        return ModuleResult()

async def bugcrowd_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Bugcrowd bug bounty researcher profile."""
        h = _h(seed)
        url = f"https://bugcrowd.com/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " | Bugcrowd", " - Bugcrowd")
        if not title or title.lower() in ("bugcrowd", ""):
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="bugcrowd_intel",
            title=f"Bugcrowd: {h}",
            url=url,
            snippet=f"Bugcrowd security researcher: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "bugcrowd", "value": h,
                  "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()

async def intigriti_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Intigriti European bug bounty platform profile."""
        h = _h(seed)
        url = f"https://app.intigriti.com/researcher/profile/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " | Intigriti", " - Intigriti")
        if not title or title.lower() in ("intigriti", ""):
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="intigriti_intel",
            title=f"Intigriti: {h}",
            url=url,
            snippet=f"Intigriti bug bounty researcher: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "intigriti", "value": h,
                  "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()

async def ctftime_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """CTFtime Capture The Flag team/player profile (JSON API)."""
        h = _h(seed)
        r = await client.get(
            f"https://ctftime.org/api/v1/teams/?name={h}",
            headers={"Accept": "application/json"}
        )
        if r.status_code != 200:
            return ModuleResult()
        teams = r.json() or []
        if not teams:
            return ModuleResult()
        # Find exact name match
        team = None
        for t in teams[:5]:
            if str(t.get("name", "")).lower() == h.lower() or \
               str(t.get("name", "")).lower().replace(" ", "") == h.lower():
                team = t
                break
        if not team:
            team = teams[0]
        name = team.get("name") or h
        team_id = team.get("id")
        country = team.get("country") or ""
        url = f"https://ctftime.org/team/{team_id}" if team_id else f"https://ctftime.org/teams/top/"
        snippet = f"CTFtime team: {name}"
        if country:
            snippet += f" ({country})"
        return ModuleResult(findings=[Finding(
            kind="account", source="ctftime_intel",
            title=f"CTFtime: {name}",
            url=url,
            snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "ctftime", "value": str(team_id or h),
                  "url": url, "display_name": name},
        )])
    except Exception:
        return ModuleResult()

async def vulnhub_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """VulnHub offensive security resource contributor profile."""
        h = _h(seed)
        url = f"https://www.vulnhub.com/author/{h}/"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " | VulnHub", " - VulnHub")
        if not title or title.lower() in ("vulnhub", ""):
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="vulnhub_intel",
            title=f"VulnHub: {h}",
            url=url,
            snippet=f"VulnHub security researcher: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "vulnhub", "value": h,
                  "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()

async def exploit_db_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Exploit-DB security researcher author page."""
        h = _h(seed)
        url = f"https://www.exploit-db.com/author/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " | Exploit Database", " - Exploit-DB")
        if not title or title.lower() in ("exploit-db", "exploit database", ""):
            return ModuleResult()
        exploits_m = re.search(r"(\d+)\s+exploits?", r.text, re.I)
        snippet = f"Exploit-DB author: {title}"
        if exploits_m:
            snippet += f" — {exploits_m.group(1)} exploits published"
        return ModuleResult(findings=[Finding(
            kind="account", source="exploit_db_intel",
            title=f"Exploit-DB: {h}",
            url=url,
            snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "exploit_db", "value": h,
                  "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()

async def securitytrails_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """SecurityTrails public asset profile for a domain/IP handle."""
        h = _h(seed)
        # Only makes sense for domain-like handles
        if not re.match(r"^[a-z0-9][a-z0-9\-]*(\.[a-z]{2,})+$", h):
            return ModuleResult(skipped="securitytrails_intel: not a domain handle")
        url = f"https://securitytrails.com/domain/{h}/dns"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " — SecurityTrails", " | SecurityTrails")
        if not title or title.lower() in ("securitytrails", ""):
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="securitytrails_intel",
            title=f"SecurityTrails: {h}",
            url=url,
            snippet=f"SecurityTrails DNS/domain history: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "securitytrails", "value": h,
                  "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()

async def shodan_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Shodan.io user profile (public search engine member page)."""
        h = _h(seed)
        url = f"https://www.shodan.io/user/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " | Shodan", " - Shodan")
        if not title or title.lower() in ("shodan", "shodan.io", ""):
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="shodan_intel",
            title=f"Shodan: {h}",
            url=url,
            snippet=f"Shodan security scanner member: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "shodan", "value": h,
                  "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()

