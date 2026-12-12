"""Twitter/X deep intelligence — public API + alt-platform presence.

Covers Twitter/X profile lookup, archiver sites, alternative social networks
(Mastodon, Gab, MeWe, Truth Social, Parler) and analytics front-ends (Social Blade,
Nitter mirrors, TwStalker, Twitonomy).  All arms are keyless.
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
    return title


# ---------------------------------------------------------------------------
# 1. twitter_username_check
# ---------------------------------------------------------------------------
async def twitter_username_check(client: Client, seed: str) -> ModuleResult:
    """Twitter profile presence via oEmbed (keyless)."""
    h = _h(seed)
    if not h:
        return ModuleResult()
    try:
        r = await client.get(
            f"https://publish.twitter.com/oembed?url=https://twitter.com/{h}",
            headers=_UA,
        )
        if r.status_code != 200:
            return ModuleResult()
        d = r.json() or {}
        name = d.get("author_name") or ""
        url = d.get("author_url") or f"https://twitter.com/{h}"
        if not name:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="twitter_username_check",
            title=f"Twitter: @{h} ({name})",
            url=url,
            snippet=f"Twitter display name: {name}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "twitter", "value": h,
                  "url": url, "display_name": name},
        )])
    except Exception:
        return ModuleResult()


# ---------------------------------------------------------------------------
# 2. twitter_id_lookup
# ---------------------------------------------------------------------------
async def twitter_id_lookup(client: Client, seed: str) -> ModuleResult:
    """Twitter snowflake ID check if handle looks numeric."""
    h = _h(seed)
    if not h.isdigit():
        return ModuleResult()
    url = f"https://twitter.com/intent/user?user_id={h}"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code not in (200, 301, 302):
            return ModuleResult()
        og = _og(r.text)
        name = _strip(og, " on Twitter", " on X")
        if not name:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="twitter_id_lookup",
            title=f"Twitter user ID {h}: {name}",
            url=url,
            snippet=f"Twitter user ID {h} resolves to {name}",
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "twitter", "value": h,
                  "url": url, "display_name": name},
        )])
    except Exception:
        return ModuleResult()


# ---------------------------------------------------------------------------
# 3. x_profile_deep
# ---------------------------------------------------------------------------
async def x_profile_deep(client: Client, seed: str) -> ModuleResult:
    """X.com profile scrape via og:title for display name."""
    h = _h(seed)
    if not h:
        return ModuleResult()
    url = f"https://x.com/{h}"
    try:
        r = await client.get(url, headers={
            "User-Agent": "Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) "
                          "AppleWebKit/605.1.15 (KHTML, like Gecko) Mobile/15E148",
        })
        if r.status_code != 200:
            return ModuleResult()
        og = _og(r.text)
        name = _strip(og, " / X", " (@" + h + ")")
        if not name or name.lower() == h:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="x_profile_deep",
            title=f"X (Twitter): @{h} — {name}",
            url=url,
            snippet=f"X profile display name: {name}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "twitter", "value": h,
                  "url": url, "display_name": name},
        )])
    except Exception:
        return ModuleResult()


# ---------------------------------------------------------------------------
# 4. nitter_intel
# ---------------------------------------------------------------------------
async def nitter_intel(client: Client, seed: str) -> ModuleResult:
    """Nitter frontends: attempt multiple instances for Twitter data."""
    h = _h(seed)
    if not h:
        return ModuleResult()
    instances = [
        "https://nitter.poast.org",
        "https://nitter.privacydev.net",
        "https://nitter.cz",
    ]
    for base in instances:
        try:
            r = await client.get(f"{base}/{h}", headers=_UA)
            if r.status_code != 200:
                continue
            og = _og(r.text)
            name = _strip(og, " / Nitter", f" (@{h})")
            if name and name.lower() != h:
                url = f"https://twitter.com/{h}"
                return ModuleResult(findings=[Finding(
                    kind="account", source="nitter_intel",
                    title=f"Twitter (via Nitter): @{h} — {name}",
                    url=url,
                    snippet=f"Nitter mirror confirms Twitter account; display name: {name}",
                    evidence="profile_page", tier=1,
                    data={"class": "account", "platform": "twitter", "value": h,
                          "url": url, "display_name": name},
                )])
        except Exception:
            continue
    return ModuleResult()


# ---------------------------------------------------------------------------
# 5. twstalker_intel
# ---------------------------------------------------------------------------
async def twstalker_intel(client: Client, seed: str) -> ModuleResult:
    """TwStalker archive: https://twstalker.com/{handle}"""
    h = _h(seed)
    if not h:
        return ModuleResult()
    url = f"https://twstalker.com/{h}"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200:
            return ModuleResult()
        og = _og(r.text)
        name = _strip(og, " - TwStalker", f" (@{h})")
        if not name or name.lower() == h:
            return ModuleResult()
        tw_url = f"https://twitter.com/{h}"
        return ModuleResult(findings=[Finding(
            kind="account", source="twstalker_intel",
            title=f"TwStalker archive: @{h} — {name}",
            url=url,
            snippet=f"TwStalker confirms Twitter account; display name: {name}",
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "twitter", "value": h,
                  "url": tw_url, "display_name": name},
        )])
    except Exception:
        return ModuleResult()


