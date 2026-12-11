"""Payment profile intelligence — PayPal.me, Cash App, Venmo, Ko-fi, BuyMeACoffee.

Payment and donation links are intentionally public — people share them!
They're designed to be found. Each reveals real name or handle:

  1. PayPal.me (completely public):
     GET https://www.paypal.com/paypalme/{handle}
     og:title: "Pay {Real Name} using PayPal"
     Real name required by PayPal for business accounts
     Reveals: first + last name, profile photo

  2. Cash App (Square):
     GET https://cash.app/${handle} (note: $ prefix in URLs)
     og:title: "Pay $handle with Cash App"
     Usually just confirms existence — no real name exposed

  3. Venmo (PayPal subsidiary):
     GET https://account.venmo.com/u/{handle}
     og:title: "Venmo | {Name}"
     Real name visible if public profile!
     og:description: "Pay {Name} with Venmo"

  4. Ko-fi (donation platform for creators):
     GET https://ko-fi.com/{handle}
     og:title: "{Name} - Ko-fi"
     Real name, tagline (what they create), country

  5. BuyMeACoffee:
     GET https://www.buymeacoffee.com/{handle}
     og:title: "{Name} | BuyMeACoffee"
     Real name, what they do, social links

  6. Patreon (subscription):
     Already covered in etsy_gumroad arm — patron count
     This extends with deeper data

  7. Open Collective:
     GET https://opencollective.com/{handle}
     For open source maintainers — real name + team members

  8. GitHub Sponsors:
     GET https://github.com/sponsors/{handle}
     og: Real name visible — confirms GitHub handle + name link
"""
from __future__ import annotations

import re

from ..http import Client, describe
from ..models import Finding, ModuleResult


