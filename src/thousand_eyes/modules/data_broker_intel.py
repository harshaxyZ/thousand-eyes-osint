"""Data broker and people-search opt-out registry arms.

Checks people-search engines and data broker opt-out portals
to show what data aggregators hold — strictly passive reads.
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


async def pipl_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Pipl people search (public search page, no API key)."""
        h = _h(seed)
        if "@" in seed:
            url = f"https://pipl.com/search/?q={seed}&l=&sloc=&in=5"
            query = seed
        else:
            query = h.replace("-", " ").replace("_", " ")
            url = f"https://pipl.com/search/?q={query}&l=&sloc=&in=1"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        # Pipl returns result count
        count_m = re.search(r'(\d+)\s+(?:matches?|results?|profiles?)', r.text, re.I)
        if not count_m:
            return ModuleResult()
        count = int(count_m.group(1))
        if count == 0:
            return ModuleResult()
        snippet = f"Pipl people search: {count} matches for '{query}'"
        return ModuleResult(findings=[Finding(
            kind="breach", source="pipl_intel",
            title=f"Pipl data broker: {h}",
            url=url,
            snippet=snippet,
            evidence="public_records", tier=2,
            data={"class": "data_broker", "platform": "pipl", "value": h,
                  "url": url, "count": count},
        )])
    except Exception:
        return ModuleResult()

async def spokeo_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Spokeo people aggregator search."""
        h = _h(seed)
        if "@" in seed:
            url = f"https://www.spokeo.com/email-search/results/{seed}"
        else:
            query = h.replace("-", " ").replace("_", " ")
            url = f"https://www.spokeo.com/{query.replace(' ', '-')}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        # Look for result count
        count_m = re.search(r'(\d+)\s+(?:results?|records?|matches?|profiles?)', r.text, re.I)
        if not count_m:
            return ModuleResult()
        count = int(count_m.group(1))
        if count == 0:
            return ModuleResult()
        snippet = f"Spokeo data broker: {count} records found"
        return ModuleResult(findings=[Finding(
            kind="breach", source="spokeo_intel",
            title=f"Spokeo: {h}",
            url=url,
            snippet=snippet,
            evidence="public_records", tier=2,
            data={"class": "data_broker", "platform": "spokeo", "value": h,
                  "url": url, "count": count},
        )])
    except Exception:
        return ModuleResult()

async def whitepages_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Whitepages people search."""
        h = _h(seed)
        if "@" in seed:
            url = f"https://www.whitepages.com/email/{seed}"
        else:
            query = h.replace("-", " ").replace("_", " ")
            url = f"https://www.whitepages.com/name/{query.replace(' ', '-')}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        count_m = re.search(r'(\d+)\s+(?:results?|matches?|listings?)', r.text, re.I)
        if not count_m:
            return ModuleResult()
        count = int(count_m.group(1))
        if count == 0:
            return ModuleResult()
        snippet = f"Whitepages: {count} listings"
        return ModuleResult(findings=[Finding(
            kind="breach", source="whitepages_intel",
            title=f"Whitepages: {h}",
            url=url,
            snippet=snippet,
            evidence="public_records", tier=2,
            data={"class": "data_broker", "platform": "whitepages", "value": h,
                  "url": url, "count": count},
        )])
    except Exception:
        return ModuleResult()

