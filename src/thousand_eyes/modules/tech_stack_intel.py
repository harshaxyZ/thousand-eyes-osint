"""Technology stack intelligence — identify tech stack from HTTP headers and HTML.

A person's domains/websites reveal their tech stack:
  - Hosting provider → AWS/GCP/Azure/Vercel/Netlify → employer/skills
  - Framework → React/Vue/Django/Rails → skills/background
  - CMS → WordPress/Ghost/Drupal → content creator vs developer
  - Analytics → Google Analytics/Plausible → privacy preferences
  - CDN → Cloudflare/Fastly → tech sophistication
  - SSL cert issuer → Let's Encrypt vs Sectigo → DIY vs enterprise
  - Server → nginx/Apache/Caddy → preference
  - Language → PHP/Python/Node.js/Ruby → stack

Keyless tech stack detection:

  1. HTTP headers (passive!):
     Server: nginx/1.21.6
     X-Powered-By: PHP/8.1
     X-Generator: Ghost 5.0
     X-Frame-Options: SAMEORIGIN (security sophistication)
     Strict-Transport-Security: (HSTS enabled → security aware)
     Content-Security-Policy: (security conscious developer)

  2. HTML meta tags:
     <meta name="generator" content="WordPress 6.1">
     <meta name="generator" content="Ghost 5.0">
     <meta name="generator" content="Hugo 0.110">
     <meta name="generator" content="Jekyll">
     <meta name="generator" content="Gatsby">

  3. HTML script/link tags:
     <script src="https://cdn.jsdelivr.net/...react..."> → React
     <script src="https://unpkg.com/vue/"> → Vue.js
     ga.js / gtag.js → Google Analytics
     plausible.io → Privacy-first analytics
     hotjar.js → UX analysis

  4. URL patterns:
     /wp-content/ → WordPress
     /wp-admin → WordPress
     /_next/ → Next.js
     /.nuxt/ → Nuxt.js
     /gatsby-*/ → Gatsby
     /__vite/ → Vite (build tool)

  5. BuiltWith (keyless basic):
     GET https://api.builtwith.com/free1/api.json?KEY=free&LOOKUP={domain}

  6. Wappalyzer open data:
     GET https://api.wappalyzer.com/v2/lookup/?urls={url}&apikey=
     Requires free key

  7. whatcms.org (scrape):
     GET https://whatcms.org/?s={domain}

  8. Similar web (scrape basic):
     GET https://www.similarweb.com/website/{domain}/

  9. DNSdumpster (domain fingerprinting):
     GET https://dnsdumpster.com/ POST with domain

STRATEGY: HTTP headers + HTML generators + script source analysis
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


TECH_SIGNALS = [
    # (pattern, technology_name)
    (r'wp-content|wp-json|wp-admin', "WordPress"),
    (r'/_next/', "Next.js"),
    (r'/\.nuxt/', "Nuxt.js"),
    (r'gatsby-', "Gatsby"),
    (r'/__vite', "Vite"),
    (r'react\.js|react\.min\.js|react-dom', "React"),
    (r'vue\.js|vue\.min\.js', "Vue.js"),
    (r'angular\.js|angular\.min\.js', "Angular"),
    (r'jquery\.js|jquery\.min\.js', "jQuery"),
    (r'bootstrap\.js|bootstrap\.min\.js', "Bootstrap"),
    (r'tailwindcss|tailwind\.min\.css', "TailwindCSS"),
    (r'gtag\.js|google-analytics|analytics\.js', "Google Analytics"),
    (r'plausible\.io', "Plausible Analytics"),
    (r'hotjar\.com', "Hotjar"),
    (r'clarity\.ms', "Microsoft Clarity"),
    (r'cdn\.shopify\.com', "Shopify"),
    (r'woocommerce', "WooCommerce"),
]

SERVER_PATTERNS = [
    (r'cloudflare', "Cloudflare"),
    (r'netlify', "Netlify"),
    (r'vercel', "Vercel"),
    (r'github\.io', "GitHub Pages"),
    (r'amazonaws\.com', "AWS"),
    (r'googleapis\.com', "Google Cloud"),
    (r'heroku', "Heroku"),
    (r'digitalocean', "DigitalOcean"),
    (r'fastly', "Fastly"),
    (r'akamai', "Akamai"),
]


async def tech_stack_intel(client: Client, seed: str) -> ModuleResult:
    """Tech stack intel: HTTP headers, HTML generators, script sources → hosting + framework."""
    domain = seed.strip().lower().lstrip("https://").lstrip("http://").split("/")[0]
    if not domain or "." not in domain:
        return ModuleResult(skipped="tech_stack_intel: not a domain: " + seed)

    findings: list[Finding] = []
    url = "https://" + domain

    try:
        resp = await client.get(url, headers={"User-Agent": "Mozilla/5.0"})
        if resp.status_code not in (200, 301, 302, 307, 308):
            return ModuleResult(error="tech_stack_intel: HTTP " + str(resp.status_code) + " for " + domain)

        html = resp.text
        headers = dict(resp.headers)

        # 1. Server header
        server = headers.get("server") or headers.get("Server") or ""
        x_powered = headers.get("x-powered-by") or headers.get("X-Powered-By") or ""

        # Hosting provider from server header
        hosting = ""
        for pattern, name in SERVER_PATTERNS:
            if re.search(pattern, server, re.I) or re.search(pattern, str(resp.url), re.I):
                hosting = name
                break

        # Security headers
        has_hsts = "strict-transport-security" in {k.lower(): v for k, v in headers.items()}
        has_csp = "content-security-policy" in {k.lower(): v for k, v in headers.items()}

        # 2. HTML generator
        generator_m = re.search(r'<meta[^>]+name="generator"[^>]+content="([^"]{3,80})"', html, re.I)
        generator = generator_m.group(1).strip() if generator_m else ""

        # 3. Technology detection from HTML
        tech_stack: list[str] = []
        for pattern, tech_name in TECH_SIGNALS:
            if re.search(pattern, html, re.I):
                if tech_name not in tech_stack:
                    tech_stack.append(tech_name)

        # Build tech summary
        tech_parts = []
        if generator:
            tech_parts.append("CMS: " + generator)
        if tech_stack:
            tech_parts.append("Tech: " + ", ".join(tech_stack[:4]))
        if hosting:
            tech_parts.append("Host: " + hosting)
        if server:
            tech_parts.append("Server: " + server[:30])
        if x_powered:
            tech_parts.append("Backend: " + x_powered[:30])

        # Security assessment
        security_score = []
        if has_hsts:
            security_score.append("HSTS")
        if has_csp:
            security_score.append("CSP")

        if tech_parts:
            findings.append(Finding(
                kind="signal", source="tech_stack_intel",
                title="Tech stack: " + domain + " — " + ", ".join(tech_parts[:3]),
                url=url,
                snippet="Tech stack: " + " | ".join(tech_parts),
                evidence="profile_page", tier=2,
                data={"class": "news",
                      "value": "tech=" + " ".join(tech_stack[:6])
                               + " hosting=" + hosting
                               + " generator=" + generator},
            ))

        if security_score:
            findings.append(Finding(
                kind="signal", source="tech_stack_intel",
                title="Security headers: " + ", ".join(security_score) + " (" + domain + ")",
                url=url,
                snippet="Domain: " + domain + " has security headers=" + ", ".join(security_score),
                evidence="profile_page", tier=2,
                data={"class": "news",
                      "value": "security_headers=" + " ".join(security_score)},
            ))

        # Employer inference from stack
        if "Shopify" in tech_stack:
            findings.append(Finding(
                kind="signal", source="tech_stack_intel",
                title="Domain is e-commerce (Shopify): " + domain,
                url=url,
                snippet="Shopify store: likely runs an e-commerce business",
                evidence="profile_page", tier=2,
                data={"class": "employer", "value": "ecommerce=shopify domain=" + domain},
            ))

    except Exception as e:
        return ModuleResult(error="tech_stack_intel: error on " + domain + ": " + str(e)[:50])

    if not findings:
        return ModuleResult(error="tech_stack_intel: no tech signals for: " + domain)
    return ModuleResult(findings=findings)
