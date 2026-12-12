"""Email arm - keyless only."""

from __future__ import annotations

import hashlib
from urllib.parse import quote

from ..http import Client, describe
from ..models import Finding, ModuleResult


async def gravatar(client: Client, seed: str) -> ModuleResult:
    digest = hashlib.md5(seed.strip().lower().encode()).hexdigest()
    url = "https://www.gravatar.com/avatar/" + digest + ".json"
    try:
        data = await client.get_json(url)
    except Exception as exc:
        return ModuleResult(error="gravatar: " + describe(exc))
    if not data:
        return ModuleResult()
    out = []
    for entry in data.get("entry") or []:
        # the avatar itself is a pivot: reverse-image it to find other profiles
        thumb = entry.get("thumbnailUrl") or ("https://www.gravatar.com/avatar/" + digest + "?s=200")
        out.append(Finding(kind="signal", source="gravatar", title="avatar image",
                           url=thumb if thumb.startswith("http") else
                               "https://www.gravatar.com/avatar/" + digest + "?s=200",
                           snippet="gravatar profile image", tier=2,
                           data={"class": "image", "value": digest}))
        name = entry.get("displayName")
        if name:
            out.append(Finding(kind="identity", source="gravatar", title="Gravatar name", url=url,
                               snippet='displayName="' + str(name) + '"', evidence="body_named",
                               tier=1, data={"value": name, "class": "name"}))
        if entry.get("aboutMe"):
            out.append(Finding(kind="identity", source="gravatar", title="Gravatar bio", url=url,
                               snippet=str(entry["aboutMe"])[:160], tier=1, data={"class": "bio"}))
        for acc in entry.get("accounts") or []:
            u = acc.get("url") or ""
            if u.startswith("http"):
                out.append(Finding(kind="account", source="gravatar", title=acc.get("shortname") or u,
                                   url=u, snippet='accounts[] url="' + u + '"', evidence="bio_link",
                                   tier=2, data={"platform": acc.get("shortname"), "constellation": ["gravatar"]}))
    return ModuleResult(findings=out)


async def pgp_keys(client: Client, seed: str) -> ModuleResult:
    if "@" not in seed:
        return ModuleResult(skipped="pgp: needs an email")
    url = "https://keys.openpgp.org/vks/v1/by-email/" + quote(seed, safe="@.")
    try:
        resp = await client.get(url)
    except Exception as exc:
        return ModuleResult(error="pgp: " + describe(exc))
    if resp.status_code == 404:
        return ModuleResult()
    if resp.status_code != 200:
        return ModuleResult(error="pgp: status " + str(resp.status_code))
    if b"BEGIN PGP PUBLIC KEY BLOCK" not in resp.content:
        return ModuleResult()
    return ModuleResult(findings=[Finding(kind="key", source="pgp", title="OpenPGP key published",
                                          url=url, snippet="BEGIN PGP PUBLIC KEY BLOCK (" + str(len(resp.content)) + " bytes)",
                                          evidence="pgp_uid", tier=1, data={"class": "pgp"})])


# Two independent resolvers. cloudflare-dns.com speaks the RFC8484 JSON API at
# /dns-query; dns.google exposes the same Answer schema at /resolve. Verified
# 2026-11-14: google returns Status:0 + Answer for a real MX and Status:3 (NXDOMAIN)
# for a name that cannot exist, so a blocked resolver no longer kills the arm.
DOH = "https://cloudflare-dns.com/dns-query"
DOH_FALLBACK = "https://dns.google/resolve"


async def _doh(client, name, rtype):
    """Try Cloudflare, then Google. Returns the JSON dict or None."""
    try:
        data = await client.get_json(DOH, params={"name": name, "type": rtype},
                                     headers={"Accept": "application/dns-json"})
        if isinstance(data, dict) and "Status" in data:
            return data
    except Exception:
        pass
    try:
        data = await client.get_json(DOH_FALLBACK, params={"name": name, "type": rtype})
        if isinstance(data, dict) and "Status" in data:
            return data
    except Exception:
        pass
    return None


# Shared public mail providers. SPF/DMARC/MX for these belong to the PROVIDER (Google,
# Microsoft, Yahoo...), not the subject - reporting them as the subject's own posture is the
# same mislabel class as naming a CDN edge the origin (#11) or a registrar the registrant (#12).
# The ransomware and score modules already refuse public providers; mail_posture must too.
_PUBLIC_MAIL = {"gmail.com", "googlemail.com", "outlook.com", "hotmail.com", "live.com",
                "yahoo.com", "icloud.com", "me.com", "proton.me", "protonmail.com",
                "aol.com", "gmx.com", "yandex.com", "mail.ru", "zoho.com", "qq.com"}


