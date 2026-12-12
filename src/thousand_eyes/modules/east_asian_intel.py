"""East Asian (Japanese, Korean, Chinese) social and professional platform arms."""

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


async def niconico_intel(client: Client, seed: str) -> ModuleResult:
    """NicoNico Japanese video user profile."""
    h = _h(seed)
    url = f"https://www.nicovideo.jp/user/{h}"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _og(r.text)
        if not og:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="niconico_intel",
            title=f"NicoNico: {og}",
            url=url, snippet=f"NicoNico Japanese video: {og}",
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "niconico", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()


async def pixiv_intel(client: Client, seed: str) -> ModuleResult:
    """Pixiv Japanese art platform user profile."""
    h = _h(seed)
    url = f"https://www.pixiv.net/en/users/{h}"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _strip(_og(r.text), " - pixiv")
        if not og:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="pixiv_intel",
            title=f"Pixiv: {og}",
            url=url, snippet=f"Pixiv Japanese art: {og}",
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "pixiv", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()


async def booth_pm_intel(client: Client, seed: str) -> ModuleResult:
    """Booth.pm Japanese indie creator store profile."""
    h = _h(seed)
    url = f"https://{h}.booth.pm/"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _og(r.text)
        if not og:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="booth_pm_intel",
            title=f"Booth.pm: {og}",
            url=url, snippet=f"Booth.pm Japanese indie store: {og}",
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "booth_pm", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()


async def fantia_intel(client: Client, seed: str) -> ModuleResult:
    """Fantia Japanese creator support fanclub profile."""
    h = _h(seed)
    url = f"https://fantia.jp/fanclubs/{h}"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _og(r.text)
        if not og:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="fantia_intel",
            title=f"Fantia: {og}",
            url=url, snippet=f"Fantia Japanese creator: {og}",
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "fantia", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()


async def skeb_intel(client: Client, seed: str) -> ModuleResult:
    """Skeb.jp Japanese artist commission profile."""
    h = _h(seed)
    url = f"https://skeb.jp/@{h}"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _strip(_og(r.text), " | Skeb")
        if not og:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="skeb_intel",
            title=f"Skeb: {og}",
            url=url, snippet=f"Skeb.jp Japanese commission: {og}",
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "skeb", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()


async def marshmallow_qa_intel(client: Client, seed: str) -> ModuleResult:
    """Marshmallow.qa Japanese anonymous Q&A profile."""
    h = _h(seed)
    url = f"https://marshmallow-qa.com/{h}"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _og(r.text)
        if not og:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="marshmallow_qa_intel",
            title=f"Marshmallow QA: {og}",
            url=url, snippet=f"Marshmallow.qa anonymous Q&A: {og}",
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "marshmallow_qa", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()


async def naver_intel(client: Client, seed: str) -> ModuleResult:
    """Naver Korean portal blog search profile."""
    h = _h(seed)
    url = (
        f"https://section.blog.naver.com/BlogHome.naver"
        f"?directoryNo=0&currentPage=1&groupId=0&searchKeyword={h}"
    )
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _og(r.text)
        if not og:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="naver_intel",
            title=f"Naver: {og}",
            url=url, snippet=f"Naver Korean portal: {og}",
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "naver", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()


async def kakao_story_intel(client: Client, seed: str) -> ModuleResult:
    """Kakao Story Korean social network profile."""
    h = _h(seed)
    url = f"https://story.kakao.com/{h}"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _og(r.text)
        if not og:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="kakao_story_intel",
            title=f"Kakao Story: {og}",
            url=url, snippet=f"Kakao Story Korean social: {og}",
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "kakao_story", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()


async def weibo_cn_intel(client: Client, seed: str) -> ModuleResult:
    """Weibo Chinese microblog profile."""
    h = _h(seed)
    url = f"https://weibo.com/{h}"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _strip(_og(r.text), " 的微博")
        if not og:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="weibo_cn_intel",
            title=f"Weibo: {og}",
            url=url, snippet=f"Weibo Chinese microblog: {og}",
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "weibo_cn", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()


async def zhihu_cn_intel(client: Client, seed: str) -> ModuleResult:
    """Zhihu Chinese Q&A platform profile."""
    h = _h(seed)
    url = f"https://www.zhihu.com/people/{h}"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _og(r.text)
        if not og:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="zhihu_cn_intel",
            title=f"Zhihu: {og}",
            url=url, snippet=f"Zhihu Chinese Q&A: {og}",
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "zhihu_cn", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()


async def bilibili_space_intel(client: Client, seed: str) -> ModuleResult:
    """Bilibili Chinese video platform space."""
    h = _h(seed)
    url = f"https://space.bilibili.com/{h}"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _og(r.text)
        if not og:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="bilibili_space_intel",
            title=f"Bilibili: {og}",
            url=url, snippet=f"Bilibili Chinese video: {og}",
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "bilibili_space", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()


async def douyin_user_intel(client: Client, seed: str) -> ModuleResult:
    """Douyin (TikTok China) user profile."""
    h = _h(seed)
    url = f"https://www.douyin.com/user/{h}"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _og(r.text)
        if not og:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="douyin_user_intel",
            title=f"Douyin: {og}",
            url=url, snippet=f"Douyin (TikTok China): {og}",
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "douyin_user", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()


async def vtuber_wiki_intel(client: Client, seed: str) -> ModuleResult:
    """VTuber Wiki user info page."""
    h = _h(seed)
    url = f"https://www.wikidot.com/user:info/{h}"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _og(r.text)
        if not og:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="vtuber_wiki_intel",
            title=f"VTuber Wiki: {og}",
            url=url, snippet=f"VTuber Wiki user: {og}",
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "vtuber_wiki", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()


async def twitter_ja_intel(client: Client, seed: str) -> ModuleResult:
    """Twitter/X Japanese profile alias lookup."""
    h = _h(seed)
    url = f"https://twitter.com/{h}"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _strip(_og(r.text), " / Twitter", " / X")
        if not og:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="twitter_ja_intel",
            title=f"Twitter/X: {og}",
            url=url, snippet=f"Twitter/X Japanese profile: {og}",
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "twitter_ja", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()


async def line_at_intel(client: Client, seed: str) -> ModuleResult:
    """LINE Official account lookup."""
    h = _h(seed)
    url = f"https://line.me/en/page/{h}"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _strip(_og(r.text), " | LINE")
        if not og:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="line_at_intel",
            title=f"LINE: {og}",
            url=url, snippet=f"LINE Official account: {og}",
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "line", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()