async def intelius_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Intelius people search."""
        h = _h(seed)
        query = h.replace("-", " ").replace("_", " ")
        url = f"https://intelius.com/people/{query.replace(' ', '-')}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        count_m = re.search(r'(\d+)\s+(?:results?|matches?|records?)', r.text, re.I)
        if not count_m:
            return ModuleResult()
        count = int(count_m.group(1))
        if count == 0:
            return ModuleResult()
        snippet = f"Intelius: {count} records for '{query}'"
        return ModuleResult(findings=[Finding(
            kind="breach", source="intelius_intel",
            title=f"Intelius: {h}",
            url=url,
            snippet=snippet,
            evidence="public_records", tier=2,
            data={"class": "data_broker", "platform": "intelius", "value": h,
                  "url": url, "count": count},
        )])
    except Exception:
        return ModuleResult()

async def peekyou_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """PeekYou username aggregator (checks social handles)."""
        h = _h(seed)
        url = f"https://www.peekyou.com/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " | PeekYou", " - PeekYou")
        if not title or "peekyou" in title.lower() or "not found" in r.text.lower():
            return ModuleResult()
        # Extract social network count
        social_count_m = re.search(r'(\d+)\s+social\s+network', r.text, re.I)
        snippet = f"PeekYou profile: {title}"
        if social_count_m:
            snippet += f" — {social_count_m.group(1)} social networks"
        return ModuleResult(findings=[Finding(
            kind="account", source="peekyou_intel",
            title=f"PeekYou: {h}",
            url=url,
            snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "peekyou", "value": h,
                  "url": url, "display_name": title,
                  "real_name": title if " " in title else ""},
        )])
    except Exception:
        return ModuleResult()

async def radaris_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Radaris people search aggregator."""
        h = _h(seed)
        if "@" in seed:
            url = f"https://radaris.com/~{seed.split('@')[0]}"
        else:
            query = h.replace("-", " ").replace("_", " ")
            url = f"https://radaris.com/p/{query.replace(' ', '/')}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " - Radaris", " | Radaris")
        if not title or "radaris" in title.lower():
            return ModuleResult()
        snippet = f"Radaris people search: {title}"
        return ModuleResult(findings=[Finding(
            kind="breach", source="radaris_intel",
            title=f"Radaris: {h}",
            url=url,
            snippet=snippet,
            evidence="public_records", tier=2,
            data={"class": "data_broker", "platform": "radaris", "value": h,
                  "url": url, "display_name": title,
                  "real_name": title if " " in title else ""},
        )])
    except Exception:
        return ModuleResult()

async def beenverified_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """BeenVerified public records search."""
        h = _h(seed)
        if "@" in seed:
            url = f"https://www.beenverified.com/email-search/{seed}/"
        else:
            query = h.replace("-", " ").replace("_", " ")
            url = f"https://www.beenverified.com/people/{query.replace(' ', '-')}-1/"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        count_m = re.search(r'(\d+)\s+(?:results?|matches?|records?)', r.text, re.I)
        if not count_m:
            return ModuleResult()
        count = int(count_m.group(1))
        if count == 0:
            return ModuleResult()
        snippet = f"BeenVerified: {count} public records"
        return ModuleResult(findings=[Finding(
            kind="breach", source="beenverified_intel",
            title=f"BeenVerified: {h}",
            url=url,
            snippet=snippet,
            evidence="public_records", tier=2,
            data={"class": "data_broker", "platform": "beenverified", "value": h,
                  "url": url, "count": count},
        )])
    except Exception:
        return ModuleResult()

async def truepeoplesearch_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """TruePeopleSearch free people search."""
        h = _h(seed)
        query = h.replace("-", " ").replace("_", " ")
        url = f"https://www.truepeoplesearch.com/results?name={query.replace(' ', '+')}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        count_m = re.search(r'(\d+)\s+(?:results?|records?|people)', r.text, re.I)
        if not count_m:
            return ModuleResult()
        count = int(count_m.group(1))
        if count == 0:
            return ModuleResult()
        snippet = f"TruePeopleSearch: {count} people records"
        return ModuleResult(findings=[Finding(
            kind="breach", source="truepeoplesearch_intel",
            title=f"TruePeopleSearch: {h}",
            url=url,
            snippet=snippet,
            evidence="public_records", tier=2,
            data={"class": "data_broker", "platform": "truepeoplesearch", "value": h,
                  "url": url, "count": count},
        )])
    except Exception:
        return ModuleResult()

