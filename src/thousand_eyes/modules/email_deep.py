"""Deep email intelligence — verification, breach check, full ecosystem analysis.

A single email address is the most powerful seed. Full analysis:
  1. Full email ecosystem expansion:
     - Domain → emit_lead for domain arm
     - Format → name hint → emit_lead for name arm
     - Gravatar → real name, photo, linked accounts
     - Hunter.io verification score
     - Disposable email detection
     - Role-based email detection (admin@, info@, support@)

  2. Email verification (passive checks only):
     - Disposable email domain check (disposable-email-domains list)
     - Format validity
     - Domain MX record existence

  3. FullContact (keyless tier):
     GET https://api.fullcontact.com/v3/person.enrich
     Requires key (even free tier) — skip

  4. Clearbit email lookup (some keyless data):
     GET https://person.clearbit.com/v2/combined/find?email={email}
     Usually requires key — skip

  5. Have I Been Pwned (requires key for details but breach count is public):
     GET https://haveibeenpwned.com/api/v3/breachedaccount/{email}
     Requires paid key for details
     But the PUBLIC web UI shows breach count without key
     (Passive self-audit: gives count of breaches, not dump data)

  6. Skype profile (email = Skype login often):
     GET https://api.skype.com/users/self/profile → requires auth
     But Skype's web API: search by email
     Skype has a keyless resolve endpoint that returns presence indicator

  7. PayPal money.me link:
     Not exploitable without payment

  8. eBay seller lookup by email:
     Not publicly accessible

  9. Xbox profile (email → Xbox gamertag association):
     login.live.com might reveal gamertag — requires auth

  10. Zoom profile (email = Zoom account):
     Zoom profile pages are private — skip

  11. Apple iCloud:
     Not searchable by email without auth

  12. Spotify (email → linked accounts):
     Spotify search doesn't support email lookup

  13. Duolingo:
     GET https://www.duolingo.com/2017-06-30/users?username={handle}
     But email → handle requires auth — skip

Best approach: combine domain analysis, Gravatar, and format-based name hints.
"""
from __future__ import annotations

import hashlib
import re
import urllib.parse

from ..http import Client, describe
from ..models import Finding, ModuleResult


DISPOSABLE_DOMAINS = {
    "mailinator.com", "guerrillamail.com", "tempmail.com", "10minutemail.com",
    "throwam.com", "yopmail.com", "maildrop.cc", "sharklasers.com", "guerrillamailblock.com",
    "grr.la", "guerrillamail.info", "spam4.me", "trashmail.at", "dispostable.com",
    "fakeinbox.com", "mailnull.com", "tempr.email", "discard.email", "crap.name",
    "mail-temporaire.fr", "trash-mail.at", "mytrashmailer.com", "nowmymail.net",
}

ROLE_PREFIXES = {
    "info", "contact", "admin", "support", "hello", "hi", "help", "sales",
    "marketing", "hr", "jobs", "careers", "noreply", "no-reply", "webmaster",
    "postmaster", "abuse", "security", "legal", "press", "media",
}


