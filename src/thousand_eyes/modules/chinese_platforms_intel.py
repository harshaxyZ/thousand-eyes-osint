"""Chinese and East Asian platform intelligence — 15 arms.

Covers Chinese social media, Korean platforms, and Japanese SNS that hold
significant user populations and can expose real names, follower counts,
and cross-platform identity signals.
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
        title = re.sub(r"\s*[|–-]\s*" + re.escape(suf) + r"$", "", title, flags=re.I).strip()
    return title


# ---------------------------------------------------------------------------
# 1. weibo_deep_intel — Sina Weibo
# ---------------------------------------------------------------------------
async def weibo_deep_intel(client: Client, seed: str) -> ModuleResult:
    """Sina Weibo Chinese microblogging platform profile check."""
    h = _h(seed)
    if not h:
        return ModuleResult()
    url = f"https://weibo.com/{h}"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), "的微博", "微博", "Weibo")
        if not title or title.lower() == h.lower():
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="weibo_deep_intel",
            title=f"Weibo: {h} ({title})",
            url=url,
            snippet=f"Weibo Chinese social: handle={h} display={title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "weibo", "value": h,
                  "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()


# ---------------------------------------------------------------------------
# 2. wechat_intel — WeChat public account
# ---------------------------------------------------------------------------
async def wechat_intel(client: Client, seed: str) -> ModuleResult:
    """WeChat public account search via Sogou WeChat search."""
    h = _h(seed)
    if not h:
        return ModuleResult()
    url = f"https://weixin.sogou.com/weixin?type=1&query={h}"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        # Extract first result title
        title_m = re.search(r'<h3[^>]*>\s*<a[^>]*>([^<]+)</a>', r.text, re.I)
        if not title_m:
            return ModuleResult()
        title = title_m.group(1).strip()
        if not title or title.lower() == h.lower():
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="wechat_intel",
            title=f"WeChat public: {h} ({title})",
            url=url,
            snippet=f"WeChat public account: query={h} first_result={title}",
            evidence="search_result", tier=2,
            data={"class": "account", "platform": "wechat", "value": h,
                  "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()


# ---------------------------------------------------------------------------
# 3. bilibili_intel — Bilibili video (JSON API, keyless)
# ---------------------------------------------------------------------------
async def bilibili_intel(client: Client, seed: str) -> ModuleResult:
    """Bilibili video platform (China): profile via JSON API (keyless)."""
    h = _h(seed)
    if not h:
        return ModuleResult()
    # Bilibili user search API (public, keyless)
    search_url = f"https://api.bilibili.com/x/web-interface/search/type?search_type=bili_user&keyword={h}"
    profile_url = f"https://space.bilibili.com/{h}"
    try:
        r = await client.get(search_url, headers=_UA)
        if r.status_code != 200:
            return ModuleResult()
        data = r.json() if r.text else {}
        result_list = (data.get("data") or {}).get("result") or []
        if not result_list:
            return ModuleResult()
        first = result_list[0]
        name = first.get("uname") or first.get("mid") or ""
        mid = str(first.get("mid") or "")
        if not name:
            return ModuleResult()
        actual_url = f"https://space.bilibili.com/{mid}" if mid else profile_url
        return ModuleResult(findings=[Finding(
            kind="account", source="bilibili_intel",
            title=f"Bilibili: {h} ({name})",
            url=actual_url,
            snippet=f"Bilibili video: query={h} uname={name} mid={mid}",
            evidence="api_check", tier=1,
            data={"class": "account", "platform": "bilibili", "value": h,
                  "url": actual_url, "display_name": name, "uid": mid},
        )])
    except Exception:
        return ModuleResult()


# ---------------------------------------------------------------------------
# 4. douyin_intel — Douyin (Chinese TikTok)
# ---------------------------------------------------------------------------
async def douyin_intel(client: Client, seed: str) -> ModuleResult:
    """Douyin short video (Chinese TikTok) profile check."""
    h = _h(seed)
    if not h:
        return ModuleResult()
    url = f"https://www.douyin.com/user/{h}"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), "的抖音", "抖音", "Douyin")
        if not title or title.lower() == h.lower():
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="douyin_intel",
            title=f"Douyin: @{h} ({title})",
            url=url,
            snippet=f"Douyin (Chinese TikTok): handle={h} display={title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "douyin", "value": h,
                  "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()


# ---------------------------------------------------------------------------
# 5. zhihu_intel — Zhihu (Chinese Quora)
# ---------------------------------------------------------------------------
async def zhihu_intel(client: Client, seed: str) -> ModuleResult:
    """Zhihu Q&A platform (China) profile check."""
    h = _h(seed)
    if not h:
        return ModuleResult()
    url = f"https://www.zhihu.com/people/{h}"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), "- 知乎", "知乎", "Zhihu")
        if not title or title.lower() == h.lower():
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="zhihu_intel",
            title=f"Zhihu: @{h} ({title})",
            url=url,
            snippet=f"Zhihu Q&A: handle={h} display={title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "zhihu", "value": h,
                  "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()


# ---------------------------------------------------------------------------
# 6. tiktok_global_intel — TikTok international profile search
# ---------------------------------------------------------------------------
async def tiktok_global_intel(client: Client, seed: str) -> ModuleResult:
    """TikTok global profile check via oEmbed."""
    h = _h(seed)
    if not h:
        return ModuleResult()
    url = f"https://www.tiktok.com/@{h}"
    try:
        r = await client.get(
            f"https://www.tiktok.com/oembed?url=https://www.tiktok.com/@{h}",
            headers=_UA,
        )
        if r.status_code != 200:
            return ModuleResult()
        data = r.json() if r.text else {}
        name = data.get("author_name") or ""
        if not name:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="tiktok_global_intel",
            title=f"TikTok global: @{h} ({name})",
            url=url,
            snippet=f"TikTok international: handle={h} display_name={name}",
            evidence="api_check", tier=1,
            data={"class": "account", "platform": "tiktok_global", "value": h,
                  "url": url, "display_name": name},
        )])
    except Exception:
        return ModuleResult()


# ---------------------------------------------------------------------------
# 7. xhs_intel — Xiaohongshu / Little Red Book (RED)
# ---------------------------------------------------------------------------
async def xhs_intel(client: Client, seed: str) -> ModuleResult:
    """Xiaohongshu (Little Red Book / RED) profile check."""
    h = _h(seed)
    if not h:
        return ModuleResult()
    url = f"https://www.xiaohongshu.com/user/profile/{h}"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), "- 小红书", "小红书", "RED", "Xiaohongshu")
        if not title or title.lower() == h.lower():
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="xhs_intel",
            title=f"Xiaohongshu: {h} ({title})",
            url=url,
            snippet=f"Xiaohongshu (RED): handle={h} display={title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "xiaohongshu", "value": h,
                  "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()


# ---------------------------------------------------------------------------
# 8. kuaishou_intel — Kuaishou short video
# ---------------------------------------------------------------------------
async def kuaishou_intel(client: Client, seed: str) -> ModuleResult:
    """Kuaishou (Kwai) short video platform profile check."""
    h = _h(seed)
    if not h:
        return ModuleResult()
    url = f"https://www.kuaishou.com/{h}"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), "- 快手", "快手", "Kuaishou", "Kwai")
        if not title or title.lower() == h.lower():
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="kuaishou_intel",
            title=f"Kuaishou: {h} ({title})",
            url=url,
            snippet=f"Kuaishou short video: handle={h} display={title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "kuaishou", "value": h,
                  "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()


# ---------------------------------------------------------------------------
# 9. line_deep_intel — LINE social app
# ---------------------------------------------------------------------------
async def line_deep_intel(client: Client, seed: str) -> ModuleResult:
    """LINE app public timeline profile check."""
    h = _h(seed)
    if not h:
        return ModuleResult()
    url = f"https://timeline.line.me/user/{h}"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), "| LINE", "- LINE", "LINE")
        if not title or title.lower() == h.lower():
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="line_deep_intel",
            title=f"LINE: @{h} ({title})",
            url=url,
            snippet=f"LINE social timeline: handle={h} display={title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "line", "value": h,
                  "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()


# ---------------------------------------------------------------------------
# 10. kakao_intel — KakaoStory (Korea)
# ---------------------------------------------------------------------------
async def kakao_intel(client: Client, seed: str) -> ModuleResult:
    """KakaoStory Korean SNS profile check."""
    h = _h(seed)
    if not h:
        return ModuleResult()
    url = f"https://story.kakao.com/{h}"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), "| 카카오스토리", "카카오스토리", "KakaoStory")
        if not title or title.lower() == h.lower():
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="kakao_intel",
            title=f"KakaoStory: @{h} ({title})",
            url=url,
            snippet=f"KakaoStory Korean SNS: handle={h} display={title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "kakao", "value": h,
                  "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()


# ---------------------------------------------------------------------------
# 11. naver_blog_intel — Naver Blog (Korea)
# ---------------------------------------------------------------------------
async def naver_blog_intel(client: Client, seed: str) -> ModuleResult:
    """Naver Blog Korean blogging platform profile check."""
    h = _h(seed)
    if not h:
        return ModuleResult()
    url = f"https://blog.naver.com/{h}"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), ": 네이버 블로그", "네이버 블로그", "NAVER Blog", "Naver Blog")
        if not title or title.lower() == h.lower():
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="naver_blog_intel",
            title=f"Naver Blog: @{h} ({title})",
            url=url,
            snippet=f"Naver Blog Korea: handle={h} display={title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "naver_blog", "value": h,
                  "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()


# ---------------------------------------------------------------------------
# 12. naver_cafe_intel — Naver Cafe community (Korea)
# ---------------------------------------------------------------------------
async def naver_cafe_intel(client: Client, seed: str) -> ModuleResult:
    """Naver Cafe Korean community platform check."""
    h = _h(seed)
    if not h:
        return ModuleResult()
    url = f"https://cafe.naver.com/{h}"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), ": 네이버 카페", "네이버 카페", "NAVER Cafe", "Naver Cafe")
        if not title or title.lower() == h.lower():
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="naver_cafe_intel",
            title=f"Naver Cafe: @{h} ({title})",
            url=url,
            snippet=f"Naver Cafe Korean community: handle={h} display={title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "naver_cafe", "value": h,
                  "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()


# ---------------------------------------------------------------------------
# 13. cyworld_intel — Cyworld Korean SNS (archived)
# ---------------------------------------------------------------------------
async def cyworld_intel(client: Client, seed: str) -> ModuleResult:
    """Cyworld Korean SNS archive check (relaunched 2022)."""
    h = _h(seed)
    if not h:
        return ModuleResult()
    url = f"https://www.cyworld.com/{h}"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), "| Cyworld", "- Cyworld", "싸이월드", "Cyworld")
        if not title or title.lower() == h.lower():
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="cyworld_intel",
            title=f"Cyworld: @{h} ({title})",
            url=url,
            snippet=f"Cyworld Korean SNS: handle={h} display={title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "cyworld", "value": h,
                  "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()


# ---------------------------------------------------------------------------
# 14. twitter_jp_intel — Japanese Twitter profile culture check
# ---------------------------------------------------------------------------
async def twitter_jp_intel(client: Client, seed: str) -> ModuleResult:
    """Twitter/X Japanese culture check via oEmbed (Japan is a top Twitter market)."""
    h = _h(seed)
    if not h:
        return ModuleResult()
    url = f"https://twitter.com/{h}"
    try:
        r = await client.get(
            f"https://publish.twitter.com/oembed?url=https://twitter.com/{h}",
            headers=_UA,
        )
        if r.status_code != 200:
            return ModuleResult()
        data = r.json() if r.text else {}
        name = data.get("author_name") or ""
        author_url = data.get("author_url") or url
        if not name:
            return ModuleResult()
        # Check for Japanese characters in name as signal
        has_jp = bool(re.search(r'[぀-ゟ゠-ヿ一-鿿]', name))
        snippet = f"Twitter JP culture: handle={h} display_name={name}"
        if has_jp:
            snippet += " [Japanese characters detected]"
        return ModuleResult(findings=[Finding(
            kind="account", source="twitter_jp_intel",
            title=f"Twitter (JP): @{h} ({name})",
            url=author_url,
            snippet=snippet,
            evidence="api_check", tier=1,
            data={"class": "account", "platform": "twitter_jp", "value": h,
                  "url": author_url, "display_name": name, "has_jp_chars": has_jp},
        )])
    except Exception:
        return ModuleResult()


# ---------------------------------------------------------------------------
# 15. mixi_intel — Mixi Japanese SNS archive
# ---------------------------------------------------------------------------
async def mixi_intel(client: Client, seed: str) -> ModuleResult:
    """Mixi Japanese SNS profile check (legacy + archive)."""
    h = _h(seed)
    if not h:
        return ModuleResult()
    url = f"https://mixi.jp/{h}"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), "| mixi", "- mixi", "mixi")
        if not title or title.lower() == h.lower():
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="mixi_intel",
            title=f"Mixi: @{h} ({title})",
            url=url,
            snippet=f"Mixi Japanese SNS: handle={h} display={title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "mixi", "value": h,
                  "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()