# ---------------------------------------------------------------------------
# 6. tweetbeaver_intel
# ---------------------------------------------------------------------------
async def tweetbeaver_intel(client: Client, seed: str) -> ModuleResult:
    """TweetBeaver stats page check."""
    h = _h(seed)
    if not h:
        return ModuleResult()
    url = f"https://tweetbeaver.com/{h}"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200:
            return ModuleResult()
        og = _og(r.text)
        if og and h.lower() in og.lower():
            tw_url = f"https://twitter.com/{h}"
            return ModuleResult(findings=[Finding(
                kind="account", source="tweetbeaver_intel",
                title=f"TweetBeaver: @{h}",
                url=url,
                snippet=f"TweetBeaver record found for @{h}",
                evidence="profile_page", tier=3,
                data={"class": "account", "platform": "twitter", "value": h,
                      "url": tw_url},
            )])
        return ModuleResult()
    except Exception:
        return ModuleResult()


# ---------------------------------------------------------------------------
# 7. twitonomy_intel
# ---------------------------------------------------------------------------
async def twitonomy_intel(client: Client, seed: str) -> ModuleResult:
    """Twitonomy analytics: https://www.twitonomy.com/profile.php?sn={handle}"""
    h = _h(seed)
    if not h:
        return ModuleResult()
    url = f"https://www.twitonomy.com/profile.php?sn={h}"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200:
            return ModuleResult()
        og = _og(r.text)
        name = _strip(og, " - Twitonomy", f" (@{h})", "'s Twitter Analytics")
        tw_url = f"https://twitter.com/{h}"
        if name and name.lower() != h:
            return ModuleResult(findings=[Finding(
                kind="account", source="twitonomy_intel",
                title=f"Twitonomy: @{h} — {name}",
                url=url,
                snippet=f"Twitonomy analytics record for @{h}; display name: {name}",
                evidence="profile_page", tier=2,
                data={"class": "account", "platform": "twitter", "value": h,
                      "url": tw_url, "display_name": name},
            )])
        return ModuleResult()
    except Exception:
        return ModuleResult()


# ---------------------------------------------------------------------------
# 8. socialblade_twitter
# ---------------------------------------------------------------------------
async def socialblade_twitter(client: Client, seed: str) -> ModuleResult:
    """Social Blade Twitter stats: follower count + account creation date."""
    h = _h(seed)
    if not h:
        return ModuleResult()
    url = f"https://socialblade.com/twitter/user/{h}"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200:
            return ModuleResult()
        og = _og(r.text)
        # og:description often has "Followers N, Following N, Created: YYYY-MM-DD"
        m_desc = re.search(
            r'<meta[^>]+(?:name=["\']description["\']|property=["\']og:description["\'])'
            r'[^>]+content=["\']([^"\']{10,})["\']',
            r.text, re.I,
        )
        snippet = m_desc.group(1).strip() if m_desc else og
        created_m = re.search(r'Created[:\s]+(\d{4}-\d{2}-\d{2})', snippet or "", re.I)
        created = created_m.group(1) if created_m else ""
        follower_m = re.search(r'Followers[:\s]+([\d,]+)', snippet or "", re.I)
        followers = follower_m.group(1) if follower_m else ""
        if not snippet or h.lower() not in r.text.lower():
            return ModuleResult()
        tw_url = f"https://twitter.com/{h}"
        title = f"Social Blade Twitter: @{h}"
        if created:
            title += f" (created {created})"
        note = []
        if followers:
            note.append(f"{followers} followers")
        if created:
            note.append(f"joined {created}")
        return ModuleResult(findings=[Finding(
            kind="account", source="socialblade_twitter",
            title=title,
            url=url,
            snippet="Social Blade Twitter stats: " + (", ".join(note) if note else snippet[:120]),
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "twitter", "value": h,
                  "url": tw_url, "followers": followers, "created": created},
        )])
    except Exception:
        return ModuleResult()


# ---------------------------------------------------------------------------
# 9. botometer_intel
# ---------------------------------------------------------------------------
async def botometer_intel(client: Client, seed: str) -> ModuleResult:
    """Botometer bot-probability public search page check."""
    h = _h(seed)
    if not h:
        return ModuleResult()
    url = f"https://botometer.osome.iu.edu/result?user={h}"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200:
            return ModuleResult()
        og = _og(r.text)
        if og and h.lower() in og.lower():
            tw_url = f"https://twitter.com/{h}"
            return ModuleResult(findings=[Finding(
                kind="account", source="botometer_intel",
                title=f"Botometer: @{h}",
                url=url,
                snippet=f"Botometer bot-probability analysis found for @{h}",
                evidence="profile_page", tier=3,
                data={"class": "account", "platform": "twitter", "value": h,
                      "url": tw_url},
            )])
        return ModuleResult()
    except Exception:
        return ModuleResult()


