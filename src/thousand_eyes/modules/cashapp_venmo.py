"""CashApp + Venmo + PayPal.me OSINT — financial identity layer.

Payment platforms are extremely valuable for OSINT because:
  1. People use real names for financial accountability
  2. The same username is used across platforms
  3. CashApp $cashtag often = real name or main handle
  4. Venmo profiles are searchable and show:
     - Real name
     - Profile picture
     - Transaction descriptions (if public) → reveals interests/lifestyle
  5. PayPal.me/{username} often uses real name
  6. Ko-fi/{username} → creator economy identity

CashApp profiles at cash.app/${username} show:
  - Full name (usually first + last)
  - Profile picture
  - $cashtag

Venmo profiles (via public API):
  - Full name
  - Profile picture URL
  - Transactions (if public)
"""
from __future__ import annotations

import re

from ..http import Client, describe
from ..models import Finding, ModuleResult


async def cashapp_venmo(client: Client, seed: str) -> ModuleResult:
    """CashApp + Venmo + PayPal.me financial platform OSINT."""
    handle = seed.strip().lstrip("@").lstrip("$")
    if not handle:
        return ModuleResult(skipped="cashapp_venmo: no handle")

    findings: list[Finding] = []

    # 1. CashApp $cashtag
    try:
        cash_resp = await client.get(
            "https://cash.app/$" + handle,
            headers={
                "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                              "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Safari/537.36",
            },
            timeout=5.0,
            follow_redirects=True,
        )
        if cash_resp.status_code == 200:
            html = cash_resp.text
            # CashApp JSON embed or og:title
            og_title_m = re.search(r'<meta property="og:title" content="([^"]{3,80})"', html)
            name_m = re.search(r'"display_name"\s*:\s*"([^"]{2,80})"', html)
            avatar_m = re.search(r'"avatar"\s*:\s*"(https://[^"]{10,200})"', html)
            is_biz_m = re.search(r'"is_business"\s*:\s*(true|false)', html)

            full_name = ""
            if name_m:
                full_name = name_m.group(1)
            elif og_title_m:
                og = og_title_m.group(1)
                n_m = re.match(r"Pay (.+) on Cash App", og)
                if n_m:
                    full_name = n_m.group(1).strip()

            if full_name:
                is_biz = is_biz_m and is_biz_m.group(1) == "true"
                findings.append(Finding(
                    kind="account", source="cashapp_venmo",
                    title="CashApp: $" + handle + " = " + full_name
                          + (" [Business]" if is_biz else ""),
                    url="https://cash.app/$" + handle,
                    snippet="CashApp $" + handle + " → " + full_name,
                    evidence="profile_page", tier=1,
                    data={"class": "account", "platform": "cashapp"},
                ))
                # CashApp requires real name → high confidence
                if not is_biz and full_name.lower() not in (handle.lower(),):
                    findings.append(Finding(
                        kind="identity", source="cashapp_venmo",
                        title="CashApp real name: " + full_name,
                        url="https://cash.app/$" + handle,
                        snippet="CashApp $cashtag real name: " + full_name,
                        evidence="profile_page", tier=1,
                        data={"class": "name", "value": full_name},
                    ))
            elif "Profile not found" not in html and "not found" not in html.lower():
                findings.append(Finding(
                    kind="account", source="cashapp_venmo",
                    title="CashApp: $" + handle + " exists",
                    url="https://cash.app/$" + handle,
                    snippet="CashApp account found: $" + handle,
                    evidence="profile_page", tier=2,
                    data={"class": "account", "platform": "cashapp"},
                ))
    except Exception:
        pass

    # 2. PayPal.me
    try:
        pp_resp = await client.get(
            "https://www.paypal.com/paypalme/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
            timeout=4.0,
            follow_redirects=True,
        )
        if pp_resp.status_code == 200:
            html = pp_resp.text
            pp_name_m = re.search(r'<meta property="og:title" content="([^"]{3,100})"', html)
            if pp_name_m:
                pp_title = pp_name_m.group(1)
                n_m = re.match(r"Send (.+?) money", pp_title) or re.match(r"Pay (.+)", pp_title)
                pp_name = n_m.group(1) if n_m else pp_title.replace(" | PayPal", "").strip()
                if pp_name and len(pp_name) > 1 and pp_name.lower() != handle.lower():
                    findings.append(Finding(
                        kind="account", source="cashapp_venmo",
                        title="PayPal.me: " + pp_name,
                        url="https://www.paypal.com/paypalme/" + handle,
                        snippet="PayPal.me/" + handle + " → " + pp_name,
                        evidence="profile_page", tier=1,
                        data={"class": "account", "platform": "paypal"},
                    ))
                    if re.match(r'^[A-Z][a-z]+ [A-Z][a-z]+$', pp_name):
                        findings.append(Finding(
                            kind="identity", source="cashapp_venmo",
                            title="PayPal.me real name: " + pp_name,
                            url="https://www.paypal.com/paypalme/" + handle,
                            snippet="PayPal.me real name=" + pp_name,
                            evidence="profile_page", tier=1,
                            data={"class": "name", "value": pp_name},
                        ))
    except Exception:
        pass

    # 3. Ko-fi creator profile
    try:
        kofi_resp = await client.get(
            "https://ko-fi.com/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
            timeout=4.0,
            follow_redirects=True,
        )
        if kofi_resp.status_code == 200:
            html = kofi_resp.text
            kofi_title_m = re.search(r'<title>([^<]{3,80})</title>', html)
            kofi_bio_m = re.search(r'<meta name="description" content="([^"]{5,300})"', html)
            if kofi_title_m:
                kofi_title = kofi_title_m.group(1)
                kofi_name = re.sub(r'\s*[|—].*$', '', kofi_title).strip()
                if kofi_name and kofi_name.lower() != handle.lower() and len(kofi_name) > 2:
                    findings.append(Finding(
                        kind="account", source="cashapp_venmo",
                        title="Ko-fi: " + kofi_name,
                        url="https://ko-fi.com/" + handle,
                        snippet="Ko-fi creator=" + kofi_name,
                        evidence="profile_page", tier=2,
                        data={"class": "account", "platform": "kofi"},
                    ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="cashapp_venmo: not found on CashApp, PayPal.me, or Ko-fi")
    return ModuleResult(findings=findings)
