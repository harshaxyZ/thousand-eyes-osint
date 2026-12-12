"""Mastodon multi-instance intelligence — federated social network lookup.

Tries multiple popular Mastodon instances via their keyless v1 API.
Also attempts WebFinger for confirmation.

Instances tried (in order):
  mastodon.social, fosstodon.org, hachyderm.io, infosec.exchange
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult

_INSTANCES = [
    "mastodon.social",
    "fosstodon.org",
    "hachyderm.io",
    "infosec.exchange",
]


async def mastodon_intel(client: Client, seed: str) -> ModuleResult:
    """Mastodon: try 4 major instances + WebFinger → display name, bio, followers."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="mastodon_intel: no handle")

    findings: list[Finding] = []
    found_instance = ""

    for instance in _INSTANCES:
        try:
            resp = await client.get(
                "https://" + instance + "/api/v1/accounts/lookup",
                params={"acct": handle},
                headers={"User-Agent": "Mozilla/5.0"},
            )
            if resp.status_code == 404:
                continue
            if resp.status_code != 200:
                continue

            d = resp.json()
            display_name = str(d.get("display_name") or "").strip()
            acct = str(d.get("acct") or handle).strip()
            profile_url = str(d.get("url") or ("https://" + instance + "/@" + handle))
            followers = int(d.get("followers_count") or 0)
            statuses = int(d.get("statuses_count") or 0)
            note_html = str(d.get("note") or "")
            bio = re.sub(r"<[^>]+>", " ", note_html).strip()[:100]

            snippet_parts = ["acct=" + acct, "instance=" + instance]
            if display_name:
                snippet_parts.append("display_name=" + display_name)
            if followers:
                snippet_parts.append("followers=" + str(followers))
            if statuses:
                snippet_parts.append("posts=" + str(statuses))

            findings.append(Finding(
                kind="account", source="mastodon_intel",
                title="Mastodon (" + instance + "): @" + handle
                      + (" → " + display_name if display_name else ""),
                url=profile_url,
                snippet="Mastodon: " + " ".join(snippet_parts),
                evidence="api_check", tier=1,
                data={"class": "identity", "platform": "mastodon",
                      "value": handle, "instance": instance,
                      "display_name": display_name, "bio": bio,
                      "followers": followers},
            ))

            if display_name and display_name.lower() != handle.lower():
                findings.append(Finding(
                    kind="identity", source="mastodon_intel",
                    title="Mastodon display name: " + display_name,
                    url=profile_url,
                    snippet="Mastodon @" + handle + "@" + instance
                            + " display_name=" + display_name,
                    evidence="api_check", tier=1,
                    data={"class": "name", "value": display_name,
                          "platform": "mastodon", "instance": instance},
                ))

            found_instance = instance
            break  # stop after first successful hit
        except Exception:
            continue

    # WebFinger as a final fallback when no instance matched
    if not findings:
        try:
            wf = await client.get(
                "https://mastodon.social/.well-known/webfinger",
                params={"resource": "acct:" + handle + "@mastodon.social"},
                headers={"Accept": "application/jrd+json"},
            )
            if wf.status_code == 200:
                wf_data = wf.json()
                subject = str(wf_data.get("subject") or "").strip()
                if subject and "@" in subject:
                    findings.append(Finding(
                        kind="account", source="mastodon_intel",
                        title="Mastodon WebFinger: " + subject,
                        url="https://mastodon.social/@" + handle,
                        snippet="Mastodon WebFinger subject=" + subject,
                        evidence="api_check", tier=2,
                        data={"class": "account", "platform": "mastodon",
                              "value": handle, "subject": subject},
                    ))
        except Exception:
            pass

    if not findings:
        return ModuleResult(error="mastodon_intel: no account found for " + handle)
    return ModuleResult(findings=findings)
