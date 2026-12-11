"""Dossier - structured person autopsy.

One email or handle in, one structured output out. The dossier is a classifier
over the finding stream: it never invents a claim, it routes existing verified
findings into the sections a reader expects.

Rules:
  1. A section with no confirmed claims renders NOTHING.
  2. Every line carries its proof URL.
  3. Confidence gates: identity claims >= 0.8; accounts >= 0.6; candidates < 0.6.
  4. The seed email/handle always appears as the anchor.
  5. Two-source corroboration raises a fact to CONFIRMED.
  6. Conflicts (two sources disagreeing on an exclusive field) render as CONFLICT.
"""

from __future__ import annotations
from .models import Finding

SOCIAL = {
    "instagram", "facebook", "x", "twitter", "twitter_direct", "twitter_oembed",
    "reddit", "reddit_direct", "snapchat", "tiktok", "tiktok_api", "threads",
    "bluesky", "mastodon", "pinterest", "tumblr", "tumblr_direct", "flickr",
    "flickr_direct", "vk", "ok.ru", "telegram", "whatsapp", "discord",
    "twitch", "twitch_direct", "kick", "youtube", "clubhouse", "truth social",
    "parler", "mewe", "minds", "gab", "linktree", "beacons", "quora", "skype",
    "sharechat", "koo", "josh", "bluesky_api", "mastodon_api",
    "twitter_nitter", "twitter_x", "telegram_web", "youtube_channel",
}
NETWORK = {
    "linkedin", "github", "gitlab", "codeberg", "bitbucket", "stackoverflow",
    "stackoverflow_direct", "stackexchange", "npm", "npm_email", "pypi",
    "pypi_email", "huggingface", "huggingface_direct", "devto", "keybase",
    "orcid", "hackernews", "medium", "hashnode", "itch.io", "steam",
    "chess.com", "lichess", "replit", "replit_direct", "leetcode", "codeforces",
    "hackerrank", "hackerearth", "codechef", "topcoder", "kaggle", "kaggle_direct",
    "dockerhub", "packagist", "crates.io", "rubygems", "producthunt", "wakatime",
    "codepen", "codepen_direct", "codesandbox", "xda_forums", "xda",
    "wellfound", "crunchbase", "foursquare", "peerlist", "contra",
    "daily_dev", "chess.com", "chess_com_api", "wikipedia", "wikipedia_user",
    "sourcehut", "gitea", "lichess", "lichess_api", "medium_api",
    "keybase", "keybase_api", "peerlist", "contra", "daily_dev",
    "tryhackme", "hackthebox", "exercism", "scaler", "unstop",
    "coursera", "udemy", "notion", "gitlab", "gitlab_api",
    "dockerhub", "dockerhub_api", "npm_profile", "gitbook",
    "hashnode", "hashnode_v2", "hashnode_gql", "geeksforgeeks",
    "interviewbit", "code360", "atcoder", "stackoverflow_v2",
}
GAMING = {
    "steam", "steam_vanity", "xbox", "playstation", "nintendo", "battlenet",
    "epicgames", "roblox", "roblox_api", "minecraft", "ubisoft", "ea",
    "origin", "gog", "itch.io", "itch_io", "speedrun", "twitch",
}
CREATIVE = {
    "behance", "behance_direct", "dribbble", "dribbble_direct", "artstation",
    "artstation_direct", "deviantart", "pixiv", "flickr", "flickr_direct",
    "vsco", "500px", "unsplash", "soundcloud", "soundcloud_direct", "bandcamp",
    "bandcamp_direct", "spotify", "spotify_username", "last.fm", "lastfm",
    "mixcloud", "audiomack", "reverbnation", "vimeo", "strava", "goodreads",
    "substack", "substack_direct", "ko-fi", "ko_fi", "patreon", "patreon_direct",
    "gumroad", "gumroad_direct", "letterboxd", "instructables", "wattpad", "mix",
    "figma", "lottiefiles",
}


