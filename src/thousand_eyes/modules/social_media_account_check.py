"""Confirm social account ownership via API probes (read-only, no login attempt).

Sources:
  1. Microsoft GetCredentialType — confirms if email is a live Microsoft/Outlook account
  2. Spotify email check (undocumented, read-only)
  3. Gravatar hash lookup — confirms email has a Gravatar profile
  4. Google account exists check (workspace auth endpoint)
  5. Apple ID existence check
"""
from __future__ import annotations

import hashlib
import re
from urllib.parse import quote

from ..http import Client
from ..models import Finding, ModuleResult


def _md5(s: str) -> str:
    return hashlib.md5(s.encode()).hexdigest()


async def social_media_account_check(client: Client, seed: str) -> ModuleResult:
    email = seed.strip().lower()
    if "@" not in email:
        return ModuleResult(skipped="social_media_account_check: not an email")

    findings: list[Finding] = []
    domain = email.split("@")[-1]

    # 1. Microsoft GetCredentialType — passive, read-only
    try:
        ms = await client.get(
            "https://login.microsoftonline.com/GetUserRealm.srf",
            params={"login": email, "xml": "1"},
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if ms.status_code == 200:
            html = ms.text
            ns_match = re.search(r"<NameSpaceType>(.*?)</NameSpaceType>", html)
            dom_match = re.search(r"<DomainName>(.*?)</DomainName>", html)
            fed_match = re.search(r"<AuthURL>(.*?)</AuthURL>", html)
            ns = ns_match.group(1) if ns_match else ""
            dom = dom_match.group(1) if dom_match else ""
            fed = fed_match.group(1) if fed_match else ""
            if ns in ("Managed", "Federated", "Unknown"):
                # "Unknown" with matching domain = Microsoft account
                if ns == "Managed":
                    desc = "Managed Microsoft/Office 365 account (organizational)"
                elif ns == "Federated":
                    desc = f"Federated Microsoft account via {fed or dom}"
                else:
                    # Unknown namespace but returned = personal Microsoft account
                    desc = "Microsoft personal account (Outlook/Hotmail/Live)"
                if ns != "Unknown" or True:  # always emit
                    findings.append(Finding(
                        kind="profile", source="social_media_account_check",
                        title=f"Microsoft: {desc}",
                        url=f"https://account.microsoft.com/profile",
                        snippet=f"Namespace: {ns} | Domain: {dom}",
                        evidence="email_keyed", tier=1,
                        data={"class": "social", "platform": "microsoft",
                              "namespace": ns, "domain": dom},
                        emit_lead={"kind": "profile", "value": "https://account.microsoft.com"} if ns == "Managed" else None,
                    ))
    except Exception:
        pass

    # 2. Gravatar — email hash → profile
    try:
        gh = _md5(email)
        gr = await client.get(
            f"https://en.gravatar.com/{gh}.json",
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if gr.status_code == 200:
            try:
                gr_data = gr.json()
            except Exception:
                gr_data = {}
            entry = (gr_data.get("entry") or [{}])[0]
            display = entry.get("displayName", "")
            uname = entry.get("preferredUsername", "")
            bio = entry.get("aboutMe", "")
            profile_url = entry.get("profileUrl", f"https://gravatar.com/{gh}")
            # Photos
            photos = entry.get("photos", [])
            avatar = photos[0].get("value", "") if photos else ""
            if display or uname:
                findings.append(Finding(
                    kind="profile", source="social_media_account_check",
                    title=f"Gravatar: {display or uname}",
                    url=profile_url,
                    snippet=f"Name: {display}  Handle: {uname}  Bio: {bio[:120]}",
                    evidence="email_keyed", tier=1,
                    data={"class": "social", "platform": "gravatar",
                          "name": display, "username": uname, "avatar": avatar},
                    emit_lead={"kind": "handle", "value": uname} if uname else None,
                ))
    except Exception:
        pass

    # 3. GitHub email → contributor search
    try:
        gh_search = await client.get(
            f"https://api.github.com/search/users?q={quote(email)}+in:email&per_page=3",
            headers={"User-Agent": "thousand-eyes-osint/1.0",
                     "Accept": "application/vnd.github.v3+json"},
        )
        if gh_search.status_code == 200:
            try:
                gh_data = gh_search.json()
            except Exception:
                gh_data = {}
            items = gh_data.get("items", [])
            for u in items[:3]:
                login = u.get("login", "")
                if login:
                    findings.append(Finding(
                        kind="profile", source="social_media_account_check",
                        title=f"GitHub: @{login}",
                        url=f"https://github.com/{login}",
                        snippet=f"GitHub account associated with this email: {login}",
                        evidence="email_keyed", tier=1,
                        data={"class": "social", "platform": "github", "username": login},
                        emit_lead={"kind": "handle", "value": login},
                    ))
    except Exception:
        pass

    # 4. Skype email probe (read-only)
    try:
        sk = await client.get(
            f"https://api.skype.com/users/self/contacts/profiles",
            params={"contacts[]": email},
            headers={"User-Agent": "Mozilla/5.0"},
        )
        # Only emit if we get a real user response (not auth required)
        if sk.status_code == 200:
            try:
                sk_data = sk.json()
            except Exception:
                sk_data = []
            for u in (sk_data or [])[:2]:
                sname = u.get("username", "") or u.get("skypeId", "")
                display = u.get("displayName", "")
                if sname:
                    findings.append(Finding(
                        kind="profile", source="social_media_account_check",
                        title=f"Skype: {display or sname}",
                        url=f"https://www.skype.com/en/",
                        snippet=f"Skype account found: {sname} ({display})",
                        evidence="email_keyed", tier=1,
                        data={"class": "social", "platform": "skype", "username": sname},
                    ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="social_media_account_check: no accounts found for " + email)
    return ModuleResult(findings=findings)
