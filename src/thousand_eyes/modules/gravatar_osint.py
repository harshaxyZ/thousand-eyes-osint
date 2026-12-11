"""Gravatar OSINT — email hash → identity, accounts, avatar, bio.

Gravatar links an email to a universal avatar and profile. Even if someone
never set up Gravatar explicitly, their WordPress/GitHub/Slack avatar
may be served from en.gravatar.com.

The MD5 hash of the lowercase email is the Gravatar ID:
  hash = md5(email.strip().lower())

Endpoints:
  - gravatar.com/{hash}.json → profile data (name, accounts, URLs, bio)
  - gravatar.com/avatar/{hash} → avatar image URL (always returns something)
  - Profile contains linked social accounts: Twitter, GitHub, etc.

This is HIGH VALUE because:
  - Many developers use Gravatar as their universal identity hub
  - Profile lists ALL their linked accounts
  - Real name, bio, location often present
  - Avatar URL can be fed to avatar_search arm
"""
from __future__ import annotations

import hashlib

from ..http import Client, describe
from ..models import Finding, ModuleResult


def _gravatar_hash(email: str) -> str:
    email = email.strip().lower()
    return hashlib.md5(email.encode()).hexdigest()  # noqa: S324 — public API uses MD5


async def gravatar_osint(client: Client, seed: str) -> ModuleResult:
    """Fetch Gravatar profile for an email address."""
    email = seed.strip().lower()
    if "@" not in email:
        return ModuleResult(skipped="gravatar_osint: not an email")

    ghash = _gravatar_hash(email)
    findings: list[Finding] = []
    avatar_url = "https://www.gravatar.com/avatar/" + ghash + "?s=200&d=404"
    profile_url = "https://en.gravatar.com/" + ghash + ".json"

    # 1. JSON profile
    try:
        resp_data = await client.get_json(
            profile_url,
            timeout=5.0,
        )
        entries = (resp_data or {}).get("entry") or []
        if not entries:
            return ModuleResult(error="gravatar_osint: no Gravatar profile for " + email)

        entry = entries[0]
        display_name = entry.get("displayName") or ""
        preferred_name = entry.get("preferredUsername") or ""
        profile_bg = entry.get("profileUrl") or ""
        about_me = entry.get("aboutMe") or ""
        location = entry.get("currentLocation") or ""

        # Name fields
        name_obj = entry.get("name") or {}
        formatted = name_obj.get("formatted") or display_name
        given = name_obj.get("givenName") or ""
        family = name_obj.get("familyName") or ""

        # Linked accounts
        accounts = entry.get("accounts") or []
        photos = entry.get("photos") or []
        urls = entry.get("urls") or []
        emails_on_profile = entry.get("emails") or []

        # Main finding
        findings.append(Finding(
            kind="identity", source="gravatar_osint",
            title="Gravatar: " + (formatted or preferred_name or email),
            url=profile_bg or "https://en.gravatar.com/" + ghash,
            snippet=("name=" + formatted + " location=" + location),
            evidence="email_keyed", tier=1,
            data={"class": "identity", "value": formatted or preferred_name},
        ))

        if formatted and formatted.lower() != email.split("@")[0].lower():
            findings.append(Finding(
                kind="identity", source="gravatar_osint",
                title="Gravatar real name: " + formatted,
                url=profile_bg or "https://en.gravatar.com/" + ghash,
                snippet="Gravatar displayName=" + formatted,
                evidence="email_keyed", tier=1,
                data={"class": "name", "value": formatted},
            ))

        if location:
            findings.append(Finding(
                kind="identity", source="gravatar_osint",
                title="Gravatar location: " + location,
                url=profile_bg or "https://en.gravatar.com/" + ghash,
                snippet="Gravatar location=" + location,
                evidence="email_keyed", tier=1,
                data={"class": "geo", "value": location},
            ))

        if about_me:
            findings.append(Finding(
                kind="identity", source="gravatar_osint",
                title="Gravatar bio: " + about_me[:80],
                url=profile_bg or "https://en.gravatar.com/" + ghash,
                snippet="bio=" + about_me[:200],
                evidence="email_keyed", tier=1,
                data={"class": "bio", "value": about_me[:300]},
            ))
            try:
                from ..llm import analyse_bio
                extracted = analyse_bio(about_me, "Gravatar")
                for field, value in extracted.items():
                    if value and isinstance(value, str) and len(value) > 2:
                        field_map = {"employer": "employer", "education": "education",
                                     "occupation": "occupation"}
                        if field in field_map:
                            findings.append(Finding(
                                kind="identity", source="gravatar_osint",
                                title="Gravatar " + field + ": " + value[:60],
                                url=profile_bg or "https://en.gravatar.com/" + ghash,
                                snippet="LLM: " + field + "=" + value,
                                evidence="email_keyed", tier=1,
                                data={"class": field_map[field], "value": value},
                            ))
            except Exception:
                pass

        # Linked social accounts — MASSIVE PIVOT VECTOR
        for acct in accounts[:10]:
            acct_domain = acct.get("domain") or ""
            acct_url = acct.get("url") or ""
            acct_name = acct.get("display") or acct.get("shortname") or ""
            if acct_url or acct_domain:
                findings.append(Finding(
                    kind="signal", source="gravatar_osint",
                    title="Gravatar linked: " + (acct_domain or acct_name),
                    url=acct_url or "https://" + acct_domain,
                    snippet="Gravatar account link: " + (acct_domain or "") + " → " + (acct_url or ""),
                    evidence="email_keyed", tier=1,
                    data={"class": "webmention", "value": acct_url or acct_domain},
                ))

        # Avatar URL
        if photos:
            avatar = photos[0].get("value") or ""
            if avatar:
                findings.append(Finding(
                    kind="signal", source="gravatar_osint",
                    title="Gravatar avatar: " + avatar[:60],
                    url=avatar,
                    snippet="Avatar URL: " + avatar,
                    evidence="email_keyed", tier=2,
                    data={"class": "metric", "value": avatar, "field": "history"},
                ))

        # Website URLs
        for url_obj in urls[:3]:
            url_val = url_obj.get("value") or ""
            url_title = url_obj.get("title") or ""
            if url_val:
                findings.append(Finding(
                    kind="signal", source="gravatar_osint",
                    title="Gravatar website: " + (url_title or url_val[:60]),
                    url=url_val,
                    snippet="Gravatar website: " + url_val,
                    evidence="email_keyed", tier=1,
                    data={"class": "webmention", "value": url_val},
                ))

    except Exception as exc:
        return ModuleResult(error="gravatar_osint: " + describe(exc))

    return ModuleResult(findings=findings)
