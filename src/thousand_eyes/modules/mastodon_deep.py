"""Mastodon deep OSINT — federated social network identity.

Mastodon is a decentralized ActivityPub network. The key difference
from mastodon_search.py (which does search): this arm does profile-level
OSINT on specific handles.

The user identity might be:
  - @handle@mastodon.social (most common)
  - @handle@fosstodon.org (FOSS community)
  - @handle@hachyderm.io (tech/infosec)
  - @handle@infosec.exchange (security researchers)
  - @handle@tech.lgbt (tech/LGBTQ+)
  - @handle@aus.social (Australia)
  - @handle@social.coop (cooperatives)

We try the top 10 known Mastodon instances using their public API.
The API: GET /{instance}/api/v1/accounts/lookup?acct={handle}

Profile data:
  - display_name (real name often)
  - note (bio HTML)
  - fields[] → custom key-value pairs (email, website, pronouns,
    employer, PGP fingerprint — users customize these)
  - bot status
  - locked (private) status
  - created_at
"""
from __future__ import annotations

import re
from typing import List, Tuple

from ..http import Client, describe
from ..models import Finding, ModuleResult

# Top Mastodon instances by user count + community focus
_INSTANCES = [
    ("mastodon.social", "general"),
    ("fosstodon.org", "FOSS"),
    ("hachyderm.io", "tech/infosec"),
    ("infosec.exchange", "security"),
    ("mastodon.online", "general"),
    ("mstdn.social", "general"),
    ("aus.social", "Australia"),
    ("mast.hpc.social", "HPC"),
    ("sigmoid.social", "ML"),
    ("mathstodon.xyz", "math"),
]


async def mastodon_deep(client: Client, seed: str) -> ModuleResult:
    """Deep Mastodon profile search across top instances."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="mastodon_deep: no handle")

    # Strip instance if given (e.g., "user@instance.com")
    if "@" in handle:
        handle, instance_override = handle.split("@", 1)
        instances_to_check = [(instance_override, "provided")] + _INSTANCES
    else:
        instances_to_check = _INSTANCES

    findings: list[Finding] = []
    found_instances = []

    for instance_domain, community in instances_to_check[:10]:
        try:
            account = await client.get_json(
                "https://" + instance_domain + "/api/v1/accounts/lookup",
                params={"acct": handle},
                timeout=4.0,
            )
            if not isinstance(account, dict) or not account.get("id"):
                continue

            display_name = account.get("display_name") or ""
            note_html = account.get("note") or ""
            followers = account.get("followers_count") or 0
            following = account.get("following_count") or 0
            created_at = account.get("created_at") or ""
            is_bot = account.get("bot") or False
            fields = account.get("fields") or []
            profile_url = account.get("url") or "https://" + instance_domain + "/@" + handle

            # Clean bio HTML
            note_clean = re.sub(r"<[^>]+>", " ", note_html)
            note_clean = re.sub(r"\s+", " ", note_clean).strip()

            found_instances.append(instance_domain)

            findings.append(Finding(
                kind="account", source="mastodon_deep",
                title="Mastodon @" + handle + "@" + instance_domain
                      + (" [bot]" if is_bot else ""),
                url=profile_url,
                snippet=community + " instance, followers=" + str(followers),
                evidence="profile_page", tier=2,
                data={"class": "account", "platform": "mastodon",
                      "instance": instance_domain},
            ))

            if display_name and display_name.lower() != handle.lower():
                findings.append(Finding(
                    kind="identity", source="mastodon_deep",
                    title="Mastodon name: " + display_name + " (@" + instance_domain + ")",
                    url=profile_url,
                    snippet="display_name=" + display_name,
                    evidence="profile_page", tier=2,
                    data={"class": "name", "value": display_name},
                ))

            if note_clean and len(note_clean) > 5:
                findings.append(Finding(
                    kind="identity", source="mastodon_deep",
                    title="Mastodon bio: " + note_clean[:80],
                    url=profile_url,
                    snippet="bio=" + note_clean[:200],
                    evidence="profile_page", tier=2,
                    data={"class": "bio", "value": note_clean[:300]},
                ))

            # Custom profile fields — extremely rich:
            # users add: "Website", "PGP", "Email", "Employer", "Location"
            for field in fields[:8]:
                field_name = field.get("name") or ""
                field_value_html = field.get("value") or ""
                field_value = re.sub(r"<[^>]+>", " ", field_value_html).strip()
                field_verified = field.get("verified_at") or None

                if field_name and field_value:
                    # Categorize field
                    fn_lower = field_name.lower()
                    if any(k in fn_lower for k in ("web", "site", "url", "homepage", "blog")):
                        url_m = re.search(r"https?://[^\s]{5,80}", field_value_html)
                        url_val = url_m.group(0) if url_m else field_value
                        findings.append(Finding(
                            kind="signal", source="mastodon_deep",
                            title="Mastodon field website: " + url_val[:60]
                                  + (" ✓" if field_verified else ""),
                            url=url_val,
                            snippet="Mastodon field " + field_name + "=" + field_value,
                            evidence="profile_page", tier=1 if field_verified else 2,
                            data={"class": "webmention", "value": url_val},
                        ))
                    elif any(k in fn_lower for k in ("pronoun",)):
                        pass  # skip pronouns
                    elif any(k in fn_lower for k in ("loc", "city", "country", "based")):
                        findings.append(Finding(
                            kind="identity", source="mastodon_deep",
                            title="Mastodon location: " + field_value[:60],
                            url=profile_url,
                            snippet="Mastodon field " + field_name + "=" + field_value,
                            evidence="profile_page", tier=2,
                            data={"class": "geo", "value": field_value},
                        ))
                    elif any(k in fn_lower for k in ("work", "employ", "company", "org",
                                                       "job", "role", "position")):
                        findings.append(Finding(
                            kind="identity", source="mastodon_deep",
                            title="Mastodon employer: " + field_value[:60],
                            url=profile_url,
                            snippet="Mastodon field " + field_name + "=" + field_value,
                            evidence="profile_page", tier=2,
                            data={"class": "employer", "value": field_value},
                        ))
                    elif "email" in fn_lower or "mail" in fn_lower:
                        em_m = re.search(r"[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z]{2,}", field_value)
                        if em_m:
                            em = em_m.group(0)
                            findings.append(Finding(
                                kind="identity", source="mastodon_deep",
                                title="Mastodon email field: " + em,
                                url=profile_url,
                                snippet="Mastodon email field: " + em,
                                evidence="profile_page", tier=1,
                                data={"class": "email", "value": em},
                                emit_lead={"kind": "email", "value": em},
                            ))
                    else:
                        # Generic field (name, etc.)
                        if len(field_value) < 100:
                            findings.append(Finding(
                                kind="signal", source="mastodon_deep",
                                title="Mastodon field: " + field_name + " = " + field_value[:40],
                                url=profile_url,
                                snippet="field " + field_name + "=" + field_value,
                                evidence="profile_page", tier=3,
                                data={"class": "metric", "value": field_name + ": " + field_value,
                                      "field": "tech_stack"},
                            ))

        except Exception:
            continue

    if not findings:
        return ModuleResult(error="mastodon_deep: @" + handle + " not found on any Mastodon instance")
    return ModuleResult(findings=findings)