async def mail_posture(client: Client, seed: str) -> ModuleResult:
    domain = seed.split("@")[-1] if "@" in seed else seed
    dom = domain.strip().lower()
    if dom in _PUBLIC_MAIL:
        return ModuleResult(skipped="mail_posture: public provider (" + dom + ") - SPF/DMARC/MX "
                            "belong to the provider, not the subject; use --domain on a domain "
                            "you own for real posture")
    out = []
    try:
        mx = await _doh(client, domain, "MX")
        txt = await _doh(client, domain, "TXT")
        # Honesty guard (#29): an absent SPF/DMARC record is a real posture finding ONLY when the
        # apex domain EXISTS and the lookup SUCCEEDED. NXDOMAIN (DoH Status 3) means the domain is
        # not registered; a failed lookup (_doh -> None) means we cannot tell. Reporting either as
        # "domain spoofable" would fabricate a security claim about a domain we never observed -
        # the same mislabel class as attributing a CDN edge to the origin (#11) or a registrar to
        # the registrant (#12). Both are surfaced as an honest gap, never as a finding.
        apex = [j for j in (mx, txt) if isinstance(j, dict)]
        if not apex:
            return ModuleResult(skipped="mail_posture: SPF/DMARC not checked - DoH lookup failed "
                                "(no answer from Cloudflare or Google)")
        _st = [j.get("Status", -1) for j in apex]
        if all(s == 3 for s in _st):
            return ModuleResult(skipped="mail_posture: domain does not exist (NXDOMAIN) - "
                                "no mail posture to assess")
        if any(s != 0 for s in _st):
            return ModuleResult(skipped="mail_posture: SPF/DMARC not checked - DNS error Status "
                                + ",".join(str(s) for s in _st))
        answers = (mx or {}).get("Answer") or []
        if answers:
            hosts = ", ".join(str(a.get("data", ""))[:60] for a in answers[:3])
            out.append(Finding(kind="signal", source="mail_posture", title="MX records",
                               url=DOH, snippet=hosts, tier=3, data={"class": "mail"}))
        recs = [str(a.get("data", "")) for a in ((txt or {}).get("Answer") or [])]
        spf = next((r for r in recs if "v=spf1" in r), "")
        if spf:
            out.append(Finding(kind="signal", source="mail_posture", title="SPF present", url=DOH,
                               snippet=spf[:180], tier=3, data={"class": "mail"}))
        else:
            out.append(Finding(kind="signal", source="mail_posture", title="SPF missing - domain spoofable",
                               url=DOH, snippet="no v=spf1 record", tier=1,
                               data={"class": "mail", "risk": "spoofable"}))
        dmarc = await _doh(client, "_dmarc." + domain, "TXT")
        drows = [str(a.get("data", "")) for a in ((dmarc or {}).get("Answer") or [])]
        policy = next((r for r in drows if "v=DMARC1" in r), "")
        if policy:
            weak = "p=none" in policy
            out.append(Finding(kind="signal", source="mail_posture",
                               title="DMARC " + ("p=none (unenforced)" if weak else "enforced"),
                               url=DOH, snippet=policy[:180], tier=1 if weak else 3,
                               data={"class": "mail"}))
        else:
            out.append(Finding(kind="signal", source="mail_posture", title="DMARC missing", url=DOH,
                               snippet="no _dmarc record", tier=1, data={"class": "mail", "risk": "spoofable"}))
    except Exception as exc:
        return ModuleResult(error="mail_posture: " + describe(exc))
    return ModuleResult(findings=out)


