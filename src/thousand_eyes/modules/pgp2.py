"""Second PGP source - keyserver.ubuntu.com (SKS/HKP).

keys.openpgp.org only publishes keys whose owner confirmed the address, which is
good but narrow. The Ubuntu keyserver holds the older, wider pool. Verified
behaviour 2026-11-14: a known address returns 200 with a key index; an address
with no key returns 404 "Not Found" (10 bytes) - a clean negative, not an error.
"""

from __future__ import annotations

import re

from ..http import Client, describe
from ..models import Finding, ModuleResult

LOOKUP = "https://keyserver.ubuntu.com/pks/lookup"
KEYID = re.compile(r'op=get&search=0x([0-9a-fA-F]{16,40})')
UIDS = re.compile(r'<a[^>]*>([^<]{3,80})</a>')


async def ubuntu_keyserver(client: Client, seed: str) -> ModuleResult:
    if "@" not in seed:
        return ModuleResult(skipped="keyserver: needs an email")
    try:
        resp = await client.get(LOOKUP, params={"op": "index", "search": seed}, timeout=20.0)
    except Exception as exc:
        return ModuleResult(error="keyserver: " + describe(exc))
    if resp.status_code == 404:
        return ModuleResult()          # no key for this address: a real negative
    if resp.status_code != 200:
        return ModuleResult(error="keyserver: HTTP " + str(resp.status_code))
    body = resp.text
    keys = list(dict.fromkeys(KEYID.findall(body)))
    if not keys:
        return ModuleResult(error="keyserver: 200 but no key id in the index - page changed, not a negative")

    url = LOOKUP + "?op=get&search=0x" + keys[0]
    out = [Finding(kind="key", source="keyserver", title="OpenPGP key on the Ubuntu keyserver",
                   url=url, snippet="key id 0x" + keys[0] + " (" + str(len(keys)) + " key(s) for this address)",
                   evidence="pgp_uid", tier=1, data={"class": "pgp", "keyid": keys[0]})]
    # uids printed on the index page are the strongest identity strings we get here
    for uid in UIDS.findall(body)[:5]:
        uid = uid.strip()
        if "@" in uid and len(uid) < 80 and seed.split("@")[0] not in uid.lower():
            continue
        if 3 <= len(uid) <= 80:
            out.append(Finding(kind="identity", source="keyserver", title="PGP uid: " + uid[:60],
                               url=url, snippet="uid=" + uid, evidence="pgp_uid", tier=1,
                               data={"value": uid, "class": "name"}))
            break
    return ModuleResult(findings=out)