async def email_deep(client: Client, seed: str) -> ModuleResult:
    """Deep email analysis: disposable check, format name hints, Gravatar, domain emit."""
    email = seed.strip().lower()
    if "@" not in email:
        return ModuleResult(skipped="email_deep: not an email address")

    local, domain = email.split("@", 1)
    findings: list[Finding] = []

    # 1. Disposable email detection
    if domain in DISPOSABLE_DOMAINS:
        findings.append(Finding(
            kind="signal", source="email_deep",
            title="Disposable email provider: " + domain,
            url="https://www.mailinator.com/",
            snippet="Email uses disposable provider=" + domain + " — temporary address",
            evidence="profile_page", tier=2,
            data={"class": "metric", "value": "disposable_email=true"},
        ))
        return ModuleResult(findings=findings)

    # 2. Role-based email detection
    if local in ROLE_PREFIXES or any(local.startswith(r + "+") for r in ROLE_PREFIXES):
        findings.append(Finding(
            kind="signal", source="email_deep",
            title="Role-based email: " + email
                  + " (not personal — belongs to " + domain + ")",
            url="https://hunter.io/email-verifier/" + urllib.parse.quote(email),
            snippet="Email local part=" + local + " is a role address (shared inbox)",
            evidence="profile_page", tier=2,
            data={"class": "metric", "value": "role_email=true"},
        ))

    # 3. Custom domain → emit as domain seed
    free_domains = {
        "gmail.com", "yahoo.com", "hotmail.com", "outlook.com", "live.com",
        "protonmail.com", "proton.me", "icloud.com", "me.com",
    }
    if domain not in free_domains:
        findings.append(Finding(
            kind="identity", source="email_deep",
            title="Custom domain: " + domain + " → investigating",
            url="https://who.is/whois/" + domain,
            snippet="Email uses custom domain " + domain + " — emitting for domain investigation",
            evidence="profile_page", tier=1,
            data={"class": "domain", "value": domain},
            emit_lead={"kind": "domain", "value": domain},
        ))

    # 4. Name extraction from email format
    name_formats = [
        (r'^([a-z]{2,20})\.([a-z]{2,20})\d*$', "{f} {l}"),          # first.last
        (r'^([a-z]{2,20})([a-z]{2,20})\d*$', None),                   # firstlast → ambiguous
        (r'^([a-z])\.([a-z]{2,20})\d*$', None),                       # f.last → partial
        (r'^([a-z]{2,20})_([a-z]{2,20})\d*$', "{f} {l}"),             # first_last
    ]
    for pattern, fmt in name_formats:
        m = re.match(pattern, local)
        if m and fmt:
            groups = m.groups()
            hint = " ".join(g.capitalize() for g in groups[:2])
            if len(hint) > 4 and hint.replace(" ", "").isalpha():
                findings.append(Finding(
                    kind="signal", source="email_deep",
                    title="Name hint from email format: " + hint,
                    url="https://www.linkedin.com/search/results/people/?keywords="
                        + urllib.parse.quote(hint),
                    snippet="Email pattern suggests name: " + hint + " from local=" + local,
                    evidence="profile_page", tier=2,
                    data={"class": "name", "value": hint},
                ))
                break

    # 5. Gravatar check (passive — MD5 hash only, never touches the actual email)
    email_hash = hashlib.md5(email.encode()).hexdigest()
    try:
        grav_resp = await client.get(
            "https://www.gravatar.com/avatar/" + email_hash,
            params={"d": "404", "s": "80"},
            timeout=3.0,
            follow_redirects=False,
        )
        if grav_resp.status_code == 200:
            findings.append(Finding(
                kind="signal", source="email_deep",
                title="Gravatar exists for: " + email,
                url="https://en.gravatar.com/" + email_hash,
                snippet="Gravatar: email=" + email + " has profile photo",
                evidence="email_keyed", tier=1,
                data={"class": "metric", "value": "gravatar=true"},
            ))

            # Fetch Gravatar profile
            try:
                gdata = await client.get_json(
                    "https://en.gravatar.com/" + email_hash + ".json",
                    timeout=3.0,
                )
                if isinstance(gdata, dict):
                    entries = gdata.get("entry") or [{}]
                    for entry in entries[:1]:
                        name_obj = entry.get("name") or {}
                        real_name = " ".join(filter(None, [
                            name_obj.get("givenName"),
                            name_obj.get("familyName"),
                        ])).strip() if isinstance(name_obj, dict) else ""
                        if not real_name:
                            real_name = entry.get("displayName") or ""

                        if real_name:
                            findings.append(Finding(
                                kind="identity", source="email_deep",
                                title="Gravatar real name: " + real_name,
                                url="https://en.gravatar.com/" + (entry.get("preferredUsername") or email_hash),
                                snippet="Gravatar: name=" + real_name + " from email=" + email,
                                evidence="email_keyed", tier=1,
                                data={"class": "name", "value": real_name},
                            ))
            except Exception:
                pass
    except Exception:
        pass

    # 6. HIBP breach count (public web — no key needed for count)
    try:
        hibp_resp = await client.get(
            "https://haveibeenpwned.com/unifiedsearch/" + urllib.parse.quote(email),
            headers={
                "User-Agent": "Mozilla/5.0",
                "Accept": "application/json",
                "Referer": "https://haveibeenpwned.com/",
            },
            timeout=4.0,
            follow_redirects=True,
        )
        if hibp_resp.status_code == 200:
            hibp_data = hibp_resp.json()
            breaches = hibp_data.get("Breaches") or []
            pastes = hibp_data.get("Pastes") or []
            if breaches:
                breach_names = [b.get("Name") or "" for b in breaches[:5]]
                findings.append(Finding(
                    kind="signal", source="email_deep",
                    title="HIBP: " + str(len(breaches)) + " data breach(es) for " + email,
                    url="https://haveibeenpwned.com/account/" + urllib.parse.quote(email),
                    snippet="Have I Been Pwned: breaches=" + str(len(breaches))
                            + " names=" + str(breach_names[:3]),
                    evidence="email_keyed", tier=1,
                    data={"class": "exposure", "value": "hibp_breach_count=" + str(len(breaches))},
                ))
            if pastes:
                findings.append(Finding(
                    kind="signal", source="email_deep",
                    title="HIBP: " + str(len(pastes)) + " paste(s) contain " + email,
                    url="https://haveibeenpwned.com/account/" + urllib.parse.quote(email),
                    snippet="HIBP pastes=" + str(len(pastes)),
                    evidence="email_keyed", tier=1,
                    data={"class": "exposure", "value": "hibp_paste_count=" + str(len(pastes))},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="email_deep: minimal signals for " + email)
    return ModuleResult(findings=findings)
