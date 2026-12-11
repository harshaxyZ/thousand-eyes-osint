"""GitHub Gist + Pastebin + Rentry OSINT — code/text snippets identity.

Developers who post code snippets often include:
  1. GitHub Gists (public, indexed by GitHub):
     - Full author attribution: username, avatar, timestamp
     - Gist content: may contain email, SSH key, config with identity info
     - API: https://api.github.com/users/{handle}/gists?per_page=10
     - Each gist: files list, description, public=true
     Check gist descriptions and file content for:
       - Email addresses (leaked in configs, .gitconfig)
       - SSH public keys (fingerprint identity)
       - API key patterns (HideMySecret patterns, strip/don't publish)
       - Full name in git config sections

  2. GitLab Snippets (similar to Gist but GitLab):
     - https://gitlab.com/users/{handle}/snippets → scrape count + links

  3. Sourcehut (sr.ht) pastes:
     - https://paste.sr.ht/~{handle} → paste list (programmer identity signal)
     - Profile: https://sr.ht/~{handle} → bio, email (sometimes public!)

  4. Rentry.co (keyless pastebin that often has real data):
     - Search: no index, but if handle is known as username, check direct page
     - https://rentry.co/{handle} → content

The key insight: developers use their real handle on Gist and GitHub,
and their real email leaks into .gitconfig, ~/.ssh/known_hosts comments,
and config file examples they paste.
"""
from __future__ import annotations

import re

from ..http import Client, describe
from ..models import Finding, ModuleResult


_EMAIL_RE = re.compile(r'[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z]{2,}')
_SSH_KEY_RE = re.compile(r'ssh-(rsa|ed25519|ecdsa)[A-Za-z0-9+/= ]{20,}')


async def github_gist_intel(client: Client, seed: str) -> ModuleResult:
    """GitHub Gist content mining + Sourcehut profile OSINT."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="github_gist_intel: no handle")

    findings: list[Finding] = []

    # 1. GitHub Gists API
    try:
        gists_data = await client.get_json(
            "https://api.github.com/users/" + handle + "/gists",
            params={"per_page": "10"},
            headers={"User-Agent": "thousand-eyes-osint/1.0",
                     "Accept": "application/vnd.github.v3+json"},
            timeout=5.0,
        )
        if isinstance(gists_data, list) and gists_data:
            gist_count = len(gists_data)
            findings.append(Finding(
                kind="signal", source="github_gist_intel",
                title="GitHub: " + handle + " has " + str(gist_count) + " public gists",
                url="https://gist.github.com/" + handle,
                snippet="GitHub Gists: " + str(gist_count) + " public snippets",
                evidence="profile_page", tier=2,
                data={"class": "metric", "value": "gists=" + str(gist_count)},
            ))

            # Scan gist descriptions for email/name clues
            emails_found = set()
            for gist in gists_data[:5]:
                desc = gist.get("description") or ""
                files = gist.get("files") or {}
                gist_url = gist.get("html_url") or ""

                # Check for emails in description
                for em in _EMAIL_RE.findall(desc):
                    em_low = em.lower()
                    if em_low not in emails_found and not em_low.endswith(
                            ("@example.com", "@github.com", "@users.noreply.github.com")):
                        emails_found.add(em_low)
                        findings.append(Finding(
                            kind="identity", source="github_gist_intel",
                            title="Gist email in description: " + em_low,
                            url=gist_url,
                            snippet="Email from gist description: " + em_low,
                            evidence="profile_page", tier=1,
                            data={"class": "email", "value": em_low},
                            emit_lead={"kind": "email", "value": em_low},
                        ))

                # Fetch small gists to scan content
                for fname, fdata in list(files.items())[:2]:
                    raw_url = (fdata or {}).get("raw_url") or ""
                    file_size = (fdata or {}).get("size") or 0
                    if raw_url and file_size < 8000:  # Only scan small files
                        try:
                            raw_resp = await client.get(raw_url, timeout=3.0)
                            if raw_resp.status_code == 200:
                                content = raw_resp.text[:4000]
                                for em in _EMAIL_RE.findall(content):
                                    em_low = em.lower()
                                    if em_low not in emails_found and not em_low.endswith(
                                            ("@example.com", "@github.com",
                                             "@users.noreply.github.com")):
                                        emails_found.add(em_low)
                                        findings.append(Finding(
                                            kind="identity", source="github_gist_intel",
                                            title="Gist file email: " + em_low,
                                            url=gist_url,
                                            snippet="Email leaked in gist " + fname + ": " + em_low,
                                            evidence="profile_page", tier=1,
                                            data={"class": "email", "value": em_low},
                                            emit_lead={"kind": "email", "value": em_low},
                                        ))
                                # SSH public key in gist
                                ssh_m = _SSH_KEY_RE.search(content)
                                if ssh_m:
                                    # SSH key: extract comment (often email or hostname)
                                    comment_m = re.search(
                                        r'ssh-(?:rsa|ed25519|ecdsa)[A-Za-z0-9+/= ]+ ([^\s"\'<>]+)',
                                        content)
                                    comment = comment_m.group(1) if comment_m else ""
                                    findings.append(Finding(
                                        kind="identity", source="github_gist_intel",
                                        title="SSH public key in gist" + (" [" + comment + "]" if comment else ""),
                                        url=gist_url,
                                        snippet="SSH key comment=" + comment + " in gist " + fname,
                                        evidence="profile_page", tier=2,
                                        data={"class": "key", "value": "ssh_public_key comment=" + comment},
                                    ))
                        except Exception:
                            continue
    except Exception:
        pass

    # 2. Sourcehut (sr.ht) profile
    try:
        srht_resp = await client.get(
            "https://sr.ht/~" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
            timeout=4.0,
            follow_redirects=True,
        )
        if srht_resp.status_code == 200:
            html = srht_resp.text
            srht_bio_m = re.search(r'<p class="[^"]*bio[^"]*">([^<]{5,200})</p>', html)
            srht_email_m = re.search(
                r'href="mailto:([a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z]{2,})"', html)
            srht_name_m = re.search(r'<h3[^>]*class="[^"]*name[^"]*"[^>]*>([^<]{3,80})</h3>', html)

            if srht_name_m or srht_email_m:
                srht_name = srht_name_m.group(1).strip() if srht_name_m else handle
                findings.append(Finding(
                    kind="account", source="github_gist_intel",
                    title="Sourcehut (sr.ht): ~" + handle
                          + (" (" + srht_name + ")" if srht_name != handle else ""),
                    url="https://sr.ht/~" + handle,
                    snippet="Sourcehut profile: name=" + srht_name,
                    evidence="profile_page", tier=2,
                    data={"class": "account", "platform": "sourcehut"},
                ))
            if srht_email_m:
                em = srht_email_m.group(1)
                findings.append(Finding(
                    kind="identity", source="github_gist_intel",
                    title="Sourcehut public email: " + em,
                    url="https://sr.ht/~" + handle,
                    snippet="Sourcehut mailto email=" + em,
                    evidence="profile_page", tier=1,
                    data={"class": "email", "value": em},
                    emit_lead={"kind": "email", "value": em},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="github_gist_intel: no gists or Sourcehut for: " + handle)
    return ModuleResult(findings=findings)
