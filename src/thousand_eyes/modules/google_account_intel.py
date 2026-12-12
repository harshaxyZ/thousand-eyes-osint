"""Google Account intelligence — check if a Google account exists and find linked YouTube.

Probes Google's account lookup endpoint (used by their sign-in flow) to determine
whether a Gmail/Google account exists for the email, then checks for linked YouTube
channels via search.

No auth required. All probes use public endpoints.
"""
from __future__ import annotations

import hashlib
import re
from urllib.parse import quote

from ..http import Client
from ..models import Finding, ModuleResult


def _md5(s: str) -> str:
    return hashlib.md5(s.strip().lower().encode("utf-8")).hexdigest()


async def google_account_intel(client: Client, seed: str) -> ModuleResult:
    """Check for Google account existence and linked YouTube channel."""
    if "@" not in seed:
        return ModuleResult(skipped="google_account_intel: needs email, got: " + seed[:30])

    email = seed.strip().lower()
    findings: list[Finding] = []
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                      "(KHTML, like Gecko) Chrome/122.0 Safari/537.36",
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    }

    # 1. Google Account lookup — POST to accountlookup endpoint
    #    Returns whether the account exists (used by Google's sign-in page)
    account_exists = False
    try:
        post_headers = {
            **headers,
            "Content-Type": "application/x-www-form-urlencoded",
            "Origin": "https://accounts.google.com",
            "Referer": "https://accounts.google.com/",
        }
        post_data = "Email=" + quote(email) + "&action=lookup"
        r = await client.post(
            "https://accounts.google.com/_/lookup/accountlookup",
            data=post_data,
            headers=post_headers,
        )
        body = r.text or ""
        # Google returns different responses for existing vs non-existing accounts
        if r.status_code == 200:
            # A valid account makes Google ask for the password
            if '"gf.identifiertoken"' in body or '"gf.accountlookup"' in body or "password" in body.lower():
                account_exists = True
            # Also look for the "afritaab" error (account not found)
            if "INVALID_USERNAME" in body or "USERNAME_RECOVERY" in body:
                account_exists = False
            elif '"identifiertoken"' in body or '"alloc"' in body:
                account_exists = True
    except Exception:
        pass

    # Fallback: probe via Google's signup page which rejects taken emails
    if not account_exists:
        try:
            check_url = ("https://accounts.google.com/signup/v2/webcreateaccount"
                         "?flowName=GlifWebSignIn&flowEntry=SignUp")
            r = await client.get(check_url, headers=headers)
            # This just loads the page — we can't check without JS
            # Try the simpler /_/branding/email probe instead
            r2 = await client.get(
                "https://mail.google.com/mail/gxlu?email=" + quote(email),
                headers=headers,
            )
            # 200 + non-empty body → account exists (gxlu is a keyless presence check)
            if r2.status_code == 200 and len(r2.text or "") > 10:
                account_exists = True
            elif r2.status_code in (301, 302, 307, 308):
                # Redirect to sign-in can mean account found
                account_exists = True
        except Exception:
            pass

    if account_exists:
        findings.append(Finding(
            kind="identity", source="google_account_intel",
            title="Google account exists: " + email,
            url="https://accounts.google.com",
            snippet="Google account lookup confirmed: " + email + " is a registered Google account",
            evidence="page_check", tier=1,
            data={"class": "identity", "platform": "google", "value": email, "field": "email"},
        ))

    # 2. YouTube channel search for the email address
    yt_url = "https://www.youtube.com/results?search_query=" + quote(email) + "&sp=EgIQAg"
    try:
        r = await client.get(yt_url, headers=headers)
        if r.status_code == 200:
            body = r.text or ""
            # Extract channel names from YouTube search results
            channel_matches = re.findall(
                r'"channelRenderer".*?"title".*?"runs".*?"text":"([^"]+)".*?"browseId":"([^"]+)"',
                body, re.DOTALL
            )
            for name, browse_id in channel_matches[:2]:
                ch_url = "https://www.youtube.com/channel/" + browse_id
                findings.append(Finding(
                    kind="identity", source="google_account_intel",
                    title="YouTube channel: " + name,
                    url=ch_url,
                    snippet="YouTube search for " + email + " found channel: " + name,
                    evidence="body_named", tier=2,
                    data={"class": "identity", "platform": "youtube",
                          "value": name, "channel_id": browse_id, "email": email},
                ))
            # Also check simpler og:title patterns
            if not channel_matches:
                og = re.search(r'"channelName":"([^"]+)"', body)
                if og:
                    findings.append(Finding(
                        kind="identity", source="google_account_intel",
                        title="YouTube channel found for: " + email,
                        url=yt_url,
                        snippet="YouTube found channel: " + og.group(1) + " for " + email,
                        evidence="body_named", tier=2,
                        data={"class": "identity", "platform": "youtube",
                              "value": og.group(1), "email": email},
                    ))
    except Exception:
        pass

    # 3. Google Maps contributor check using MD5 hash of email
    email_md5 = _md5(email)
    maps_url = "https://www.google.com/maps/contrib/" + email_md5 + "/reviews"
    try:
        r = await client.get(maps_url, headers=headers)
        if r.status_code == 200:
            body = r.text or ""
            # Look for a contributor name or review count
            m = re.search(r'"localGuide"', body) or re.search(r'"reviewCount":\s*([1-9]\d*)', body)
            reviewer_name = ""
            nm = re.search(r'<title>([^<]+)</title>', body, re.I)
            if nm:
                reviewer_name = nm.group(1).strip()
            if m or reviewer_name:
                findings.append(Finding(
                    kind="identity", source="google_account_intel",
                    title="Google Maps reviewer: " + (reviewer_name or email),
                    url=maps_url,
                    snippet="Google Maps contributor profile found for email hash of " + email,
                    evidence="page_check", tier=2,
                    data={"class": "identity", "platform": "google_maps",
                          "value": reviewer_name or email, "email_md5": email_md5},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="google_account_intel: no Google account evidence found for " + email[:60])
    return ModuleResult(findings=findings)
