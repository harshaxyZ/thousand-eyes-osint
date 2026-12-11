"""Wayback CDX: when a profile first appeared, and what it looked like then.

The live page shows today. An archive shows when the account first became visible to a
crawler - a date the person cannot edit afterwards - and the earliest capture often still
shows a name, a city or a link the page has since removed. That is why it feeds History.

The capture is the proof: every line carries the snapshot url, so the date can be re-checked
by opening it. Nothing here is inferred from the archived page's markup; the fact is the
capture itself, and the snapshot is there for a reader who wants to look.
"""

from __future__ import annotations

from ..http import Client, describe
from ..models import Finding, ModuleResult

CDX = "https://web.archive.org/cdx/search/cdx"


def first_capture(rows) -> tuple:
    """(timestamp, url) of the earliest successful capture, or ("", "").

    The CDX response starts with a header row, and a capture whose timestamp is not a
    timestamp is not a capture; both are skipped rather than trusted.
    """
    best = ("", "")
    for row in rows or ():
        if not isinstance(row, (list, tuple)) or len(row) < 2:
            continue
        ts, url = str(row[0]).strip(), str(row[1]).strip()
        if len(ts) < 8 or not ts.isdigit():
            continue
        if not best[0] or ts < best[0]:
            best = (ts, url)
    return best


def as_date(ts: str) -> str:
    return ts[:4] + "-" + ts[4:6] + "-" + ts[6:8]


def snapshot_url(ts: str, url: str) -> str:
    return "https://web.archive.org/web/" + ts + "/" + url


async def history(client: Client, url: str, limit: int = 25) -> ModuleResult:
    """The earliest capture of one profile url, as a history fact proved by the capture."""
    if not url:
        return ModuleResult(skipped="wayback: no url")
    try:
        resp = await client.get(CDX, params={"url": url, "output": "json",
                                             "filter": "statuscode:200",
                                             "fl": "timestamp,original",
                                             "limit": str(limit)}, timeout=15.0)
    except Exception as exc:
        return ModuleResult(error="wayback: " + describe(exc))
    if resp.status_code != 200:
        return ModuleResult(error="wayback: status " + str(resp.status_code))
    try:
        rows = resp.json()
    except Exception:
        return ModuleResult(error="wayback: non-JSON")
    ts, original = first_capture(rows)
    if not ts:
        # No archive is not a statement about the person, so it is not a gap either: the
        # arm answered, and the answer is that there is nothing to cite.
        return ModuleResult(checked=1)
    snap = snapshot_url(ts, original or url)
    value = "profile archived " + as_date(ts)
    return ModuleResult(checked=1, findings=[Finding(
        kind="signal", source="wayback", title=value, url=snap,
        snippet="earliest Wayback capture " + ts + " of " + (original or url),
        tier=2, data={"class": "webmention", "value": value})])
