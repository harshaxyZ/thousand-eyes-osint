"""Circadian fingerprint - geography from timestamps, without geolocation.

Public activity carries a clock. Collect UTC timestamps of a person's posts or
comments, build a 24-hour histogram, and find the six-hour trough: that is
sleep. Then choose the timezone offset whose "asleep 01:00-06:00 local" best
explains the data.

This is elimination, not identification: it returns a band with a confidence,
never a city.
"""

from __future__ import annotations

from ..http import Client, describe
from ..models import Finding, ModuleResult

API = "https://arctic-shift.photon-reddit.com/api/comments/search"
BSKY_FEED = "https://public.api.bsky.app/xrpc/app.bsky.feed.getAuthorFeed"
MASTO_LOOKUP = "https://mastodon.social/api/v1/accounts/lookup"
CANDIDATE_OFFSETS = list(range(-12, 15))
SLEEP_HOURS = {1, 2, 3, 4, 5, 6}          # assumed asleep, local time
AWAKE_HOURS = {8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22}


def _iso_hour(iso: str) -> int:
    """ISO8601 -> UTC hour. Bluesky/Mastodon emit ...T12:34:56.789Z."""
    try:
        t = iso.replace("Z", "").split("+")[0].split(".")[0]
        return int(t.split("T")[1].split(":")[0])
    except Exception:
        return 0


async def circadian(client: Client, seed: str) -> ModuleResult:
    import os
    if os.environ.get("TE_CIRCADIAN") != "1":
        return ModuleResult(skipped="circadian: disabled - failed validation (inferred UTC-10 for a "
                                    "Berlin handle, truth UTC+1/+2). Set TE_CIRCADIAN=1 to experiment.")
    handle = seed.split("@")[0] if "@" in seed else seed
    try:
        data = await client.get_json(API, params={"author": handle, "limit": 200})
    except Exception as exc:
        return ModuleResult(error="circadian: " + describe(exc))
    rows = (data or {}).get("data") or []
    hours = []
    for r in rows:
        ts = r.get("created_utc")
        if ts:
            try:
                hours.append(int(int(ts) // 3600) % 24)
            except Exception:
                continue

    # Fallback 1: Bluesky author feed carries an ISO createdAt per post
    if len(hours) < 25:
        try:
            feed = await client.get_json(BSKY_FEED, params={"actor": handle + ".bsky.social", "limit": 100})
            for item in (feed or {}).get("feed") or []:
                iso = (((item.get("post") or {}).get("record") or {}).get("createdAt") or "")
                if iso:
                    hours.append(_iso_hour(iso))
        except Exception:
            pass

    # Fallback 2: Mastodon statuses
    if len(hours) < 25:
        try:
            acct = await client.get_json(MASTO_LOOKUP, params={"acct": handle})
            uid = (acct or {}).get("id")
            if uid:
                st = await client.get_json("https://mastodon.social/api/v1/accounts/" + str(uid) + "/statuses",
                                           params={"limit": 40})
                for post in (st or []):
                    iso = post.get("created_at") or ""
                    if iso:
                        hours.append(_iso_hour(iso))
        except Exception:
            pass
    if len(hours) < 25:
        return ModuleResult(skipped="circadian: not enough timestamped posts (" + str(len(hours)) + ")")

    hist = [0] * 24
    for h in hours:
        hist[h] += 1

    # Sleep is the six-hour window with the least activity. Its centre is
    # assumed to be 03:00 local time, which is the standard assumption behind
    # every "activity clock" inference. offset = 3 - centre_utc.
    windows = []
    for start in range(24):
        idx = [(start + i) % 24 for i in range(6)]
        windows.append((sum(hist[i] for i in idx), start))
    windows.sort()
    trough_sum, trough_start = windows[0]
    centre = (trough_start + 2.5) % 24
    best = int(round(3 - centre))
    while best < -12:
        best += 24
    while best > 14:
        best -= 24

    sleep_share = sum(hist[(h - best) % 24] for h in SLEEP_HOURS) / max(1, len(hours))
    awake_share = sum(hist[(h - best) % 24] for h in AWAKE_HOURS) / max(1, len(hours))
    # confidence: how much activity concentrates in waking hours at this offset
    outside = 1.0 - sleep_share
    conf = round(max(0.0, min(1.0, (outside - sleep_share) * 1.4)), 2)
    sign = "+" if best >= 0 else "-"
    label = "UTC" + sign + str(abs(best)) + ":00"

    return ModuleResult(findings=[Finding(
        kind="geo", source="circadian",
        title="activity clock consistent with " + label,
        url=API + "?author=" + handle,
        snippet="n=" + str(len(hours)) + " timestamps; awake share " + format(awake_share, ".0%") +
                ", sleep share " + format(sleep_share, ".0%") + " at this offset",
        evidence="co_activity" if conf >= 0.5 else "handle_only",
        confidence=conf, tier=2,
        data={"class": "geo", "utc_offset": best, "confidence": conf, "value": label,
              "samples": len(hours)})])
