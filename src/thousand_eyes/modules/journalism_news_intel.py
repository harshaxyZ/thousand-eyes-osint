"""Journalism and CMS blog platform intelligence.

CMS and blogging platforms expose author/contributor profiles with real names,
bios, and cross-links to other identities.

Platforms covered (all keyless, og:title + 200-check):
  1. WordPress.com feed reader  → author display name
  2. Blogger profile            → real name
  3. Typepad blog               → real name from og:title
  4. Tumblr deep                → blog title / display name
  5. Squarespace blog           → site og:title
  6. Weebly                     → site og:title
  7. Wix site                   → site og:title
  8. WordPress.org contributor  → real name + gravatar
  9. Drupal.org                 → real name
  10. Joomla Extensions         → contributor display name
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult

_UA = {"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36"}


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


async def wordpress_author_intel(client: Client, seed: str) -> ModuleResult:
    """WordPress.com feed/author lookup by handle."""
    h = seed.strip().lstrip("@")
    if not h:
        return ModuleResult(skipped="wordpress_author_intel: no handle")
    url = f"https://wordpress.com/read/feeds/{h}"
    try:
        r = await client.get(url, headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 300:
        return ModuleResult()
    title = _strip(_og(r.text), " — WordPress.com", " - WordPress.com", " | WordPress.com")
    if not title or "wordpress" in title.lower():
        return ModuleResult()
    return ModuleResult(findings=[Finding(
        kind="account", source="wordpress_author_intel",
        title=f"WordPress.com: @{h}",
        url=url,
        snippet=f"WordPress.com feed: {title}",
        evidence="profile_page", tier=1,
        data={"class": "account", "platform": "wordpress_com", "value": h, "url": url},
    )])


async def blogger_profile_intel(client: Client, seed: str) -> ModuleResult:
    """Blogger/Blogspot profile by numeric or username ID."""
    h = seed.strip().lstrip("@")
    if not h:
        return ModuleResult(skipped="blogger_profile_intel: no handle")
    url = f"https://www.blogger.com/profile/{h}"
    try:
        r = await client.get(url, headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 300:
        return ModuleResult()
    title = _strip(_og(r.text), " - Blogger", " | Blogger", " – Blogger")
    if not title or "blogger" in title.lower():
        return ModuleResult()
    return ModuleResult(findings=[Finding(
        kind="account", source="blogger_profile_intel",
        title=f"Blogger: {h}",
        url=url,
        snippet=f"Blogger profile: {title}",
        evidence="profile_page", tier=1,
        data={"class": "account", "platform": "blogger", "value": h, "url": url},
    )])


async def typepad_intel(client: Client, seed: str) -> ModuleResult:
    """Typepad blog subdomain."""
    h = seed.strip().lstrip("@")
    if not h:
        return ModuleResult(skipped="typepad_intel: no handle")
    url = f"https://{h}.typepad.com/"
    try:
        r = await client.get(url, headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 300:
        return ModuleResult()
    title = _strip(_og(r.text), " - Typepad", " | Typepad", " – Typepad")
    if not title or "typepad" in title.lower():
        return ModuleResult()
    return ModuleResult(findings=[Finding(
        kind="account", source="typepad_intel",
        title=f"Typepad: @{h}",
        url=url,
        snippet=f"Typepad blog: {title}",
        evidence="profile_page", tier=1,
        data={"class": "account", "platform": "typepad", "value": h, "url": url},
    )])


async def tumblr_news_intel(client: Client, seed: str) -> ModuleResult:
    """Tumblr blog og:title deep check."""
    h = seed.strip().lstrip("@")
    if not h:
        return ModuleResult(skipped="tumblr_news_intel: no handle")
    url = f"https://{h}.tumblr.com/"
    try:
        r = await client.get(url, headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 300:
        return ModuleResult()
    title = _strip(_og(r.text), " | Tumblr", " - Tumblr", " – Tumblr")
    if not title or "tumblr" in title.lower():
        return ModuleResult()
    return ModuleResult(findings=[Finding(
        kind="account", source="tumblr_news_intel",
        title=f"Tumblr: @{h}",
        url=url,
        snippet=f"Tumblr blog: {title}",
        evidence="profile_page", tier=1,
        data={"class": "account", "platform": "tumblr", "value": h, "url": url},
    )])


async def squarespace_intel(client: Client, seed: str) -> ModuleResult:
    """Squarespace blog subdomain."""
    h = seed.strip().lstrip("@")
    if not h:
        return ModuleResult(skipped="squarespace_intel: no handle")
    url = f"https://{h}.squarespace.com/"
    try:
        r = await client.get(url, headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 300:
        return ModuleResult()
    title = _strip(_og(r.text), " — Squarespace", " - Squarespace", " | Squarespace")
    if not title or "squarespace" in title.lower():
        return ModuleResult()
    return ModuleResult(findings=[Finding(
        kind="account", source="squarespace_intel",
        title=f"Squarespace: @{h}",
        url=url,
        snippet=f"Squarespace site: {title}",
        evidence="profile_page", tier=1,
        data={"class": "account", "platform": "squarespace", "value": h, "url": url},
    )])


async def weebly_intel(client: Client, seed: str) -> ModuleResult:
    """Weebly site subdomain."""
    h = seed.strip().lstrip("@")
    if not h:
        return ModuleResult(skipped="weebly_intel: no handle")
    url = f"https://{h}.weebly.com/"
    try:
        r = await client.get(url, headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 300:
        return ModuleResult()
    title = _strip(_og(r.text), " - Weebly", " | Weebly", " – Weebly")
    if not title or "weebly" in title.lower():
        return ModuleResult()
    return ModuleResult(findings=[Finding(
        kind="account", source="weebly_intel",
        title=f"Weebly: @{h}",
        url=url,
        snippet=f"Weebly site: {title}",
        evidence="profile_page", tier=1,
        data={"class": "account", "platform": "weebly", "value": h, "url": url},
    )])


async def wix_intel(client: Client, seed: str) -> ModuleResult:
    """Wix site subdomain."""
    h = seed.strip().lstrip("@")
    if not h:
        return ModuleResult(skipped="wix_intel: no handle")
    url = f"https://{h}.wixsite.com/"
    try:
        r = await client.get(url, headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 300:
        return ModuleResult()
    title = _strip(_og(r.text), " | Wix.com", " - Wix.com", " | Wix", " - Wix")
    if not title or "wix" in title.lower():
        return ModuleResult()
    return ModuleResult(findings=[Finding(
        kind="account", source="wix_intel",
        title=f"Wix: @{h}",
        url=url,
        snippet=f"Wix site: {title}",
        evidence="profile_page", tier=1,
        data={"class": "account", "platform": "wix", "value": h, "url": url},
    )])


async def wordpress_org_intel(client: Client, seed: str) -> ModuleResult:
    """WordPress.org contributor profile."""
    h = seed.strip().lstrip("@")
    if not h:
        return ModuleResult(skipped="wordpress_org_intel: no handle")
    url = f"https://profiles.wordpress.org/{h}/"
    try:
        r = await client.get(url, headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 300:
        return ModuleResult()
    title = _strip(_og(r.text), " — WordPress.org", " | WordPress.org", " - WordPress.org")
    if not title or "wordpress" in title.lower():
        return ModuleResult()
    return ModuleResult(findings=[Finding(
        kind="account", source="wordpress_org_intel",
        title=f"WordPress.org: @{h}",
        url=url,
        snippet=f"WordPress.org contributor: {title}",
        evidence="profile_page", tier=1,
        data={"class": "account", "platform": "wordpress_org", "value": h, "url": url},
    )])


async def drupal_org_intel(client: Client, seed: str) -> ModuleResult:
    """Drupal.org contributor profile."""
    h = seed.strip().lstrip("@")
    if not h:
        return ModuleResult(skipped="drupal_org_intel: no handle")
    url = f"https://www.drupal.org/u/{h}"
    try:
        r = await client.get(url, headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 300:
        return ModuleResult()
    title = _strip(_og(r.text), " | Drupal.org", " - Drupal.org", " – Drupal.org")
    if not title or "drupal" in title.lower():
        return ModuleResult()
    return ModuleResult(findings=[Finding(
        kind="account", source="drupal_org_intel",
        title=f"Drupal.org: @{h}",
        url=url,
        snippet=f"Drupal.org profile: {title}",
        evidence="profile_page", tier=1,
        data={"class": "account", "platform": "drupal_org", "value": h, "url": url},
    )])


async def joomla_ext_intel(client: Client, seed: str) -> ModuleResult:
    """Joomla Extensions Directory contributor profile."""
    h = seed.strip().lstrip("@")
    if not h:
        return ModuleResult(skipped="joomla_ext_intel: no handle")
    url = f"https://extensions.joomla.org/profile/profile/{h}"
    try:
        r = await client.get(url, headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 300:
        return ModuleResult()
    title = _strip(_og(r.text), " | Joomla! Extensions Directory", " - Joomla!", " | Joomla!")
    if not title or "joomla" in title.lower():
        return ModuleResult()
    return ModuleResult(findings=[Finding(
        kind="account", source="joomla_ext_intel",
        title=f"Joomla Extensions: @{h}",
        url=url,
        snippet=f"Joomla contributor: {title}",
        evidence="profile_page", tier=1,
        data={"class": "account", "platform": "joomla_extensions", "value": h, "url": url},
    )])
