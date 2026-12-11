"""Mastodon / ActivityPub identity — deep profile lookup by handle on known instances.

This arm does handle-to-profile lookup (not name search, which is mastodon_search).
Uses the Mastodon keyless API on popular instances.
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


POPULAR_INSTANCES = [
    "mastodon.social",
    "fosstodon.org",
    "infosec.exchange",
    "hachyderm.io",
    "masto.ai",
    "mas.to",
    "tech.lgbt",
    "mastodon.online",
    "mastodon.world",
    "social.coop",
]


async def mastodon_handle_deep(client: Client, seed: str) -> ModuleResult:
    """Mastodon/ActivityPub profile lookup by handle across popular instances."""
    handle = seed.strip().lstrip("@")
    if not handle or len(handle) < 2:
        return ModuleResult(skipped="mastodon_handle_deep: no handle")

    # Strip instance if handle is full @user@instance format
    if "@" in handle:
        parts = handle.split("@", 1)
        handle = parts[0]

    findings: list[Finding] = []

    # Try popular instances via keyless Mastodon API
    for instance in POPULAR_INSTANCES:
        try:
            acct_data = await client.get_json(
                "https://" + instance + "/api/v1/accounts/lookup",
                params={"acct": handle},
                timeout=4.0,
            )
            if isinstance(acct_data, dict) and acct_data.get("id"):
                display_name = acct_data.get("display_name") or ""
                bio_raw = acct_data.get("note") or ""
                bio = re.sub(r'<[^>]+>', ' ', bio_raw).strip()[:150]
                url = acct_data.get("url") or ("https://" + instance + "/@" + handle)
                followers = acct_data.get("followers_count") or 0
                posts = acct_data.get("statuses_count") or 0
                created = (acct_data.get("created_at") or "")[:10]
                fields = acct_data.get("fields") or []

                name_to_show = display_name or handle
                findings.append(Finding(
                    kind="account", source="mastodon_handle_deep",
                    title="Mastodon @" + handle + "@" + instance
                          + (" (" + display_name + ")" if display_name and display_name != handle else "")
                          + (" | " + str(followers) + " followers" if followers else ""),
                    url=url,
                    snippet="Mastodon: name=" + name_to_show + " instance=" + instance
                            + " followers=" + str(followers) + " posts=" + str(posts),
                    evidence="profile_page", tier=1,
                    data={"class": "account", "platform": "mastodon"},
                ))

                if display_name and display_name.lower() != handle.lower():
                    findings.append(Finding(
                        kind="identity", source="mastodon_handle_deep",
                        title="Mastodon display name: " + display_name,
                        url=url,
                        snippet="Mastodon: display_name=" + display_name + " on " + instance,
                        evidence="profile_page", tier=1,
                        data={"class": "name", "value": display_name},
                    ))

                # Email in bio
                bio_emails = re.findall(r'[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z]{2,}', bio)
                for em in bio_emails[:1]:
                    em_lower = em.lower()
                    findings.append(Finding(
                        kind="identity", source="mastodon_handle_deep",
                        title="Email in Mastodon bio: " + em_lower,
                        url=url,
                        snippet="Email from Mastodon bio: " + em_lower,
                        evidence="profile_page", tier=1,
                        data={"class": "email", "value": em_lower},
                        emit_lead={"kind": "email", "value": em_lower},
                    ))

                # Verified profile fields
                for field in fields[:4]:
                    fname = (field.get("name") or "").lower()
                    fval = field.get("value") or ""
                    fval_clean = re.sub(r'<[^>]+>', '', fval).strip()
                    verified = bool(field.get("verified_at"))
                    if fval_clean:
                        findings.append(Finding(
                            kind="signal", source="mastodon_handle_deep",
                            title="Mastodon field " + ("(verified) " if verified else "") + fname
                                  + ": " + fval_clean[:60],
                            url=url,
                            snippet="Mastodon profile field: " + fname + "=" + fval_clean
                                    + " verified=" + str(verified),
                            evidence="profile_page", tier=1 if verified else 2,
                            data={"class": "webmention", "value": fval_clean},
                        ))
                break  # Found on this instance, stop
        except Exception:
            continue

    if not findings:
        return ModuleResult(error="mastodon_handle_deep: no Mastodon account for: " + handle)
    return ModuleResult(findings=findings)
