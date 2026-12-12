"""Security research, bug bounty, and CTF platform arms."""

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


async def hackerone_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """HackerOne bug bounty researcher profile (JSON API)."""
        h = _h(seed)
        r = await client.get(
            f"https://api.hackerone.com/v1/hackers/{h}",
            headers={"Accept": "application/json", **_UA}
        )
        if r.status_code == 200:
            d = r.json() or {}
            attrs = d.get("data", {}).get("attributes") or {}
            name = attrs.get("name") or h
            bio = (attrs.get("bio") or "")[:120]
            reputation = attrs.get("reputation") or 0
            rank = attrs.get("rank") or 0
            url = f"https://hackerone.com/{h}"
            snippet = f"HackerOne: {name}"
            if reputation:
                snippet += f" — rep {reputation}"
            if rank:
                snippet += f", rank #{rank}"
            return ModuleResult(findings=[Finding(
                kind="account", source="hackerone_intel",
                title=f"HackerOne: {name}",
                url=url, snippet=snippet,
                evidence="profile_page", tier=1,
                data={"class": "account", "platform": "hackerone", "value": h,
                      "url": url, "display_name": name,
                      "reputation": reputation, "rank": rank, "bio": bio},
            )])
        # Fallback to HTML
        url = f"https://hackerone.com/{h}"
        r2 = await client.get(url, headers=_UA)
        if r2.status_code != 200 or len(r2.text) < 500:
            return ModuleResult()
        og = _strip(_og(r2.text), " | HackerOne", " | Bug Bounty")
        if not og or og.lower() in ("hackerone", ""):
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="hackerone_intel",
            title=f"HackerOne: {og}",
            url=url, snippet=f"HackerOne: {og}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "hackerone", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()

async def bugcrowd_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Bugcrowd researcher profile."""
        h = _h(seed)
        url = f"https://bugcrowd.com/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _strip(_og(r.text), " | Bugcrowd", " - Bugcrowd")
        if not og or og.lower() in ("bugcrowd", ""):
            return ModuleResult()
        # Extract stats
        points_m = re.search(r'"points"\s*:\s*(\d+)', r.text)
        points = int(points_m.group(1)) if points_m else 0
        snippet = f"Bugcrowd: {og}"
        if points:
            snippet += f" — {points} points"
        return ModuleResult(findings=[Finding(
            kind="account", source="bugcrowd_intel",
            title=f"Bugcrowd: {og}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "bugcrowd", "value": h,
                  "url": url, "display_name": og, "points": points},
        )])
    except Exception:
        return ModuleResult()

async def intigriti_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Intigriti bug bounty researcher profile."""
        h = _h(seed)
        url = f"https://app.intigriti.com/profile/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _strip(_og(r.text), " | Intigriti", " - Intigriti")
        if not og or og.lower() in ("intigriti", ""):
            return ModuleResult()
        snippet = f"Intigriti: {og}"
        return ModuleResult(findings=[Finding(
            kind="account", source="intigriti_intel",
            title=f"Intigriti: {og}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "intigriti", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()

async def ctftime_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """CTFtime.org CTF team/user (JSON API)."""
        h = _h(seed)
        # Search teams by name
        r = await client.get(
            f"https://ctftime.org/api/v1/teams/?q={h}",
            headers={"Accept": "application/json", **_UA}
        )
        if r.status_code == 200:
            d = r.json() or {}
            teams = d if isinstance(d, list) else []
            if teams:
                team = teams[0]
                name = team.get("name") or h
                rating = team.get("rating") or {}
                country = team.get("country") or ""
                team_id = team.get("id") or ""
                url = f"https://ctftime.org/team/{team_id}" if team_id else f"https://ctftime.org/search/?q={h}"
                snippet = f"CTFtime: {name}"
                if country:
                    snippet += f" / {country}"
                return ModuleResult(findings=[Finding(
                    kind="account", source="ctftime_intel",
                    title=f"CTFtime: {name}",
                    url=url, snippet=snippet,
                    evidence="profile_page", tier=1,
                    data={"class": "account", "platform": "ctftime", "value": h,
                          "url": url, "display_name": name, "country": country},
                )])
        # Fallback HTML
        url2 = f"https://ctftime.org/search/?q={h}"
        r2 = await client.get(url2, headers=_UA)
        if r2.status_code != 200 or len(r2.text) < 500:
            return ModuleResult()
        og = _strip(_og(r2.text), " — CTFtime")
        if not og:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="ctftime_intel",
            title=f"CTFtime: {og}",
            url=url2, snippet=f"CTFtime: {og}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "ctftime", "value": h,
                  "url": url2, "display_name": og},
        )])
    except Exception:
        return ModuleResult()

