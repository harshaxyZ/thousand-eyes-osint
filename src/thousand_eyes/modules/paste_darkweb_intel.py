"""Paste site and dark web mention intelligence arms.

Checks public paste aggregators for mentions of email/handle.
No .onion access — clearnet mirrors and aggregators only.
"""

from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult

_UA = {"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36"}


def _h(seed: str) -> str:
    return seed.split("@")[0].lower() if "@" in seed else seed.lower()


async def psbdmp_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """psbdmp.ws paste search — public paste site aggregator."""
        h = _h(seed)
        query = seed if "@" in seed else h
        r = await client.get(
            f"https://psbdmp.ws/api/search/{query}",
            headers={"Accept": "application/json", **_UA}
        )
        if r.status_code != 200:
            return ModuleResult()
        d = r.json() or {}
        items = d.get("data") or d if isinstance(d, list) else []
        if not items:
            return ModuleResult()
        findings = []
        for item in items[:5]:
            paste_id = item.get("id") or item.get("key") or ""
            if not paste_id:
                continue
            paste_url = f"https://pastebin.com/{paste_id}"
            snippet = (item.get("text") or "")[:120]
            findings.append(Finding(
                kind="breach", source="psbdmp_intel",
                title=f"Paste mention: {paste_id}",
                url=paste_url,
                snippet=f"Found in paste: {snippet}",
                evidence="paste_site", tier=2,
                data={"class": "paste", "platform": "pastebin",
                      "value": paste_id, "url": paste_url},
            ))
        return ModuleResult(findings=findings)
    except Exception:
        return ModuleResult()

async def pastebin_public_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Pastebin public user paste archive."""
        h = _h(seed)
        url = f"https://pastebin.com/u/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        # Look for paste count indicator
        count_m = re.search(r"(\d+)\s+(?:public\s+)?pastes?", r.text, re.I)
        if not count_m:
            # Check if page shows any pastes
            if "No pastes" in r.text or "hasn't uploaded" in r.text.lower():
                return ModuleResult()
        # Try to get display name from og:title
        og_m = re.search(r'<meta[^>]+property=["\']og:title["\'][^>]+content=["\']([^"\']+)["\']', r.text, re.I)
        display = og_m.group(1) if og_m else h
        display = re.sub(r"\s*[\-\|]\s*Pastebin.*$", "", display, flags=re.I).strip()
        count = count_m.group(1) if count_m else "some"
        return ModuleResult(findings=[Finding(
            kind="account", source="pastebin_public_intel",
            title=f"Pastebin: {h}",
            url=url,
            snippet=f"Pastebin user with {count} public pastes: {display}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "pastebin", "value": h,
                  "url": url, "display_name": display},
        )])
    except Exception:
        return ModuleResult()

async def ghostbin_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Ghostbin paste site user profile check."""
        h = _h(seed)
        url = f"https://ghostbin.co/user/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        if "not found" in r.text.lower() or "doesn't exist" in r.text.lower():
            return ModuleResult()
        og_m = re.search(r'<meta[^>]+property=["\']og:title["\'][^>]+content=["\']([^"\']+)["\']', r.text, re.I)
        display = og_m.group(1) if og_m else h
        display = re.sub(r"\s*[\-\|]\s*Ghostbin.*$", "", display, flags=re.I).strip()
        return ModuleResult(findings=[Finding(
            kind="account", source="ghostbin_intel",
            title=f"Ghostbin: {h}",
            url=url,
            snippet=f"Ghostbin paste user: {display}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "ghostbin", "value": h,
                  "url": url, "display_name": display},
        )])
    except Exception:
        return ModuleResult()

async def rentry_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Rentry.co Markdown paste check."""
        h = _h(seed)
        url = f"https://rentry.co/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 200:
            return ModuleResult()
        if "this entry does not exist" in r.text.lower():
            return ModuleResult()
        og_m = re.search(r'<meta[^>]+property=["\']og:title["\'][^>]+content=["\']([^"\']+)["\']', r.text, re.I)
        display = og_m.group(1) if og_m else h
        return ModuleResult(findings=[Finding(
            kind="account", source="rentry_intel",
            title=f"Rentry: {h}",
            url=url,
            snippet=f"Rentry paste/page: {display[:80]}",
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "rentry", "value": h,
                  "url": url, "display_name": display},
        )])
    except Exception:
        return ModuleResult()

async def github_gist_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """GitHub Gist user gist archive."""
        h = _h(seed)
        r = await client.get(
            f"https://api.github.com/users/{h}/gists?per_page=5",
            headers={"Accept": "application/json", "User-Agent": "thousand-eyes-osint"}
        )
        if r.status_code != 200:
            return ModuleResult()
        gists = r.json() or []
        if not gists:
            return ModuleResult()
        url = f"https://gist.github.com/{h}"
        # Get display name from first gist owner
        owner = gists[0].get("owner") or {}
        display = owner.get("login") or h
        files = sum(len(g.get("files", {})) for g in gists[:5])
        snippet = f"GitHub Gist: {display} has {len(gists)}+ public gists"
        if files:
            snippet += f" ({files} files)"
        return ModuleResult(findings=[Finding(
            kind="account", source="github_gist_intel",
            title=f"GitHub Gist: {h}",
            url=url,
            snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "github_gist", "value": h,
                  "url": url, "display_name": display},
        )])
    except Exception:
        return ModuleResult()

async def hastebin_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Hastebin / TopTal hastebin paste mention search."""
        h = _h(seed)
        # Hastebin doesn't have user profiles — check if handle matches a known paste ID
        if not re.match(r"^[a-z]{8,12}$", h):
            return ModuleResult(skipped="hastebin_intel: handle format doesn't match paste ID pattern")
        url = f"https://hastebin.com/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 100:
            return ModuleResult()
        if "not found" in r.text.lower():
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="hastebin_intel",
            title=f"Hastebin: {h}",
            url=url,
            snippet=f"Hastebin paste found with ID matching handle: {h}",
            evidence="profile_page", tier=3,
            data={"class": "paste", "platform": "hastebin", "value": h, "url": url},
        )])
    except Exception:
        return ModuleResult()

