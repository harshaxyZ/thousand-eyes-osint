"""Face Trail - reverse image search without an upload or a key.

Measured 2026-11-14: yandex.com/images/search?rpt=imageview&url=<encoded> returns
200 with cbir markers and outbound links to pages hosting that image, no captcha.
Bing's visual endpoint returns 302 with zero anchors, so it is not used.

This answers one question: where else does this face/avatar appear?
"""

from __future__ import annotations

import re
from urllib.parse import quote

from ..http import Client, describe
from ..models import Finding, ModuleResult

YANDEX = "https://yandex.com/images/search"
LINK = re.compile(r'href="(https?://[^"]+)"')
SKIP = ("yandex", "yastatic", "ya.ru", "yandexcloud")


async def yandex_reverse(client: Client, seed: str) -> ModuleResult:
    if not seed.startswith("http"):
        return ModuleResult(skipped="yandex_reverse: needs an image URL")
    try:
        resp = await client.get(YANDEX, params={"rpt": "imageview", "url": seed},
                                cache=False, timeout=35.0)
    except Exception as exc:
        return ModuleResult(error="yandex_reverse: " + describe(exc))
    if resp.status_code != 200:
        return ModuleResult(error="yandex_reverse: HTTP " + str(resp.status_code))
    body = resp.text
    if "cbir" not in body:
        return ModuleResult(error="yandex_reverse: page carried no cbir marker - engine did not "
                                  "process the image (not a negative about the image)")
    if "smart-captcha" in body or "showcaptcha" in body:
        return ModuleResult(error="yandex_reverse: captcha challenge, image not processed")

    seen, out = set(), []
    for url in LINK.findall(body):
        if any(s in url for s in SKIP):
            continue
        if re.search(r"\.(css|js|svg|woff2?)(\?|$)", url):
            continue
        if url.rstrip("/") == seed.rstrip("/") or url in seen:
            continue
        seen.add(url)
        out.append(Finding(
            kind="exposure", source="yandex_reverse",
            title="same image appears at: " + url.split("/")[2][:50],
            url=url, snippet="reverse-image match for " + seed[:80],
            tier=2, data={"class": "face", "value": url, "image": seed}))
        if len(out) >= 12:
            break
    return ModuleResult(findings=out, checked=max(1, len(seen)) or 1)
