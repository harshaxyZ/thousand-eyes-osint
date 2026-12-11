"""Fediverse deep intelligence — Mastodon, Pleroma, Akkoma, Calckey, Misskey.

The Fediverse is growing fast and many tech people are on it.
All Mastodon instances provide open APIs (keyless!):

  1. Mastodon WebFinger (discover handle across instances):
     GET https://{instance}/.well-known/webfinger?resource=acct:{handle}@{instance}
     Returns: JRD (JSON Resource Descriptor) with links to profile

  2. Mastodon user lookup API (keyless!):
     GET https://{instance}/api/v1/accounts/lookup?acct={handle}
     Returns: id, username, acct, display_name, note (bio!), url,
              avatar, header, followers_count, following_count,
              statuses_count, created_at, fields[]
     The fields[] array is GOLD: custom profile metadata!
     Fields often contain: website, Twitter, pronouns, location, employer, etc.

  3. Known Mastodon instances to check (top 20 by users):
     - mastodon.social
     - fosstodon.org  (FOSS community)
     - infosec.exchange  (security community!)
     - hachyderm.io  (tech/open source)
     - techhub.social
     - mstdn.social
     - mas.to
     - mastodon.world
     - dice.camp  (gaming)
     - functional.cafe  (Haskell/FP)
     - ruby.social
     - kolektiva.social
     - sfba.social  (Bay Area)
     - mastodon.online
     - sigmoid.social  (AI/ML community!)
     - aus.social  (Australia)

  4. Instance search:
     GET https://{instance}/api/v2/search?q={handle}&type=accounts&limit=5
     Returns: accounts matching handle name!

  5. Mastodon statuses (toots):
     GET https://{instance}/api/v1/accounts/{id}/statuses?limit=5
     Returns recent posts → extract email from bio/toots

  6. Node info (discover instance type):
     GET https://{instance}/.well-known/nodeinfo
     Returns: instance software (mastodon/pleroma/akkoma/misskey)

STRATEGY: Check top 5 instances via API → extract display_name, bio, fields
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


MASTODON_INSTANCES = [
    "mastodon.social",
    "fosstodon.org",
    "infosec.exchange",
    "hachyderm.io",
    "sigmoid.social",
]


async def fediverse_deep(client: Client, seed: str) -> ModuleResult:
    """Fediverse deep: check top Mastodon instances for handle, extract bio fields."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="fediverse_deep: no handle")

    # Strip instance from handle@instance format
    if "@" in handle:
        handle, _ = handle.rsplit("@", 1)

    findings: list[Finding] = []

    for instance in MASTODON_INSTANCES[:3]:
        try:
            account_data = await client.get_json(
                "https://" + instance + "/api/v1/accounts/lookup",
                params={"acct": handle},
            )
            if isinstance(account_data, dict) and account_data.get("id"):
                display_name = account_data.get("display_name") or ""
                username = account_data.get("username") or handle
                bio_html = account_data.get("note") or ""
                bio = re.sub(r'<[^>]+>', ' ', bio_html).strip()
                followers = account_data.get("followers_count") or 0
                following = account_data.get("following_count") or 0
                statuses = account_data.get("statuses_count") or 0
                url = account_data.get("url") or ("https://" + instance + "/@" + username)
                created_at = (account_data.get("created_at") or "")[:10]
                fields = account_data.get("fields") or []

                name_to_show = display_name or username
                meta_parts = []
                if followers:
                    meta_parts.append(str(followers) + " followers")
                if statuses:
                    meta_parts.append(str(statuses) + " toots")
                if created_at:
                    meta_parts.append("joined " + created_at[:7])

                findings.append(Finding(
                    kind="account", source="fediverse_deep",
                    title="Mastodon (@" + username + "@" + instance + ")"
                          + (" (" + ", ".join(meta_parts[:2]) + ")" if meta_parts else ""),
                    url=url,
                    snippet="Mastodon: name=" + name_to_show + " bio=" + bio[:60],
                    evidence="api_check", tier=1,
                    data={"class": "account", "platform": "mastodon"},
                ))

                if display_name and display_name.lower() != username.lower():
                    findings.append(Finding(
                        kind="identity", source="fediverse_deep",
                        title="Mastodon display name: " + display_name,
                        url=url,
                        snippet="Mastodon: display_name=" + display_name + " on " + instance,
                        evidence="api_check", tier=1,
                        data={"class": "name", "value": display_name},
                    ))

                # Extract links from bio
                email_m = re.search(r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}', bio)
                if email_m:
                    email = email_m.group(0).lower()
                    if "noreply" not in email:
                        findings.append(Finding(
                            kind="identity", source="fediverse_deep",
                            title="Mastodon bio email: " + email,
                            url=url,
                            snippet="Mastodon: bio contains email=" + email,
                            evidence="api_check", tier=1,
                            data={"class": "email", "value": email},
                            emit_lead={"kind": "email", "value": email},
                        ))

                # Profile fields (custom metadata)
                for field in fields[:4]:
                    name_f = (field.get("name") or "").strip()
                    value_f = re.sub(r'<[^>]+>', '', field.get("value") or "").strip()
                    if name_f and value_f:
                        findings.append(Finding(
                            kind="signal", source="fediverse_deep",
                            title="Mastodon field: " + name_f + " → " + value_f[:50],
                            url=url,
                            snippet="Mastodon profile field: " + name_f + "=" + value_f,
                            evidence="api_check", tier=1,
                            data={"class": "identity",
                                  "value": "field_" + name_f.lower() + "=" + value_f},
                        ))

                break  # Found on this instance

        except Exception:
            continue

    if not findings:
        return ModuleResult(error="fediverse_deep: not found on major Mastodon instances: @" + handle)
    return ModuleResult(findings=findings)
