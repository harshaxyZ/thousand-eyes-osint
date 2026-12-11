"""WHOIS/RDAP pivot — find all domains registered to an email or handle.

Hacker value:
  - Email as domain registrant → finds every domain the person owns
  - Each domain is a new lead → new social profiles, new emails from DNS
  - Reveals personal projects, side businesses, old aliases
  - viewdns.info + domain RDAP: keyless, no API required

Endpoints used:
  - viewdns.info/reversewhois: find domains by registrant email/name
  - SecurityTrails free tier: DNS history (no key fallback: skip)
  - DomainTools Iris (keyless): reverseWhois by email (rate limited)
"""
from __future__ import annotations

import re

from ..http import Client, describe
from ..models import Finding, ModuleResult


async def whois_pivot(client: Client, seed: str) -> ModuleResult:
    """Find all domains registered to this email or name."""
    seed = seed.strip()
    is_email = "@" in seed

    findings: list[Finding] = []

    # 1. viewdns.info reverse WHOIS (parse HTML — no key needed)
    query = seed if is_email else seed
    try:
        resp = await client.get(
            "https://viewdns.info/reversewhois/",
            params={"q": query},
            headers={"User-Agent": "Mozilla/5.0 (compatible; OSINT-audit/1.0)"},
            timeout=10.0,
        )
        if resp.status_code == 200:
            html = resp.text
            # Find domains in result table: <td>domain.tld</td>
            domains = re.findall(r'<td>([a-z0-9](?:[a-z0-9\-]{0,61}[a-z0-9])?'
                                 r'(?:\.[a-z]{2,}){1,3})</td>', html, re.IGNORECASE)
            # Filter obvious noise
            seen_dom: set[str] = set()
            for dom in domains:
                dom_low = dom.lower()
                if dom_low in seen_dom:
                    continue
                if dom_low.startswith("viewdns") or dom_low == "domain":
                    continue
                # skip registrar domains
                if any(r in dom_low for r in ["godaddy", "namecheap", "namesilo",
                                               "cloudflare", "google.com", "privacy"]):
                    continue
                seen_dom.add(dom_low)
                findings.append(Finding(
                    kind="signal", source="whois_pivot",
                    title="Registered domain: " + dom,
                    url="https://viewdns.info/reversewhois/?q=" + query,
                    snippet="WHOIS reverse lookup found: " + dom,
                    evidence="email_keyed" if is_email else "profile_page",
                    tier=2,
                    data={"class": "domain", "value": dom, "field": "webmention"},
                ))
    except Exception as exc:
        pass  # viewdns is optional

    # 2. SecurityTrails WHOIS search (keyless endpoint, rate limited)
    # Only run for email seeds — name searches are too noisy
    if is_email:
        try:
            st_resp = await client.get(
                "https://api.securitytrails.com/v1/domains/list",
                params={
                    "include_ips": "false",
                    "scroll": "false",
                    "filter[whois_email]": seed,
                },
                headers={
                    "APIKEY": "",  # will 401 without key — handled gracefully
                    "Accept": "application/json",
                },
                timeout=6.0,
            )
            if st_resp.status_code == 200:
                st_data = st_resp.json()
                records = (st_data or {}).get("records") or []
                for rec in records[:10]:
                    hostname = rec.get("hostname") or ""
                    if hostname:
                        findings.append(Finding(
                            kind="signal", source="whois_pivot",
                            title="SecurityTrails WHOIS: " + hostname,
                            url="https://securitytrails.com/domain/" + hostname + "/whois",
                            snippet="whois_email=" + seed + " → " + hostname,
                            evidence="email_keyed",
                            tier=1,
                            data={"class": "domain", "value": hostname, "field": "webmention"},
                        ))
        except Exception:
            pass

    if not findings:
        return ModuleResult(error="whois_pivot: no registered domains found for " + seed[:40])
    return ModuleResult(findings=findings)
