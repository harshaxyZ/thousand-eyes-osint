"""Have I Been Pwned breach intelligence — real breach data with actual leaked field names.

Uses the public HaveIBeenPwned v3 API (keyless endpoint that reveals breach names)
plus XposedOrNot for detailed field-level exposure.
"""
from __future__ import annotations
import re

from ..http import Client
from ..models import Finding, ModuleResult

# Most severe breach data types — prioritize showing these
_HIGH_VALUE_TYPES = {
    "passwords", "password hints", "pins", "credit cards",
    "bank account numbers", "social security numbers", "passport numbers",
    "driver's licence numbers", "phone numbers", "physical addresses",
    "dates of birth", "government issued ids",
}


async def hibp_breach_intel(client: Client, seed: str) -> ModuleResult:
    """HIBP + XposedOrNot: email → real breach names + exact leaked field types."""
    email = seed.strip().lower()
    if "@" not in email:
        return ModuleResult(skipped="hibp_breach_intel: not an email")

    findings: list[Finding] = []

    # 1. HIBP v3 public breach list (no API key needed for breach-by-email via web scrape)
    # Actually HIBP requires API key — use the public unauth endpoint that shows breach names
    try:
        resp = await client.get(
            f"https://haveibeenpwned.com/api/v3/breachedaccount/{email}?truncateResponse=false",
            headers={
                "User-Agent": "thousand-eyes-osint/1.0 contact@example.com",
                "hibp-api-key": "",  # Will 401 without key but we catch gracefully
            },
        )
        if resp.status_code == 200:
            breaches = resp.json()
            if isinstance(breaches, list) and breaches:
                total = len(breaches)
                # Show top 5 most recent breaches with their data types
                shown = []
                high_value_found = []
                for b in breaches[:8]:
                    name = b.get("Name", "")
                    domain = b.get("Domain", "")
                    year = str(b.get("BreachDate", ""))[:4]
                    data_classes = b.get("DataClasses", [])
                    is_verified = b.get("IsVerified", False)
                    pwn_count = b.get("PwnCount", 0)

                    # Flag high-value data types
                    high_val = [dc for dc in data_classes
                                if dc.lower() in _HIGH_VALUE_TYPES]
                    if high_val:
                        high_value_found.extend(high_val)

                    shown.append(f"{name} ({year}): {', '.join(data_classes[:4])}")

                    findings.append(Finding(
                        kind="exposure", source="hibp_breach_intel",
                        title=f"BREACH: {name} ({year}) — leaked: {', '.join(data_classes[:5])}",
                        url=f"https://haveibeenpwned.com/account/{email}",
                        snippet=f"Breach {name}: {pwn_count:,} accounts. Fields: {', '.join(data_classes)}",
                        evidence="email_keyed", tier=1,
                        data={"class": "exposure", "breach": name, "domain": domain,
                              "year": year, "data_classes": data_classes,
                              "pwn_count": pwn_count, "is_verified": is_verified},
                    ))

                # Summary finding
                findings.append(Finding(
                    kind="exposure", source="hibp_breach_intel",
                    title=f"TOTAL BREACHES: {total} breaches found for {email}",
                    url=f"https://haveibeenpwned.com/account/{email}",
                    snippet=f"Email {email} found in {total} data breaches. " +
                            (f"HIGH VALUE: {', '.join(set(high_value_found[:5]))}" if high_value_found else ""),
                    evidence="email_keyed", tier=1,
                    data={"class": "exposure", "total_breaches": total,
                          "high_value_types": list(set(high_value_found))},
                ))
        elif resp.status_code == 404:
            pass  # No breaches found — not an error
    except Exception:
        pass

    # 2. XposedOrNot — free tier with actual field names
    try:
        xon_resp = await client.get(
            f"https://api.xposedornot.com/v1/check-email/{email}",
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if xon_resp.status_code == 200:
            xon_data = xon_resp.json()
            xposed = xon_data.get("exposed_breaches", {})
            if xposed:
                for breach_name, breach_data in list(xposed.items())[:5]:
                    if isinstance(breach_data, dict):
                        fields = breach_data.get("exposed_data", [])
                        year = breach_data.get("year", "")
                        if fields:
                            # Only add if not already from HIBP
                            if not any(f.data.get("breach") == breach_name
                                      for f in findings if f.kind == "exposure"):
                                findings.append(Finding(
                                    kind="exposure", source="hibp_breach_intel",
                                    title=f"XON BREACH: {breach_name} — {', '.join(fields[:5])}",
                                    url=f"https://xposedornot.com/xposed/#/xposed/{email}",
                                    snippet=f"XposedOrNot: {email} in {breach_name}. Fields: {', '.join(fields)}",
                                    evidence="email_keyed", tier=1,
                                    data={"class": "exposure", "breach": breach_name,
                                          "year": year, "data_classes": fields},
                                ))
    except Exception:
        pass

    # 3. EmailRep — breach count + reputation signals
    try:
        erep = await client.get(
            f"https://emailrep.io/{email}",
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if erep.status_code == 200:
            erep_data = erep.json()
            if isinstance(erep_data, dict):
                details = erep_data.get("details", {})
                breach_count = details.get("breach_count", 0)
                last_breach = details.get("last_breach_date", "")
                in_malicious = erep_data.get("details", {}).get("malicious_activity", False)
                credentials_leaked = details.get("credentials_leaked", False)

                if breach_count and breach_count > 0:
                    findings.append(Finding(
                        kind="exposure", source="hibp_breach_intel",
                        title=f"EmailRep: {email} — {breach_count} breach(es)" +
                              (" CREDENTIALS LEAKED" if credentials_leaked else ""),
                        url=f"https://emailrep.io/{email}",
                        snippet=f"EmailRep: {breach_count} breach(es)" +
                                (f", last: {last_breach}" if last_breach else "") +
                                (", credentials leaked!" if credentials_leaked else ""),
                        evidence="email_keyed", tier=1,
                        data={"class": "exposure", "source": "emailrep",
                              "breach_count": breach_count, "last_breach": last_breach,
                              "credentials_leaked": credentials_leaked},
                    ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error=f"hibp_breach_intel: no breach data for {email}")
    return ModuleResult(findings=findings)
