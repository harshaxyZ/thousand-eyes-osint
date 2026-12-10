"""Domain arm - keyless infrastructure lookups."""

from __future__ import annotations

import ipaddress
from urllib.parse import urlsplit

from ..http import Client, describe
from ..models import Finding, ModuleResult

DOH = "https://cloudflare-dns.com/dns-query"


def _d(seed: str) -> str:
    return seed.split("@")[-1] if "@" in seed else seed


async def crtsh(client: Client, seed: str) -> ModuleResult:
    domain = _d(seed)
    url = "https://crt.sh/"
    try:
        # crt.sh is a slow CT log; 20s is enough for a real answer and small enough
        # that a direct call cannot eat a whole --quick (45s) budget by itself.
        resp = await client.get(url, params={"q": "%." + domain, "output": "json"}, timeout=20.0)
    except Exception as exc:
        return ModuleResult(error="crtsh: " + describe(exc))
    if resp.status_code != 200:
        return ModuleResult(error="crtsh: status " + str(resp.status_code))
    try:
        data = resp.json()
    except Exception:
        return ModuleResult(error="crtsh: HTML/ratelimit page instead of JSON (retry later)")
    if not isinstance(data, list):
        return ModuleResult(error="crtsh: non-list response")
    names = set()
    for row in data:
        for n in str(row.get("name_value", "")).split("\n"):
            n = n.strip().lower()
            if n and n != domain and "*" not in n:
                names.add(n)
    names = sorted(names)
    if not names:
        return ModuleResult()
    return ModuleResult(findings=[
        Finding(kind="signal", source="crtsh", title="subdomain: " + n,
                url="https://crt.sh/?q=%25." + domain, snippet="certificate transparency: " + n,
                tier=3, data={"class": "subdomain", "value": n}) for n in names[:40]], checked=len(data))


async def rdap_domain(client: Client, seed: str) -> ModuleResult:
    domain = _d(seed)
    url = "https://rdap.org/domain/" + domain
    try:
        resp = await client.get(url, headers={"Accept": "application/rdap+json"})
    except Exception as exc:
        return ModuleResult(error="rdap: " + describe(exc))
    if resp.status_code == 404:
        return ModuleResult()
    if resp.status_code != 200:
        return ModuleResult(error="rdap: status " + str(resp.status_code))
    try:
        d = resp.json()
    except Exception:
        return ModuleResult(error="rdap: non-JSON")
    out = []
    for ev in d.get("events") or []:
        if ev.get("eventAction") in ("registration", "expiration", "last changed"):
            out.append(Finding(kind="signal", source="rdap", title="domain " + str(ev.get("eventAction")),
                               url=url, snippet=str(ev.get("eventAction")) + "=" + str(ev.get("eventDate"))[:40],
                               tier=3, data={"class": "domain"}))
    for ent in d.get("entities") or []:
        eroles = ent.get("roles") or []
        roles = ",".join(eroles)
        name = ""
        try:
            for item in (ent.get("vcardArray") or [])[1]:
                if item[0] == "fn":
                    name = str(item[3])
        except Exception:
            pass
        if not name:
            continue
        low = name.lower()
        # Redacted / privacy placeholders are not a name about the subject.
        if any(m in low for m in ("redacted", "not disclosed", "data protected", "privacy",
                                   "whoisguard", "withheld", "statutory masking")):
            out.append(Finding(kind="signal", source="rdap",
                               title="registrant redacted (" + roles + ")", url=url,
                               snippet="vcard fn=" + name[:80], tier=3,
                               evidence="handle_only", confidence=0.3,
                               data={"class": "registrant", "redacted": True}))
            continue
        # A REGISTRAR is the reseller (GoDaddy, etc.), NOT the domain owner. Emitting it
        # as a confident record 'about the subject' is the same mislabel class as naming
        # a CDN edge as the origin: it presents a third party as the subject.
        if "registrant" not in eroles:
            out.append(Finding(kind="signal", source="rdap",
                               title="registrar contact (" + roles + ")", url=url,
                               snippet="vcard fn=" + name[:80], tier=3,
                               evidence="handle_only", confidence=0.3,
                               data={"class": "registrar", "value": name}))
            continue
        out.append(Finding(kind="record", source="rdap", title="registrant/contact (" + roles + ")",
                           url=url, snippet="vcard fn=" + name[:80], tier=2,
                           data={"class": "registrant", "value": name}))
    return ModuleResult(findings=out)


def _host(url: str) -> str:
    try:
        return (urlsplit(url).hostname or "").lower()
    except ValueError:
        return ""