# ---------------------------------------------------------------------------
# 10. tweepdiff_intel
# ---------------------------------------------------------------------------
async def tweepdiff_intel(client: Client, seed: str) -> ModuleResult:
    """TweepDiff public comparison page check."""
    h = _h(seed)
    if not h:
        return ModuleResult()
    url = f"https://tweepdiff.com/{h}"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200:
            return ModuleResult()
        og = _og(r.text)
        if og and h.lower() in og.lower():
            tw_url = f"https://twitter.com/{h}"
            return ModuleResult(findings=[Finding(
                kind="account", source="tweepdiff_intel",
                title=f"TweepDiff: @{h}",
                url=url,
                snippet=f"TweepDiff record found for @{h}",
                evidence="profile_page", tier=3,
                data={"class": "account", "platform": "twitter", "value": h,
                      "url": tw_url},
            )])
        return ModuleResult()
    except Exception:
        return ModuleResult()


# ---------------------------------------------------------------------------
# 11. truthsocial_intel
# ---------------------------------------------------------------------------
async def truthsocial_intel(client: Client, seed: str) -> ModuleResult:
    """Truth Social profile: https://truthsocial.com/@{handle}"""
    h = _h(seed)
    if not h:
        return ModuleResult()
    url = f"https://truthsocial.com/@{h}"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200:
            return ModuleResult()
        og = _og(r.text)
        name = _strip(og, " - Truth Social", f" (@{h})")
        if not name or name.lower() == h:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="truthsocial_intel",
            title=f"Truth Social: @{h} — {name}",
            url=url,
            snippet=f"Truth Social account; display name: {name}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "truthsocial", "value": h,
                  "url": url, "display_name": name},
        )])
    except Exception:
        return ModuleResult()


# ---------------------------------------------------------------------------
# 12. parler_intel
# ---------------------------------------------------------------------------
async def parler_intel(client: Client, seed: str) -> ModuleResult:
    """Parler profile: https://parler.com/profile/{handle}"""
    h = _h(seed)
    if not h:
        return ModuleResult()
    url = f"https://parler.com/profile/{h}"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200:
            return ModuleResult()
        og = _og(r.text)
        name = _strip(og, " - Parler", f" (@{h})")
        if not name or name.lower() == h:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="parler_intel",
            title=f"Parler: @{h} — {name}",
            url=url,
            snippet=f"Parler account; display name: {name}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "parler", "value": h,
                  "url": url, "display_name": name},
        )])
    except Exception:
        return ModuleResult()


# ---------------------------------------------------------------------------
# 13. mastodon_intel
# ---------------------------------------------------------------------------
async def mastodon_intel(client: Client, seed: str) -> ModuleResult:
    """Mastodon.social profile: https://mastodon.social/@{handle}"""
    h = _h(seed)
    if not h:
        return ModuleResult()
    url = f"https://mastodon.social/@{h}"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200:
            return ModuleResult()
        og = _og(r.text)
        name = _strip(og, " - Mastodon", f" (@{h}@mastodon.social)")
        if not name or name.lower() == h:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="mastodon_intel",
            title=f"Mastodon: @{h}@mastodon.social — {name}",
            url=url,
            snippet=f"Mastodon.social account; display name: {name}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "mastodon", "value": h,
                  "url": url, "display_name": name},
        )])
    except Exception:
        return ModuleResult()


# ---------------------------------------------------------------------------
# 14. gab_intel
# ---------------------------------------------------------------------------
async def gab_intel(client: Client, seed: str) -> ModuleResult:
    """Gab Social: https://gab.com/{handle}"""
    h = _h(seed)
    if not h:
        return ModuleResult()
    url = f"https://gab.com/{h}"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200:
            return ModuleResult()
        og = _og(r.text)
        name = _strip(og, " - Gab Social", f" (@{h})")
        if not name or name.lower() == h:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="gab_intel",
            title=f"Gab Social: @{h} — {name}",
            url=url,
            snippet=f"Gab Social account; display name: {name}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "gab", "value": h,
                  "url": url, "display_name": name},
        )])
    except Exception:
        return ModuleResult()


# ---------------------------------------------------------------------------
# 15. mewe_intel
# ---------------------------------------------------------------------------
async def mewe_intel(client: Client, seed: str) -> ModuleResult:
    """MeWe: https://mewe.com/i/{handle}"""
    h = _h(seed)
    if not h:
        return ModuleResult()
    url = f"https://mewe.com/i/{h}"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200:
            return ModuleResult()
        og = _og(r.text)
        name = _strip(og, " - MeWe", " | MeWe")
        if not name or name.lower() == h:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="mewe_intel",
            title=f"MeWe: {h} — {name}",
            url=url,
            snippet=f"MeWe account; display name: {name}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "mewe", "value": h,
                  "url": url, "display_name": name},
        )])
    except Exception:
        return ModuleResult()