async def hudson_rock(client: Client, seed: str) -> ModuleResult:
    """Hudson Rock Cavalier infostealer DB — HIGHEST VALUE breach source.

    When an email appears in a stealer log it means the person's browser
    passwords were physically stolen from an infected machine.
    Endpoint: https://cavalier.hudsonrock.com/api/json/v2/osint-tools/search-by-email
    """
    url = "https://cavalier.hudsonrock.com/api/json/v2/osint-tools/search-by-email"
    try:
        data = await client.get_json(url, params={"email": seed})
    except Exception as exc:
        return ModuleResult(error="hudsonrock: " + describe(exc))
    if not data:
        # An empty body is the API refusing or throttling us, not a clean "no stealer
        # logs". Saying "empty response" made a refusal look like a negative.
        return ModuleResult(error="hudsonrock: empty body - refused or throttled, "
                                  "not a clean negative")
    stealers = data.get("stealers") or []
    computers = data.get("computers") or []
    if not stealers and not computers:
        return ModuleResult()

    # Hudson Rock returns the literal string "Not Found" as a placeholder for unknown
    # values. Treat placeholder/garbage values as absent.
    _PLACEHOLDER = {"not found", "unknown", "n/a", "na", "none", "null", "", "-"}
    def _clean(v):
        t = str(v or "").strip()
        return "" if t.lower() in _PLACEHOLDER else t

    out = []

    # --- Per-stealer-log findings ---
    for s in stealers[:5]:
        fam = _clean(s.get("stealer_family")) or _clean(s.get("malware_path")) or "unidentified stealer"
        date = _clean(s.get("date_uploaded") or s.get("date_compromised")) or "unknown date"
        computer = _clean(s.get("computer_name")) or "unknown machine"
        os_name = _clean(s.get("operating_system")) or ""
        malware_path = _clean(s.get("malware_path")) or ""

        # Count credentials from computers list (matched by computer_name) or fall back to 0
        num_creds = 0
        for c in computers:
            if isinstance(c, dict) and c.get("computer_name") == s.get("computer_name"):
                creds = c.get("credentials") or []
                num_creds = len(creds) if isinstance(creds, list) else int(creds or 0)
                break

        title = f"INFOSTEALER: {num_creds} credentials stolen by {fam} on {date}"
        snippet_parts = [f"computer={computer}", f"malware={fam}", f"date={date}"]
        if os_name:
            snippet_parts.append(f"os={os_name}")
        if malware_path:
            snippet_parts.append(f"path={malware_path[:60]}")
        if num_creds:
            snippet_parts.append(f"credentials_count={num_creds}")

        # A stealer log is not a stale email list: it is saved passwords + live session
        # cookies lifted from an infected machine. has_password=True so the verdict escalates
        # it to the loudest rung ("change every password and sign out all sessions TODAY").
        out.append(Finding(
            kind="breach", source="hudsonrock",
            title=title,
            url=url,
            snippet=" | ".join(snippet_parts)[:200],
            evidence="email_keyed", tier=1,
            data={"breach": str(fam), "class": "stealer", "has_password": True,
                  "computer_name": computer, "date": date,
                  "num_credentials": num_creds,
                  "data_classes": "saved passwords; session cookies; autofill"},
        ))

    # --- Per-computer findings (if no stealer logs mapped to them) ---
    for c in computers[:3]:
        if not isinstance(c, dict):
            continue
        computer = _clean(c.get("computer_name")) or "unknown machine"
        creds = c.get("credentials") or []
        num_creds = len(creds) if isinstance(creds, list) else int(creds or 0)
        # Only emit standalone computer finding if not already covered by a stealer log
        already_shown = any(
            f.data and f.data.get("computer_name") == computer for f in out
        )
        if not already_shown and num_creds:
            out.append(Finding(
                kind="breach", source="hudsonrock",
                title=f"INFOSTEALER: {num_creds} credentials on {computer}",
                url=url,
                snippet=f"computer={computer} | credentials_count={num_creds}",
                evidence="email_keyed", tier=1,
                data={"breach": "infostealer", "class": "stealer", "has_password": True,
                      "computer_name": computer, "num_credentials": num_creds,
                      "data_classes": "saved passwords; session cookies; autofill"},
            ))

    return ModuleResult(findings=out)


async def xposedornot(client: Client, seed: str) -> ModuleResult:
    url = "https://api.xposedornot.com/v1/check-email/" + quote(seed, safe="@.")
    try:
        resp = await client.get(url)
    except Exception as exc:
        return ModuleResult(error="xposedornot: " + describe(exc))
    if resp.status_code == 404:
        return ModuleResult()
    if resp.status_code != 200:
        return ModuleResult(error="xposedornot: status " + str(resp.status_code))
    try:
        data = resp.json()
    except Exception:
        return ModuleResult(error="xposedornot: non-JSON")
    breaches = data.get("breaches") or []
    if breaches and isinstance(breaches[0], list):
        breaches = breaches[0]
    return ModuleResult(findings=[
        Finding(kind="breach", source="xposedornot", title="Breach: " + str(b), url=url,
                snippet="breaches[]=" + str(b), tier=1, data={"breach": str(b), "class": "breach"})
        for b in breaches[:15]])


