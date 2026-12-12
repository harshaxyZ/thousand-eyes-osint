from __future__ import annotations
import hashlib

from ..http import Client
from ..models import Finding, ModuleResult


async def mass_account_checker(client: Client, seed: str) -> ModuleResult:
    email = seed.strip().lower()
    if "@" not in email:
        return ModuleResult(skipped="mass_account_checker: not an email")
    findings: list[Finding] = []
    email_prefix = email.split("@")[0]
    md5 = hashlib.md5(email.lower().strip().encode()).hexdigest()

    # Gravatar — hash-based presence check (most reliable)
    try:
        r = await client.get(f"https://www.gravatar.com/avatar/{md5}?d=404")
        if r and r.status_code == 200:
            findings.append(Finding(
                kind="account",
                source="mass_account_checker",
                title="ACCOUNT: Gravatar — profile exists",
                url=f"https://en.gravatar.com/{md5}",
                snippet=f"Gravatar profile exists for {email}",
                evidence="email_keyed",
                tier=1,
                data={"class": "account", "platform": "gravatar"},
            ))
    except Exception:
        pass

    # Gravatar JSON — linked accounts (goldmine!)
    try:
        r = await client.get(
            f"https://en.gravatar.com/{md5}.json",
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if r and r.status_code == 200:
            data = r.json() if hasattr(r, "json") else {}
            entries = data.get("entry", []) if isinstance(data, dict) else []
            for entry in entries[:1]:
                display_name = entry.get("displayName") or entry.get("name", {}).get("formatted", "")
                if display_name:
                    findings.append(Finding(
                        kind="identity",
                        source="mass_account_checker",
                        title=f"IDENTITY: Gravatar display name — {display_name}",
                        url=f"https://en.gravatar.com/{md5}",
                        snippet=f"Gravatar profile name: {display_name}",
                        evidence="email_keyed",
                        tier=1,
                        data={"class": "identity", "name": display_name},
                        emit_lead={"kind": "name", "value": display_name},
                    ))
                for url_obj in entry.get("urls", []):
                    url_val = url_obj.get("value", "")
                    url_title = url_obj.get("title", url_val)
                    if url_val:
                        findings.append(Finding(
                            kind="account",
                            source="mass_account_checker",
                            title=f"ACCOUNT: Gravatar-linked — {url_title}",
                            url=url_val,
                            snippet=f"Gravatar links to: {url_val}",
                            evidence="email_keyed",
                            tier=1,
                            data={"class": "account", "platform": "gravatar_linked", "linked_url": url_val},
                        ))
                for acct in entry.get("accounts", []):
                    svc = acct.get("shortname") or acct.get("domain", "")
                    acct_url = acct.get("url", "")
                    if svc:
                        findings.append(Finding(
                            kind="account",
                            source="mass_account_checker",
                            title=f"ACCOUNT: {svc} (via Gravatar) — {acct_url or svc}",
                            url=acct_url,
                            snippet=f"Gravatar links {email} to {svc} account",
                            evidence="email_keyed",
                            tier=1,
                            data={"class": "account", "platform": svc},
                        ))
    except Exception:
        pass

    # Spotify account existence (keyless API endpoint)
    try:
        r = await client.get(
            f"https://spclient.wg.spotify.com/signup/public/v1/account?validate=1&email={email}",
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if r and r.status_code == 200:
            data = r.json() if hasattr(r, "json") else {}
            status = data.get("status") if isinstance(data, dict) else None
            if status == 20:
                findings.append(Finding(
                    kind="account",
                    source="mass_account_checker",
                    title="ACCOUNT: Spotify — registered",
                    url=f"https://open.spotify.com/user/{email_prefix}",
                    snippet=f"{email} has a Spotify account",
                    evidence="email_keyed",
                    tier=1,
                    data={"class": "account", "platform": "spotify"},
                ))
    except Exception:
        pass

    # GitHub by email prefix (most people use same prefix)
    try:
        r = await client.get(
            f"https://api.github.com/users/{email_prefix}",
            headers={"User-Agent": "Mozilla/5.0", "Accept": "application/vnd.github.v3+json"},
        )
        if r and r.status_code == 200:
            data = r.json() if hasattr(r, "json") else {}
            if isinstance(data, dict) and data.get("login"):
                login = data["login"]
                name = data.get("name", "")
                bio = data.get("bio", "")
                findings.append(Finding(
                    kind="account",
                    source="mass_account_checker",
                    title=f"ACCOUNT: GitHub — github.com/{login}",
                    url=f"https://github.com/{login}",
                    snippet=f"GitHub: {login}" + (f" ({name})" if name else "") + (f" — {bio}" if bio else ""),
                    evidence="email_keyed",
                    tier=1,
                    data={"class": "account", "platform": "github", "username": login, "name": name},
                    emit_lead={"kind": "handle", "value": login},
                ))
    except Exception:
        pass

    # Reddit by email prefix
    try:
        r = await client.get(
            f"https://www.reddit.com/user/{email_prefix}/about.json",
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if r and r.status_code == 200:
            data = r.json() if hasattr(r, "json") else {}
            if isinstance(data, dict) and data.get("data", {}).get("name"):
                username = data["data"]["name"]
                findings.append(Finding(
                    kind="account",
                    source="mass_account_checker",
                    title=f"ACCOUNT: Reddit — reddit.com/u/{username}",
                    url=f"https://www.reddit.com/user/{username}",
                    snippet=f"Reddit account: u/{username}",
                    evidence="email_keyed",
                    tier=1,
                    data={"class": "account", "platform": "reddit", "username": username},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error=f"mass_account_checker: no accounts found for {email}")
    return ModuleResult(findings=findings)
