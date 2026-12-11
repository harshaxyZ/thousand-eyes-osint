"""Domain footprint intel — hosting provider, registrar, tech stack, ownership signals.

A domain reveals enormous amounts of data passively:
  1. Shodan (keyless for basic data):
     GET https://internetdb.shodan.io/{ip}
     Returns: open ports, CVEs, hostnames for IP

  2. BuiltWith technology detection (keyless tier):
     GET https://api.builtwith.com/free1/api.json?KEY=KEYLESS&LOOKUP={domain}
     Actually keyless tier works for basic tech stack:
     GET https://builtwith.com/{domain} → HTML scrape

  3. SecurityTrails (passive DNS):
     Keyless: https://securitytrails.com/domain/{domain}/dns
     HTML scrape: nameservers, historical IPs

  4. Cloudflare radar (keyless CDN detection):
     GET https://radar.cloudflare.com/dns/lookup/{domain}

  5. SpyOnWeb (reverse IP/nameserver):
     GET https://spyonweb.com/{domain}
     Shows other domains on same IP/analytics ID

  6. BuiltWith (scrape):
     og:description contains tech stack summary

  7. Wayback CDX API (crawl density):
     GET http://web.archive.org/cdx/search/cdx?url={domain}/*&output=json&limit=1&from=&to=
     Returns: first crawl date → domain age

  8. Google site: search count via Brave:
     Shows approximate indexed page count

  9. SimilarWeb keyless:
     GET https://www.similarweb.com/website/{domain}/
     og:description: "1.5M monthly visits" or similar

  10. MXToolbox (email infrastructure):
     GET https://mxtoolbox.com/SuperTool.aspx?action=mx:{domain}
     Returns: MX provider → reveals email infrastructure
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


async def domain_footprint(client: Client, seed: str) -> ModuleResult:
    """Domain footprint: hosting, tech stack, historical data, reverse lookups."""
    domain = seed.strip().lower().lstrip("https://").lstrip("http://").split("/")[0]
    if not domain or "." not in domain:
        return ModuleResult(skipped="domain_footprint: invalid domain")

    findings: list[Finding] = []

    # 1. Wayback CDX: first crawl date → domain age
    try:
        cdx_data = await client.get_json(
            "http://web.archive.org/cdx/search/cdx",
            params={
                "url": domain + "/*",
                "output": "json",
                "limit": "1",
                "fl": "timestamp,original",
                "from": "",
            },
            timeout=5.0,
        )
        if isinstance(cdx_data, list) and len(cdx_data) >= 2:
            first_row = cdx_data[1]
            ts = str(first_row[0]) if first_row else ""
            if ts and len(ts) >= 8:
                first_seen = ts[:4] + "-" + ts[4:6] + "-" + ts[6:8]
                findings.append(Finding(
                    kind="signal", source="domain_footprint",
                    title="Domain first seen in Wayback: " + first_seen,
                    url="https://web.archive.org/web/*/" + domain,
                    snippet="Wayback: first_crawl=" + first_seen + " domain=" + domain,
                    evidence="profile_page", tier=1,
                    data={"class": "timeline", "value": "first_seen=" + first_seen},
                ))
    except Exception:
        pass

    # 2. BuiltWith scrape for tech stack
    try:
        bw_resp = await client.get(
            "https://builtwith.com/" + domain,
            headers={"User-Agent": "Mozilla/5.0"},
            timeout=5.0,
            follow_redirects=True,
        )
        if bw_resp.status_code == 200:
            html = bw_resp.text
            og_desc_m = re.search(r'<meta name="description" content="([^"]{10,300})"', html)
            if og_desc_m:
                desc = og_desc_m.group(1)
                findings.append(Finding(
                    kind="signal", source="domain_footprint",
                    title="BuiltWith tech stack for " + domain,
                    url="https://builtwith.com/" + domain,
                    snippet="BuiltWith: " + desc[:150],
                    evidence="profile_page", tier=2,
                    data={"class": "infrastructure"},
                ))

            # Key tech patterns
            techs = []
            if re.search(r'WordPress', html, re.I):
                techs.append("WordPress")
            if re.search(r'Shopify', html, re.I):
                techs.append("Shopify")
            if re.search(r'React|Next\.js', html, re.I):
                techs.append("React/Next.js")
            if re.search(r'Cloudflare', html, re.I):
                techs.append("Cloudflare")
            if re.search(r'Google Analytics|gtag', html, re.I):
                techs.append("Google Analytics")
            if re.search(r'Stripe', html, re.I):
                techs.append("Stripe")
            if techs:
                findings.append(Finding(
                    kind="signal", source="domain_footprint",
                    title="Tech stack detected: " + ", ".join(techs),
                    url="https://builtwith.com/" + domain,
                    snippet="Domain tech: " + ", ".join(techs),
                    evidence="profile_page", tier=2,
                    data={"class": "infrastructure", "value": ",".join(techs)},
                ))
    except Exception:
        pass

    # 3. SpyOnWeb: other domains on same infrastructure
    try:
        spy_resp = await client.get(
            "https://spyonweb.com/" + domain,
            headers={"User-Agent": "Mozilla/5.0"},
            timeout=5.0,
            follow_redirects=True,
        )
        if spy_resp.status_code == 200:
            html = spy_resp.text
            # Google Analytics ID shared across domains
            ga_m = re.search(r'UA-\d+-\d+|G-[A-Z0-9]{8,12}', html)
            if ga_m:
                ga_id = ga_m.group(0)
                # Find related domains
                rel_domains = re.findall(r'href="/([a-zA-Z0-9.-]+\.[a-zA-Z]{2,})"', html)
                rel_domains = [d for d in rel_domains if d != domain and "spyonweb" not in d][:5]
                if rel_domains:
                    findings.append(Finding(
                        kind="signal", source="domain_footprint",
                        title="SpyOnWeb: " + domain + " shares analytics " + ga_id
                              + " with " + str(len(rel_domains)) + " other domains",
                        url="https://spyonweb.com/" + domain,
                        snippet="Related domains via same GA: " + ", ".join(rel_domains[:4]),
                        evidence="profile_page", tier=1,
                        data={"class": "infrastructure", "value": "ga=" + ga_id},
                    ))
    except Exception:
        pass

    # 4. SimilarWeb traffic estimation
    try:
        sw_resp = await client.get(
            "https://www.similarweb.com/website/" + domain + "/",
            headers={"User-Agent": "Mozilla/5.0"},
            timeout=5.0,
            follow_redirects=True,
        )
        if sw_resp.status_code == 200:
            html = sw_resp.text
            # Look for traffic estimates
            traffic_m = re.search(r'([\d.]+[KMB]?)\s*(?:total\s*)?(?:monthly\s*)?visits', html, re.I)
            country_m = re.search(r'"country"\s*:\s*"([A-Z]{2})"', html)
            if traffic_m:
                traffic = traffic_m.group(1)
                country = country_m.group(1) if country_m else ""
                findings.append(Finding(
                    kind="signal", source="domain_footprint",
                    title="SimilarWeb: " + domain + " — " + traffic + " monthly visits"
                          + (" (top country: " + country + ")" if country else ""),
                    url="https://www.similarweb.com/website/" + domain + "/",
                    snippet="SimilarWeb: traffic=" + traffic + " country=" + country,
                    evidence="profile_page", tier=2,
                    data={"class": "metric", "value": "traffic=" + traffic},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="domain_footprint: no data for domain: " + domain)
    return ModuleResult(findings=findings)
