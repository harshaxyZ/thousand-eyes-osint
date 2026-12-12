"""Content creator platform arms – 15 arms."""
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


async def creator_economy_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    findings = []
    for platform, url in [
        ("Gumroad", f"https://gumroad.com/{h}"),
        ("Ko-fi", f"https://ko-fi.com/{h}"),
    ]:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            continue
        title = _og(r.text)
        title = _strip(title, f" | {platform}", f" - {platform}")
        if not title:
            continue
        findings.append(Finding(
            kind="account", source="creator_economy_intel",
            title=f"{platform}: {h}",
            url=url,
            snippet=f"{platform} creator profile: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": platform.lower(), "value": h,
                  "url": url, "display_name": title},
        ))
    return ModuleResult(findings=findings) if findings else ModuleResult()

async def gumroad_intel(client: Client, seed: str) -> ModuleResult:
    try:
        h = _h(seed)
        url = f"https://gumroad.com/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _og(r.text)
        title = _strip(title, " | Gumroad", " - Gumroad")
        if not title:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="gumroad_intel",
            title=f"Gumroad: {h}",
            url=url,
            snippet=f"Gumroad creator: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "gumroad", "value": h,
                  "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()

async def stan_store_intel(client: Client, seed: str) -> ModuleResult:
    try:
        h = _h(seed)
        url = f"https://stan.store/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _og(r.text)
        title = _strip(title, " | Stan Store", " - Stan Store", " | Stan")
        if not title:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="stan_store_intel",
            title=f"Stan Store: {h}",
            url=url,
            snippet=f"Stan Store creator: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "stan_store", "value": h,
                  "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()

async def fourthwall_intel(client: Client, seed: str) -> ModuleResult:
    try:
        h = _h(seed)
        url = f"https://{h}.fourthwall.com"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _og(r.text)
        if not title or "fourthwall" not in r.text.lower():
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="fourthwall_intel",
            title=f"Fourthwall: {h}",
            url=url,
            snippet=f"Fourthwall creator store: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "fourthwall", "value": h,
                  "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()

async def whop_intel(client: Client, seed: str) -> ModuleResult:
    try:
        h = _h(seed)
        url = f"https://whop.com/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _og(r.text)
        title = _strip(title, " | Whop", " - Whop")
        if not title:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="whop_intel",
            title=f"Whop: {h}",
            url=url,
            snippet=f"Whop creator marketplace: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "whop", "value": h,
                  "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()

async def circle_so_intel(client: Client, seed: str) -> ModuleResult:
    try:
        h = _h(seed)
        url = f"https://circle.so/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _og(r.text)
        title = _strip(title, " | Circle", " - Circle")
        if not title:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="circle_so_intel",
            title=f"Circle.so: {h}",
            url=url,
            snippet=f"Circle community: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "circle_so", "value": h,
                  "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()

async def kajabi_intel(client: Client, seed: str) -> ModuleResult:
    try:
        h = _h(seed)
        url = f"https://{h}.kajabi.com"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _og(r.text)
        if not title or "kajabi" not in r.text.lower():
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="kajabi_intel",
            title=f"Kajabi: {h}",
            url=url,
            snippet=f"Kajabi course creator: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "kajabi", "value": h,
                  "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()

async def teachable_intel(client: Client, seed: str) -> ModuleResult:
    try:
        h = _h(seed)
        url = f"https://{h}.teachable.com"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _og(r.text)
        if not title or "teachable" not in r.text.lower():
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="teachable_intel",
            title=f"Teachable: {h}",
            url=url,
            snippet=f"Teachable course creator: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "teachable", "value": h,
                  "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()

async def thinkific_intel(client: Client, seed: str) -> ModuleResult:
    try:
        h = _h(seed)
        url = f"https://{h}.thinkific.com"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _og(r.text)
        if not title or "thinkific" not in r.text.lower():
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="thinkific_intel",
            title=f"Thinkific: {h}",
            url=url,
            snippet=f"Thinkific course creator: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "thinkific", "value": h,
                  "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()

async def podia_intel(client: Client, seed: str) -> ModuleResult:
    try:
        h = _h(seed)
        url = f"https://{h}.podia.com"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _og(r.text)
        if not title or "podia" not in r.text.lower():
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="podia_intel",
            title=f"Podia: {h}",
            url=url,
            snippet=f"Podia creator site: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "podia", "value": h,
                  "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()

async def mighty_networks_intel(client: Client, seed: str) -> ModuleResult:
    try:
        h = _h(seed)
        url = f"https://{h}.mn.co"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _og(r.text)
        if not title or ("mighty" not in r.text.lower() and "mn.co" not in r.text.lower()):
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="mighty_networks_intel",
            title=f"Mighty Networks: {h}",
            url=url,
            snippet=f"Mighty Networks community: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "mighty_networks", "value": h,
                  "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()

async def discourse_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    url = f"https://meta.discourse.org/u/{h}.json"
    r = await client.get(url, headers=_UA)
    if r.status_code != 200:
        return ModuleResult()
    try:
        data = r.json()
    except Exception:
        return ModuleResult()
    user = data.get("user", {})
    name = user.get("name") or user.get("username", "")
    if not name:
        return ModuleResult()
    profile_url = f"https://meta.discourse.org/u/{h}"
    return ModuleResult(findings=[Finding(
        kind="account", source="discourse_intel",
        title=f"Discourse Meta: {h}",
        url=profile_url,
        snippet=f"Discourse Meta forum user: {name}",
        evidence="api_response", tier=1,
        data={"class": "account", "platform": "discourse", "value": h,
              "url": profile_url, "display_name": name},
    )])

async def substack_deep_intel(client: Client, seed: str) -> ModuleResult:
    try:
        h = _h(seed)
        url = f"https://{h}.substack.com"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _og(r.text)
        title = _strip(title, " | Substack", " - Substack")
        if not title or "substack" not in r.text.lower():
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="substack_deep_intel",
            title=f"Substack (deep): {h}",
            url=url,
            snippet=f"Substack newsletter: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "substack", "value": h,
                  "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()

async def ghost_deep_intel(client: Client, seed: str) -> ModuleResult:
    try:
        h = _h(seed)
        url = f"https://{h}.ghost.io"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _og(r.text)
        if not title or "ghost" not in r.text.lower():
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="ghost_deep_intel",
            title=f"Ghost (deep): {h}",
            url=url,
            snippet=f"Ghost blog/newsletter: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "ghost", "value": h,
                  "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()

async def beehiiv_deep_intel(client: Client, seed: str) -> ModuleResult:
    try:
        h = _h(seed)
        url = f"https://{h}.beehiiv.com"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _og(r.text)
        title = _strip(title, " | beehiiv", " - beehiiv")
        if not title or "beehiiv" not in r.text.lower():
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="beehiiv_deep_intel",
            title=f"Beehiiv (deep): {h}",
            url=url,
            snippet=f"Beehiiv newsletter: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "beehiiv", "value": h,
                  "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()

