"""GitHub advanced intelligence v3 — package authorship, CI metadata, project affiliations.

Deep GitHub OSINT beyond the basic profile:

  1. GitHub packages (npm, PyPI, Maven, Docker) linked to handle:
     GET https://api.github.com/users/{handle}/packages
     Returns packages they maintain on npm, PyPI, etc.
     Package description + READMEs often contain email/name!

  2. GitHub discussions (beta, requires auth) — skip

  3. GitHub release assets:
     GET https://api.github.com/users/{handle}/repos?per_page=5&sort=updated
     → For each repo: GET https://api.github.com/repos/{handle}/{repo}/releases?per_page=1
     Release body often contains thanks/credits with other identities

  4. GitHub README mining:
     GET https://raw.githubusercontent.com/{handle}/{repo}/main/README.md
     README often contains: email, website, Twitter, LinkedIn links

  5. GitHub profile README:
     Special repo: {handle}/{handle}
     GET https://raw.githubusercontent.com/{handle}/{handle}/main/README.md
     Profile README = personal website! Contains links, bio, contact info

  6. GitHub Actions workflows:
     .github/workflows/*.yml
     CI configs often reference:
     - Email for notifications
     - Slack channels (team info)
     - AWS/GCP/Azure accounts (org info)

  7. GitHub commit co-authors:
     "Co-authored-by:" in commit messages reveals team members

  8. GitHub sponsored:
     GET https://github.com/sponsors/{handle}
     og:description: "Sponsor @handle - GitHub Sponsors"
     Proves they're a recognized developer

  9. GitHub pages:
     GET https://{handle}.github.io
     Custom domain → personal website!
     Often contains full bio

  10. GitHub project boards:
      Public boards reveal team structure

  11. GitHub collaborators:
      GET https://api.github.com/repos/{handle}/{repo}/collaborators
      Requires auth for private repos but public repos list collaborators

  12. GitHub citations:
      CITATION.cff files in repos
      Contains: author name, email, ORCID, affiliation, website!
      This is very common in academic repos!

STRATEGY: Profile README mining (highest value) → CITATION.cff → GitHub Pages
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


PROFILE_README_PATTERNS = [
    "https://raw.githubusercontent.com/{handle}/{handle}/main/README.md",
    "https://raw.githubusercontent.com/{handle}/{handle}/master/README.md",
]

CITATION_PATTERNS = [
    "CITATION.cff",
    "citation.cff",
    "CITATION.bib",
]


async def github_advanced3(client: Client, seed: str) -> ModuleResult:
    """GitHub v3: profile README mining, CITATION.cff, GitHub Pages, sponsor status."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="github_advanced3: no handle")

    findings: list[Finding] = []

    # 1. Profile README (highest value: intentional self-presentation)
    for readme_pattern in PROFILE_README_PATTERNS[:1]:
        readme_url = readme_pattern.format(handle=handle)
        try:
            readme_resp = await client.get(readme_url)
            if readme_resp.status_code == 200:
                readme = readme_resp.text

                # Extract email from README
                email_matches = re.findall(r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}', readme)
                for email in email_matches[:2]:
                    if "noreply" not in email and "example" not in email and "placeholder" not in email:
                        findings.append(Finding(
                            kind="identity", source="github_advanced3",
                            title="Profile README email: " + email,
                            url="https://github.com/" + handle + "?tab=readme",
                            snippet="Profile README: contains email=" + email,
                            evidence="profile_page", tier=1,
                            data={"class": "email", "value": email},
                            emit_lead={"kind": "email", "value": email},
                        ))

                # Extract social links
                twitter_m = re.search(r'twitter\.com/([A-Za-z0-9_]{1,15})(?![A-Za-z0-9_])', readme, re.I)
                linkedin_m = re.search(r'linkedin\.com/in/([A-Za-z0-9_-]{3,40})', readme, re.I)
                website_m = re.search(r'https?://(?!github\.com|twitter\.com|linkedin\.com)[^\s"\'<]{5,80}', readme)

                if twitter_m:
                    tw = twitter_m.group(1)
                    findings.append(Finding(
                        kind="signal", source="github_advanced3",
                        title="Profile README → Twitter: @" + tw,
                        url="https://github.com/" + handle,
                        snippet="Profile README: twitter=@" + tw,
                        evidence="profile_page", tier=1,
                        data={"class": "account", "platform": "twitter", "value": tw},
                        emit_lead={"kind": "handle", "value": tw},
                    ))

                if linkedin_m:
                    li = linkedin_m.group(1)
                    findings.append(Finding(
                        kind="signal", source="github_advanced3",
                        title="Profile README → LinkedIn: /in/" + li,
                        url="https://www.linkedin.com/in/" + li + "/",
                        snippet="Profile README: linkedin=/in/" + li,
                        evidence="profile_page", tier=1,
                        data={"class": "account", "platform": "linkedin", "value": li},
                    ))

                if website_m:
                    website = website_m.group(0).rstrip(".,)")
                    findings.append(Finding(
                        kind="signal", source="github_advanced3",
                        title="Profile README website: " + website[:60],
                        url=website,
                        snippet="Profile README: personal_site=" + website,
                        evidence="profile_page", tier=1,
                        data={"class": "url", "value": website},
                    ))

                if readme and not findings:
                    findings.append(Finding(
                        kind="signal", source="github_advanced3",
                        title="GitHub has profile README: " + handle,
                        url="https://github.com/" + handle,
                        snippet="GitHub: profile README exists, length=" + str(len(readme)),
                        evidence="profile_page", tier=2,
                        data={"class": "news", "value": "has_profile_readme=true"},
                    ))
                break  # Found README
        except Exception:
            continue

    # 2. GitHub Pages (personal website)
    try:
        pages_resp = await client.get(
            "https://" + handle.lower() + ".github.io",
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if pages_resp.status_code == 200:
            html = pages_resp.text
            og_title_m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]{3,80})"', html)
            og_desc_m = re.search(r'<meta[^>]+property="og:description"[^>]+content="([^"]{5,200})"', html)
            # Title tag
            title_m = re.search(r'<title[^>]*>([^<]{3,80})</title>', html, re.I)

            page_title = (og_title_m or title_m)
            if page_title:
                pt = page_title.group(1).strip()
                findings.append(Finding(
                    kind="account", source="github_advanced3",
                    title="GitHub Pages: " + pt[:60],
                    url="https://" + handle.lower() + ".github.io",
                    snippet="GitHub Pages: title=" + pt,
                    evidence="profile_page", tier=1,
                    data={"class": "account", "platform": "github_pages"},
                ))

            # Mine email from personal website
            email_m = re.search(r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}', html)
            if email_m:
                email = email_m.group(0).lower()
                if "noreply" not in email and "github" not in email:
                    findings.append(Finding(
                        kind="identity", source="github_advanced3",
                        title="GitHub Pages email: " + email,
                        url="https://" + handle.lower() + ".github.io",
                        snippet="GitHub Pages: contains email=" + email,
                        evidence="profile_page", tier=1,
                        data={"class": "email", "value": email},
                        emit_lead={"kind": "email", "value": email},
                    ))
    except Exception:
        pass

    # 3. CITATION.cff (academic repos — huge info!)
    try:
        repos_data = await client.get_json(
            "https://api.github.com/users/" + handle + "/repos",
            params={"per_page": "5", "sort": "updated"},
            headers={"Accept": "application/vnd.github.v3+json"},
        )
        if isinstance(repos_data, list) and repos_data:
            for repo in repos_data[:3]:
                repo_name = repo.get("name") or ""
                if not repo_name:
                    continue
                try:
                    cit_resp = await client.get(
                        "https://raw.githubusercontent.com/" + handle + "/" + repo_name + "/main/CITATION.cff"
                    )
                    if cit_resp.status_code == 200:
                        cit = cit_resp.text
                        # Parse CITATION.cff YAML fields
                        email_m = re.search(r'email:\s*(.+)', cit)
                        name_m = re.search(r'family-names:\s*(.+)\s*\n.*given-names:\s*(.+)', cit)
                        affil_m = re.search(r'affiliation:\s*(.+)', cit)
                        orcid_m = re.search(r'orcid:\s*(.+)', cit)

                        if email_m:
                            email = email_m.group(1).strip().strip('"\'')
                            if "@" in email:
                                findings.append(Finding(
                                    kind="identity", source="github_advanced3",
                                    title="CITATION.cff email: " + email,
                                    url="https://github.com/" + handle + "/" + repo_name,
                                    snippet="CITATION.cff: email=" + email,
                                    evidence="api_check", tier=1,
                                    data={"class": "email", "value": email},
                                    emit_lead={"kind": "email", "value": email},
                                ))

                        if affil_m:
                            affil = affil_m.group(1).strip().strip('"\'')
                            if affil:
                                findings.append(Finding(
                                    kind="signal", source="github_advanced3",
                                    title="Academic affiliation: " + affil[:60],
                                    url="https://github.com/" + handle + "/" + repo_name,
                                    snippet="CITATION.cff: affiliation=" + affil,
                                    evidence="api_check", tier=1,
                                    data={"class": "employer", "value": "affiliation=" + affil},
                                ))
                        break  # Found CITATION.cff, stop scanning repos
                except Exception:
                    continue
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="github_advanced3: no advanced data for: @" + handle)
    return ModuleResult(findings=findings)
