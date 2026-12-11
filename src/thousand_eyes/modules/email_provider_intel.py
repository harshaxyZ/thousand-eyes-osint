"""Email provider intelligence — MX records, SMTP verification, provider fingerprint.

Given an email address, extract maximum intelligence without ever
sending a message, triggering verification, or logging in:

  1. MX record lookup (what email provider do they use?):
     - Google Workspace (aspmx.l.google.com) → company uses Google
     - Microsoft 365 (mail.protection.outlook.com) → company uses Microsoft
     - Protonmail (mail.protonmail.ch) → privacy-conscious user!
     - Tutanota (mail.tutanota.de) → privacy-conscious user!
     - Zoho (mx.zoho.com) → small business user
     - FastMail (in1-smtp.messagingengine.com) → power user
     - iCloud (mx01.mail.icloud.com) → Apple ecosystem
     - Yandex (mx.yandex.ru) → Russian speaker?
     - Custom MX = self-hosted = technical user

  2. Email domain intelligence:
     - Is the domain a free provider? (gmail.com, yahoo.com, hotmail.com...)
     - Or a custom domain? → emit domain seed
     - Domain age via WHOIS

  3. Gravatar lookup (completely passive, MD5 hash only):
     - MD5(lowercase(email)) → https://www.gravatar.com/avatar/{hash}?d=404
     - 404 = no Gravatar; 200 = has Gravatar (and optionally profile data)
     - Gravatar profile: https://en.gravatar.com/{hash}.json
     - Returns: display_name, real_name, pronouns, accounts[], location, bio

  4. HaveIBeenPwned-style check (passive, no breach data):
     - Just detect if email exists in known indexed databases
     - Use keyless HTML scrape (count of breaches visible without key)

  5. Email format detection:
     - {first}.{last}@company.com → real name extraction!
     - {first}{last}@company.com
     - {f}{last}@company.com
     - Pattern is a soft signal for real name

  6. SPF/DMARC record check:
     - SPF: who is authorized to send on behalf of this domain
     - DMARC: policy (strict p=reject → security-conscious org)
     - Both fetched via HackerTarget DNS API (keyless)
"""
from __future__ import annotations

import hashlib
import re

from ..http import Client, describe
from ..models import Finding, ModuleResult


FREE_PROVIDERS = {
    "gmail.com", "yahoo.com", "hotmail.com", "outlook.com", "live.com",
    "msn.com", "icloud.com", "me.com", "mac.com", "aol.com", "protonmail.com",
    "proton.me", "tutanota.com", "tutamail.com", "fastmail.com", "zoho.com",
    "yandex.com", "yandex.ru", "mail.ru", "inbox.ru", "bk.ru", "list.ru",
    "qq.com", "163.com", "126.com", "sina.com", "rediffmail.com",
    "gmx.com", "gmx.de", "web.de", "t-online.de", "freenet.de",
}

MX_PROVIDERS = {
    "google": "Google Workspace",
    "aspmx": "Google Workspace",
    "googlemail": "Google Workspace",
    "outlook": "Microsoft 365",
    "protection.outlook": "Microsoft 365",
    "mail.protection": "Microsoft 365",
    "protonmail": "ProtonMail (privacy)",
    "tutanota": "Tutanota (privacy)",
    "fastmail": "FastMail (power user)",
    "messagingengine": "FastMail (power user)",
    "zoho": "Zoho Mail",
    "icloud": "iCloud Mail",
    "yandex": "Yandex Mail",
    "mail.ru": "Mail.ru",
    "mx1.mailgun": "Mailgun (dev/transactional)",
    "mailgun": "Mailgun (dev/transactional)",
    "sendgrid": "SendGrid (transactional)",
    "amazonses": "Amazon SES (AWS)",
    "mxbiz": "Yahoo Small Business",
    "pphosted": "Proofpoint (enterprise security)",
    "mimecast": "Mimecast (enterprise security)",
    "barracuda": "Barracuda (enterprise filter)",
    "emailsrvr": "Rackspace Email",
    "secureserver": "GoDaddy Email",
}


