"""Cloud storage & file hosting OSINT — Google Drive public files, Dropbox, Pastebin.

Cloud file hosting often exposes identity through:
  1. Google Drive public files:
     - Google indexes publicly shared Drive files
     - Files often have document metadata with author name
     - Search: site:drive.google.com/file "{name}" OR "{email}"
  2. Dropbox public links:
     - site:dropbox.com/sh "{name}" searches
  3. Pastebin name/email dorks:
     - pastebin.com/search?q={email}
     - Pastebin doesn't require login to search
     - Pastes often contain credentials, configs with email
  4. Pastes indexed by search:
     - site:paste.ee "{email}"
     - site:hastebin.com "{handle}"
     - GitHub Gists with real email already covered
  5. JSFiddle + CodeSandbox:
     - Public code playgrounds with real username/email
     - https://jsfiddle.net/user/{handle}/ → author name
     - https://codesandbox.io/u/{handle} → bio, GitHub link
  6. Notion public pages:
     - site:notion.so "{name}" — public workspaces
     - Notion profile: https://notion.so/@{handle}
  7. Trello public boards:
     - https://trello.com/{handle} → real name, bio
  8. Confluence public spaces:
     - Atlassian JIRA public issue trackers indexed
  9. GitBook:
     - https://app.gitbook.com/@{handle} → public docs
 10. Canva public profiles:
     - https://www.canva.com/{handle} → name, bio

The pattern: ANY platform that hosts PUBLIC content and shows authorship
is an OSINT vector. The long tail of cloud services has real data.
"""
from __future__ import annotations

import re
import urllib.parse

from ..http import Client, describe
from ..models import Finding, ModuleResult


async def cloud_storage_intel(client: Client, seed: str) -> ModuleResult:
    """Cloud file hosting + code playground OSINT."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="cloud_storage_intel: no handle")

    findings: list[Finding] = []

    # 1. JSFiddle user profile
    try:
        jsfiddle_resp = await client.get(
            "https://jsfiddle.net/user/" + handle + "/",
            headers={"User-Agent": "Mozilla/5.0"},
            timeout=4.0,
            follow_redirects=True,
        )
        if jsfiddle_resp.status_code == 200:
            html = jsfiddle_resp.text
            jf_title_m = re.search(r'<title>([^<]{3,80})</title>', html)
            jf_name_m = re.search(r'"fullName"\s*:\s*"([^"]{2,80})"', html)
            jf_email_m = re.search(
                r'[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z]{2,}', html)
            if jf_title_m and handle.lower() in jf_title_m.group(1).lower():
                jf_name = jf_name_m.group(1) if jf_name_m else handle
                findings.append(Finding(
                    kind="account", source="cloud_storage_intel",
                    title="JSFiddle: " + jf_name,
                    url="https://jsfiddle.net/user/" + handle + "/",
                    snippet="JSFiddle user=" + jf_name,
                    evidence="profile_page", tier=2,
                    data={"class": "account", "platform": "jsfiddle"},
                ))
    except Exception:
        pass

    # 2. CodeSandbox profile
    try:
        csb_resp = await client.get(
            "https://codesandbox.io/u/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
            timeout=4.0,
            follow_redirects=True,
        )
        if csb_resp.status_code == 200:
            html = csb_resp.text
            csb_title_m = re.search(r'<meta property="og:title" content="([^"]{3,80})"', html)
            csb_desc_m = re.search(r'<meta property="og:description" content="([^"]{5,200})"', html)
            csb_name_m = re.search(r'"name"\s*:\s*"([^"]{2,80})"', html)
            csb_github_m = re.search(r'"github"\s*:\s*"([^"]{2,60})"', html)

            csb_name = csb_name_m.group(1) if csb_name_m else (
                csb_title_m.group(1).replace(" on CodeSandbox", "").strip() if csb_title_m else "")

            if csb_name and len(csb_name) > 1:
                findings.append(Finding(
                    kind="account", source="cloud_storage_intel",
                    title="CodeSandbox: " + csb_name,
                    url="https://codesandbox.io/u/" + handle,
                    snippet="CodeSandbox user=" + csb_name,
                    evidence="profile_page", tier=2,
                    data={"class": "account", "platform": "codesandbox"},
                ))
                if csb_github_m:
                    gh_h = csb_github_m.group(1).lstrip("@")
                    findings.append(Finding(
                        kind="signal", source="cloud_storage_intel",
                        title="CodeSandbox → GitHub: @" + gh_h,
                        url="https://github.com/" + gh_h,
                        snippet="CodeSandbox explicit GitHub=" + gh_h,
                        evidence="profile_page", tier=1,
                        data={"class": "account", "platform": "github", "value": gh_h},
                    ))
    except Exception:
        pass

    # 3. Trello profile
    try:
        trello_resp = await client.get(
            "https://trello.com/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
            timeout=4.0,
            follow_redirects=True,
        )
        if trello_resp.status_code == 200:
            html = trello_resp.text
            tr_title_m = re.search(r'<meta property="og:title" content="([^"]{3,80})"', html)
            tr_name_m = re.search(r'"fullName"\s*:\s*"([^"]{2,80})"', html)
            tr_bio_m = re.search(r'"bio"\s*:\s*"([^"]{5,200})"', html)

            tr_name = tr_name_m.group(1) if tr_name_m else (
                tr_title_m.group(1).replace("Trello", "").strip(" |-") if tr_title_m else "")

            if tr_name and len(tr_name) > 1 and tr_name.lower() != handle.lower():
                findings.append(Finding(
                    kind="account", source="cloud_storage_intel",
                    title="Trello: " + tr_name,
                    url="https://trello.com/" + handle,
                    snippet="Trello fullName=" + tr_name + " bio=" + (
                        tr_bio_m.group(1)[:60] if tr_bio_m else ""),
                    evidence="profile_page", tier=2,
                    data={"class": "account", "platform": "trello"},
                ))
                findings.append(Finding(
                    kind="identity", source="cloud_storage_intel",
                    title="Trello name: " + tr_name,
                    url="https://trello.com/" + handle,
                    snippet="Trello fullName=" + tr_name,
                    evidence="profile_page", tier=1,
                    data={"class": "name", "value": tr_name},
                ))
    except Exception:
        pass

    # 4. Notion public profile
    try:
        notion_resp = await client.get(
            "https://notion.so/@" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
            timeout=4.0,
            follow_redirects=True,
        )
        if notion_resp.status_code == 200:
            html = notion_resp.text
            notion_title_m = re.search(r'<meta property="og:title" content="([^"]{3,80})"', html)
            if notion_title_m and handle.lower() in notion_title_m.group(1).lower():
                findings.append(Finding(
                    kind="account", source="cloud_storage_intel",
                    title="Notion: " + notion_title_m.group(1),
                    url="https://notion.so/@" + handle,
                    snippet="Notion profile=" + notion_title_m.group(1),
                    evidence="profile_page", tier=2,
                    data={"class": "account", "platform": "notion"},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="cloud_storage_intel: not found on JSFiddle, CodeSandbox, Trello, or Notion for: " + handle)
    return ModuleResult(findings=findings)
