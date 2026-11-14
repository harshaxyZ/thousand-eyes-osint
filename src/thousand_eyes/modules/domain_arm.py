"""Domain arm - keyless infrastructure lookups."""

from __future__ import annotations

from ..http import Client, describe
from ..models import Finding, ModuleResult

DOH = "https://cloudflare-dns.com/dns-query"


def _d(seed: str) -> str:
    return seed.split("@")[-1] if "@" in seed else seed


async def crtsh(client: Client, seed: str) -> ModuleResult:
    domain = _d(seed)
    url = "https://crt.sh/"
    try:
        resp = await client.get(url, params={"q": "%." + domain, "output": "json"}, timeout=45.0)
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
    if resp.status_code != 200:
        return ModuleResult()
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
        roles = ",".join(ent.get("roles") or [])
        name = ""
        try:
            for item in (ent.get("vcardArray") or [])[1]:
                if item[0] == "fn":
                    name = str(item[3])
        except Exception:
            pass
        if name:
            out.append(Finding(kind="record", source="rdap", title="registrant/contact (" + roles + ")",
                               url=url, snippet="vcard fn=" + name[:80], tier=2,
                               data={"class": "registrant", "value": name}))
    return ModuleResult(findings=out)


async def urlscan(client: Client, seed: str) -> ModuleResult:
    domain = _d(seed)
    url = "https://urlscan.io/api/v1/search/"
    try:
        data = await client.get_json(url, params={"q": "domain:" + domain, "size": 5})
    except Exception as exc:
        return ModuleResult(error="urlscan: " + describe(exc))
    results = (data or {}).get("results") or []
    out = []
    for r in results[:5]:
        page = r.get("page") or {}
        out.append(Finding(kind="signal", source="urlscan", title="scan: " + str(page.get("url"))[:90],
                           url="https://urlscan.io/result/" + str(r.get("_id")) + "/",
                           snippet="server=" + str(page.get("server")) + " ip=" + str(page.get("ip")),
                           tier=3, data={"class": "http"}))
    return ModuleResult(findings=out, checked=max(1, len(results)))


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
            out.append(Finding(kind="signal", source="internetdb", title="exposed services on " + ip,
                               url="https://internetdb.shodan.io/" + ip,
                               snippet="ports=" + str(ports) + " tags=" + str(tags),
                               tier=2, data={"class": "infra", "value": ip, "ports": ports}))
    return ModuleResult(findings=out)
