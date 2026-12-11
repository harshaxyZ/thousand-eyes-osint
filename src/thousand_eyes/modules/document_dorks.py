"""Document/file dorks — Google Scholar docs, PDF metadata, exposed files.

Documents published online contain rich identity metadata:
  1. Google Scholar document dork:
     site:scholar.google.com "{name}" → academic papers
     (Covered by academia_platforms; here we do file format dorks)
  2. PDF/DOCX metadata extraction:
     Documents with name in them often have author metadata:
     - PDFs have XMP metadata: creator, author, producer
     - DOCX have document properties: author, last_modified_by
  3. File search dorks via Common Crawl index:
     Finds publicly exposed documents with the target's name
     GET https://index.commoncrawl.org/CC-MAIN-{date}-index?url=*.pdf&output=json
     (Too broad; better: use Google Cache dorks via SERP)
  4. Slideshare profile:
     https://www.slideshare.net/{handle} → name, company, location, LinkedIn
     Slideshare has EXPLICIT LinkedIn, Twitter, Facebook links in profiles
  5. Scribd profile:
     https://www.scribd.com/{handle} → uploaded documents, real name
  6. ResearchGate deep (extends academia_platforms):
     https://www.researchgate.net/profile/{handle} → institution, department,
     research interest topics, co-author network

The document trail is underused because it requires knowing the person
published something, but: anyone who gave a talk, wrote a paper, submitted
a form, or published a resume has document trail.
"""
from __future__ import annotations

import re
import urllib.parse

from ..http import Client, describe
from ..models import Finding, ModuleResult


async def document_dorks(client: Client, seed: str) -> ModuleResult:
    """Slideshare + Scribd + document platform OSINT."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="document_dorks: no handle")

    findings: list[Finding] = []

    # 1. SlideShare profile
    try:
        ss_resp = await client.get(
            "https://www.slideshare.net/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
            timeout=5.0,
            follow_redirects=True,
        )
        if ss_resp.status_code == 200:
            html = ss_resp.text
            ss_title_m = re.search(r'<meta property="og:title" content="([^"]{3,80})"', html)
            ss_desc_m = re.search(r'<meta property="og:description" content="([^"]{5,200})"', html)
            ss_name_m = re.search(r'"fullName"\s*:\s*"([^"]{2,80})"', html)
            ss_company_m = re.search(r'"company"\s*:\s*"([^"]{2,80})"', html)
            ss_title2_m = re.search(r'"title"\s*:\s*"([^"]{2,100})"', html)
            ss_location_m = re.search(r'"location"\s*:\s*"([^"]{2,80})"', html)
            ss_linkedin_m = re.search(r'"linkedin"\s*:\s*"([^"]{5,200})"', html)
            ss_twitter_m = re.search(r'"twitter"\s*:\s*"([^"]{2,60})"', html)
            ss_fb_m = re.search(r'"facebook"\s*:\s*"([^"]{5,200})"', html)

            ss_name = ""
            if ss_name_m:
                ss_name = ss_name_m.group(1)
            elif ss_title_m:
                ss_name = ss_title_m.group(1).replace(" | SlideShare", "").strip()

            if ss_name and len(ss_name) > 1:
                company = ss_company_m.group(1) if ss_company_m else ""
                title2 = ss_title2_m.group(1) if ss_title2_m else ""
                location = ss_location_m.group(1) if ss_location_m else ""

                findings.append(Finding(
                    kind="account", source="document_dorks",
                    title="SlideShare: " + ss_name
                          + (" @ " + company if company else "")
                          + (" (" + location + ")" if location else ""),
                    url="https://www.slideshare.net/" + handle,
                    snippet="SlideShare: name=" + ss_name + " company=" + company
                            + " title=" + title2 + " location=" + location,
                    evidence="profile_page", tier=2,
                    data={"class": "account", "platform": "slideshare"},
                ))
                if ss_name.lower() not in (handle.lower(),
                                           handle.lower().replace("-", " ")):
                    findings.append(Finding(
                        kind="identity", source="document_dorks",
                        title="SlideShare name: " + ss_name,
                        url="https://www.slideshare.net/" + handle,
                        snippet="SlideShare fullName=" + ss_name,
                        evidence="profile_page", tier=1,
                        data={"class": "name", "value": ss_name},
                    ))
                if company:
                    findings.append(Finding(
                        kind="identity", source="document_dorks",
                        title="SlideShare employer: " + company
                              + (" — " + title2 if title2 else ""),
                        url="https://www.slideshare.net/" + handle,
                        snippet="SlideShare company=" + company + " title=" + title2,
                        evidence="profile_page", tier=1,
                        data={"class": "employer", "value": company},
                    ))

            # Explicit social links from SlideShare
            for platform, val_m in [
                ("LinkedIn", ss_linkedin_m), ("Twitter", ss_twitter_m),
                ("Facebook", ss_fb_m)
            ]:
                if val_m:
                    link = val_m.group(1)
                    p_handle = link.rstrip("/").split("/")[-1] if "/" in link else link
                    findings.append(Finding(
                        kind="signal", source="document_dorks",
                        title="SlideShare → " + platform + ": " + p_handle[:40],
                        url=link if link.startswith("http") else "https://linkedin.com/in/" + p_handle,
                        snippet="SlideShare explicit " + platform + "=" + link,
                        evidence="profile_page", tier=1,
                        data={"class": "account", "platform": platform.lower(),
                              "value": p_handle},
                    ))
    except Exception:
        pass

    # 2. Scribd profile
    try:
        scribd_resp = await client.get(
            "https://www.scribd.com/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
            timeout=4.0,
            follow_redirects=True,
        )
        if scribd_resp.status_code == 200:
            html = scribd_resp.text
            scribd_title_m = re.search(r'<meta property="og:title" content="([^"]{3,80})"', html)
            scribd_name_m = re.search(r'"name"\s*:\s*"([^"]{2,80})"', html)
            if scribd_title_m or scribd_name_m:
                raw_name = ""
                if scribd_name_m:
                    raw_name = scribd_name_m.group(1)
                elif scribd_title_m:
                    raw_name = scribd_title_m.group(1).replace("Scribd", "").strip(" |-")
                if raw_name and len(raw_name) > 1:
                    findings.append(Finding(
                        kind="account", source="document_dorks",
                        title="Scribd: " + raw_name,
                        url="https://www.scribd.com/" + handle,
                        snippet="Scribd profile=" + raw_name,
                        evidence="profile_page", tier=2,
                        data={"class": "account", "platform": "scribd"},
                    ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="document_dorks: not found on SlideShare or Scribd for: " + handle)
    return ModuleResult(findings=findings)
