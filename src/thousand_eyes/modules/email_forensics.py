"""Email forensics — deep analysis of an email address itself.

An email address encodes information:
- Username: often real name, birth year, or handle
- Domain: tells us provider, country, company
- Registration date: when was this email created?

Sources:
  1. Email username analysis:
     - Pattern matching: john.doe1990@ → "John Doe, born 1990"
     - Common patterns: firstname.lastname@, firstlast@, firstname_lastname@

  2. Email age via HaveIBeenPwned date:
     Tells us WHICH BREACH and WHEN — reveals approximate account age
     (requires API key for full access)

  3. Email provider MX → real company detection:
     - Company email → employer!
     - University email → student/faculty!
     - ISP email → country/region!

  4. Email at academic domain → LDAP/directory lookup:
     GET https://{university}/people/search?q={email_username}

  5. WHOIS of email domain (already in rdap_domain.py):
     Registration of company → owner/registrant

  6. Email username permutations → social media handles:
     john.doe@gmail.com → johndoe, john_doe, johndoe_, john.doe
     (These permutations feed other arms)

  7. Skype username search (email-keyed):
     GET https://api.skype.com/users/self/contacts/search?searchstring={email}
     Requires auth — SKIP

  8. PayPal/Venmo lookup:
     GET https://www.paypal.com/paypalme/{handle}
     GET https://venmo.com/{handle}
     PayPal.me pages are publicly viewable!

  9. Cash App (keyless!):
     GET https://cash.app/${handle}
     og:title: "{Full Name}'s Cash App" ← REAL NAME!

  10. Wise/TransferWise (keyless!):
       GET https://wise.com/{handle}

STRATEGY: PayPal.me (confirms PayPal account), Cash App (REAL NAME!), email username decomposition
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


def _decompose_email_username(username: str) -> dict:
    """Try to extract first/last name and birth year from email username."""
    result = {"first": "", "last": "", "year": "", "variations": []}

    # Try to find a 4-digit year
    year_m = re.search(r'(19[6-9]\d|20[0-2]\d)', username)
    if year_m:
        result["year"] = year_m.group(1)
        username_no_year = username.replace(year_m.group(1), "")
    else:
        username_no_year = username

    # Clean the username
    clean = re.sub(r'[._\-]', ' ', username_no_year).strip()
    words = [w for w in clean.split() if len(w) > 1]

    if len(words) == 2:
        result["first"] = words[0].capitalize()
        result["last"] = words[1].capitalize()
    elif len(words) == 1 and len(words[0]) > 4:
        # Could be "johndoe" → "John" + "doe" (harder to split)
        pass

    # Generate handle variations
    if result["first"] and result["last"]:
        f, l = result["first"].lower(), result["last"].lower()
        result["variations"] = [
            f + l,
            f + "_" + l,
            f + "." + l,
            f + l[0],
            f[0] + l,
        ]

    return result


async def email_forensics(client: Client, seed: str) -> ModuleResult:
    """Email forensics: Cash App (real name!), PayPal.me, email username decomposition + handle variations."""
    seed_clean = seed.strip().lower()
    if "@" not in seed_clean:
        return ModuleResult(skipped="email_forensics: not an email")

    username, domain = seed_clean.split("@", 1)
    findings: list[Finding] = []

    # 1. Cash App (og:title has REAL NAME!)
    try:
        cash_resp = await client.get(
            "https://cash.app/$" + username,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if cash_resp.status_code == 200:
            html = cash_resp.text
            title_m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html, re.IGNORECASE)
            og_title = title_m.group(1).strip() if title_m else ""

            if og_title and "Cash App" in og_title:
                # Format: "{Full Name}'s Cash App" or "Pay {Full Name} $1+"
                cash_name = og_title.replace("'s Cash App", "").replace("Pay ", "").strip()
                # Remove "$1+" type suffixes
                cash_name = re.sub(r'\s*\$\d+\+.*$', '', cash_name).strip()
                if cash_name and cash_name.lower() != username.lower() and len(cash_name) > 2:
                    findings.append(Finding(
                        kind="identity", source="email_forensics",
                        title="Cash App: " + cash_name + " ($" + username + ")",
                        url="https://cash.app/$" + username,
                        snippet="Cash App: name=" + cash_name + " cashtag=" + username,
                        evidence="page_check", tier=1,
                        data={"class": "identity", "platform": "cashapp",
                              "value": username,
                              "real_name": cash_name},
                    ))
    except Exception:
        pass

    # 2. PayPal.me (confirms PayPal account + shows display name)
    try:
        pp_resp = await client.get(
            "https://www.paypal.com/paypalme/" + username,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if pp_resp.status_code == 200:
            html2 = pp_resp.text
            title_m2 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html2, re.IGNORECASE)
            og_title2 = title_m2.group(1).strip() if title_m2 else ""

            if og_title2 and "PayPal" in og_title2:
                # Format: "Pay {Name} with PayPal" or "{Name} - PayPal.Me"
                pp_name = og_title2.replace("Pay ", "").replace(" with PayPal", "").replace("- PayPal.Me", "").replace("| PayPal", "").strip()
                if pp_name and len(pp_name) > 2:
                    findings.append(Finding(
                        kind="identity", source="email_forensics",
                        title="PayPal.me: " + pp_name + " (@" + username + ")",
                        url="https://www.paypal.com/paypalme/" + username,
                        snippet="PayPal.me: name=" + pp_name + " handle=" + username,
                        evidence="page_check", tier=1,
                        data={"class": "identity", "platform": "paypal",
                              "value": username,
                              "real_name": pp_name},
                    ))
    except Exception:
        pass

    # 3. Email username decomposition → structured name + handle variations
    decomp = _decompose_email_username(username)
    if decomp["first"] and decomp["last"]:
        full_name = decomp["first"] + " " + decomp["last"]
        year = decomp["year"]

        findings.append(Finding(
            kind="signal", source="email_forensics",
            title="Email username analysis: " + seed_clean
                  + " → " + full_name
                  + (" (born ~" + year + ")" if year else ""),
            url="",
            snippet="Email pattern analysis: username=" + username
                    + " parsed_name=" + full_name
                    + (" year=" + year if year else "")
                    + " variations=" + ",".join(decomp["variations"][:3]),
            evidence="heuristic", tier=2,
            data={"class": "identity", "value": full_name,
                  "parsed_first": decomp["first"],
                  "parsed_last": decomp["last"],
                  "birth_year": year},
            emit_lead={"kind": "name", "value": full_name},
        ))

    # 4. Academic domain → indicates student/faculty
    if domain.endswith(".edu") or any(x in domain for x in [".ac.uk", ".edu.au", ".ac.in", ".ac.jp"]):
        institution = domain.replace(".edu", "").replace(".ac.uk", "").replace(".edu.au", "").strip()
        findings.append(Finding(
            kind="signal", source="email_forensics",
            title="Academic email: " + seed_clean + " → " + institution + " student/faculty",
            url="https://" + domain,
            snippet="Academic email: domain=" + domain + " → institution=" + institution,
            evidence="heuristic", tier=1,
            data={"class": "news", "value": "academic_affiliation=" + institution},
        ))

    if not findings:
        return ModuleResult(error="email_forensics: no forensics data for: " + seed_clean)
    return ModuleResult(findings=findings)
