"""Deep email intelligence arms.

Checks email reputation, domain catch-all detection, and
email-to-identity mapping services — all strictly passive.
"""

from __future__ import annotations

import re
import hashlib

from ..http import Client
from ..models import Finding, ModuleResult

_UA = {"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36"}


def _is_email(seed: str) -> bool:
    return bool(re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", seed))


def _h(seed: str) -> str:
    return seed.split("@")[0].lower() if "@" in seed else seed.lower()


async def hunter_io_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Hunter.io email finder (public search - no API key required)."""
        if not _is_email(seed):
            # Try domain search
            h = _h(seed)
            if "." not in h:
                return ModuleResult(skipped="hunter_io_intel: not email or domain")
            url = f"https://hunter.io/email-finder/{h}"
            r = await client.get(url, headers=_UA)
            if r.status_code != 200 or len(r.text) < 500:
                return ModuleResult()
            count_m = re.search(r'(\d+)\s+email(?:s)?\s+found', r.text, re.I)
            if not count_m:
                return ModuleResult()
            snippet = f"Hunter.io: {count_m.group(1)} emails indexed for domain {h}"
            return ModuleResult(findings=[Finding(
                kind="breach", source="hunter_io_intel",
                title=f"Hunter.io domain: {h}",
                url=url,
                snippet=snippet,
                evidence="email_intel", tier=2,
                data={"class": "email_exposure", "platform": "hunter_io",
                      "value": h, "url": url},
            )])
        domain = seed.split("@")[1]
        url = f"https://hunter.io/try/email-verifier/{seed}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        # Look for verification result
        if "deliverable" in r.text.lower():
            snippet = f"Hunter.io: {seed} is deliverable"
        elif "undeliverable" in r.text.lower():
            snippet = f"Hunter.io: {seed} undeliverable"
        else:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="breach", source="hunter_io_intel",
            title=f"Hunter.io email: {seed}",
            url=url,
            snippet=snippet,
            evidence="email_intel", tier=2,
            data={"class": "email_exposure", "platform": "hunter_io",
                  "value": seed, "url": url},
        )])
    except Exception:
        return ModuleResult()

async def emailrep_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """EmailRep email reputation API (keyless)."""
        if not _is_email(seed):
            return ModuleResult(skipped="emailrep_intel: not an email")
        r = await client.get(
            f"https://emailrep.io/{seed}",
            headers={"Accept": "application/json", "User-Agent": "thousand-eyes/1.0"}
        )
        if r.status_code != 200:
            return ModuleResult()
        d = r.json() or {}
        reputation = d.get("reputation") or "unknown"
        suspicious = d.get("suspicious", False)
        details = d.get("details") or {}
        profiles = details.get("profiles", [])
        days_since_breach = details.get("days_since_domain_breach")
        blacklisted = details.get("blacklisted", False)
        malicious_activity = details.get("malicious_activity", False)
        url = f"https://emailrep.io/{seed}"
        snippet = f"EmailRep: {seed} — reputation={reputation}"
        if suspicious:
            snippet += " ⚠ suspicious"
        if blacklisted:
            snippet += " ⚠ blacklisted"
        if profiles:
            snippet += f" — found on {', '.join(profiles[:3])}"
        if days_since_breach is not None:
            snippet += f" — domain breached {days_since_breach}d ago"
        return ModuleResult(findings=[Finding(
            kind="breach", source="emailrep_intel",
            title=f"EmailRep: {seed}",
            url=url,
            snippet=snippet,
            evidence="email_intel", tier=1,
            data={"class": "email_exposure", "platform": "emailrep",
                  "value": seed, "url": url,
                  "reputation": reputation, "profiles": profiles},
        )])
    except Exception:
        return ModuleResult()

async def snov_io_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Snov.io email intelligence (public search page)."""
        if not _is_email(seed):
            return ModuleResult(skipped="snov_io_intel: not an email")
        domain = seed.split("@")[1]
        url = f"https://snov.io/email-verifier"
        r = await client.get(
            f"https://snov.io/email-verifier/{seed}",
            headers=_UA
        )
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        if "valid" in r.text.lower():
            snippet = f"Snov.io: {seed} — email verified"
        elif "invalid" in r.text.lower():
            snippet = f"Snov.io: {seed} — email invalid"
        else:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="breach", source="snov_io_intel",
            title=f"Snov.io: {seed}",
            url=url,
            snippet=snippet,
            evidence="email_intel", tier=2,
            data={"class": "email_exposure", "platform": "snov_io",
                  "value": seed, "url": url},
        )])
    except Exception:
        return ModuleResult()

