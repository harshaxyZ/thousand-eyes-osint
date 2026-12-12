from __future__ import annotations
import re
from ..http import Client
from ..models import Finding, ModuleResult


async def domain_registration_intel(client: Client, seed: str) -> ModuleResult:
    email = seed.strip().lower()
    if "@" not in email:
        return ModuleResult(skipped="domain_registration_intel: not an email")
    findings: list[Finding] = []

    # ViewDNS.info — reverse Whois by email
    try:
        resp = await client.get(
            f"https://viewdns.info/reversewhois/?q={email}",
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if resp.status_code == 200:
            html = resp.text
            # Look for domain count
            m = re.search(r'There are\s+(\d+)\s+domain', html, re.IGNORECASE)
            if m:
                count = int(m.group(1))
                # Try to extract domain names
                domains = re.findall(r'<td>([a-zA-Z0-9.\-]+\.[a-zA-Z]{2,})</td>', html)
                domains = [d for d in domains if "viewdns" not in d.lower()][:10]
                if count > 0:
                    findings.append(Finding(
                        kind="domain", source="domain_registration_intel",
                        title=f"ViewDNS reverse Whois: {email} owns/owned {count} domain(s)",
                        url=f"https://viewdns.info/reversewhois/?q={email}",
                        snippet=f"Domains registered to {email}: {', '.join(domains[:5])}" if domains else f"{count} domain(s) found",
                        evidence="email_keyed", tier=1,
                        data={"class": "domain", "source": "reversewhois", "count": count, "domains": domains},
                    ))
    except Exception:
        pass

    # DomainBigData reverse Whois
    try:
        db_resp = await client.get(
            f"https://domainbigdata.com/email/{email}",
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if db_resp.status_code == 200:
            html2 = db_resp.text
            m2 = re.search(r'(\d+)\s+domain', html2, re.IGNORECASE)
            domains2 = re.findall(r'<td[^>]*>\s*([a-zA-Z0-9.\-]+\.[a-zA-Z]{2,})\s*</td>', html2)
            domains2 = [d for d in domains2 if "domainbigdata" not in d.lower()][:10]
            if m2 and int(m2.group(1)) > 0:
                count2 = int(m2.group(1))
                findings.append(Finding(
                    kind="domain", source="domain_registration_intel",
                    title=f"DomainBigData: {email} → {count2} domain(s)",
                    url=f"https://domainbigdata.com/email/{email}",
                    snippet=f"DomainBigData: {', '.join(domains2[:5])}",
                    evidence="email_keyed", tier=1,
                    data={"class": "domain", "source": "domainbigdata", "count": count2, "domains": domains2},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error=f"domain_registration_intel: no domains found for {email}")
    return ModuleResult(findings=findings)
