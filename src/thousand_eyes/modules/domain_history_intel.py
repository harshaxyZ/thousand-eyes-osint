"""Domain history intelligence — registration history, previous owners, tech stack.

Domain history is incredibly rich for OSINT — previous owners' email/names
are often preserved in historical WHOIS data.

Sources:
  1. ViewDNS (keyless!):
     GET https://viewdns.info/reverseip/?host={domain}&apiresponse=true
     Returns: other domains hosted on same IP

     GET https://api.viewdns.info/reversewhois/?q={email}&output=json&apikey=...
     Requires API key

  2. DomainTools (requires API key) — SKIP

  3. Historical WHOIS via archive:
     Wayback Machine has cached WHOIS lookups
     GET https://timetravel.mementoweb.org/api/json/{timestamp}/{url}

  4. DomainBigData (keyless!):
     GET https://domainbigdata.com/{domain}
     Returns: registrant info (name + org!)

  5. WHOIS History via SecurityTrails (requires API key) — SKIP

  6. Spyfu (domain intel — keyless! for basic data):
     GET https://www.spyfu.com/needle#q={domain}
     Not easily parseable

  7. BuiltWith (tech stack — keyless!):
     GET https://builtwith.com/{domain}
     Returns: technology stack (CMS, analytics, ad networks)

  8. SimilarWeb (traffic data — keyless!):
     GET https://www.similarweb.com/website/{domain}
     Returns: traffic rank, visitor count
     og: description has traffic info

  9. W3Techs (web technology survey — keyless!):
     GET https://w3techs.com/sites/info/{domain}
     Returns: technology stack

  10. Netcraft (domain intel — keyless!):
       GET https://www.netcraft.com/json/domains/{domain}
       Returns: hosting, OS, web server

  11. MXToolbox (email server + domain health — keyless!):
       GET https://mxtoolbox.com/SuperTool.aspx?action=mx:{domain}

  12. Shodan (domain scan — requires API key) — SKIP

STRATEGY: BuiltWith (tech stack!), SimilarWeb (traffic!), DomainBigData (registrant name!)
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


async def domain_history_intel(client: Client, seed: str) -> ModuleResult:
    """Domain history intel: BuiltWith (tech stack!), SimilarWeb (traffic), DomainBigData (registrant!)."""
    seed_clean = seed.strip().lower()
    # Remove protocol if present
    domain = re.sub(r'^https?://', '', seed_clean).split("/")[0]
    if not domain or "." not in domain:
        return ModuleResult(skipped="domain_history_intel: not a domain")

    findings: list[Finding] = []

    # 1. SimilarWeb (traffic rank + visitor count in og:description!)
    try:
        sw_resp = await client.get(
            "https://www.similarweb.com/website/" + domain + "/",
            headers={"User-Agent": "Mozilla/5.0",
                     "Accept": "text/html"},
        )
        if sw_resp.status_code == 200:
            html = sw_resp.text
            og_title_m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html, re.IGNORECASE)
            og_desc_m = re.search(r'<meta[^>]+property="og:description"[^>]+content="([^"]+)"', html, re.IGNORECASE)

            og_title = og_title_m.group(1).strip() if og_title_m else ""
            og_desc = og_desc_m.group(1).strip() if og_desc_m else ""

            # Rank info in description
            rank_m = re.search(r'#(\d+)', og_desc)
            rank = rank_m.group(1) if rank_m else ""

            if og_desc:
                findings.append(Finding(
                    kind="signal", source="domain_history_intel",
                    title="SimilarWeb: " + domain
                          + (" — rank #" + rank if rank else ""),
                    url="https://www.similarweb.com/website/" + domain + "/",
                    snippet="SimilarWeb: domain=" + domain
                            + (" rank=#" + rank if rank else "")
                            + " desc=" + og_desc[:60],
                    evidence="page_check", tier=2,
                    data={"class": "news", "value": "domain_traffic=" + domain,
                          "rank": rank},
                ))
    except Exception:
        pass

    # 2. BuiltWith (tech stack — keyless!)
    try:
        bw_resp = await client.get(
            "https://builtwith.com/" + domain,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if bw_resp.status_code == 200:
            html2 = bw_resp.text
            # Look for technology categories
            tech_m = re.findall(r'<span[^>]+class="label[^"]*"[^>]*>([^<]+)</span>', html2)
            techs = list(set(t.strip() for t in tech_m[:10] if len(t.strip()) > 2))

            if techs:
                findings.append(Finding(
                    kind="signal", source="domain_history_intel",
                    title="Tech stack: " + domain + " — " + ", ".join(techs[:5]),
                    url="https://builtwith.com/" + domain,
                    snippet="BuiltWith: domain=" + domain
                            + " tech=" + ", ".join(techs[:5]),
                    evidence="page_check", tier=2,
                    data={"class": "news", "value": "tech_stack=" + domain,
                          "tech_stack": techs[:8]},
                ))
    except Exception:
        pass

    # 3. Netcraft hosting info (keyless!)
    try:
        nc_data = await client.get_json(
            "https://www.netcraft.com/json/domains/" + domain,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if isinstance(nc_data, dict):
            os_info = nc_data.get("os") or ""
            webserver = nc_data.get("webserver") or ""
            hosting = nc_data.get("hosting") or ""
            first_seen = nc_data.get("firstseen") or ""

            if os_info or webserver:
                findings.append(Finding(
                    kind="signal", source="domain_history_intel",
                    title="Netcraft: " + domain
                          + (" — " + webserver if webserver else "")
                          + (" (" + os_info + ")" if os_info else ""),
                    url="https://www.netcraft.com/sites/?host=" + domain,
                    snippet="Netcraft: domain=" + domain
                            + (" os=" + os_info if os_info else "")
                            + (" webserver=" + webserver if webserver else "")
                            + (" hosting=" + hosting[:30] if hosting else "")
                            + (" first_seen=" + first_seen if first_seen else ""),
                    evidence="api_check", tier=2,
                    data={"class": "news", "value": "domain_infra=" + domain,
                          "os": os_info, "webserver": webserver},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="domain_history_intel: no data for: " + domain)
    return ModuleResult(findings=findings)
