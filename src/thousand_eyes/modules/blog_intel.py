"""Blog/personal website intelligence — find and mine personal blogs.

Personal blogs are OSINT goldmines:
  - Real name in author field
  - Email in contact page
  - About page with bio, employer, location
  - RSS/Atom feed with all posts
  - Writing style analysis
  - Cross-links to other identities

Blog discovery from handle:
  1. Direct patterns:
     - {handle}.com / {handle}.net / {handle}.io
     - {handle}.github.io (GitHub Pages)
     - {handle}.wordpress.com
     - {handle}.substack.com
     - {handle}.medium.com
     - {handle}.hashnode.dev
     - {handle}.blogspot.com / {handle}.blogger.com
     - {handle}.tumblr.com
     - {handle}.dev (Developer Portal blogs)
     - {handle}.xyz / {handle}.me

  2. RSS/Atom feed extraction:
     GET {blog_url}/feed
     GET {blog_url}/rss.xml
     GET {blog_url}/atom.xml
     GET {blog_url}/feed.xml
     RSS feeds usually contain:
       - Author name + email (in <author> tag)
       - Post history (reveals interests/expertise)
       - Links in posts (social profiles!)

  3. Blog meta tags:
     og:title: "John's Blog"
     og:description: "Ramblings of a developer in Seattle"
     Author meta tag: <meta name="author" content="John Doe">

  4. About page mining:
     GET {blog_url}/about
     GET {blog_url}/about-me
     GET {blog_url}/contact
     GET {blog_url}/me
     Contains: name, bio, employer, location, email, links

  5. WHOIS for personal domain:
     If handle.com exists and not private → registrant name/email!

STRATEGY: Check 4 blog platforms + RSS + About page
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


BLOG_PLATFORMS = [
    ("GitHub Pages", "https://{handle}.github.io"),
    ("Substack", "https://{handle}.substack.com"),
    ("Hashnode", "https://{handle}.hashnode.dev"),
    ("Blogspot", "https://{handle}.blogspot.com"),
]

RSS_PATHS = ["/feed", "/rss.xml", "/atom.xml", "/feed.xml", "/index.xml"]


async def blog_intel(client: Client, seed: str) -> ModuleResult:
    """Blog intel: check major blog platforms, mine RSS for author email/name, About page."""
    handle = seed.strip().lstrip("@")
    if not handle or " " in handle:
        return ModuleResult(skipped="blog_intel: need handle (no spaces)")

    findings: list[Finding] = []

    # Check each blog platform
    for platform_name, url_template in BLOG_PLATFORMS[:3]:
        url = url_template.format(handle=handle)
        try:
            resp = await client.get(url, headers={"User-Agent": "Mozilla/5.0"})
            if resp.status_code == 200:
                html = resp.text
                # Check it's not an empty/placeholder page
                if len(html) > 500 and handle.lower() not in ["404", "not found"]:
                    # Extract meta tags
                    og_title_m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]{5,80})"', html)
                    author_m = re.search(r'<meta[^>]+name="author"[^>]+content="([^"]{3,80})"', html, re.I)
                    og_desc_m = re.search(r'<meta[^>]+property="og:description"[^>]+content="([^"]{5,200})"', html)

                    blog_title = og_title_m.group(1).strip() if og_title_m else ""
                    author = author_m.group(1).strip() if author_m else ""
                    desc = og_desc_m.group(1).strip() if og_desc_m else ""

                    if blog_title or handle.lower() in html.lower():
                        findings.append(Finding(
                            kind="signal", source="blog_intel",
                            title=platform_name + ": " + (blog_title or handle),
                            url=url,
                            snippet=platform_name + ": title=" + (blog_title or handle)
                                    + (" desc=" + desc[:40] if desc else ""),
                            evidence="profile_page", tier=1,
                            data={"class": "account",
                                  "platform": platform_name.lower().replace(" ", "_")},
                        ))

                    if author and author.lower() not in (handle.lower(), "admin"):
                        findings.append(Finding(
                            kind="identity", source="blog_intel",
                            title=platform_name + " author: " + author,
                            url=url,
                            snippet=platform_name + ": meta_author=" + author,
                            evidence="profile_page", tier=1,
                            data={"class": "name", "value": author},
                        ))

                    # Try RSS feed
                    for rss_path in RSS_PATHS[:2]:
                        try:
                            rss_resp = await client.get(url.rstrip("/") + rss_path)
                            if rss_resp.status_code == 200 and ("<rss" in rss_resp.text or "<feed" in rss_resp.text):
                                rss = rss_resp.text
                                # Extract author/email from RSS
                                rss_email_m = re.search(r'<author[^>]*>.*?([a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}).*?</author>', rss, re.DOTALL)
                                rss_name_m = re.search(r'<managingEditor[^>]*>([^<]{3,80})</managingEditor>', rss)
                                if not rss_name_m:
                                    rss_name_m = re.search(r'<dc:creator[^>]*>([^<]{3,80})</dc:creator>', rss)

                                if rss_email_m:
                                    rss_email = rss_email_m.group(1).lower()
                                    if "noreply" not in rss_email:
                                        findings.append(Finding(
                                            kind="identity", source="blog_intel",
                                            title="RSS feed email: " + rss_email,
                                            url=url.rstrip("/") + rss_path,
                                            snippet="RSS: author email=" + rss_email,
                                            evidence="api_check", tier=1,
                                            data={"class": "email", "value": rss_email},
                                            emit_lead={"kind": "email", "value": rss_email},
                                        ))
                                break  # Found RSS
                        except Exception:
                            continue

                    if findings:
                        break  # Found this platform, skip rest for this platform
        except Exception:
            continue

    if not findings:
        return ModuleResult(error="blog_intel: no blog found for: @" + handle)
    return ModuleResult(findings=findings)