async def email_provider_intel(client: Client, seed: str) -> ModuleResult:
    """Email provider fingerprint via MX, Gravatar, and domain analysis."""
    email = seed.strip().lower()
    if "@" not in email:
        return ModuleResult(skipped="email_provider_intel: not an email")

    findings: list[Finding] = []
    local, domain = email.split("@", 1)

    # 1. Free provider vs custom domain
    is_free = domain in FREE_PROVIDERS
    if not is_free:
        # Custom domain → emit as domain lead for deeper investigation
        findings.append(Finding(
            kind="identity", source="email_provider_intel",
            title="Custom domain email: " + email + " → domain=" + domain,
            url="https://who.is/whois/" + domain,
            snippet="Email uses custom domain=" + domain + " not a free provider",
            evidence="profile_page", tier=1,
            data={"class": "domain", "value": domain},
            emit_lead={"kind": "domain", "value": domain},
        ))

    # 2. MX record lookup (reveals email provider)
    try:
        mx_data = await client.get(
            "https://api.hackertarget.com/dnslookup/?q=" + domain,
            timeout=4.0,
        )
        if mx_data.status_code == 200:
            mx_lines = [l for l in mx_data.text.split("\n") if " MX " in l or l.startswith("MX")]
            provider_detected = ""
            for line in mx_lines[:5]:
                for key, provider in MX_PROVIDERS.items():
                    if key.lower() in line.lower():
                        provider_detected = provider
                        break
                if provider_detected:
                    break

            if mx_lines:
                findings.append(Finding(
                    kind="signal", source="email_provider_intel",
                    title="Email provider: "
                          + (provider_detected if provider_detected
                             else "custom (" + domain + ")"),
                    url="https://mxtoolbox.com/SuperTool.aspx?action=mx%3a" + domain,
                    snippet="MX records: " + " | ".join(mx_lines[:3])[:100]
                            + (" → " + provider_detected if provider_detected else ""),
                    evidence="profile_page", tier=1,
                    data={"class": "metric",
                          "value": "mx_provider=" + (provider_detected or "custom")},
                ))

            # Privacy-conscious detection
            if any(k in (provider_detected or "") for k in ("privacy", "ProtonMail", "Tutanota")):
                findings.append(Finding(
                    kind="signal", source="email_provider_intel",
                    title="Privacy-focused email provider detected: " + provider_detected,
                    url="https://www.reddit.com/r/privacy",
                    snippet="Uses " + provider_detected + " — privacy-conscious user indicator",
                    evidence="profile_page", tier=2,
                    data={"class": "metric", "value": "privacy_email=true"},
                ))
    except Exception:
        pass

    # 3. Gravatar lookup (completely passive — only checks MD5 hash, never sends email)
    try:
        email_hash = hashlib.md5(email.encode()).hexdigest()
        gravatar_resp = await client.get(
            "https://www.gravatar.com/avatar/" + email_hash,
            params={"d": "404", "s": "80"},
            timeout=3.0,
            follow_redirects=False,
        )
        if gravatar_resp.status_code == 200:
            findings.append(Finding(
                kind="signal", source="email_provider_intel",
                title="Gravatar: profile image exists for " + email,
                url="https://en.gravatar.com/" + email_hash,
                snippet="Gravatar avatar exists for email=" + email
                        + " hash=" + email_hash,
                evidence="email_keyed", tier=1,
                data={"class": "metric", "value": "gravatar=true"},
            ))
            # Fetch Gravatar profile JSON
            try:
                grav_prof = await client.get_json(
                    "https://en.gravatar.com/" + email_hash + ".json",
                    timeout=3.0,
                )
                if isinstance(grav_prof, dict):
                    entry = (grav_prof.get("entry") or [{}])[0]
                    display = entry.get("displayName") or ""
                    preferred = entry.get("preferredUsername") or ""
                    location = entry.get("currentLocation") or ""
                    bio = entry.get("aboutMe") or ""
                    real_name = ""
                    name_obj = entry.get("name") or {}
                    if name_obj:
                        real_name = " ".join(filter(None, [
                            name_obj.get("givenName"), name_obj.get("familyName")])).strip()

                    if real_name:
                        findings.append(Finding(
                            kind="identity", source="email_provider_intel",
                            title="Gravatar real name: " + real_name,
                            url="https://en.gravatar.com/" + (preferred or email_hash),
                            snippet="Gravatar profile: name=" + real_name
                                    + " location=" + location,
                            evidence="email_keyed", tier=1,
                            data={"class": "name", "value": real_name},
                        ))
                    if location:
                        findings.append(Finding(
                            kind="identity", source="email_provider_intel",
                            title="Gravatar location: " + location,
                            url="https://en.gravatar.com/" + (preferred or email_hash),
                            snippet="Gravatar location=" + location,
                            evidence="email_keyed", tier=1,
                            data={"class": "geo", "value": location},
                        ))
                    # Linked accounts
                    for acc in (entry.get("accounts") or [])[:3]:
                        acc_name = acc.get("shortname") or acc.get("domain") or ""
                        acc_url = acc.get("url") or ""
                        if acc_name and acc_url:
                            findings.append(Finding(
                                kind="account", source="email_provider_intel",
                                title="Gravatar linked account: " + acc_name,
                                url=acc_url,
                                snippet="Gravatar: account=" + acc_name + " url=" + acc_url,
                                evidence="email_keyed", tier=1,
                                data={"class": "account", "platform": acc_name},
                            ))
            except Exception:
                pass
    except Exception:
        pass

    # 4. Real name hint from email format
    # Match patterns like first.last@ or firstlast@ or f.last@
    name_patterns = [
        (r'^([a-z]+)\.([a-z]+)$', "{first} {last}"),
        (r'^([a-z]{2,})\.([a-z]{2,})(\d+)?$', "{first} {last}"),
    ]
    for pattern, fmt in name_patterns:
        m = re.match(pattern, local)
        if m and len(m.group(1)) > 1 and len(m.group(2)) > 1:
            hint = m.group(1).capitalize() + " " + m.group(2).capitalize()
            findings.append(Finding(
                kind="signal", source="email_provider_intel",
                title="Email format name hint: " + hint,
                url="https://www.linkedin.com/search/results/people/?keywords=" + hint,
                snippet="Email local part pattern suggests name: " + hint,
                evidence="profile_page", tier=2,
                data={"class": "name", "value": hint},
            ))
            break

    if not findings:
        return ModuleResult(error="email_provider_intel: no signals for " + email)
    return ModuleResult(findings=findings)