async def mailboxvalidator_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """MailboxValidator email check (free tier keyless)."""
        if not _is_email(seed):
            return ModuleResult(skipped="mailboxvalidator_intel: not an email")
        r = await client.get(
            f"https://www.mailboxvalidator.com/api/v2/validation/single?format=json&email={seed}",
            headers={"Accept": "application/json"}
        )
        if r.status_code != 200:
            return ModuleResult()
        d = r.json() or {}
        # Even without API key the public endpoint returns some data
        is_valid = d.get("is_valid") or d.get("status")
        if not is_valid:
            return ModuleResult()
        url = f"https://www.mailboxvalidator.com/api/v2/validation/single?email={seed}"
        snippet = f"MailboxValidator: {seed} — {is_valid}"
        return ModuleResult(findings=[Finding(
            kind="breach", source="mailboxvalidator_intel",
            title=f"MailboxValidator: {seed}",
            url=url,
            snippet=snippet,
            evidence="email_intel", tier=2,
            data={"class": "email_exposure", "platform": "mailboxvalidator",
                  "value": seed, "url": url},
        )])
    except Exception:
        return ModuleResult()

async def gravatar_email_deep(client: Client, seed: str) -> ModuleResult:
    try:
        """Gravatar deep profile from email hash (email_keyed)."""
        if not _is_email(seed):
            return ModuleResult(skipped="gravatar_email_deep: not an email")
        md5 = hashlib.md5(seed.lower().strip().encode()).hexdigest()
        r = await client.get(
            f"https://www.gravatar.com/{md5}.json",
            headers={"Accept": "application/json"}
        )
        if r.status_code != 200:
            return ModuleResult()
        d = r.json() or {}
        entries = d.get("entry", [])
        if not entries:
            return ModuleResult()
        entry = entries[0]
        display = entry.get("displayName") or entry.get("preferredUsername") or seed.split("@")[0]
        name_obj = entry.get("name") or {}
        real_name = name_obj.get("formatted") or ""
        location = ""
        urls = entry.get("urls", [])
        accounts = entry.get("accounts", [])
        profile_url = entry.get("profileUrl") or f"https://www.gravatar.com/{md5}"
        snippet = f"Gravatar: {display}"
        if real_name:
            snippet += f" ({real_name})"
        if accounts:
            platform_names = [a.get("shortname") or a.get("name") or "" for a in accounts[:3]]
            snippet += f" — linked: {', '.join(filter(None, platform_names))}"
        findings = [Finding(
            kind="account", source="gravatar_email_deep",
            title=f"Gravatar: {display}",
            url=profile_url,
            snippet=snippet,
            evidence="email_keyed", tier=1,
            data={"class": "account", "platform": "gravatar", "value": md5,
                  "url": profile_url, "display_name": display,
                  "real_name": real_name, "accounts": accounts},
        )]
        # Emit linked accounts as leads
        for acc in accounts[:5]:
            url_val = acc.get("url") or ""
            name_val = acc.get("shortname") or acc.get("name") or ""
            if url_val and name_val:
                findings.append(Finding(
                    kind="account", source="gravatar_email_deep",
                    title=f"Gravatar-linked: {name_val} ({display})",
                    url=url_val,
                    snippet=f"Linked from Gravatar profile of {display}: {url_val}",
                    evidence="email_keyed", tier=1,
                    data={"class": "account", "platform": name_val, "value": display,
                          "url": url_val},
                ))
        return ModuleResult(findings=findings)
    except Exception:
        return ModuleResult()

async def fullcontact_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """FullContact person enrichment (public lookup page)."""
        if not _is_email(seed):
            return ModuleResult(skipped="fullcontact_intel: not an email")
        url = f"https://www.fullcontact.com/developer/email-lookup-api/"
        # Try the public demo endpoint
        r = await client.get(
            f"https://person.clearbit.com/v2/combined/find?email={seed}",
            headers={"Accept": "application/json",
                     "Authorization": "Bearer sk_placeholder"}
        )
        if r.status_code not in (200, 422):
            return ModuleResult()
        # Even 422 means the email was found but couldn't be enriched
        if r.status_code == 422:
            snippet = f"Clearbit/FullContact: {seed} exists in enrichment database"
            return ModuleResult(findings=[Finding(
                kind="account", source="fullcontact_intel",
                title=f"Clearbit: {seed}",
                url=url,
                snippet=snippet,
                evidence="email_intel", tier=2,
                data={"class": "email_exposure", "platform": "clearbit",
                      "value": seed, "url": url},
            )])
        d = r.json() or {}
        person = d.get("person") or {}
        name = person.get("name", {})
        full_name = name.get("fullName") or ""
        bio = person.get("bio") or ""
        url = person.get("site") or url
        snippet = f"Clearbit: {seed}"
        if full_name:
            snippet += f" → {full_name}"
        if bio:
            snippet += f" — {bio[:60]}"
        return ModuleResult(findings=[Finding(
            kind="account", source="fullcontact_intel",
            title=f"Clearbit: {full_name or seed}",
            url=url,
            snippet=snippet,
            evidence="email_intel", tier=1,
            data={"class": "email_exposure", "platform": "clearbit",
                  "value": seed, "url": url, "real_name": full_name},
        )])
    except Exception:
        return ModuleResult()

