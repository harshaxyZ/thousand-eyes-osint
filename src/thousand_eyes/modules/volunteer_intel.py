"""Volunteer/non-profit intelligence — open source contributions, volunteering.

People often reveal their real identity through volunteer and open-source work:

  1. Meetup.com (keyless!):
     GET https://api.meetup.com/{handle}
     Returns: member profile (requires auth for details)

     Keyless: GET https://www.meetup.com/{handle}
     og:title: "{Full Name} | Meetup"

  2. Eventbrite (keyless!):
     GET https://www.eventbrite.com/u/{id}
     Requires numeric ID, not handle

  3. Luma calendar (keyless!):
     GET https://lu.ma/{handle}
     og:title: has host name

  4. GitHub sponsors (keyless!):
     GET https://github.com/sponsors/{handle}
     og:title: "Sponsor @{handle} on GitHub Sponsors"
     og:description: has bio and sponsorship tiers

  5. Open Collective (keyless!):
     GET https://opencollective.com/{handle}
     og:title: "{Organization Name} | Open Collective"
     JSON API:
     GET https://opencollective.com/{handle}.json
     Returns: id, name, website, description, twitter, github, country, currency

  6. Wikipedia editor profile:
     GET https://en.wikipedia.org/wiki/User:{handle}
     og: tags or userpage content

  7. VolunteerMatch:
     Not public

  8. Idealist.org:
     Not public enough

  9. Change.org profiles (keyless!):
     GET https://www.change.org/p/{slug}/supporters
     Not easy to search by handle

  10. Charity Navigator:
       Not searchable by person handle

STRATEGY: Open Collective JSON (name, country, twitter, github!), Meetup og: tags
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


async def volunteer_intel(client: Client, seed: str) -> ModuleResult:
    """Volunteer/non-profit intel: Open Collective JSON (name + socials!), Meetup og:."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="volunteer_intel: no handle")

    findings: list[Finding] = []

    # 1. Open Collective JSON API (keyless!)
    try:
        oc_data = await client.get_json(
            "https://opencollective.com/" + handle + ".json",
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if isinstance(oc_data, dict) and not oc_data.get("error"):
            name = oc_data.get("name") or ""
            description = oc_data.get("description") or ""
            website = oc_data.get("website") or ""
            twitter = oc_data.get("twitterHandle") or ""
            github = oc_data.get("githubHandle") or ""
            country = oc_data.get("countryISO") or ""
            currency = oc_data.get("currency") or ""
            collective_type = oc_data.get("type") or ""  # USER, COLLECTIVE, ORGANIZATION

            if name:
                findings.append(Finding(
                    kind="identity" if collective_type == "USER" else "signal",
                    source="volunteer_intel",
                    title="Open Collective: " + name + " (" + (collective_type or "unknown") + ")",
                    url="https://opencollective.com/" + handle,
                    snippet="OpenCollective: name=" + name
                            + (" type=" + collective_type if collective_type else "")
                            + (" country=" + country if country else "")
                            + (" twitter=@" + twitter if twitter else "")
                            + (" github=@" + github if github else ""),
                    evidence="api_check", tier=1,
                    data={"class": "identity" if collective_type == "USER" else "affiliation",
                          "platform": "opencollective",
                          "value": handle,
                          "real_name": name if collective_type == "USER" else ""},
                ))

                if twitter:
                    findings.append(Finding(
                        kind="signal", source="volunteer_intel",
                        title="Open Collective Twitter: @" + twitter,
                        url="https://twitter.com/" + twitter,
                        snippet="OpenCollective: twitter_handle=" + twitter,
                        evidence="api_check", tier=2,
                        data={"class": "account", "platform": "twitter", "value": twitter},
                        emit_lead={"kind": "handle", "value": twitter},
                    ))

                if github:
                    findings.append(Finding(
                        kind="signal", source="volunteer_intel",
                        title="Open Collective GitHub: @" + github,
                        url="https://github.com/" + github,
                        snippet="OpenCollective: github_handle=" + github,
                        evidence="api_check", tier=2,
                        data={"class": "account", "platform": "github", "value": github},
                        emit_lead={"kind": "handle", "value": github},
                    ))

                if website:
                    findings.append(Finding(
                        kind="signal", source="volunteer_intel",
                        title="Open Collective website: " + website[:50],
                        url=website,
                        snippet="OpenCollective: website=" + website[:50],
                        evidence="api_check", tier=2,
                        data={"class": "url", "value": website[:50]},
                    ))
    except Exception:
        pass

    # 2. Meetup profile (og: tags)
    try:
        meetup_resp = await client.get(
            "https://www.meetup.com/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if meetup_resp.status_code == 200:
            html = meetup_resp.text
            title_m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html, re.IGNORECASE)
            og_title = title_m.group(1).strip() if title_m else ""

            if og_title and "Meetup" in og_title:
                # Format: "{Full Name} | Meetup" or "Meetup Group Name | Meetup"
                member_name = og_title.replace("| Meetup", "").strip()
                if member_name and member_name.lower() != handle.lower():
                    findings.append(Finding(
                        kind="signal", source="volunteer_intel",
                        title="Meetup profile: " + member_name,
                        url="https://www.meetup.com/" + handle,
                        snippet="Meetup og:title=" + member_name,
                        evidence="page_check", tier=2,
                        data={"class": "account", "platform": "meetup",
                              "value": handle},
                    ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="volunteer_intel: no data for @" + handle)
    return ModuleResult(findings=findings)
