"""Gravatar full intelligence — extract ALL linked accounts and real identity.

Gravatar stores real name, bio, AND all linked social accounts in a public JSON.
This is one of the highest-yield arms for identity pivoting.
"""
from __future__ import annotations
import hashlib
import re

from ..http import Client
from ..models import Finding, ModuleResult

_PLATFORM_PATTERNS = [
    ("twitter.com", "twitter"), ("x.com", "twitter"),
    ("github.com", "github"), ("linkedin.com", "linkedin"),
    ("facebook.com", "facebook"), ("instagram.com", "instagram"),
    ("youtube.com", "youtube"), ("tiktok.com", "tiktok"),
    ("medium.com", "medium"), ("reddit.com", "reddit"),
    ("wordpress.com", "wordpress"), ("tumblr.com", "tumblr"),
    ("mastodon.social", "mastodon"), ("flickr.com", "flickr"),
    ("pinterest.com", "pinterest"), ("soundcloud.com", "soundcloud"),
    ("spotify.com", "spotify"), ("twitch.tv", "twitch"),
    ("patreon.com", "patreon"), ("discord.gg", "discord"),
    ("telegram.me", "telegram"), ("t.me", "telegram"),
]


def _infer_platform(url: str) -> str:
    for domain, platform in _PLATFORM_PATTERNS:
        if domain in url.lower():
            return platform
    return "website"


async def gravatar_full_intel(client: Client, seed: str) -> ModuleResult:
    """Gravatar: email → real name + ALL linked social accounts + bio + phone."""
    email = seed.strip().lower()
    if "@" not in email:
        return ModuleResult(skipped="gravatar_full_intel: not an email")

    findings: list[Finding] = []
    md5_hash = hashlib.md5(email.encode()).hexdigest()

    # 1. Gravatar JSON profile — the gold mine
    try:
        resp = await client.get(
            f"https://en.gravatar.com/{md5_hash}.json",
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if resp.status_code == 200:
            data = resp.json()
            entries = data.get("entry", [])
            if entries:
                entry = entries[0]
                display_name = entry.get("displayName", "")
                preferred_name = entry.get("preferredUsername", "")
                name_data = entry.get("name", {})
                formatted_name = name_data.get("formatted", "") if name_data else ""
                real_name = formatted_name or display_name or preferred_name

                # URLs — these are the LINKED ACCOUNTS
                urls = entry.get("urls", [])
                accounts = entry.get("accounts", [])
                bio = ""
                for field in ("aboutMe", "currentLocation", "profileUrl"):
                    if entry.get(field):
                        if field == "aboutMe":
                            bio = entry[field][:100]
                        break

                phone_numbers = []
                for phone in entry.get("phoneNumbers", []):
                    if phone.get("value"):
                        phone_numbers.append(phone["value"])

                if real_name:
                    snippet_parts = [f"name={real_name}"]
                    if bio:
                        snippet_parts.append(f"bio={bio}")
                    if phone_numbers:
                        snippet_parts.append(f"phones={','.join(phone_numbers)}")
                    snippet_parts.append(f"linked_accounts={len(urls)}")

                    findings.append(Finding(
                        kind="identity", source="gravatar_full_intel",
                        title=f"Gravatar: {email} → {real_name}",
                        url=f"https://en.gravatar.com/{preferred_name or md5_hash}",
                        snippet="Gravatar: " + " | ".join(snippet_parts),
                        evidence="email_keyed", tier=1,
                        data={"class": "identity", "platform": "gravatar",
                              "value": email, "real_name": real_name,
                              "bio": bio, "phones": phone_numbers},
                    ))

                # Emit phone numbers as leads
                for phone in phone_numbers:
                    findings.append(Finding(
                        kind="phone", source="gravatar_full_intel",
                        title=f"PHONE FOUND: {phone} (from Gravatar)",
                        url=f"https://en.gravatar.com/{md5_hash}",
                        snippet=f"Phone {phone} linked to {email} via Gravatar profile",
                        evidence="email_keyed", tier=1,
                        data={"class": "phone", "value": phone},
                        emit_lead={"kind": "phone", "value": phone},
                    ))

                # Emit all linked URLs as accounts
                for url_obj in urls[:10]:
                    url = url_obj.get("value", "")
                    title = url_obj.get("title", "")
                    if url and url.startswith("http"):
                        platform = _infer_platform(url)
                        findings.append(Finding(
                            kind="account", source="gravatar_full_intel",
                            title=f"GRAVATAR LINK: {title or platform} → {url}",
                            url=url,
                            snippet=f"Gravatar linked account: {title or platform} = {url}",
                            evidence="email_keyed", tier=1,
                            data={"class": "account", "platform": platform,
                                  "url": url, "title": title},
                            emit_lead={"kind": "url", "value": url},
                        ))
    except Exception:
        pass

    # 2. Gravatar avatar check (even without profile, avatar=200 means email is registered)
    if not findings:
        try:
            avatar_resp = await client.get(
                f"https://www.gravatar.com/avatar/{md5_hash}?d=404&s=1",
                headers={"User-Agent": "Mozilla/5.0"},
            )
            if avatar_resp.status_code == 200:
                findings.append(Finding(
                    kind="identity", source="gravatar_full_intel",
                    title=f"Gravatar: {email} — account found (no public profile)",
                    url=f"https://en.gravatar.com/{md5_hash}",
                    snippet=f"Gravatar: email {email} has an account (avatar exists)",
                    evidence="email_keyed", tier=2,
                    data={"class": "identity", "platform": "gravatar", "value": email},
                ))
        except Exception:
            pass

    if not findings:
        return ModuleResult(error=f"gravatar_full_intel: no Gravatar data for {email}")
    return ModuleResult(findings=findings)
