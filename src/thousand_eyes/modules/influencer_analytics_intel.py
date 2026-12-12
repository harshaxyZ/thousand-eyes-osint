"""Influencer analytics platform arms – 15 arms."""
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


async def socialblade_intel(client: Client, seed: str) -> ModuleResult:
    try:
        h = _h(seed)
        url = f"https://socialblade.com/youtube/user/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _og(r.text)
        title = _strip(title, " - Social Blade", " | Social Blade")
        if not title or h not in title.lower() and "social blade" not in r.text.lower():
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="socialblade_intel",
            title=f"Social Blade YouTube: {h}",
            url=url,
            snippet=f"Social Blade profile: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "socialblade", "value": h,
                  "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()

async def socialblade_twitter_intel(client: Client, seed: str) -> ModuleResult:
    try:
        h = _h(seed)
        url = f"https://socialblade.com/twitter/user/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        if "socialblade" not in r.text.lower():
            return ModuleResult()
        title = _og(r.text)
        title = _strip(title, " - Social Blade", " | Social Blade")
        if not title:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="socialblade_twitter_intel",
            title=f"Social Blade Twitter: {h}",
            url=url,
            snippet=f"Social Blade Twitter stats: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "socialblade_twitter", "value": h,
                  "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()

async def socialblade_instagram_intel(client: Client, seed: str) -> ModuleResult:
    try:
        h = _h(seed)
        url = f"https://socialblade.com/instagram/user/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _og(r.text)
        title = _strip(title, " - Social Blade", " | Social Blade")
        if not title or "instagram" not in r.text.lower():
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="socialblade_instagram_intel",
            title=f"Social Blade Instagram: {h}",
            url=url,
            snippet=f"Social Blade Instagram stats: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "socialblade_instagram", "value": h,
                  "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()

async def socialblade_tiktok_intel(client: Client, seed: str) -> ModuleResult:
    try:
        h = _h(seed)
        url = f"https://socialblade.com/tiktok/user/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _og(r.text)
        title = _strip(title, " - Social Blade", " | Social Blade")
        if not title or "tiktok" not in r.text.lower():
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="socialblade_tiktok_intel",
            title=f"Social Blade TikTok: {h}",
            url=url,
            snippet=f"Social Blade TikTok stats: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "socialblade_tiktok", "value": h,
                  "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()

async def hypeauditor_intel(client: Client, seed: str) -> ModuleResult:
    try:
        h = _h(seed)
        url = f"https://hypeauditor.com/instagram/{h}/"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _og(r.text)
        title = _strip(title, " — HypeAuditor", " - HypeAuditor")
        if not title:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="hypeauditor_intel",
            title=f"HypeAuditor: {h}",
            url=url,
            snippet=f"HypeAuditor influencer profile: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "hypeauditor", "value": h,
                  "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()

async def not_just_analytics_intel(client: Client, seed: str) -> ModuleResult:
    try:
        h = _h(seed)
        url = f"https://www.notjustanalytics.com/twitter/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _og(r.text)
        title = _strip(title, " - Not Just Analytics", " | Not Just Analytics")
        if not title:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="not_just_analytics_intel",
            title=f"Not Just Analytics: {h}",
            url=url,
            snippet=f"Twitter analytics profile: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "not_just_analytics", "value": h,
                  "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()

async def influencermarketinghub_intel(client: Client, seed: str) -> ModuleResult:
    try:
        h = _h(seed)
        url = f"https://influencermarketinghub.com/influencer/{h}/"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _og(r.text)
        title = _strip(title, " - Influencer Marketing Hub", " | Influencer Marketing Hub")
        if not title:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="influencermarketinghub_intel",
            title=f"Influencer Marketing Hub: {h}",
            url=url,
            snippet=f"Influencer profile: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "influencermarketinghub", "value": h,
                  "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()

async def klear_intel(client: Client, seed: str) -> ModuleResult:
    try:
        h = _h(seed)
        url = f"https://klear.com/profile/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _og(r.text)
        title = _strip(title, " | Klear", " - Klear")
        if not title:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="klear_intel",
            title=f"Klear: {h}",
            url=url,
            snippet=f"Klear influencer profile: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "klear", "value": h,
                  "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()

async def traackr_intel(client: Client, seed: str) -> ModuleResult:
    try:
        h = _h(seed)
        url = f"https://app.traackr.com/influencers/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _og(r.text)
        title = _strip(title, " | Traackr", " - Traackr")
        if not title:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="traackr_intel",
            title=f"Traackr: {h}",
            url=url,
            snippet=f"Traackr influencer profile: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "traackr", "value": h,
                  "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()

async def modash_intel(client: Client, seed: str) -> ModuleResult:
    try:
        h = _h(seed)
        url = f"https://www.modash.io/find-influencers/instagram/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _og(r.text)
        title = _strip(title, " | Modash", " - Modash")
        if not title:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="modash_intel",
            title=f"Modash: {h}",
            url=url,
            snippet=f"Modash influencer profile: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "modash", "value": h,
                  "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()

async def phlanx_intel(client: Client, seed: str) -> ModuleResult:
    try:
        h = _h(seed)
        url = f"https://phlanx.com/engagement-calculator/instagram/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _og(r.text)
        title = _strip(title, " | Phlanx", " - Phlanx")
        if not title:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="phlanx_intel",
            title=f"Phlanx: {h}",
            url=url,
            snippet=f"Phlanx influencer engagement: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "phlanx", "value": h,
                  "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()

async def followerwonk_intel(client: Client, seed: str) -> ModuleResult:
    try:
        h = _h(seed)
        url = f"https://followerwonk.com/analyze/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _og(r.text)
        title = _strip(title, " | Followerwonk", " - Followerwonk")
        if not title:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="followerwonk_intel",
            title=f"Followerwonk: {h}",
            url=url,
            snippet=f"Followerwonk Twitter analytics: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "followerwonk", "value": h,
                  "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()

async def tweetreach_intel(client: Client, seed: str) -> ModuleResult:
    try:
        h = _h(seed)
        url = f"https://tweetreach.com/reports/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _og(r.text)
        title = _strip(title, " - TweetReach", " | TweetReach")
        if not title:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="tweetreach_intel",
            title=f"TweetReach: {h}",
            url=url,
            snippet=f"TweetReach analytics: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "tweetreach", "value": h,
                  "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()

async def mention_intel(client: Client, seed: str) -> ModuleResult:
    try:
        h = _h(seed)
        url = f"https://mention.com/en/influencer/{h}/"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _og(r.text)
        title = _strip(title, " | Mention", " - Mention")
        if not title:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="mention_intel",
            title=f"Mention.com: {h}",
            url=url,
            snippet=f"Mention.com profile: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "mention", "value": h,
                  "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()

async def brand24_intel(client: Client, seed: str) -> ModuleResult:
    try:
        h = _h(seed)
        url = f"https://brand24.com/influencer/{h}/"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _og(r.text)
        title = _strip(title, " | Brand24", " - Brand24")
        if not title:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="brand24_intel",
            title=f"Brand24: {h}",
            url=url,
            snippet=f"Brand24 influencer profile: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "brand24", "value": h,
                  "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()