async def leakcheck(client: Client, seed: str) -> ModuleResult:
    url = "https://leakcheck.io/api/public"
    try:
        data = await client.get_json(url, params={"check": seed})
    except Exception as exc:
        return ModuleResult(error="leakcheck: " + describe(exc))
    if not data or not data.get("found"):
        return ModuleResult()
    # Breach DEPTH: the public API reports the leaked field TYPES once per email
    # (fields[] -> e.g. "email","password","hash"). Carry them onto every breach so
    # the verdict can say WHAT leaked ("passwords"), not just "you are in a breach".
    fields = [str(x) for x in (data.get("fields") or [])]
    classes = "; ".join(fields)[:200]
    has_pw = any(("password" in f.lower() or "hash" in f.lower()) for f in fields)
    out = []
    for s in (data.get("sources") or [])[:15]:
        if isinstance(s, dict):
            name = s.get("name") or s.get("domain") or "unknown"
            year = str(s.get("date") or s.get("breach_date") or s.get("year") or "")[:10]
        else:
            name, year = str(s), ""
        d = {"breach": str(name), "class": "breach", "data_classes": classes, "has_password": has_pw}
        if year:
            d["year"] = year
        title = "Breach: " + str(name) + ((" (" + year + ")") if year else "")
        out.append(Finding(kind="breach", source="leakcheck", title=title, url=url,
                           snippet=("fields=" + classes) if classes else ("sources[]=" + str(name)),
                           tier=1, data=d))
    if fields:
        out.append(Finding(kind="breach", source="leakcheck", title="Leaked field types", url=url,
                           snippet="fields=" + ",".join(fields)[:160], tier=1,
                           data={"class": "breach_fields", "has_password": has_pw, "fields": fields}))
    return ModuleResult(findings=out)


async def pwned_password(client: Client, seed: str) -> ModuleResult:
    digest = hashlib.sha1(seed.encode("utf-8")).hexdigest().upper()
    prefix, suffix = digest[:5], digest[5:]
    url = "https://api.pwnedpasswords.com/range/" + prefix
    try:
        body = await client.get_text(url)
    except Exception as exc:
        return ModuleResult(error="pwned_password: " + describe(exc))
    for line in body.splitlines():
        h, _, count = line.partition(":")
        if h.strip().upper() == suffix:
            return ModuleResult(findings=[Finding(kind="breach", source="pwned_password",
                                                  title="Password appears in breach corpus", url=url,
                                                  snippet="occurrences=" + str(count.strip()), tier=1,
                                                  data={"class": "password", "occurrences": count.strip()})])
    return ModuleResult()


