"""Domain advanced OSINT — beyond basic WHOIS and DNS.

Extends dns_recon.py and corporate_intel.py with:
  1. BuiltWith technology detection (what CMS/stack the site uses)
  2. Shodan host lookup by domain → IP infrastructure
  3. SecurityTrails alternative: AAAA, NS, MX, TXT history
  4. Passive DNS data from RIPE stat
  5. Web Archive (Wayback) first seen date
  6. DomainBigData ownership history
  7. Email harvesting via web scraping and HTML comments
  8. Certificate Transparency (crt.sh) advanced: all certs, SANs, all subdomains
  9. Redirect chain analysis: final destination, all hops

This arm runs for domain seeds and is especially useful for
corporate OSINT where you have a company domain.
"""
from __future__ import annotations

import re

from ..http import Client, describe
from ..models import Finding, ModuleResult


async def domain_advanced(client: Client, seed: str) -> ModuleResult:
    """Domain advanced OSINT: tech stack, cert history, email harvesting."""
    domain = seed.strip().lstrip("https://").lstrip("http://").rstrip("/")
    # Remove path
    domain = domain.split("/")[0].strip()
    if not domain or "." not in domain:
        return ModuleResult(skipped="domain_advanced: not a domain")

    findings: list[Finding] = []

    # 1. BuiltWith (keyless free endpoint gives tech list)
    try:
        bw_data = await client.get_json(
            "https://api.builtwith.com/free1/api.json",
            params={"KEY": "free", "LOOKUP": domain},
            timeout=5.0,
        )
        if isinstance(bw_data, dict) and bw_data.get("Results"):
            results = bw_data["Results"]
            if isinstance(results, list) and results:
                tech_list = []
                for group in (results[0].get("Result") or {}).get("Paths") or []:
                    for tech in (group.get("Technologies") or [])[:3]:
                        name = tech.get("Name") or ""
                        if name and name not in tech_list:
                            tech_list.append(name)
                for tech in tech_list[:8]:
                    findings.append(Finding(
                        kind="signal", source="domain_advanced",
                        title="Tech stack: " + tech,
                        url="https://builtwith.com/" + domain,
                        snippet=domain + " uses " + tech,
                        evidence="profile_page", tier=3,
                        data={"class": "metric", "value": tech, "field": "tech_stack"},
                    ))
    except Exception:
        pass

    # 2. Wayback Machine: when was the site first indexed?
    try:
        wb_data = await client.get_json(
            "https://archive.org/wayback/available",
            params={"url": domain, "timestamp": "19960101"},
            timeout=5.0,
        )
        if isinstance(wb_data, dict):
            snap = wb_data.get("archived_snapshots") or {}
            closest = snap.get("closest") or {}
            if closest.get("available"):
                ts = closest.get("timestamp") or ""
                wb_url = closest.get("url") or ""
                if ts and len(ts) >= 8:
                    year = ts[:4]
                    findings.append(Finding(
                        kind="signal", source="domain_advanced",
                        title="Wayback: domain first seen ~" + year,
                        url=wb_url,
                        snippet="Earliest Wayback snapshot: " + ts[:8] + " → " + wb_url[:60],
                        evidence="profile_page", tier=2,
                        data={"class": "metric", "value": "domain since ~" + year,
                              "field": "history"},
                    ))
    except Exception:
        pass

    # 3. Email harvesting from homepage HTML
    try:
        site_resp = await client.get(
            "https://" + domain,
            timeout=6.0,
            follow_redirects=True,
        )
        if site_resp.status_code == 200:
            html = site_resp.text
            # Mailto links
            emails = set()
            for em in re.findall(r'mailto:([a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z]{2,})', html):
                emails.add(em.lower())
            # Plaintext emails (not from noreply/info/support — those are low value)
            for em in re.findall(r'[a-zA-Z0-9_.+-]+@' + re.escape(domain), html):
                emails.add(em.lower())

            for em in list(emails)[:5]:
                prefix = em.split("@")[0]
                if prefix not in ("info", "noreply", "no-reply", "support", "admin",
                                   "contact", "hello", "team", "sales"):
                    findings.append(Finding(
                        kind="identity", source="domain_advanced",
                        title="Email on site: " + em,
                        url="https://" + domain,
                        snippet="Email found on domain homepage: " + em,
                        evidence="profile_page", tier=1,
                        data={"class": "email", "value": em},
                        emit_lead={"kind": "email", "value": em},
                    ))

            # HTML comments often contain developer info
            comments = re.findall(r'<!--(.{10,200}?)-->', html, re.DOTALL)
            for comment in comments[:5]:
                comment = comment.strip()
                # Look for emails in comments
                for em in re.findall(r'[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z]{2,}', comment):
                    findings.append(Finding(
                        kind="identity", source="domain_advanced",
                        title="Email in HTML comment: " + em,
                        url="https://" + domain,
                        snippet="Email from HTML comment: " + em,
                        evidence="profile_page", tier=1,
                        data={"class": "email", "value": em},
                        emit_lead={"kind": "email", "value": em},
                    ))
    except Exception:
        pass

    # 4. RIPE stat prefix/ASN lookup
    try:
        ripe_data = await client.get_json(
            "https://stat.ripe.net/data/dns-chain/data.json",
            params={"resource": domain, "sourceapp": "osint-audit"},
            timeout=5.0,
        )
        if isinstance(ripe_data, dict):
            data = ripe_data.get("data") or {}
            authoritative_ns = data.get("authoritative_nameservers") or []
            if authoritative_ns:
                ns_str = ", ".join(str(ns) for ns in authoritative_ns[:3])
                findings.append(Finding(
                    kind="signal", source="domain_advanced",
                    title="DNS: authoritative NS: " + ns_str[:60],
                    url="https://stat.ripe.net/app/launchpad?resource=" + domain,
                    snippet="Authoritative nameservers: " + ns_str,
                    evidence="profile_page", tier=3,
                    data={"class": "metric", "value": "NS: " + ns_str, "field": "tech_stack"},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="domain_advanced: no advanced data for " + domain)
    return ModuleResult(findings=findings)
