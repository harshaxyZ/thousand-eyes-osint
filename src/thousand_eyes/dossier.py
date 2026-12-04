"""Dossier - the 12-section structured person autopsy.

One email in, one structured output out. The dossier is a CLASSIFIER over the
finding stream: it never invents a claim, it routes existing verified findings
into the sections a reader expects. Rules encoded here:

  1. A section with no confirmed claims renders NOTHING (no "not found", no
     placeholder). The dossier is a list of proven facts, not a form.
  2. Every line carries its proof URL when the finding has one.
  3. Confidence gates: identity-class claims need >= 0.8; accounts >= 0.6
     (handle_only 0.35 is a candidate, never a line).
  4. The seed email always appears (it is the input, the anchor).
"""

from __future__ import annotations

from .models import Finding

# platforms that read as "social" vs "network" vs "other" - the reader's mental
# model of the output. Unknown platforms fall to OTHERS.
SOCIAL = {"instagram", "facebook", "x", "twitter", "reddit", "snapchat", "tiktok",
          "threads", "bluesky", "mastodon", "pinterest", "tumblr", "flickr", "vk",
          "ok.ru", "telegram", "whatsapp", "discord", "twitch", "kick", "kick.com",
          "youtube", "snapchat"}
NETWORK = {"linkedin", "github", "gitlab", "codeberg", "stackoverflow", "stackexchange",
           "npm", "pypi", "huggingface", "devto", "keybase", "orcid", "hackernews",
           "medium", "substack", "behance", "dribbble", "artstation", "soundcloud",
           "bandcamp", "itch.io", "steam", "chess.com", "lichess"}


def _cls(f: Finding) -> str:
    return str((f.data or {}).get("class") or "")


def _val(f: Finding) -> str:
    return str((f.data or {}).get("value") or "").strip()


def _conf(f: Finding, floor: float) -> bool:
    return f.confidence >= floor


def build(result) -> dict:
    """Return the 12-section dossier. Every value is a list of
    (line_text, url_or_empty) tuples; empty list = section hidden."""
    fs = result.findings
    seed = result.seed.strip()

    # 1. full name + role
    names, seen = [], set()
    for f in fs:
        if _cls(f) == "name" and _conf(f, 0.8):
            v = _val(f)
            if v and v.lower() not in seen:
                seen.add(v.lower())
                names.append((v, f.url))
    role = []
    for f in fs:
        c = _cls(f)
        if c in ("academic", "directorship", "company") and _conf(f, 0.8):
            v = _val(f)
            if v:
                role.append((v, f.url))

    # 2. emails: the seed + any mail-class / discovered alias claims.
    # A handle seed is NOT an email - only an @-bearing seed goes in.
    emails = [(seed, "")] if "@" in seed else []
    for f in fs:
        if _cls(f) == "mail" and f.url:
            emails.append((_val(f) or "mail record", f.url))

    # 3. phone: any phone-class claim (breach fields, dorks, profile JSON)
    phones = [( _val(f), f.url) for f in fs
              if _cls(f) in ("phone",) and _val(f) and _conf(f, 0.6)]

    # 4. gender / 5. dob: mined candidates (breach fields, bio pronouns, dork
    # mentions) are real observed mentions - shown with their source, marked
    # candidate so the reader knows it is not a confirmed field.
    from .modules.bio_arm import mine_breach_fields, mine_pronouns
    gender = [(_val(f), f.url) for f in fs
              if _cls(f) == "gender" and _val(f) and _conf(f, 0.6)]
    dob = [(_val(f), f.url) for f in fs
           if _cls(f) in ("dob", "birthday") and _val(f) and _conf(f, 0.6)]
    for want, label, url in mine_breach_fields(fs) + mine_pronouns(fs):
        if want == "gender":
            gender.append((label + " [candidate]", url))
        elif want == "dob":
            dob.append((label + " [candidate]", url))

    # 6. what they are: employer / role claims
    employer = [(_val(f), f.url) for f in fs
                if _cls(f) == "employer" and _val(f) and _conf(f, 0.6)]

    # 7/8/9. accounts, split into social / networks / others
    social, network, others = [], [], []
    for f in fs:
        if f.kind != "account" or not _conf(f, 0.6):
            continue
        p = str((f.data or {}).get("platform") or (f.title or "").split(":")[0]).strip().lower()
        handle = str((f.data or {}).get("handle") or "").strip()
        label = p + (" : " + handle if handle else "")
        row = (label, f.url)
        if p in SOCIAL:
            social.append(row)
        elif p in NETWORK:
            network.append(row)
        else:
            others.append(row)

    # CANDIDATES: sub-0.6 account hits (speculative lattice handles, single-source
    # platform hits). Never folded into the confirmed sections - the reader must
    # see the spread WITHOUT it masquerading as confirmed fact.
    candidates, cand_seen = [], set()
    for f in fs:
        if f.kind != "account" or _conf(f, 0.6):
            continue
        p = str((f.data or {}).get("platform") or (f.title or "").split(":")[0]).strip()
        if not p:
            continue
        handle = str((f.data or {}).get("handle") or "").strip()
        if not handle and ":" in (f.title or ""):
            handle = f.title.split(":", 1)[1].strip()
        key = (p.lower(), handle.lower())
        if key in cand_seen:
            continue
        cand_seen.add(key)
        label = p + (" : " + handle if handle else "") + "  [candidate]"
        candidates.append((label, f.url))

    # 10. location
    geo = [(_val(f), f.url) for f in fs
           if _cls(f) == "geo" and _val(f) and _conf(f, 0.6)]

    # 11. history: timeline facts from three honest sources -
    #   (a) joined/created dates carried in module snippets,
    #   (b) scrub-map temporal signals (NEW / VANISHED since last run) - what
    #       changed and when, the most useful history a footprint audit has,
    #   (c) wayback captures with dates.
    history, hist_seen = [], set()
    def _hrow(line, url):
        k = line.strip().lower()
        if k and k not in hist_seen:
            hist_seen.add(k)
            history.append((line, url))
    for f in fs:
        snip = (f.snippet or "").lower()
        if ("joined=" in snip or "created=" in snip) and f.url:
            _hrow((f.title or f.source)[:80], f.url)
        if f.source == "scrub-map" and f.url:
            change = str((f.data or {}).get("change") or "")
            verb = "vanished" if change == "removed" else ("appeared" if change == "added" else "changed")
            # strip the redundant "NEW/VANISHED since last run:" prefix the title carries
            t = (f.title or "")
            for pref in ("NEW since last run: ", "VANISHED since last run: ", "CHANGED since last run: "):
                if t.startswith(pref):
                    t = t[len(pref):]
            _hrow(verb + ": " + t[:70], f.url)
        if f.source == "wayback" and f.url and f.snippet:
            _hrow((f.title or "")[:60] + " (" + f.snippet[:40] + ")", f.url)

    # 12. leaks: every breach-class finding with its data classes
    leaks = []
    for f in fs:
        if f.kind != "breach":
            continue
        name = str((f.data or {}).get("breach") or f.title or "").replace("Breach:", "").strip()
        cls = str((f.data or {}).get("data_classes") or "").strip()
        line = name + ((" · " + cls[:80]) if cls else "")
        leaks.append((line, f.url))

    return {
        "name": names,
        "role": role,
        "emails": emails,
        "phone": phones,
        "gender": gender,
        "dob": dob,
        "employer": employer,
        "social": social,
        "network": network,
        "others": others,
        "candidates": candidates,
        "geo": geo,
        "history": history,
        "leaks": leaks,
    }