async def emailrep(client: Client, seed: str) -> ModuleResult:
    """EmailRep.io - keyless reputation + profile metadata from email address.

    Returns the platforms the address has been seen on, its reputation tier,
    first/last observed date, and whether credentials have been leaked.
    No API key required; rate limit is ~10/min from one IP.
    """
    if "@" not in seed:
        return ModuleResult(skipped="emailrep: needs an email")
    url = "https://emailrep.io/" + seed
    try:
        data = await client.get_json(url, headers={"User-Agent": "thousand-eyes/1.0 osint-self-audit"})
    except Exception as exc:
        return ModuleResult(error="emailrep: " + describe(exc))
    if not data or not isinstance(data, dict):
        return ModuleResult(error="emailrep: empty or non-JSON response")
    if data.get("status") == "unknown":
        return ModuleResult()
    out = []
    details = data.get("details") or {}
    profiles = details.get("profiles") or []
    for p in profiles:
        plat = str(p).strip()
        if plat:
            out.append(Finding(kind="account", source="emailrep",
                               title=plat + ": registered (emailrep)",
                               url=url, snippet="emailrep profiles[]=" + plat,
                               evidence="email_keyed", tier=2,
                               data={"platform": plat, "class": "account",
                                     "verified_title": plat,
                                     "tied_back": True}))
    # First/last seen as history
    if details.get("first_seen"):
        out.append(Finding(kind="exposure", source="emailrep",
                           title="email first seen " + str(details["first_seen"])[:20],
                           url=url, snippet="emailrep first_seen=" + str(details["first_seen"]),
                           tier=2, data={"class": "webmention",
                                         "value": "email first observed " + str(details["first_seen"])[:20]}))
    if details.get("last_seen"):
        out.append(Finding(kind="exposure", source="emailrep",
                           title="email last seen " + str(details["last_seen"])[:20],
                           url=url, snippet="emailrep last_seen=" + str(details["last_seen"]),
                           tier=2, data={"class": "webmention",
                                         "value": "email last observed " + str(details["last_seen"])[:20]}))
    # Credentials leaked flag
    if details.get("credentials_leaked"):
        out.append(Finding(kind="breach", source="emailrep",
                           title="Credentials leaked (emailrep)",
                           url=url, snippet="emailrep credentials_leaked=true",
                           tier=1, data={"class": "breach", "breach": "emailrep"}))
    if details.get("data_breach"):
        out.append(Finding(kind="breach", source="emailrep",
                           title="Appeared in data breaches (emailrep)",
                           url=url, snippet="emailrep data_breach=true",
                           tier=1, data={"class": "breach", "breach": "emailrep-breach"}))
    # Spam/malicious flag as a signal
    if data.get("reputation") in ("low", "none"):
        out.append(Finding(kind="signal", source="emailrep",
                           title="Low email reputation: " + str(data.get("reputation", "")),
                           url=url, snippet="emailrep reputation=" + str(data.get("reputation", "")),
                           tier=2, data={"class": "reputation"}))
    return ModuleResult(findings=out)


async def xposedornot_analytics(client: Client, seed: str) -> ModuleResult:
    """Breach depth: which datasets, which year, which data classes.

    Existence alone says "you are in a breach". Data classes say *what an
    attacker already has* - passwords, phone numbers, addresses - which is the
    difference between a scary line and an actionable one.
    """
    url = "https://api.xposedornot.com/v1/breach-analytics"
    try:
        resp = await client.get(url, params={"email": seed})
    except Exception as exc:
        return ModuleResult(error="xposedornot_analytics: " + describe(exc))
    if resp.status_code == 404:
        return ModuleResult()
    if resp.status_code != 200:
        return ModuleResult(error="xposedornot_analytics: status " + str(resp.status_code))
    try:
        d = resp.json()
    except Exception:
        return ModuleResult(error="xposedornot_analytics: non-JSON response")
    if isinstance(d, dict) and d.get("Error"):
        return ModuleResult()

    out: list[Finding] = []
    details = []
    for key in ("ExposedBreaches", "Breaches_Details", "breaches"):
        v = (d or {}).get(key)
        if isinstance(v, dict):
            details = v.get("breaches_details") or v.get("Breaches_Details") or []
        elif isinstance(v, list):
            details = v
        if details:
            break
    for b in (details or [])[:15]:
        if not isinstance(b, dict):
            continue
        name = b.get("breach") or b.get("breachID") or b.get("name") or "unknown"
        year = b.get("xposed_date") or b.get("breach_date") or b.get("year") or ""
        classes = b.get("xposed_data") or b.get("data_classes") or b.get("data") or ""
        if isinstance(classes, list):
            classes = ", ".join(str(c) for c in classes)
        # Explicit credential flag from the data-class list, so the verdict escalates a
        # password-bearing deep breach to the same rung as leakcheck/stealer rather than
        # relying on the keyword fallback (covers "Passwords","Hashed passwords","Passwords (plaintext)").
        _cl = str(classes).lower()
        _has_pw = any(k in _cl for k in ("password", "hash", "credential", "secret"))
        out.append(Finding(
            kind="breach", source="xposedornot",
            title="Breach: " + str(name)[:60] + " (" + str(year)[:12] + ")",
            url=url, snippet="data classes exposed: " + str(classes)[:140],
            tier=1, data={"breach": str(name), "class": "breach_data",
                          "year": str(year)[:12], "data_classes": str(classes)[:200],
                          "has_password": _has_pw}))

    risk = (d or {}).get("BreachMetrics") or {}
    if isinstance(risk, dict) and risk:
        out.append(Finding(
            kind="signal", source="xposedornot", title="breach risk breakdown",
            url=url, snippet="risk=" + str(risk.get("risk") or risk.get("risk_label") or "")[:100],
            tier=1, data={"class": "breach_risk"}))
    return ModuleResult(findings=out)