async def urlscan(client: Client, seed: str) -> ModuleResult:
    """Recent public scans whose page is ON the seed domain.

    `domain:` in urlscan's search API matches any domain anywhere in a scan's request
    chain, so a query for example.com returned scans of wheregoes.com, yahoo.com and
    weather.com - pages that merely redirected through the seed. Reporting those as
    "scan: https://www.yahoo.com/" is a fabricated association (measured on a live run
    2026-12-10), so a result only counts when the scanned PAGE is the seed domain or a
    subdomain of it. Leftovers are reported as a gap, never as findings.
    """
    domain = _d(seed).lower()
    url = "https://urlscan.io/api/v1/search/"
    try:
        data = await client.get_json(url, params={"q": "domain:" + domain, "size": 5})
    except Exception as exc:
        return ModuleResult(error="urlscan: " + describe(exc))
    results = (data or {}).get("results") or []
    out, off = [], 0
    for r in results[:10]:
        page = r.get("page") or {}
        purl = str(page.get("url") or "")
        host = _host(purl)
        if not host or not (host == domain or host.endswith("." + domain)):
            off += 1
            continue
        out.append(Finding(kind="signal", source="urlscan", title="scan: " + purl[:90],
                           url="https://urlscan.io/result/" + str(r.get("_id")) + "/",
                           snippet="server=" + str(page.get("server")) + " ip=" + str(page.get("ip")),
                           tier=3, data={"class": "http", "value": purl}))
    if not out and off:
        return ModuleResult(error="urlscan: " + str(off) + " scan(s) matched only through a redirect "
                                  "chain, none was a page on " + domain + " - not a negative")
    return ModuleResult(findings=out, checked=max(1, len(results)))


# Cloudflare's published edge ranges (subset that matters for CDN detection).
_CF_RANGES = [ipaddress.ip_network(n) for n in (
    "104.16.0.0/13", "172.64.0.0/13", "104.24.0.0/14", "162.158.0.0/15",
    "173.245.48.0/20", "103.21.244.0/22", "103.22.200.0/22", "103.31.4.0/22",
    "141.101.64.0/18", "108.162.192.0/18", "190.93.240.0/20", "188.114.96.0/20",
    "197.234.240.0/22", "198.41.128.0/17", "131.0.72.0/22",
)]


def _behind_cf(ip: str) -> bool:
    try:
        a = ipaddress.ip_address(ip)
    except ValueError:
        return False
    return any(a in n for n in _CF_RANGES)


async def hackertarget(client: Client, seed: str) -> ModuleResult:
    """Passive-DNS host search (keyless). Control-verified to discriminate: the
    operator's real domain returns its recorded hosts, a reserved .invalid domain
    returns "error invalid host". Flags any subdomain resolving to an IP OUTSIDE
    the shared CDN's ranges - that host bypasses the CDN/WAF and is the classic
    origin-exposure signal."""
    domain = _d(seed)
    url = "https://api.hackertarget.com/hostsearch/"
    try:
        text = await client.get_text(url, params={"q": domain}, timeout=30.0)
    except Exception as exc:
        return ModuleResult(error="hackertarget: " + describe(exc))
    out = []
    for line in (text or "").splitlines():
        host, _, ip = line.partition(",")
        host, ip = host.strip(), ip.strip()
        if not host or not ip:
            continue
        try:
            ipaddress.ip_address(ip)
        except ValueError:
            continue
        exposed = not _behind_cf(ip)
        out.append(Finding(
            kind="signal", source="hackertarget",
            title=("origin IP exposed: " if exposed else "host: ") + host,
            url="https://api.hackertarget.com/hostsearch/?q=" + domain,
            snippet=("%s -> %s%s" % (host, ip,
                     " (not on the CDN edge; direct-to-origin possible)" if exposed else " (CDN edge)")),
            tier=2 if exposed else 3,
            data={"class": "infra", "value": host, "ip": ip, "origin_exposed": exposed}))
    return ModuleResult(findings=out)


async def internetdb(client: Client, seed: str) -> ModuleResult:
    domain = _d(seed)
    try:
        doh = await client.get_json(DOH, params={"name": domain, "type": "A"},
                                    headers={"Accept": "application/dns-json"})
        ips = [str(a.get("data")) for a in ((doh or {}).get("Answer") or []) if a.get("type") == 1]
    except Exception as exc:
        return ModuleResult(error="internetdb: dns " + describe(exc))
    if not ips:
        return ModuleResult()
    out = []
    for ip in ips[:3]:
        try:
            d = await client.get_json("https://internetdb.shodan.io/" + ip)
        except Exception:
            continue
        if not d:
            continue
        ports = d.get("ports") or []
        tags = d.get("tags") or []
        if ports or tags:
            # A CDN-fronted domain's A record points at the CDN's SHARED anycast edge
            # (e.g. Cloudflare 172.67.x / 104.21.x). Those ports belong to the CDN, not
            # the customer's origin - reporting them as "the target's exposed services"
            # misattributes a shared surface to the subject. Label them honestly and
            # lower the tier; the real origin surfaces via hackertarget (off-CDN IP).
            cdn = _behind_cf(ip)
            out.append(Finding(
                kind="signal", source="internetdb",
                title=("CDN edge IP " + ip + " (shared, not the origin)") if cdn else ("exposed services on " + ip),
                url="https://internetdb.shodan.io/" + ip,
                snippet=("ports=" + str(ports) + " tags=" + str(tags)) +
                        (" [CDN shared edge: these ports are the CDN's, NOT this target's origin]" if cdn else ""),
                tier=3 if cdn else 2,
                data={"class": "infra", "value": ip, "ports": ports, "cdn": cdn}))
    return ModuleResult(findings=out)
