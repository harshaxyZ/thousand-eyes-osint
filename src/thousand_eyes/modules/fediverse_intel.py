"""Fediverse intelligence — ActivityPub networks (Mastodon, Pixelfed, Lemmy, etc.)

The fediverse uses ActivityPub — a decentralized protocol.
Profiles are public JSON-LD documents!

Sources:
  1. Mastodon WebFinger (keyless!):
     GET https://mastodon.social/.well-known/webfinger?resource=acct:{handle}@mastodon.social
     Returns: links to profile, public key, etc.

  2. ActivityPub profile (keyless!):
     GET https://mastodon.social/users/{handle}
     Accept: application/activity+json
     Returns: JSON-LD with:
     - name (display name)
     - preferredUsername (handle)
     - summary (bio as HTML)
     - icon (profile picture URL)
     - url (profile URL)
     - attachments: [{"name": "Website", "value": "https://..."}] ← GOLD!
     - endpoints

  3. Mastodon API (keyless for public data):
     GET https://mastodon.social/api/v1/accounts/lookup?acct={handle}
     Returns: id, username, display_name, note (bio!), url, avatar, header,
              created_at, followers_count, following_count, statuses_count!
              fields: [{name, value, verified_at}] ← verified links!

  4. Pixelfed (Instagram-like, ActivityPub):
     GET https://pixelfed.social/api/v1/accounts/lookup?acct={handle}
     Same API as Mastodon!

  5. Lemmy (Reddit-like):
     GET https://lemmy.world/api/v3/user?username={handle}
     Returns: person profile with bio, local/external

  6. Misskey/Calckey/Firefish:
     GET https://misskey.io/api/users/show?username={handle}
     Returns: JSON with name, description (bio!), location, birthday, followersCount

  7. Pleroma/Akkoma:
     Same Mastodon API compatible

STRATEGY: Mastodon API (display name + bio + verified links!), ActivityPub JSON-LD, Pixelfed
"""
from __future__ import annotations

import re
from html import unescape

from ..http import Client
from ..models import Finding, ModuleResult


MASTODON_INSTANCES = [
    "mastodon.social",
    "mastodon.online",
    "fosstodon.org",
    "hachyderm.io",
    "infosec.exchange",
]


def _strip_html(html: str) -> str:
    """Strip HTML tags from string."""
    clean = re.sub(r'<[^>]+>', '', html)
    return unescape(clean).strip()


async def fediverse_intel(client: Client, seed: str) -> ModuleResult:
    """Fediverse intel: Mastodon API (display name + bio + verified links!), Pixelfed."""
    seed_clean = seed.strip().lstrip("@")
    if not seed_clean:
        return ModuleResult(skipped="fediverse_intel: no handle")

    # Handle "user@instance" format
    if "@" in seed_clean and "." in seed_clean.split("@")[-1]:
        parts = seed_clean.split("@", 1)
        handle = parts[0]
        instance = parts[1]
        instances_to_try = [instance]
    else:
        handle = seed_clean
        instances_to_try = MASTODON_INSTANCES[:2]  # Only try first 2 to stay under time budget

    findings: list[Finding] = []

    for instance in instances_to_try[:2]:
        try:
            # Mastodon API v1 account lookup (keyless!)
            acct_data = await client.get_json(
                "https://" + instance + "/api/v1/accounts/lookup?acct=" + handle,
                headers={"Accept": "application/json",
                         "User-Agent": "Mozilla/5.0"},
            )
            if not isinstance(acct_data, dict) or not acct_data.get("username"):
                continue

            display_name = acct_data.get("display_name") or ""
            note = _strip_html(acct_data.get("note") or "")
            url = acct_data.get("url") or ""
            avatar = acct_data.get("avatar") or ""
            created_at = (acct_data.get("created_at") or "")[:10]
            followers = acct_data.get("followers_count") or 0
            fields = acct_data.get("fields") or []

            if display_name or note:
                findings.append(Finding(
                    kind="identity" if display_name else "account",
                    source="fediverse_intel",
                    title="Mastodon (@" + instance + "): @" + handle
                          + (" → " + display_name if display_name else ""),
                    url=url or "https://" + instance + "/@" + handle,
                    snippet="Mastodon: handle=" + handle + "@" + instance
                            + (" name=" + display_name if display_name else "")
                            + (" bio=" + note[:40] if note else "")
                            + (" followers=" + str(followers) if followers else "")
                            + (" joined=" + created_at if created_at else ""),
                    evidence="api_check", tier=1,
                    data={"class": "identity" if display_name else "account",
                          "platform": "mastodon",
                          "value": handle + "@" + instance,
                          "display_name": display_name,
                          "joined": created_at},
                ))

            # Extract verified links from fields
            for field in fields[:4]:
                if not isinstance(field, dict):
                    continue
                field_name = field.get("name") or ""
                field_value = field.get("value") or ""
                verified = bool(field.get("verified_at"))

                # Strip HTML from value
                field_value_clean = _strip_html(field_value)
                # Look for URLs
                url_m = re.search(r'https?://[^\s<>"]+', field_value)
                field_url = url_m.group(0) if url_m else field_value_clean

                if field_url and len(field_url) > 5:
                    findings.append(Finding(
                        kind="signal", source="fediverse_intel",
                        title=("VERIFIED: " if verified else "") + "Mastodon link: "
                              + field_name + " → " + field_url[:40],
                        url=field_url if field_url.startswith("http") else "",
                        snippet="Mastodon field: name=" + field_name + " value=" + field_url[:40]
                                + (" VERIFIED" if verified else ""),
                        evidence="api_check", tier=1 if verified else 2,
                        data={"class": "url" if verified else "news",
                              "value": field_name + "=" + field_url[:40]},
                    ))

                # Extract email from field value
                email_m = re.search(r'[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}', field_value_clean)
                if email_m:
                    email = email_m.group(0)
                    findings.append(Finding(
                        kind="identity", source="fediverse_intel",
                        title="Mastodon field email: " + email,
                        url=url or "https://" + instance + "/@" + handle,
                        snippet="Mastodon: field_email=" + email + " field=" + field_name,
                        evidence="api_check", tier=1,
                        data={"class": "email", "value": email},
                        emit_lead={"kind": "email", "value": email},
                    ))

            # If we found something, don't try other instances
            if findings:
                break
        except Exception:
            continue

    if not findings:
        return ModuleResult(error="fediverse_intel: no fediverse data for @" + handle)
    return ModuleResult(findings=findings)
