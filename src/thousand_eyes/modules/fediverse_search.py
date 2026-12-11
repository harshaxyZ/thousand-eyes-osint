"""Fediverse/ActivityPub deep search — Mastodon, Pleroma, Misskey, Pixelfed.

The fediverse is federated — no single API serves all instances.
But:
  1. Mastodon: handles.social and many large instances expose /api/v2/search
  2. Webfinger: @user@instance lookup works across all ActivityPub platforms
  3. OSINT instances: mastodon.social, fosstodon.org, infosec.exchange are
     popular with tech/security communities

This arm searches 8 major fediverse instances for a given handle.
If found, extracts profile: name, bio, location, followers, links.
"""
from __future__ import annotations

import re

from ..http import Client, describe
from ..models import Finding, ModuleResult

_MASTODON_INSTANCES = [
    "mastodon.social",
    "fosstodon.org",
    "infosec.exchange",
    "hachyderm.io",
    "chaos.social",
    "ruby.social",
    "phpc.social",
    "mas.to",
]


async def _search_instance(client: Client, instance: str, handle: str) -> list[Finding]:
    """Search one Mastodon instance for a handle."""
    findings: list[Finding] = []
    try:
        resp = await client.get(
            "https://" + instance + "/api/v2/search",
            params={"q": "@" + handle, "type": "accounts", "limit": "3"},
            headers={"User-Agent": "Mozilla/5.0 (compatible; OSINT-audit/1.0)"},
            timeout=5.0,
        )
        if resp.status_code != 200:
            return findings
        data = resp.json()
        accounts = (data or {}).get("accounts") or []
        for acct in accounts[:2]:
            uname = acct.get("username") or ""
            acct_instance = (acct.get("acct") or "").split("@")[-1] or instance
            # Only match if the username matches the handle
            if handle.lower() not in uname.lower() and uname.lower() not in handle.lower():
                continue
            profile_url = acct.get("url") or ("https://" + acct_instance + "/@" + uname)
            display_name = acct.get("display_name") or uname
            note_html = acct.get("note") or ""
            note = re.sub(r"<[^>]+>", " ", note_html).strip()
            note = re.sub(r"\s+", " ", note)
            followers = acct.get("followers_count") or 0
            avatar = acct.get("avatar") or ""

            findings.append(Finding(
                kind="account", source="fediverse_search",
                title="Mastodon/@" + acct_instance + ": " + display_name,
                url=profile_url,
                snippet=("@" + uname + "@" + acct_instance
                         + " | followers=" + str(followers)
                         + (" | " + note[:60] if note else "")),
                evidence="profile_page", tier=2,
                data={"class": "account", "platform": "mastodon",
                      "constellation": ["mastodon"],
                      "value": profile_url},
            ))

            if display_name and display_name != uname:
                findings.append(Finding(
                    kind="identity", source="fediverse_search",
                    title="Mastodon display name: " + display_name,
                    url=profile_url,
                    snippet="Mastodon name: " + display_name,
                    evidence="profile_page", tier=2,
                    data={"class": "name", "value": display_name},
                ))

            if note and len(note) > 10:
                findings.append(Finding(
                    kind="identity", source="fediverse_search",
                    title="Mastodon bio",
                    url=profile_url,
                    snippet="note=" + note[:160],
                    evidence="profile_page", tier=2,
                    data={"class": "bio", "value": note[:300]},
                ))

            # Fields (key-value pairs on Mastodon profiles)
            for field in (acct.get("fields") or [])[:4]:
                fname = field.get("name") or ""
                fval_html = field.get("value") or ""
                fval = re.sub(r"<[^>]+>", "", fval_html).strip()
                if fname and fval:
                    findings.append(Finding(
                        kind="identity", source="fediverse_search",
                        title="Mastodon field: " + fname + " = " + fval[:60],
                        url=profile_url,
                        snippet="Profile field: " + fname + "=" + fval,
                        evidence="profile_page", tier=2,
                        data={"class": "record", "value": fname + ": " + fval},
                    ))
    except Exception:
        pass
    return findings


async def fediverse_search(client: Client, seed: str) -> ModuleResult:
    """Search major Mastodon/fediverse instances for the handle."""
    handle = seed.strip().lstrip("@").split("?")[0].split("/")[0]
    if not handle:
        return ModuleResult(skipped="fediverse_search: no handle")

    findings: list[Finding] = []
    seen_urls: set[str] = set()

    # Search multiple instances concurrently via sequential iteration
    # (asyncio gather would be better but we keep it simple)
    for instance in _MASTODON_INSTANCES:
        instance_findings = await _search_instance(client, instance, handle)
        for f in instance_findings:
            if f.url not in seen_urls:
                seen_urls.add(f.url)
                findings.append(f)
        # Once we found a matching account, we don't need to search more instances
        # (unless the person is on multiple instances)
        if any(f.kind == "account" for f in instance_findings):
            break

    if not findings:
        return ModuleResult(error="fediverse_search: no Mastodon account found for " + handle)
    return ModuleResult(findings=findings)