async def vulnhub_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """VulnHub writeup author search."""
        h = _h(seed)
        url = f"https://www.vulnhub.com/?q={h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _strip(_og(r.text), " — VulnHub", " | VulnHub")
        if not og:
            return ModuleResult()
        snippet = f"VulnHub: {og}"
        return ModuleResult(findings=[Finding(
            kind="account", source="vulnhub_intel",
            title=f"VulnHub: {og}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "vulnhub", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()

async def exploit_db_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Exploit-DB author search (JSON API)."""
        h = _h(seed)
        r = await client.get(
            f"https://www.exploit-db.com/search?author={h}&type=&platform=&cve=&draw=1&columns[0][search][value]=&start=0&length=5&_=1",
            headers={"Accept": "application/json",
                     "X-Requested-With": "XMLHttpRequest", **_UA}
        )
        if r.status_code == 200:
            d = r.json() or {}
            records_total = d.get("recordsTotal") or 0
            if records_total and records_total > 0:
                url = f"https://www.exploit-db.com/search?author={h}"
                snippet = f"Exploit-DB: {h} — {records_total} exploit(s)"
                return ModuleResult(findings=[Finding(
                    kind="account", source="exploit_db_intel",
                    title=f"Exploit-DB: {h}",
                    url=url, snippet=snippet,
                    evidence="profile_page", tier=1,
                    data={"class": "account", "platform": "exploit_db", "value": h,
                          "url": url, "display_name": h, "count": records_total},
                )])
        return ModuleResult()
    except Exception:
        return ModuleResult()

async def shodan_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Shodan community profile."""
        h = _h(seed)
        url = f"https://account.shodan.io/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _strip(_og(r.text), " | Shodan", " - Shodan")
        if not og or og.lower() in ("shodan", "shodan community"):
            return ModuleResult()
        snippet = f"Shodan: {og}"
        return ModuleResult(findings=[Finding(
            kind="account", source="shodan_intel",
            title=f"Shodan: {og}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "shodan", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()

async def virustotal_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """VirusTotal community profile."""
        h = _h(seed)
        url = f"https://www.virustotal.com/gui/user/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _strip(_og(r.text), " - VirusTotal", " | VirusTotal")
        if not og or og.lower() in ("virustotal", ""):
            return ModuleResult()
        snippet = f"VirusTotal: {og}"
        return ModuleResult(findings=[Finding(
            kind="account", source="virustotal_intel",
            title=f"VirusTotal: {og}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "virustotal", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()

async def snyk_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Snyk security profile."""
        h = _h(seed)
        url = f"https://snyk.io/advisor/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _strip(_og(r.text), " | Snyk Advisor", " - Snyk")
        if not og or og.lower() in ("snyk", ""):
            return ModuleResult()
        snippet = f"Snyk: {og}"
        return ModuleResult(findings=[Finding(
            kind="account", source="snyk_intel",
            title=f"Snyk: {og}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "snyk", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()

async def securitytrails_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """SecurityTrails community / blog author."""
        h = _h(seed)
        url = f"https://securitytrails.com/blog/author/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _strip(_og(r.text), " | SecurityTrails Blog", " - SecurityTrails")
        if not og:
            return ModuleResult()
        snippet = f"SecurityTrails: {og}"
        return ModuleResult(findings=[Finding(
            kind="account", source="securitytrails_intel",
            title=f"SecurityTrails: {og}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "securitytrails", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()

async def pwnedlabs_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """PwnedLabs learning platform profile."""
        h = _h(seed)
        url = f"https://pwnedlabs.io/users/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _strip(_og(r.text), " | PwnedLabs", " - PwnedLabs")
        if not og:
            return ModuleResult()
        snippet = f"PwnedLabs: {og}"
        return ModuleResult(findings=[Finding(
            kind="account", source="pwnedlabs_intel",
            title=f"PwnedLabs: {og}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "pwnedlabs", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()

async def tryhackme_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """TryHackMe learning platform (JSON API)."""
        h = _h(seed)
        r = await client.get(
            f"https://tryhackme.com/api/user/exist?username={h}",
            headers={"Accept": "application/json", **_UA}
        )
        if r.status_code == 200:
            d = r.json() or {}
            if d.get("exists") or d.get("success"):
                url = f"https://tryhackme.com/p/{h}"
                # Get profile
                r2 = await client.get(
                    f"https://tryhackme.com/api/user/rank/{h}",
                    headers={"Accept": "application/json", **_UA}
                )
                rank = ""
                points = 0
                if r2.status_code == 200:
                    p = r2.json() or {}
                    rank = p.get("rank") or ""
                    points = p.get("points") or 0
                snippet = f"TryHackMe: {h}"
                if points:
                    snippet += f" — {points} points"
                if rank:
                    snippet += f", rank #{rank}"
                return ModuleResult(findings=[Finding(
                    kind="account", source="tryhackme_intel",
                    title=f"TryHackMe: {h}",
                    url=url, snippet=snippet,
                    evidence="profile_page", tier=1,
                    data={"class": "account", "platform": "tryhackme", "value": h,
                          "url": url, "display_name": h, "points": points, "rank": rank},
                )])
        return ModuleResult()
    except Exception:
        return ModuleResult()

async def hackthebox_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """HackTheBox profile search."""
        h = _h(seed)
        url = f"https://app.hackthebox.com/users/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _strip(_og(r.text), " | Hack The Box", " - Hack The Box")
        if not og or og.lower() in ("hack the box", "hackthebox", ""):
            return ModuleResult()
        snippet = f"HackTheBox: {og}"
        return ModuleResult(findings=[Finding(
            kind="account", source="hackthebox_intel",
            title=f"HackTheBox: {og}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "hackthebox", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()

async def root_me_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Root-Me.org CTF/security training profile."""
        h = _h(seed)
        url = f"https://www.root-me.org/{h}"
        r = await client.get(url, headers={"Accept-Language": "en", **_UA})
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _strip(_og(r.text), " | Root Me", " - Root Me")
        if not og:
            return ModuleResult()
        # Extract score
        score_m = re.search(r'(\d+)\s*points', r.text, re.I)
        score = int(score_m.group(1)) if score_m else 0
        snippet = f"Root-Me: {og}"
        if score:
            snippet += f" — {score} points"
        return ModuleResult(findings=[Finding(
            kind="account", source="root_me_intel",
            title=f"Root-Me: {og}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "root_me", "value": h,
                  "url": url, "display_name": og, "score": score},
        )])
    except Exception:
        return ModuleResult()

async def pwn_college_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """pwn.college security education profile."""
        h = _h(seed)
        url = f"https://pwn.college/hacker/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _strip(_og(r.text), " | pwn.college", " - pwn.college")
        if not og:
            return ModuleResult()
        snippet = f"pwn.college: {og}"
        return ModuleResult(findings=[Finding(
            kind="account", source="pwn_college_intel",
            title=f"pwn.college: {og}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "pwn_college", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()

