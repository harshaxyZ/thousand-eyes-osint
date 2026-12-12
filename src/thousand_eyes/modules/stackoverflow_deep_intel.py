"""Stack Overflow deep OSINT via public API (keyless).

  1. StackExchange API: GET https://api.stackexchange.com/2.3/users?inname={handle}&site=stackoverflow
     Returns: display_name, reputation, location, website_url, creation_date
     (Rate limited but keyless — 300 requests/day without key)
  2. Stack Overflow profile page: GET https://stackoverflow.com/users/{handle}
     og:title: "{Name} - Stack Overflow"
  3. Stack Overflow user tab search:
     GET https://stackoverflow.com/users/tab?userName={handle}
  4. Cross-site: Check ServerFault, SuperUser, AskUbuntu via StackExchange API.
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


async def stackoverflow_deep_intel(client: Client, seed: str) -> ModuleResult:
    """Stack Overflow + StackExchange network OSINT via keyless API."""
    handle = seed.strip()
    if not handle:
        return ModuleResult(skipped="stackoverflow_deep_intel: empty handle")

    findings: list[Finding] = []
    headers = {
        "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                      "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Safari/537.36",
        "Accept": "application/json",
    }

    # 1. StackExchange API – search by username (keyless, compressed response)
    se_url = "https://api.stackexchange.com/2.3/users"
    try:
        resp = await client.get(
            se_url,
            params={
                "inname": handle,
                "site": "stackoverflow",
                "pagesize": "5",
                "order": "desc",
                "sort": "reputation",
            },
            headers=headers,
            follow_redirects=True,
        )
        if resp.status_code == 200:
            try:
                data = resp.json()
            except Exception:
                data = {}
            items = data.get("items") or []
            for user in items[:3]:
                disp_name = user.get("display_name") or ""
                reputation = user.get("reputation") or 0
                location = user.get("location") or ""
                website = user.get("website_url") or ""
                user_id = user.get("user_id") or 0
                created = user.get("creation_date") or 0
                profile_url = "https://stackoverflow.com/users/" + str(user_id)

                # Only add if the name matches the handle closely
                if disp_name.lower().replace(" ", "") == handle.lower().replace(" ", "") or \
                   handle.lower() in disp_name.lower():
                    findings.append(Finding(
                        kind="account", source="stackoverflow_deep_intel",
                        title="Stack Overflow: " + disp_name,
                        url=profile_url,
                        snippet="reputation=" + str(reputation) +
                                (", location: " + location if location else "") +
                                (", website: " + website if website else ""),
                        evidence="profile_page", tier=2,
                        data={
                            "class": "account", "platform": "stackoverflow",
                            "display_name": disp_name, "reputation": reputation,
                            "location": location, "user_id": user_id,
                        },
                    ))
                    if location:
                        findings.append(Finding(
                            kind="identity", source="stackoverflow_deep_intel",
                            title="Stack Overflow location: " + location,
                            url=profile_url,
                            snippet="Location from Stack Overflow profile: " + location,
                            evidence="profile_page", tier=2,
                            data={"class": "geo", "value": location},
                        ))
                    if website and website.startswith("http"):
                        findings.append(Finding(
                            kind="signal", source="stackoverflow_deep_intel",
                            title="Stack Overflow website: " + website,
                            url=website,
                            snippet="Website linked on Stack Overflow profile",
                            evidence="bio_link", tier=2,
                            data={"class": "url", "value": website},
                        ))
                    break  # Only use the best match
    except Exception:
        pass

    # 2. Stack Overflow profile page (handle as slug)
    so_url = "https://stackoverflow.com/users/" + handle
    try:
        resp = await client.get(
            so_url,
            headers={**headers, "Accept": "text/html"},
            follow_redirects=True,
        )
        if resp.status_code == 200:
            html = resp.text
            # og:title: "Name - Stack Overflow"
            m = re.search(r'<meta[^>]+property=["\']og:title["\'][^>]+content=["\']([^"\']+)["\']', html)
            if not m:
                m = re.search(r'<meta[^>]+content=["\']([^"\']+)["\'][^>]+property=["\']og:title["\']', html)
            if m:
                og_title = m.group(1)
                if "stack overflow" in og_title.lower() and " - " in og_title:
                    name = og_title.split(" - ")[0].strip()
                    if name and len(name) > 1 and name.lower() != handle.lower():
                        # Avoid duplicate if already found from API
                        if not any(f.data.get("class") == "account" and
                                   "stackoverflow" in f.data.get("platform", "") for f in findings):
                            findings.append(Finding(
                                kind="account", source="stackoverflow_deep_intel",
                                title="Stack Overflow profile: " + name,
                                url=so_url,
                                snippet="og:title: " + og_title,
                                evidence="profile_page", tier=2,
                                data={"class": "real_name", "value": name},
                            ))
    except Exception:
        pass

    # 3. StackExchange cross-site (ServerFault for DevOps/SysAdmin signal)
    if findings:  # Only if we found something, to save requests
        try:
            resp = await client.get(
                se_url,
                params={
                    "inname": handle,
                    "site": "serverfault",
                    "pagesize": "1",
                    "order": "desc",
                    "sort": "reputation",
                },
                headers=headers,
                follow_redirects=True,
            )
            if resp.status_code == 200:
                try:
                    data = resp.json()
                except Exception:
                    data = {}
                items = data.get("items") or []
                if items:
                    u = items[0]
                    disp = u.get("display_name") or ""
                    rep = u.get("reputation") or 0
                    if disp.lower().replace(" ", "") == handle.lower().replace(" ", ""):
                        findings.append(Finding(
                            kind="signal", source="stackoverflow_deep_intel",
                            title="ServerFault profile: " + disp,
                            url="https://serverfault.com/users/" + str(u.get("user_id", "")),
                            snippet="ServerFault reputation: " + str(rep),
                            evidence="profile_page", tier=3,
                            data={"class": "account", "platform": "serverfault", "reputation": rep},
                        ))
        except Exception:
            pass

    if not findings:
        return ModuleResult(error="stackoverflow_deep_intel: no data for: " + handle)
    return ModuleResult(findings=findings)