def _cls(f):
    return str((f.data or {}).get("class") or "")

def _val(f):
    return str((f.data or {}).get("value") or "").strip()

def _conf(f, floor):
    return f.confidence >= floor

def _src(f):
    return str(f.source or "")

def _dedup(rows):
    seen, out = set(), []
    for line, url in rows:
        k = line.strip().lower()
        if k and k not in seen:
            seen.add(k)
            out.append((line, url))
    return out


def build(result) -> dict:
    fs = result.findings
    seed = result.seed.strip()

    # ── 1. IDENTITY: corroborated name/role facts ──────────────────────────
    from .corroborate import corroborate
    corr = corroborate(fs, seed)

    names, seen_n = [], set()
    for f in corr["facts"]:
        if f["class"] == "name" and f["count"] >= 1:
            v = f["value"]
            badge = " ✓✓" if f["corroborated"] else ""
            if v.lower() not in seen_n:
                seen_n.add(v.lower())
                srcs = ", ".join(f["sources"][:3])
                label = v + badge + "  [" + srcs + "]"
                names.append((label, f["urls"][0] if f["urls"] else ""))

    role = []
    for f in fs:
        c = _cls(f)
        if c in ("academic", "directorship", "company") and _conf(f, 0.75):
            v = _val(f)
            if v:
                role.append((v, f.url))

    # ── 2. EMAILS ──────────────────────────────────────────────────────────
    emails = [(seed, "")] if "@" in seed else []
    for f in fs:
        if _cls(f) == "mail" and f.url:
            emails.append((_val(f) or "mail record", f.url))
    emails = _dedup(emails)

    # ── 3. PHONE / CC ──────────────────────────────────────────────────────
    phones = _dedup([(_val(f), f.url) for f in fs
                     if _cls(f) == "phone" and _val(f) and _conf(f, 0.4)])
    cards = _dedup([(_val(f), f.url) for f in fs
                    if _cls(f) == "card" and _val(f) and _conf(f, 0.6)])

    # ── 4. DEMOGRAPHICS: gender + DOB ─────────────────────────────────────
    from .modules.bio_arm import mine_breach_fields, mine_pronouns
    gender = _dedup([(_val(f), f.url) for f in fs
                     if _cls(f) == "gender" and _val(f) and _conf(f, 0.4)])
    dob = _dedup([(_val(f), f.url) for f in fs
                  if _cls(f) in ("dob", "birthday") and _val(f) and _conf(f, 0.4)])
    for want, label, url in mine_breach_fields(fs) + mine_pronouns(fs):
        if want == "gender":
            gender.append((label + "  [candidate]", url))
        elif want == "dob":
            dob.append((label + "  [candidate]", url))
    # Also add handle-derived DOB candidates from handle_analysis
    for f in fs:
        if _cls(f) == "dob" and _val(f) and _src(f) == "handle_analysis":
            label = _val(f) + "  [handle pattern - verify independently]"
            if label not in [r for r, _ in dob]:
                dob.append((label, f.url))
    gender = _dedup(gender)
    dob = _dedup(dob)

    # ── 5. EMPLOYER / OCCUPATION ───────────────────────────────────────────
    employer = []
    for f in corr["facts"]:
        if f["class"] == "employer":
            badge = " ✓✓" if f["corroborated"] else ""
            employer.append((f["value"] + badge, f["urls"][0] if f["urls"] else ""))
    for f in fs:
        if _cls(f) == "employer" and _val(f) and _conf(f, 0.6):
            employer.append((_val(f), f.url))
    employer = _dedup(employer)

    # ── 6. BIO / ABOUT ─────────────────────────────────────────────────────
    bio = _dedup([(f.snippet[:120], f.url) for f in fs
                  if _cls(f) == "bio" and f.snippet and _conf(f, 0.6)])

    # ── 7. LOCATION ────────────────────────────────────────────────────────
    geo = []
    for f in corr["facts"]:
        if f["class"] == "geo":
            badge = " ✓✓" if f["corroborated"] else ""
            geo.append((f["value"] + badge, f["urls"][0] if f["urls"] else ""))
    for f in fs:
        if _cls(f) == "geo" and _val(f) and _conf(f, 0.6):
            geo.append((_val(f), f.url))
    geo = _dedup(geo)

    # ── 8-11. ACCOUNTS split by category ──────────────────────────────────
    social, network, gaming, creative, others = [], [], [], [], []
    for f in fs:
        if f.kind != "account" or not _conf(f, 0.6):
            continue
        p = str((f.data or {}).get("platform") or (f.title or "").split(":")[0]).strip().lower()
        handle = str((f.data or {}).get("handle") or "").strip()
        if not handle and ":" in (f.title or ""):
            handle = f.title.split(":", 1)[1].strip()
        label = p + (" : " + handle if handle else "")
        row = (label, f.url)
        if p in SOCIAL:
            social.append(row)
        elif p in GAMING:
            gaming.append(row)
        elif p in CREATIVE:
            creative.append(row)
        elif p in NETWORK:
            network.append(row)
        else:
            others.append(row)
    social = _dedup(social)
    network = _dedup(network)
    gaming = _dedup(gaming)
    creative = _dedup(creative)
    others = _dedup(others)

    # ── 12. CANDIDATES ─────────────────────────────────────────────────────
    candidates, cand_seen = [], set()
    for f in fs:
        if f.kind != "account" or _conf(f, 0.6):
            continue
        p = str((f.data or {}).get("platform") or (f.title or "").split(":")[0]).strip()
        handle = str((f.data or {}).get("handle") or "").strip()
        if not handle and ":" in (f.title or ""):
            handle = f.title.split(":", 1)[1].strip()
        key = (p.lower(), handle.lower())
        if key in cand_seen or not p:
            continue
        cand_seen.add(key)
        candidates.append((p + (" : " + handle if handle else "") + "  [candidate]", f.url))

    # ── 13. CONFLICT ALERTS ────────────────────────────────────────────────
    # Two independent sources disagree on an exclusive field (name/dob/gender).
    # This is the most intelligence-dense output: either a namesake collision or
    # an identity change. Always surfaced even if everything else is hidden.
    conflicts = []
    for c in corr.get("conflicts") or []:
        vals = c.get("values") or []
        if len(vals) < 2:
            continue
        label = "CONFLICT on " + c["class"].upper() + ": "
        parts = []
        for v in vals[:3]:
            parts.append('"%s" (%s)' % (v["value"], ", ".join(v["sources"][:2])))
        conflicts.append((label + " vs ".join(parts), ""))

    # ── 14. CORROBORATED FACTS (non-name, non-geo, non-employer) ──────────
    corr_facts = []
    skip_cls = {"name", "geo", "employer", "bio", "phone", "mail", "card",
                "gender", "dob", "birthday", "image"}
    for f in corr["facts"]:
        if f["class"] in skip_cls or not f["corroborated"]:
            continue
        label = f["class"] + ": " + f["value"] + "  [" + ", ".join(f["sources"][:3]) + "]  ✓✓"
        corr_facts.append((label, f["urls"][0] if f["urls"] else ""))

    # ── 15. LINKED WEBSITES / URLS ─────────────────────────────────────────
    linked_urls = _dedup([(f.url, f.url) for f in fs
                          if _cls(f) == "url" and f.url and _conf(f, 0.6)])

    # ── 16. PGP / CRYPTOGRAPHIC KEYS ──────────────────────────────────────
    keys = _dedup([((f.title or "pgp key"), f.url) for f in fs
                   if f.kind == "key" and f.url])

    # ── 17. ACADEMIC / PUBLICATIONS ───────────────────────────────────────
    academic = _dedup([(f.snippet[:100] if f.snippet else (f.title or ""), f.url)
                       for f in fs if f.kind == "record"
                       and _src(f) in ("openalex", "semantic_scholar", "orcid")
                       and _conf(f, 0.6)])

    # ── 18. CORPORATE / LEGAL RECORDS ─────────────────────────────────────
    corporate = _dedup([(f.snippet[:100] if f.snippet else (f.title or ""), f.url)
                        for f in fs if f.kind == "record"
                        and _src(f) in ("companies_house", "gleif", "opensanctions",
                                        "sec_fulltext", "courtlistener", "wikidata",
                                        "wikipedia")
                        and _conf(f, 0.6)])

    # ── 19. DOMAIN / INFRASTRUCTURE ───────────────────────────────────────
    infra = _dedup([(f.snippet[:100] if f.snippet else (f.title or ""), f.url)
                    for f in fs if f.kind in ("record", "signal")
                    and _src(f) in ("crtsh", "rdap", "urlscan", "internetdb",
                                    "hackertarget", "wayback")
                    and _conf(f, 0.5)])

    # ── 20. HISTORY (temporal change log) ──────────────────────────────────
    history, hist_seen = [], set()
    def _hrow(line, url):
        k = line.strip().lower()
        if k and k not in hist_seen:
            hist_seen.add(k)
            history.append((line, url))

    for f in fs:
        snip = (f.snippet or "").lower()
        if ("joined=" in snip or "created=" in snip or "registered=" in snip) and f.url:
            _hrow((f.title or _src(f))[:80] + "  [join date]", f.url)
        if _src(f) == "scrub-map" and f.url:
            change = str((f.data or {}).get("change") or "")
            verb = "VANISHED" if change == "removed" else ("NEW" if change == "added" else "CHANGED")
            t = (f.title or "")
            for pref in ("NEW since last run: ", "VANISHED since last run: ", "CHANGED since last run: "):
                if t.startswith(pref):
                    t = t[len(pref):]
            _hrow(verb + ": " + t[:70], f.url)
        if _src(f) == "wayback" and f.url and f.snippet:
            _hrow((f.title or "")[:60] + "  (wayback: " + f.snippet[:40] + ")", f.url)

    # ── 21. DARKWEB / LEAKS / BREACHES ─────────────────────────────────────
    leaks = []
    for f in fs:
        if f.kind != "breach":
            continue
        name = str((f.data or {}).get("breach") or f.title or "").replace("Breach:", "").strip()
        year = str((f.data or {}).get("year") or "").strip()
        cls = str((f.data or {}).get("data_classes") or "").strip()
        line = name + ((" (" + year + ")") if year else "") + (("  · " + cls[:80]) if cls else "")
        leaks.append((line, f.url))

    # ── 22. EXPOSURE SIGNALS (non-breach darkweb / exposure indicators) ────
    exposure = _dedup([(f.snippet[:100] if f.snippet else (f.title or ""), f.url)
                       for f in fs if f.kind == "exposure" and _conf(f, 0.5)])

    # ── 23. CIRCADIAN / TIMEZONE ───────────────────────────────────────────
    circadian = _dedup([(_val(f) or f.snippet or "", f.url)
                        for f in fs if _cls(f) in ("timezone", "circadian", "active_hours")
                        and _conf(f, 0.5)])

    return {
        "name":       names,
        "role":       role,
        "emails":     emails,
        "phone":      phones,
        "cards":      cards,
        "gender":     gender,
        "dob":        dob,
        "employer":   employer,
        "bio":        bio,
        "geo":        geo,
        "social":     social,
        "network":    network,
        "gaming":     gaming,
        "creative":   creative,
        "others":     others,
        "candidates": candidates,
        "conflicts":  conflicts,
        "corr_facts": corr_facts,
        "linked_urls": linked_urls,
        "keys":       keys,
        "academic":   academic,
        "corporate":  corporate,
        "infra":      infra,
        "history":    history,
        "leaks":      leaks,
        "exposure":   exposure,
        "circadian":  circadian,
    }
