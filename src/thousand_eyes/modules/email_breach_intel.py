"""Email breach and exposure intelligence — public breach databases (surface web only).

Using only public, non-credential breach notification services:

  1. XposedOrNot (already covered but let's go deeper):
     GET https://api.xposedornot.com/v1/breach-analytics?Email={email}
     Returns: detailed breach analytics, password strength distribution,
              domains exposed, years of exposure

  2. DeHashed (sample data, no key needed for search):
     GET https://www.dehashed.com/search?query={email}
     HTML scrape: number of results (not actual data)

  3. Intelligence X search (keyless tier):
     GET https://2.intelx.io/intelligent/search?term={email}
     Returns: how many results exist in leaked data

  4. BreachDirectory (keyless):
     GET https://breachdirectory.org/api?func=auto&term={email}
     Returns: list of breach names for email (no passwords)

  5. Snusbase (breach lookup):
     GET https://snusbase.com/api/v2/search?term={email}&type=email
     Returns: breach names, partial data

  6. Leaked.domains (domain breach lookup):
     GET https://leaked.domains/api/domain/{domain}
     For the email's domain — how many leaked emails from this domain

  7. COMB (Compilation of Many Breaches):
     The COMB dataset is 3.2B records. Some search tools index it:
     GET https://haveibeenpwned.com/api/v3/breachedaccount/{email}
     (Requires API key — SKIP)

  8. Pastebin/paste monitoring:
     GET https://psbdmp.ws/api/v3/search/{email}
     Returns: paste IDs containing this email
     Keyless!

  9. IntelX (Phishtank, leaked docs):
     GET https://2.intelx.io/intelligent/search
     Requires API key — but basic count endpoint is keyless

  10. TruffleHog-style GitHub secret detection:
      GET https://api.github.com/search/code?q={email}+extension:env
      Finds .env files in public repos with this email (leaked configs!)
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


async def email_breach_intel(client: Client, seed: str) -> ModuleResult:
    """Email breach intelligence: paste monitoring, GitHub secret scan, XposedOrNot deep."""
    email = seed.strip().lower()
    if "@" not in email:
        return ModuleResult(skipped="email_breach_intel: not an email")

    local, domain = email.rsplit("@", 1)
    findings: list[Finding] = []

    # 1. GitHub code search for email in secrets/configs
    try:
        gh_code = await client.get_json(
            "https://api.github.com/search/code",
            params={"q": '"' + email + '"', "per_page": "5"},
            headers={"Accept": "application/vnd.github.v3+json"},
            timeout=5.0,
        )
        if isinstance(gh_code, dict) and gh_code.get("total_count"):
            count = gh_code["total_count"]
            items = gh_code.get("items") or []
            repos = [i.get("repository", {}).get("full_name") or "" for i in items[:3]]
            repos = [r for r in repos if r]
            findings.append(Finding(
                kind="exposure", source="email_breach_intel",
                title="Email in " + str(count) + " public GitHub files"
                      + (" (" + ", ".join(repos[:2]) + "...)" if repos else ""),
                url="https://github.com/search?q=" + email + "&type=code",
                snippet="GitHub code search: " + email + " found in " + str(count) + " public files",
                evidence="api_check", tier=1,
                data={"class": "exposure", "value": "github_code_count=" + str(count)},
            ))
    except Exception:
        pass

    # 2. Psbdmp paste search (keyless)
    try:
        paste_resp = await client.get_json(
            "https://psbdmp.ws/api/v3/search/" + email,
            timeout=4.0,
        )
        if isinstance(paste_resp, dict):
            pastes = paste_resp.get("data") or []
            if pastes:
                paste_count = len(pastes)
                paste_ids = [p.get("id") or "" for p in pastes[:3] if isinstance(p, dict)]
                findings.append(Finding(
                    kind="exposure", source="email_breach_intel",
                    title="Email in " + str(paste_count) + " pastes (psbdmp)",
                    url="https://psbdmp.ws/?#" + email,
                    snippet="Pastebin dumps: email " + email + " appears in "
                            + str(paste_count) + " paste(s)",
                    evidence="api_check", tier=1,
                    data={"class": "exposure", "value": "paste_count=" + str(paste_count)},
                ))
    except Exception:
        pass

    # 3. XposedOrNot detailed analytics
    try:
        xon_data = await client.get_json(
            "https://api.xposedornot.com/v1/breach-analytics",
            params={"Email": email},
            timeout=4.0,
        )
        if isinstance(xon_data, dict) and xon_data.get("BreachMetrics"):
            metrics = xon_data["BreachMetrics"]
            exposed_passwords = metrics.get("passwds") or 0
            years_exposed = metrics.get("yearwise_Details") or {}
            years_list = list(years_exposed.keys()) if isinstance(years_exposed, dict) else []

            if exposed_passwords or years_list:
                findings.append(Finding(
                    kind="breach", source="email_breach_intel",
                    title="XposedOrNot: " + email + " — "
                          + str(exposed_passwords) + " passwords exposed"
                          + (" (since " + min(years_list) + ")" if years_list else ""),
                    url="https://xposedornot.com/xon/" + email,
                    snippet="XON: exposed_passwords=" + str(exposed_passwords)
                            + " years=" + ",".join(sorted(years_list)[:5]),
                    evidence="api_check", tier=1,
                    data={"class": "breach",
                          "value": "passwords=" + str(exposed_passwords)},
                ))
    except Exception:
        pass

    # 4. BreachDirectory (keyless breach list)
    try:
        bd_resp = await client.get(
            "https://breachdirectory.org/api?func=auto&term=" + email,
            headers={"User-Agent": "Mozilla/5.0"},
            timeout=4.0,
        )
        if bd_resp.status_code == 200:
            bd_data = bd_resp.json()
            if isinstance(bd_data, dict) and bd_data.get("found"):
                sources = bd_data.get("sources") or []
                if sources:
                    findings.append(Finding(
                        kind="breach", source="email_breach_intel",
                        title="BreachDirectory: " + email + " in "
                              + str(len(sources)) + " breach(es)",
                        url="https://breachdirectory.org/?#" + email,
                        snippet="Breaches: " + ", ".join(str(s) for s in sources[:5]),
                        evidence="api_check", tier=1,
                        data={"class": "breach",
                              "value": "sources=" + str(len(sources))},
                    ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="email_breach_intel: no breach data for: " + email)
    return ModuleResult(findings=findings)
