"""Writing and publishing platform intelligence — 15 arms.

Covers blogging platforms, newsletter tools, and content-writing communities
where creators publish under a consistent handle.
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
        html,
        re.I,
    )
    return (m.group(1) or m.group(2) or "").strip() if m else ""


def _strip(title: str, *suffixes: str) -> str:
    for suf in suffixes:
        title = re.sub(re.escape(suf) + r"$", "", title, flags=re.I).strip()
    return title


# ---------------------------------------------------------------------------
# 1. medium_deep_intel
# ---------------------------------------------------------------------------
async def medium_deep_intel(client: Client, seed: str) -> ModuleResult:
    try:
        h = _h(seed)
        url = f"https://medium.com/@{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200:
            return ModuleResult()
        title = _strip(_og(r.text), " – Medium", " - Medium")
        if not title:
            return ModuleResult()
        snippet = f"Medium: {title} (@{h})"
        return ModuleResult(findings=[Finding(
            kind="account", source="medium_deep_intel",
            title=f"Medium: {title}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "medium", "value": h, "url": url,
                  "display_name": h, "real_name": title},
        )])


    # ---------------------------------------------------------------------------
    # 2. substack_deep_intel
    # ---------------------------------------------------------------------------
    except Exception:
        return ModuleResult()

async def substack_deep_intel(client: Client, seed: str) -> ModuleResult:
    try:
        h = _h(seed)
        url = f"https://{h}.substack.com"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200:
            return ModuleResult()
        title = _strip(_og(r.text), " | Substack", " - Substack")
        if not title:
            return ModuleResult()
        snippet = f"Substack: {title} ({h}.substack.com)"
        return ModuleResult(findings=[Finding(
            kind="account", source="substack_deep_intel",
            title=f"Substack: {title}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "substack", "value": h, "url": url,
                  "display_name": h},
        )])


    # ---------------------------------------------------------------------------
    # 3. ghost_intel
    # ---------------------------------------------------------------------------
    except Exception:
        return ModuleResult()

async def ghost_intel(client: Client, seed: str) -> ModuleResult:
    try:
        h = _h(seed)
        url = f"https://{h}.ghost.io"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200:
            return ModuleResult()
        title = _strip(_og(r.text), " - Ghost", " | Ghost")
        if not title:
            return ModuleResult()
        snippet = f"Ghost blog: {title} ({h}.ghost.io)"
        return ModuleResult(findings=[Finding(
            kind="account", source="ghost_intel",
            title=f"Ghost: {title}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "ghost", "value": h, "url": url},
        )])


    # ---------------------------------------------------------------------------
    # 4. wordpress_deep_intel
    # ---------------------------------------------------------------------------
    except Exception:
        return ModuleResult()

async def wordpress_deep_intel(client: Client, seed: str) -> ModuleResult:
    try:
        h = _h(seed)
        url = f"https://{h}.wordpress.com"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200:
            return ModuleResult()
        title = _strip(_og(r.text), " | WordPress.com", " – WordPress.com")
        if not title:
            return ModuleResult()
        snippet = f"WordPress.com: {title} ({h}.wordpress.com)"
        return ModuleResult(findings=[Finding(
            kind="account", source="wordpress_deep_intel",
            title=f"WordPress.com: {title}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "wordpress_com", "value": h, "url": url},
        )])


    # ---------------------------------------------------------------------------
    # 5. typepad_intel
    # ---------------------------------------------------------------------------
    except Exception:
        return ModuleResult()

async def typepad_intel(client: Client, seed: str) -> ModuleResult:
    try:
        h = _h(seed)
        url = f"https://{h}.typepad.com"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200:
            return ModuleResult()
        title = _strip(_og(r.text), " - Typepad", " | TypePad")
        if not title:
            return ModuleResult()
        snippet = f"TypePad: {title} ({h}.typepad.com)"
        return ModuleResult(findings=[Finding(
            kind="account", source="typepad_intel",
            title=f"TypePad: {title}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "typepad", "value": h, "url": url},
        )])


    # ---------------------------------------------------------------------------
    # 6. blogger_deep_intel
    # ---------------------------------------------------------------------------
    except Exception:
        return ModuleResult()

async def blogger_deep_intel(client: Client, seed: str) -> ModuleResult:
    try:
        h = _h(seed)
        url = f"https://www.blogger.com/profile/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200:
            return ModuleResult()
        title = _strip(_og(r.text), " - Blogger", " | Blogger")
        if not title:
            return ModuleResult()
        snippet = f"Blogger: {title}"
        return ModuleResult(findings=[Finding(
            kind="account", source="blogger_deep_intel",
            title=f"Blogger: {title}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "blogger", "value": h, "url": url},
        )])


    # ---------------------------------------------------------------------------
    # 7. write_as_intel
    # ---------------------------------------------------------------------------
    except Exception:
        return ModuleResult()

async def write_as_intel(client: Client, seed: str) -> ModuleResult:
    try:
        h = _h(seed)
        url = f"https://write.as/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200:
            return ModuleResult()
        title = _strip(_og(r.text), " — Write.as", " - Write.as")
        if not title:
            title = h
        snippet = f"Write.as: {title} (@{h})"
        return ModuleResult(findings=[Finding(
            kind="account", source="write_as_intel",
            title=f"Write.as: {title}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "write_as", "value": h, "url": url},
        )])


    # ---------------------------------------------------------------------------
    # 8. dev_to_deep_intel  — JSON API
    # ---------------------------------------------------------------------------
    except Exception:
        return ModuleResult()

async def dev_to_deep_intel(client: Client, seed: str) -> ModuleResult:
    try:
        h = _h(seed)
        r = await client.get(
            f"https://dev.to/api/users/by_username?url={h}",
            headers={"Accept": "application/json"},
        )
        if r.status_code != 200:
            return ModuleResult()
        d = r.json() or {}
        name = d.get("name") or h
        username = d.get("username") or h
        bio = d.get("summary") or ""
        location = d.get("location") or ""
        github_username = d.get("github_username") or ""
        twitter_username = d.get("twitter_username") or ""
        website = d.get("website_url") or ""
        joined = d.get("joined_at") or ""
        url = f"https://dev.to/{username}"
        snippet = f"DEV.to: {name} (@{username})"
        if location:
            snippet += f" — {location}"
        if bio:
            snippet += f" / {bio[:60]}"
        socials = [
            s for s in [
                f"GitHub: {github_username}" if github_username else "",
                f"Twitter: @{twitter_username}" if twitter_username else "",
            ]
            if s
        ]
        if socials:
            snippet += f" [{', '.join(socials)}]"
        leads = []
        if github_username:
            from ..models import Lead
            leads.append(Lead(kind="handle", value=github_username, source="dev_to_deep_intel"))
        return ModuleResult(findings=[Finding(
            kind="account", source="dev_to_deep_intel",
            title=f"DEV.to: {name}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "dev_to", "value": h,
                  "url": url, "display_name": username, "real_name": name,
                  "github": github_username, "twitter": twitter_username,
                  "location": location, "website": website},
        )], leads=leads)


    # ---------------------------------------------------------------------------
    # 9. hashnode_intel
    # ---------------------------------------------------------------------------
    except Exception:
        return ModuleResult()

async def hashnode_intel(client: Client, seed: str) -> ModuleResult:
    try:
        h = _h(seed)
        url = f"https://hashnode.com/@{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200:
            return ModuleResult()
        title = _strip(_og(r.text), " | Hashnode", " - Hashnode")
        if not title:
            return ModuleResult()
        snippet = f"Hashnode: {title} (@{h})"
        return ModuleResult(findings=[Finding(
            kind="account", source="hashnode_intel",
            title=f"Hashnode: {title}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "hashnode", "value": h, "url": url},
        )])


    # ---------------------------------------------------------------------------
    # 10. beehiiv_intel
    # ---------------------------------------------------------------------------
    except Exception:
        return ModuleResult()

async def beehiiv_intel(client: Client, seed: str) -> ModuleResult:
    try:
        h = _h(seed)
        url = f"https://www.beehiiv.com/p/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200:
            return ModuleResult()
        title = _strip(_og(r.text), " | beehiiv", " - beehiiv")
        if not title:
            return ModuleResult()
        snippet = f"Beehiiv: {title}"
        return ModuleResult(findings=[Finding(
            kind="account", source="beehiiv_intel",
            title=f"Beehiiv: {title}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "beehiiv", "value": h, "url": url},
        )])


    # ---------------------------------------------------------------------------
    # 11. mirror_xyz_intel
    # ---------------------------------------------------------------------------
    except Exception:
        return ModuleResult()

async def mirror_xyz_intel(client: Client, seed: str) -> ModuleResult:
    try:
        h = _h(seed)
        url = f"https://mirror.xyz/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200:
            return ModuleResult()
        title = _strip(_og(r.text), " — Mirror", " - Mirror")
        if not title:
            return ModuleResult()
        snippet = f"Mirror.xyz: {title}"
        return ModuleResult(findings=[Finding(
            kind="account", source="mirror_xyz_intel",
            title=f"Mirror.xyz: {title}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "mirror_xyz", "value": h, "url": url},
        )])


    # ---------------------------------------------------------------------------
    # 12. paragraph_xyz_intel
    # ---------------------------------------------------------------------------
    except Exception:
        return ModuleResult()

async def paragraph_xyz_intel(client: Client, seed: str) -> ModuleResult:
    try:
        h = _h(seed)
        url = f"https://paragraph.xyz/@{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200:
            return ModuleResult()
        title = _strip(_og(r.text), " | Paragraph", " - Paragraph")
        if not title:
            return ModuleResult()
        snippet = f"Paragraph.xyz: {title} (@{h})"
        return ModuleResult(findings=[Finding(
            kind="account", source="paragraph_xyz_intel",
            title=f"Paragraph.xyz: {title}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "paragraph_xyz", "value": h, "url": url},
        )])


    # ---------------------------------------------------------------------------
    # 13. readable_intel
    # ---------------------------------------------------------------------------
    except Exception:
        return ModuleResult()

async def readable_intel(client: Client, seed: str) -> ModuleResult:
    try:
        h = _h(seed)
        url = f"https://readable.com/blog/{h}/"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200:
            return ModuleResult()
        title = _strip(_og(r.text), " | Readable", " - Readable")
        if not title:
            return ModuleResult()
        snippet = f"Readable: {title}"
        return ModuleResult(findings=[Finding(
            kind="account", source="readable_intel",
            title=f"Readable: {title}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "readable", "value": h, "url": url},
        )])


    # ---------------------------------------------------------------------------
    # 14. vocal_media_intel
    # ---------------------------------------------------------------------------
    except Exception:
        return ModuleResult()

async def vocal_media_intel(client: Client, seed: str) -> ModuleResult:
    try:
        h = _h(seed)
        url = f"https://vocal.media/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200:
            return ModuleResult()
        title = _strip(_og(r.text), " | Vocal", " - Vocal")
        if not title:
            return ModuleResult()
        snippet = f"Vocal.media: {title} (@{h})"
        return ModuleResult(findings=[Finding(
            kind="account", source="vocal_media_intel",
            title=f"Vocal.media: {title}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "vocal_media", "value": h, "url": url},
        )])


    # ---------------------------------------------------------------------------
    # 15. buttondown_intel
    # ---------------------------------------------------------------------------
    except Exception:
        return ModuleResult()

async def buttondown_intel(client: Client, seed: str) -> ModuleResult:
    try:
        h = _h(seed)
        url = f"https://buttondown.email/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200:
            return ModuleResult()
        title = _strip(_og(r.text), " | Buttondown", " - Buttondown")
        if not title:
            return ModuleResult()
        snippet = f"Buttondown: {title} (buttondown.email/{h})"
        return ModuleResult(findings=[Finding(
            kind="account", source="buttondown_intel",
            title=f"Buttondown: {title}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "buttondown", "value": h, "url": url},
        )])
    except Exception:
        return ModuleResult()

