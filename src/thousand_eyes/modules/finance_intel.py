"""Finance and payment platform intelligence (passive / public only).

Financial platforms often expose real names for payment trust and accountability.

Sources:
  1. Venmo (keyless!):
     GET https://venmo.com/{handle}
     og:title: "Pay {Full Name} on Venmo" ← REAL NAME!

  2. CashApp (keyless!):
     GET https://cash.app/${handle}
     og:title: "{Full Name} - $cashtag" or "{handle} - Cash App" ← sometimes REAL NAME!

  3. Robinhood (keyless!):
     GET https://robinhood.com/u/{handle}
     og:title: "{Full Name} - Robinhood Profile" ← sometimes REAL NAME!

  4. Coinbase Pay (keyless!):
     GET https://pay.coinbase.com/buy/select-asset?destinationWallet={handle}
     og:title / JSON
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


async def finance_intel(client: Client, seed: str) -> ModuleResult:
    """Finance intel: Venmo (real name!), CashApp, Robinhood profile."""
    handle = seed.strip().lstrip("@").lstrip("$")
    if not handle:
        return ModuleResult(skipped="finance_intel: no handle")

    findings: list[Finding] = []

    # 1. Venmo public profile (real name!)
    try:
        ve_resp = await client.get(
            "https://venmo.com/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if ve_resp.status_code == 200:
            html = ve_resp.text
            og_title_m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html, re.IGNORECASE)
            og_title = og_title_m.group(1).strip() if og_title_m else ""
            # Pattern: "Pay Full Name on Venmo"
            ve_name_m = re.match(r'^Pay\s+(.+?)\s+on\s+Venmo', og_title, re.IGNORECASE)
            if not ve_name_m:
                ve_name = re.sub(r'\s*[-–]\s*Venmo.*$', '', og_title, flags=re.IGNORECASE).strip()
                ve_name = re.sub(r'^Pay\s+', '', ve_name, flags=re.IGNORECASE).strip()
            else:
                ve_name = ve_name_m.group(1).strip()

            if ve_name and ve_name.lower() not in {handle.lower(), "venmo", ""} and "venmo" not in ve_name.lower():
                findings.append(Finding(
                    kind="identity", source="finance_intel",
                    title="Venmo: @" + handle + " → " + ve_name,
                    url="https://venmo.com/" + handle,
                    snippet="Venmo: handle=" + handle + " name=" + ve_name + " [payment platform - financial accountability]",
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "venmo",
                          "value": handle, "real_name": ve_name},
                ))
    except Exception:
        pass

    # 2. CashApp public profile
    try:
        ca_resp = await client.get(
            "https://cash.app/$" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if ca_resp.status_code == 200:
            html2 = ca_resp.text
            og_title_m2 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html2, re.IGNORECASE)
            og_title2 = og_title_m2.group(1).strip() if og_title_m2 else ""
            # Pattern: "Full Name - $cashtag" or "Full Name | Cash App"
            ca_name = re.sub(r'\s*[-–|]\s*\$.*$', '', og_title2).strip()
            ca_name = re.sub(r'\s*[-–|]\s*Cash\s*App.*$', '', ca_name, flags=re.IGNORECASE).strip()

            if ca_name and ca_name.lower() not in {handle.lower(), "cash app", ""} and "cash" not in ca_name.lower():
                findings.append(Finding(
                    kind="identity", source="finance_intel",
                    title="CashApp: $" + handle + " → " + ca_name,
                    url="https://cash.app/$" + handle,
                    snippet="CashApp: handle=$" + handle + " name=" + ca_name + " [payment platform]",
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "cashapp",
                          "value": handle, "real_name": ca_name},
                ))
    except Exception:
        pass

    # 3. Robinhood public profile
    try:
        rh_resp = await client.get(
            "https://robinhood.com/u/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if rh_resp.status_code == 200:
            html3 = rh_resp.text
            og_title_m3 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html3, re.IGNORECASE)
            og_title3 = og_title_m3.group(1).strip() if og_title_m3 else ""
            rh_name = re.sub(r'\s*[-–]\s*Robinhood.*$', '', og_title3, flags=re.IGNORECASE).strip()
            rh_name = re.sub(r'\s*Profile$', '', rh_name, flags=re.IGNORECASE).strip()

            if rh_name and rh_name.lower() not in {handle.lower(), "robinhood", ""} and "robinhood" not in rh_name.lower():
                findings.append(Finding(
                    kind="identity", source="finance_intel",
                    title="Robinhood: @" + handle + " → " + rh_name,
                    url="https://robinhood.com/u/" + handle,
                    snippet="Robinhood: handle=" + handle + " name=" + rh_name + " [investment platform]",
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "robinhood",
                          "value": handle, "real_name": rh_name},
                ))
    except Exception:
        pass

    # 4. Coinbase Pay (wallet address lookup)
    try:
        cb_resp = await client.get(
            "https://pay.coinbase.com/buy/select-asset",
            params={"destinationWallet": handle},
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if cb_resp.status_code == 200:
            html4 = cb_resp.text
            og_title_m4 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html4, re.IGNORECASE)
            og_title4 = og_title_m4.group(1).strip() if og_title_m4 else ""
            cb_name = re.sub(r'\s*[-–|]\s*Coinbase.*$', '', og_title4, flags=re.IGNORECASE).strip()

            if cb_name and cb_name.lower() not in {handle.lower(), "coinbase", ""} and "coinbase" not in cb_name.lower():
                findings.append(Finding(
                    kind="identity", source="finance_intel",
                    title="Coinbase: " + handle + " → " + cb_name,
                    url="https://pay.coinbase.com/buy/select-asset?destinationWallet=" + handle,
                    snippet="Coinbase Pay: wallet=" + handle + " name=" + cb_name,
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "coinbase",
                          "value": handle, "real_name": cb_name},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="finance_intel: no data for @" + handle)
    return ModuleResult(findings=findings)