async def payment_intel(client: Client, seed: str) -> ModuleResult:
    """Payment profile intelligence: PayPal.me, Venmo, Ko-fi, BuyMeACoffee."""
    handle = seed.strip().lstrip("@").lstrip("$")
    if not handle:
        return ModuleResult(skipped="payment_intel: no handle")

    findings: list[Finding] = []

    # 1. PayPal.me (real name required)
    try:
        pp_resp = await client.get(
            "https://www.paypal.com/paypalme/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
            timeout=5.0,
            follow_redirects=True,
        )
        if pp_resp.status_code == 200:
            html = pp_resp.text
            og_title_m = re.search(r'<meta property="og:title" content="([^"]{3,80})"', html)
            if og_title_m:
                raw = og_title_m.group(1)
                # "Pay John Doe using PayPal"
                name_m = re.match(r'^Pay\s+(.+?)\s+using PayPal', raw, re.I)
                if name_m:
                    pp_name = name_m.group(1).strip()
                    if pp_name and pp_name.lower() != handle.lower():
                        findings.append(Finding(
                            kind="identity", source="payment_intel",
                            title="PayPal.me real name: " + pp_name,
                            url="https://www.paypal.com/paypalme/" + handle,
                            snippet="PayPal.me: name=" + pp_name + " handle=" + handle,
                            evidence="profile_page", tier=1,
                            data={"class": "name", "value": pp_name},
                        ))
    except Exception:
        pass

    # 2. Venmo public profile
    try:
        venmo_resp = await client.get(
            "https://account.venmo.com/u/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
            timeout=4.0,
            follow_redirects=True,
        )
        if venmo_resp.status_code == 200:
            html = venmo_resp.text
            og_title_m = re.search(r'<meta property="og:title" content="([^"]{3,80})"', html)
            og_desc_m = re.search(r'<meta property="og:description" content="([^"]{3,200})"', html)
            if og_title_m:
                raw = og_title_m.group(1)
                # "Venmo | John Doe"
                name_m = re.match(r'^Venmo\s*\|\s*(.+)', raw, re.I)
                venmo_name = name_m.group(1).strip() if name_m else ""
                if venmo_name and venmo_name.lower() not in ("venmo", handle.lower()):
                    findings.append(Finding(
                        kind="identity", source="payment_intel",
                        title="Venmo name: " + venmo_name,
                        url="https://account.venmo.com/u/" + handle,
                        snippet="Venmo: name=" + venmo_name,
                        evidence="profile_page", tier=1,
                        data={"class": "name", "value": venmo_name},
                    ))
    except Exception:
        pass

    # 3. Ko-fi (popular with artists/creators)
    try:
        kofi_resp = await client.get(
            "https://ko-fi.com/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
            timeout=4.0,
            follow_redirects=True,
        )
        if kofi_resp.status_code == 200:
            html = kofi_resp.text
            og_title_m = re.search(r'<meta property="og:title" content="([^"]{3,80})"', html)
            og_desc_m = re.search(r'<meta property="og:description" content="([^"]{3,200})"', html)
            if og_title_m:
                raw = og_title_m.group(1)
                # "Name - Ko-fi" or "Support Name on Ko-fi"
                name_m = re.match(r'^([^-]+?)\s*-\s*Ko-?fi', raw, re.I)
                if not name_m:
                    name_m = re.match(r'^Support\s+(.+?)\s+on Ko-?fi', raw, re.I)
                kofi_name = name_m.group(1).strip() if name_m else ""

                tagline = ""
                if og_desc_m:
                    desc = og_desc_m.group(1)
                    tagline = desc[:100]

                if kofi_name and "Ko-fi" not in kofi_name:
                    findings.append(Finding(
                        kind="identity", source="payment_intel",
                        title="Ko-fi: " + kofi_name
                              + (" — " + tagline[:40] if tagline else ""),
                        url="https://ko-fi.com/" + handle,
                        snippet="Ko-fi: name=" + kofi_name + " tagline=" + tagline[:60],
                        evidence="profile_page", tier=1,
                        data={"class": "account", "platform": "kofi"},
                    ))
                    if kofi_name.lower() != handle.lower():
                        findings.append(Finding(
                            kind="identity", source="payment_intel",
                            title="Ko-fi real name: " + kofi_name,
                            url="https://ko-fi.com/" + handle,
                            snippet="Ko-fi name=" + kofi_name,
                            evidence="profile_page", tier=1,
                            data={"class": "name", "value": kofi_name},
                        ))
    except Exception:
        pass

    # 4. BuyMeACoffee
    try:
        bmc_resp = await client.get(
            "https://www.buymeacoffee.com/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
            timeout=4.0,
            follow_redirects=True,
        )
        if bmc_resp.status_code == 200:
            html = bmc_resp.text
            og_title_m = re.search(r'<meta property="og:title" content="([^"]{3,80})"', html)
            if og_title_m:
                raw = og_title_m.group(1)
                # "Name | Buy Me a Coffee"
                name_m = re.match(r'^(.+?)\s*\|', raw)
                bmc_name = name_m.group(1).strip() if name_m else ""
                if bmc_name and "Buy Me" not in bmc_name and bmc_name.lower() != handle.lower():
                    findings.append(Finding(
                        kind="identity", source="payment_intel",
                        title="BuyMeACoffee: " + bmc_name,
                        url="https://www.buymeacoffee.com/" + handle,
                        snippet="BuyMeACoffee: name=" + bmc_name,
                        evidence="profile_page", tier=1,
                        data={"class": "account", "platform": "buymeacoffee"},
                    ))
    except Exception:
        pass

    # 5. Open Collective (open source maintainers)
    try:
        oc_resp = await client.get_json(
            "https://opencollective.com/" + handle + ".json",
            timeout=3.0,
        )
        if isinstance(oc_resp, dict) and oc_resp.get("name"):
            oc_name = oc_resp.get("name") or ""
            oc_desc = oc_resp.get("description") or ""
            oc_location = oc_resp.get("location") or ""
            oc_members = oc_resp.get("members") or []

            if oc_name:
                findings.append(Finding(
                    kind="identity", source="payment_intel",
                    title="Open Collective: " + oc_name
                          + (" | " + oc_location if oc_location else ""),
                    url="https://opencollective.com/" + handle,
                    snippet="OpenCollective: name=" + oc_name + " location=" + oc_location,
                    evidence="profile_page", tier=1,
                    data={"class": "account", "platform": "opencollective"},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="payment_intel: no payment profile data for: " + handle)
    return ModuleResult(findings=findings)
