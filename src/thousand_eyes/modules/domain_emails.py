"""Domain-based email pattern discovery and harvest.

Given a domain, this arm finds all email addresses associated with it
across various public sources:
  1. Hunter.io domain search (free tier: 25 searches/month)
     — returns email format + publicly verified emails
  2. GitHub search: 'user:handle @domain.com' OR 'email:*@domain.com'
  3. crt.sh Subject Alternative Names: email SANs sometimes appear
  4. MX record + SPF → mail provider infrastructure
  5. HTML scrape: careers/about/team pages on the domain
  6. Common email format generation + verification hints

Also attempts to find the company's team page:
  - /team, /about, /about-us, /people, /employees, /staff
  - Extracts names and emails from these pages
"""
from __future__ import annotations

import re
import urllib.parse

from ..http import Client, describe
from ..models import Finding, ModuleResult


_TEAM_PATHS = ["/team", "/about", "/about-us", "/people", "/staff", "/employees",
               "/contact", "/contact-us", "/leadership"]


async def domain_emails(client: Client, seed: str) -> ModuleResult:
    """Domain email harvest: team pages, Hunter.io, crt.sh email SANs."""
    # Accept either domain seed or email (extract domain)
    if "@" in seed:
        domain = seed.split("@", 1)[1].strip().lower()
    else:
        domain = seed.strip().lower().lstrip("www.").lstrip("https://").lstrip("http://")
        domain = domain.split("/")[0]

    if not domain or "." not in domain:
        return ModuleResult(skipped="domain_emails: not a valid domain")

    findings: list[Finding] = []

    # 1. Hunter.io domain search (keyless but limited)
    try:
        hunter_data = await client.get_json(
            "https://api.hunter.io/v2/domain-search",
            params={"domain": domain, "limit": "10"},
            timeout=5.0,
        )
        if isinstance(hunter_data, dict):
            hunter_data_inner = hunter_data.get("data") or {}
            emails = hunter_data_inner.get("emails") or []
            email_format = hunter_data_inner.get("pattern") or ""
            org_name = hunter_data_inner.get("organization") or ""
            webmail = hunter_data_inner.get("webmail")

            if email_format:
                findings.append(Finding(
                    kind="signal", source="domain_emails",
                    title="Hunter.io email format: " + email_format + "@" + domain,
                    url="https://hunter.io/domain-search/" + domain,
                    snippet="Email pattern for @" + domain + ": " + email_format,
                    evidence="profile_page", tier=1,
                    data={"class": "metric", "value": "email_format=" + email_format,
                          "field": "email_format"},
                ))

            if org_name:
                findings.append(Finding(
                    kind="identity", source="domain_emails",
                    title="Hunter.io org: " + org_name,
                    url="https://hunter.io/domain-search/" + domain,
                    snippet="Domain @" + domain + " org=" + org_name,
                    evidence="profile_page", tier=1,
                    data={"class": "employer", "value": org_name},
                ))

            for em_obj in emails[:5]:
                em = em_obj.get("value") or ""
                confidence = em_obj.get("confidence") or 0
                first = em_obj.get("first_name") or ""
                last = em_obj.get("last_name") or ""
                position = em_obj.get("position") or ""
                if em:
                    findings.append(Finding(
                        kind="identity", source="domain_emails",
                        title="Hunter.io: " + em
                              + (" (" + position + ")" if position else ""),
                        url="https://hunter.io/email-verifier/" + em,
                        snippet="email=" + em + " confidence=" + str(confidence)
                                + " name=" + first + " " + last
                                + " position=" + position,
                        evidence="email_keyed", tier=1,
                        data={"class": "email", "value": em},
                        emit_lead={"kind": "email", "value": em},
                    ))
                    if first and last:
                        findings.append(Finding(
                            kind="identity", source="domain_emails",
                            title="Hunter.io employee: " + first + " " + last
                                  + (" — " + position if position else ""),
                            url="https://hunter.io/domain-search/" + domain,
                            snippet="Employee from Hunter: " + first + " " + last
                                    + " " + em + " " + position,
                            evidence="email_keyed", tier=1,
                            data={"class": "name",
                                  "value": first + " " + last},
                        ))
    except Exception:
        pass

    # 2. Team page scraping
    base_url = "https://" + domain
    for path in _TEAM_PATHS[:4]:
        try:
            resp = await client.get(
                base_url + path,
                headers={"User-Agent": "Mozilla/5.0"},
                timeout=4.0,
                follow_redirects=True,
            )
            if resp.status_code == 200:
                html = resp.text
                # Extract emails from page
                emails_found = set(re.findall(
                    r'[a-zA-Z0-9_.+-]+@' + re.escape(domain), html))
                for em in list(emails_found)[:3]:
                    em_lower = em.lower()
                    prefix = em_lower.split("@")[0]
                    if prefix not in ("info", "contact", "admin", "support", "hello",
                                     "noreply", "no-reply", "team", "press", "hr"):
                        findings.append(Finding(
                            kind="identity", source="domain_emails",
                            title="Email on team page: " + em_lower,
                            url=base_url + path,
                            snippet="Email from " + path + " page: " + em_lower,
                            evidence="email_keyed", tier=1,
                            data={"class": "email", "value": em_lower},
                            emit_lead={"kind": "email", "value": em_lower},
                        ))
                # Also find LinkedIn profiles listed on team page
                li_handles = re.findall(r'linkedin\.com/in/([A-Za-z0-9_-]{3,80})', html)
                for lh in li_handles[:3]:
                    findings.append(Finding(
                        kind="signal", source="domain_emails",
                        title="Team page LinkedIn: /in/" + lh,
                        url="https://linkedin.com/in/" + lh,
                        snippet="LinkedIn from " + domain + path + ": /in/" + lh,
                        evidence="profile_page", tier=2,
                        data={"class": "account", "platform": "linkedin",
                              "value": lh},
                    ))
                if emails_found or li_handles:
                    break
        except Exception:
            continue

    # 3. crt.sh email SANs
    try:
        crt_data = await client.get_json(
            "https://crt.sh/",
            params={"q": "%" + domain + "&output=json"},
            timeout=5.0,
        )
        if isinstance(crt_data, list):
            san_emails: set[str] = set()
            for cert in crt_data[:30]:
                name = cert.get("name_value") or ""
                # TLS certs occasionally include email SANs
                if "@" in name:
                    for em in re.findall(
                        r'[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z]{2,}', name
                    ):
                        san_emails.add(em.lower())
            for em in list(san_emails)[:2]:
                findings.append(Finding(
                    kind="identity", source="domain_emails",
                    title="crt.sh SAN email: " + em,
                    url="https://crt.sh/?q=" + urllib.parse.quote(domain),
                    snippet="TLS cert SAN email: " + em,
                    evidence="email_keyed", tier=1,
                    data={"class": "email", "value": em},
                    emit_lead={"kind": "email", "value": em},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="domain_emails: no emails found for " + domain)
    return ModuleResult(findings=findings)
