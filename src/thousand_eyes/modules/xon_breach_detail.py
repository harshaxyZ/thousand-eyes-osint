"""XposedOrNot detailed breach intelligence — keyless, shows exact leaked field names.

XposedOrNot has a free public API that returns:
- Exact breach names (LinkedIn, Adobe, Collection#1, etc.)
- Exact data types leaked (passwords, emails, phone numbers, etc.)
- Password status (exposed, hashed, plaintext)
No API key required.
"""
from __future__ import annotations

from ..http import Client
from ..models import Finding, ModuleResult

# Field names that mean the user's security is directly at risk
_CRITICAL_FIELDS = {"passwords", "password", "plaintext_passwords",
                    "phone_numbers", "physical_addresses", "dates_of_birth",
                    "social_security_numbers", "credit_cards", "bank_accounts",
                    "passport_numbers", "government_issued_ids", "pins"}


async def xon_breach_detail(client: Client, seed: str) -> ModuleResult:
    """XposedOrNot: email → real breach names + exact leaked field types (keyless)."""
    email = seed.strip().lower()
    if "@" not in email:
        return ModuleResult(skipped="xon_breach_detail: not an email")

    findings: list[Finding] = []

    # 1. XposedOrNot check-email endpoint (free, no key)
    try:
        resp = await client.get(
            f"https://api.xposedornot.com/v1/check-email/{email}",
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if resp.status_code == 200:
            data = resp.json()
            # Response: {"exposed_breaches": {"BreachName": {"exposed_data": [...], "year": "YYYY", ...}}}
            exposed = data.get("exposed_breaches", {})
            if exposed and isinstance(exposed, dict):
                total = len(exposed)
                all_critical = []

                for breach_name, breach_info in exposed.items():
                    if not isinstance(breach_info, dict):
                        continue
                    fields = breach_info.get("exposed_data", [])
                    year = breach_info.get("year", "")
                    domain = breach_info.get("domain", "")
                    pwn_count = breach_info.get("breachCount", 0)

                    critical = [f for f in fields if f.lower().replace(" ", "_") in _CRITICAL_FIELDS
                                or "password" in f.lower() or "phone" in f.lower()]
                    if critical:
                        all_critical.extend(critical)

                    findings.append(Finding(
                        kind="breach", source="xon_breach_detail",
                        title=f"DATA BREACH: {breach_name}" +
                              (f" ({year})" if year else "") +
                              (f" ⚠ CRITICAL: {', '.join(critical[:3])}" if critical else ""),
                        url=f"https://xposedornot.com/xposed/#/xposed/{email}",
                        snippet=f"Breach {breach_name}: {email} exposed. "
                                f"Fields: {', '.join(fields)}" +
                                (f". Count: {pwn_count:,}" if pwn_count else ""),
                        evidence="email_keyed", tier=1,
                        data={"class": "exposure", "breach": breach_name,
                              "year": year, "domain": domain,
                              "data_classes": str(fields), "critical_fields": critical},
                    ))

                # Summary
                findings.append(Finding(
                    kind="breach", source="xon_breach_detail",
                    title=f"TOTAL BREACHES: {total} breaches — {email} is EXPOSED",
                    url=f"https://xposedornot.com/xposed/#/xposed/{email}",
                    snippet=f"Email {email} found in {total} data breach(es). " +
                            (f"⚠ CRITICAL: {', '.join(set(all_critical[:5]))} leaked!"
                             if all_critical else "No passwords directly found."),
                    evidence="email_keyed", tier=1,
                    data={"class": "exposure", "total_breaches": total,
                          "critical_fields": list(set(all_critical))},
                ))
        elif resp.status_code == 404:
            # Clean email - still report it
            findings.append(Finding(
                kind="exposure", source="xon_breach_detail",
                title=f"NO BREACHES: {email} — not found in XposedOrNot database",
                url=f"https://xposedornot.com/xposed/#/xposed/{email}",
                snippet=f"Email {email} not found in XposedOrNot breach database.",
                evidence="email_keyed", tier=2,
                data={"class": "exposure", "total_breaches": 0},
            ))
    except Exception:
        pass

    # 2. XposedOrNot analytics (breach statistics, also free)
    if not findings:
        try:
            analytics = await client.get(
                f"https://api.xposedornot.com/v1/breach-analytics?email={email}",
                headers={"User-Agent": "Mozilla/5.0"},
            )
            if analytics.status_code == 200:
                adata = analytics.json()
                exposure_stats = adata.get("ExposureStats", {})
                risk = adata.get("BreachMetrics", {}).get("risk", [])
                if exposure_stats:
                    total = exposure_stats.get("site", 0)
                    if total > 0:
                        findings.append(Finding(
                            kind="exposure", source="xon_breach_detail",
                            title=f"BREACH ANALYTICS: {email} — {total} site(s) breached",
                            url=f"https://xposedornot.com/xposed/#/xposed/{email}",
                            snippet=f"XON analytics: {total} breach site(s) for {email}. " +
                                    (f"Risk: {risk}" if risk else ""),
                            evidence="email_keyed", tier=1,
                            data={"class": "exposure", "total_breaches": total,
                                  "risk": risk},
                        ))
        except Exception:
            pass

    # 3. EmailRep.io (keyless, shows breach data)
    try:
        er = await client.get(
            f"https://emailrep.io/{email}",
            headers={"User-Agent": "thousand-eyes/1.0", "Accept": "application/json"},
        )
        if er.status_code == 200:
            ed = er.json()
            details = ed.get("details", {})
            breach_count = details.get("breach_count", 0)
            profiles = details.get("profiles", [])
            first_breach = details.get("first_seen", "")
            last_breach = details.get("last_seen", "")
            reputation = ed.get("reputation", "")
            suspicious = ed.get("suspicious", False)

            if breach_count and breach_count > 0:
                findings.append(Finding(
                    kind="breach", source="xon_breach_detail",
                    title=f"EMAILREP: {breach_count} breach(es) for {email}"
                          + (f" — first seen {first_breach}" if first_breach else ""),
                    url=f"https://emailrep.io/{email}",
                    snippet=f"EmailRep: {breach_count} breaches. Reputation: {reputation}. "
                            + (f"Profiles: {', '.join(profiles[:5])}" if profiles else "")
                            + (f". Suspicious: yes" if suspicious else ""),
                    evidence="email_keyed", tier=1,
                    data={"class": "exposure", "breach": "emailrep_aggregate",
                          "total_breaches": breach_count,
                          "data_classes": "emails, passwords (aggregate)",
                          "critical_fields": ["passwords"] if breach_count > 0 else []},
                ))
            elif profiles:
                findings.append(Finding(
                    kind="signal", source="xon_breach_detail",
                    title=f"EMAILREP: {email} linked to {len(profiles)} profile(s): {', '.join(profiles[:5])}",
                    url=f"https://emailrep.io/{email}",
                    snippet=f"EmailRep profiles: {', '.join(profiles)}. Reputation: {reputation}.",
                    evidence="email_keyed", tier=2,
                    data={"class": "exposure", "profiles": profiles},
                ))
    except Exception:
        pass

    # 4. HaveIBeenPwned free web endpoint (shows breach count without API key)
    try:
        hibp_web = await client.get(
            f"https://haveibeenpwned.com/unifiedsearch/{email}",
            headers={
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
                "Accept": "application/json",
                "Referer": "https://haveibeenpwned.com/",
            },
        )
        if hibp_web.status_code == 200:
            hd = hibp_web.json()
            breaches = hd.get("Breaches", [])
            pastes = hd.get("Pastes", [])
            if breaches:
                total = len(breaches)
                breach_names = [b.get("Name", "") for b in breaches[:8]]
                all_classes = []
                for b in breaches[:8]:
                    all_classes.extend(b.get("DataClasses", []))
                high_val = [c for c in all_classes if any(kw in c.lower()
                            for kw in ["password", "phone", "credit", "ssn", "social security",
                                       "address", "date of birth", "passport"])]

                for b in breaches[:6]:
                    name = b.get("Name", "")
                    year = str(b.get("BreachDate", ""))[:4]
                    classes = b.get("DataClasses", [])
                    is_verified = b.get("IsVerified", False)
                    findings.append(Finding(
                        kind="breach", source="xon_breach_detail",
                        title=f"HIBP BREACH: {name}" + (f" ({year})" if year else "")
                              + (f" ✓verified" if is_verified else "")
                              + (f" — {', '.join(classes[:4])}" if classes else ""),
                        url=f"https://haveibeenpwned.com/account/{email}",
                        snippet=f"HIBP: {name} breach. Fields leaked: {', '.join(classes)}.",
                        evidence="email_keyed", tier=1,
                        data={"class": "exposure", "breach": name, "year": year,
                              "data_classes": str(classes),
                              "critical_fields": [c for c in classes if any(
                                  kw in c.lower() for kw in ["password", "phone", "credit"])]},
                    ))

                findings.append(Finding(
                    kind="breach", source="xon_breach_detail",
                    title=f"HIBP: {total} breaches — {email} COMPROMISED"
                          + (f" ⚠ {', '.join(set(high_val[:3]))}" if high_val else ""),
                    url=f"https://haveibeenpwned.com/account/{email}",
                    snippet=f"HaveIBeenPwned: {total} breach(es). Pastes: {len(pastes)}. "
                            f"Breaches: {', '.join(breach_names[:6])}.",
                    evidence="email_keyed", tier=1,
                    data={"class": "exposure", "total_breaches": total,
                          "breach_names": breach_names,
                          "critical_fields": list(set(high_val))},
                ))
            if pastes:
                findings.append(Finding(
                    kind="breach", source="xon_breach_detail",
                    title=f"HIBP PASTES: {len(pastes)} paste(s) contain {email}",
                    url=f"https://haveibeenpwned.com/account/{email}",
                    snippet=f"Found in {len(pastes)} paste(s) on Pastebin/etc.",
                    evidence="email_keyed", tier=1,
                    data={"class": "exposure", "breach": "paste",
                          "total_pastes": len(pastes)},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error=f"xon_breach_detail: no breach data for {email}")
    return ModuleResult(findings=findings)
