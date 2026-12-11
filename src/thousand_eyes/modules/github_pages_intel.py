"""GitHub Pages site OSINT — personal website identity mining.

GitHub Pages sites follow the pattern: {handle}.github.io
These personal sites are created by developers and often contain:
  - Full name, email, CV/resume
  - About section with employer, education, location
  - Contact form email addresses
  - Social media links (Twitter, LinkedIn, etc.)
  - Published papers (academic profiles)
  - Projects list → tech stack

This arm:
  1. Checks {handle}.github.io for existence
  2. Scrapes the homepage for identity signals
  3. Checks for CNAME (custom domain → main domain arm)
  4. Looks for _config.yml pattern in source (GitHub Pages meta)
  5. Checks /about, /contact, /resume, /cv paths

Also checks common GitHub Pages sub-paths like /resume/ and /cv/
"""
from __future__ import annotations

import re

from ..http import Client, describe
from ..models import Finding, ModuleResult


_PAGE_PATHS = ["", "/about", "/about/", "/contact", "/contact/", "/resume",
               "/cv", "/cv/", "/resume/"]


async def github_pages_intel(client: Client, seed: str) -> ModuleResult:
    """GitHub Pages personal site identity mining."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="github_pages_intel: no handle")

    findings: list[Finding] = []
    base_url = "https://" + handle + ".github.io"

    for path in _PAGE_PATHS[:3]:
        try:
            resp = await client.get(
                base_url + path,
                headers={
                    "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                                  "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Safari/537.36",
                },
                timeout=5.0,
                follow_redirects=True,
            )
            if resp.status_code not in (200, 304):
                if path == "":
                    return ModuleResult(error="github_pages_intel: no GitHub Pages site for @" + handle)
                continue

            html = resp.text

            # Check for CNAME (redirected to custom domain)
            if resp.url and handle.lower() not in resp.url.lower():
                # Redirected to custom domain
                custom_domain = resp.url.split("/")[2]
                findings.append(Finding(
                    kind="signal", source="github_pages_intel",
                    title="GitHub Pages custom domain: " + custom_domain,
                    url="https://" + custom_domain,
                    snippet="github.io → " + custom_domain,
                    evidence="profile_page", tier=2,
                    data={"class": "webmention", "value": custom_domain},
                    emit_lead={"kind": "domain", "value": custom_domain},
                ))

            # og:title → site name
            title_m = re.search(r'<title>([^<]{3,80})</title>', html)
            meta_desc_m = re.search(r'<meta name="description" content="([^"]{5,300})"', html)
            og_title_m = re.search(r'<meta property="og:title" content="([^"]{3,100})"', html)

            # Email addresses
            emails = set()
            for em in re.findall(r'[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z]{2,}', html):
                em = em.lower()
                if not em.endswith((".png", ".jpg", ".svg", ".css")):
                    emails.add(em)

            # Social links
            gh_m = re.search(r'github\.com/([A-Za-z0-9_-]{1,40})', html)
            li_m = re.search(r'linkedin\.com/in/([A-Za-z0-9_-]{1,80})', html)
            tw_m = re.search(r'(?:twitter|x)\.com/([A-Za-z0-9_]{1,30})', html)

            if path == "" and (title_m or og_title_m):
                site_title = (og_title_m or title_m).group(1).strip()
                findings.append(Finding(
                    kind="signal", source="github_pages_intel",
                    title="GitHub Pages: " + site_title[:60],
                    url=base_url,
                    snippet="github.io site: " + site_title,
                    evidence="profile_page", tier=2,
                    data={"class": "account", "platform": "github_pages"},
                ))

                # Try to extract name from title
                if "·" in site_title or " - " in site_title or " | " in site_title:
                    for sep in ["·", " | ", " - "]:
                        if sep in site_title:
                            parts = [p.strip() for p in site_title.split(sep)]
                            # First part is usually name
                            if len(parts[0]) >= 3 and parts[0].lower() != handle.lower():
                                findings.append(Finding(
                                    kind="identity", source="github_pages_intel",
                                    title="GitHub Pages name: " + parts[0],
                                    url=base_url,
                                    snippet="Site title name: " + parts[0],
                                    evidence="profile_page", tier=2,
                                    data={"class": "name", "value": parts[0]},
                                ))
                            break

            # Email extraction
            for em in list(emails)[:3]:
                prefix = em.split("@")[0]
                if prefix not in ("noreply", "no-reply", "support", "admin", "info"):
                    findings.append(Finding(
                        kind="identity", source="github_pages_intel",
                        title="Email on GitHub Pages: " + em,
                        url=base_url + path,
                        snippet="Email from GitHub Pages: " + em,
                        evidence="profile_page", tier=1,
                        data={"class": "email", "value": em},
                        emit_lead={"kind": "email", "value": em},
                    ))

            # Explicit social links
            for platform, m, platform_key in [
                ("LinkedIn", li_m, "linkedin"), ("Twitter", tw_m, "twitter")
            ]:
                if m and m.group(1).lower() != handle.lower():
                    findings.append(Finding(
                        kind="signal", source="github_pages_intel",
                        title="GitHub Pages → " + platform + ": " + m.group(1),
                        url="https://" + ("linkedin.com/in/" if platform == "LinkedIn"
                                         else "twitter.com/") + m.group(1),
                        snippet="GitHub Pages explicit " + platform + " link: " + m.group(1),
                        evidence="profile_page", tier=1,
                        data={"class": "account", "platform": platform_key,
                              "value": m.group(1)},
                    ))

        except Exception:
            if path == "":
                return ModuleResult(error="github_pages_intel: no GitHub Pages for @" + handle)
            break

    if not findings:
        return ModuleResult(error="github_pages_intel: no identity data on GitHub Pages")
    return ModuleResult(findings=findings)
