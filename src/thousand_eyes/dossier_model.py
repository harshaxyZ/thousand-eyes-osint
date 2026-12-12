"""The dossier as data: 20+ sections, proved lines only, each line with its proof.

This is the contract between the engine and the interface. The TUI renders
`Dossier.sections` (a list of Section, in order) and nothing else; it never reads the ledger, so a presentation bug
cannot invent a fact and a proof bug cannot be papered over by the renderer.

A line is (text, proof_urls). A section with no proved line is omitted entirely -
the brief is explicit that "not found" is never printed, and an empty heading
still tells the reader something false: that we looked and it was not there.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from .identity.fields import LABEL_OF, MULTI_FIELDS, SECTION_OF, SECTIONS, prints

# Platform names are a brand, not a slug: "Github" reads as scraped, "GitHub" as made.
_DISPLAY = {
    "github": "GitHub", "gitlab": "GitLab", "hackerearth": "HackerEarth",
    "huggingface": "Hugging Face", "hackthebox": "Hack The Box", "office365": "Office 365",
    "chess_com": "Chess.com", "chesscom": "Chess.com", "devto": "dev.to", "namemc": "NameMC",
    "dockerhub": "Docker Hub", "npm": "npm", "lichess": "Lichess", "codeberg": "Codeberg",
    "stackexchange": "Stack Exchange", "hackernews": "Hacker News", "keybase": "Keybase",
    "mastodon": "Mastodon", "bluesky": "Bluesky", "telegram": "Telegram", "reddit": "Reddit",
    "steam": "Steam", "figma": "Figma", "canva": "Canva", "coursera": "Coursera",
    "atlassian": "Atlassian", "freelancer": "Freelancer", "gravatar": "Gravatar",
    "user_scanner": "registration check", "pgp": "OpenPGP", "keyserver": "Keyserver",
    "youtube": "YouTube", "youtube_user": "YouTube", "youtube_user2": "YouTube",
    "youtube user": "YouTube", "youtube user2": "YouTube", "youtube  user": "YouTube",
    "xhamster": "xHamster", "roblox": "Roblox", "pinterest": "Pinterest",
    "snapchat": "Snapchat", "substack": "Substack", "telegram": "Telegram",
    "linkedin": "LinkedIn", "instagram": "Instagram", "facebook": "Facebook",
    "twitter": "X", "x": "X", "reddit": "Reddit", "tiktok": "TikTok",
    "twitch": "Twitch", "clubhouse": "Clubhouse", "mastodon": "Mastodon",
    "bluesky": "Bluesky", "threads": "Threads", "discord": "Discord",
    "wellfound": "Wellfound", "angellist": "AngelList", "stackoverflow": "Stack Overflow",
    "researchgate": "ResearchGate", "behance": "Behance", "dribbble": "Dribbble",
    "kaggle": "Kaggle", "medium": "Medium", "producthunt": "Product Hunt",
}


def display_name(platform: str) -> str:
    p = " ".join(str(platform or "").split()).strip()
    return _DISPLAY.get(p.lower(), p[:1].upper() + p[1:] if p else p)


# Platforms that carry code, a public body of work someone can walk into.
CODE_PLATFORMS = {"github", "gitlab", "codeberg", "npm", "docker hub", "dockerhub",
                  "hugging face", "huggingface", "stack overflow", "stack exchange",
                  "kaggle", "pypi", "hackerrank", "hackerearth", "hackerone",
                  "dev.to", "devto", "keybase"}


def capability(platform: str, fields, tied: bool) -> int:
    """What an account carries, not how many accounts there are.

    The brief asked twice for this: an account that can reach people or unlock another
    account outranks fifteen that cannot. Every point below is a fact already proved
    about the account, so the order never claims more than the lines do:
      audience   a follower count the page itself shows            3
      identity   the page names the person it belongs to           2
      access     a registration keyed to this address, so a reset
                 for it lands in this inbox                        2
      code       a platform that carries public work               2
      reach      a bio or links out the page shows                 1
    """
    labels = {str(f[0]).lower() for f in (fields or ())}
    score = 0
    if "followers" in labels:
        score += 3
    if "display name" in labels:
        score += 2
    if tied:
        score += 2
    if display_name(platform).lower() in CODE_PLATFORMS:
        score += 2
    if "bio" in labels or "links" in labels:
        score += 1
    return score


@dataclass
class Line:
    text: str
    proofs: list = field(default_factory=list)   # urls, strongest first
    note: str = ""
    # What the account's own page states about its owner: (label, value, proof url).
    # Only ever read off the page (workers/pagefields.py), never inferred, and each one
    # carries the url it came from so the reader can check it.
    fields: list = field(default_factory=list)
    # What this account carries (audience, identity, code, access). Section 9 is ordered
    # by it so one account that can reach people outranks fifteen that cannot.
    rank: int = 0

    def to_dict(self) -> dict:
        d = {"text": self.text, "proofs": list(self.proofs), "note": self.note}
        if self.fields:
            d["fields"] = [{"label": f[0], "value": f[1], "proof": f[2]} for f in self.fields]
        if self.rank:
            d["rank"] = self.rank
        return d


@dataclass
class Section:
    number: int
    title: str
    lines: list = field(default_factory=list)
    note: str = ""      # said once for the section instead of on every line

    def to_dict(self) -> dict:
        return {"number": self.number, "title": self.title, "note": self.note,
                "lines": [ln.to_dict() for ln in self.lines]}


@dataclass
class Dossier:
    seed_email: str = ""
    sections: list = field(default_factory=list)
    meta: dict = field(default_factory=dict)
    leads_held: int = 0        # unproved claims kept back (count only, never the values)
    conflicts: list = field(default_factory=list)

    @classmethod
    def from_ledger(cls, ledger, seed_email: str = "", meta: dict | None = None) -> "Dossier":
        """Build from a field-claim store: the classic engine's path."""
        return cls._build(ledger, seed_email=seed_email, meta=meta)

    @classmethod
    def from_investigation(cls, inv, seed_email: str = "", meta: dict | None = None) -> "Dossier":
        """Build from the investigation itself: the graph is the printing path.

        The field claims live on the investigation (`Investigation.claims`), so there is
        nothing to reconcile between two records of the same finding - what the nodes
        proved is what the dossier prints.
        """
        return cls._build(inv.claims, seed_email=seed_email, meta=meta)

    @classmethod
    def _build(cls, ledger, seed_email: str = "", meta: dict | None = None) -> "Dossier":
        by_section: dict = {}
        for fld in LABEL_OF:
            if fld in ("account", "social", "network"):
                continue
            if fld in MULTI_FIELDS:
                # a person has many accounts; every proved one is its own line
                rows = [c for c in ledger.claims(fld) if prints(fld, c)]
                rows.sort(key=lambda c: (-c.confidence, c.value.lower()))
            else:
                w = ledger.winner(fld)
                rows = [w] if prints(fld, w) else []
            for claim in rows:
                # Section 11 is "History", so a line under it that starts "History:"
                # says the heading twice. The value carries it.
                text = claim.value if fld == "history" else LABEL_OF[fld] + ": " + claim.value
                by_section.setdefault(SECTION_OF[fld], []).append(
                    Line(text=text,
                         proofs=claim.urls(),
                         note=claim.basis + ("" if claim.urls()
                                             else " (no public link: local check)")))
        # One platform, one line. A registration check says "Canva"; a profile says
        # "canva: asha". They are the same account, so they merge, the handle wins the
        # text and both proofs are kept - a platform described twice reads as two findings.
        # What each account's own page stated about its owner, keyed the way the account
        # rows below are keyed: display name of the platform, then the handle.
        detail: dict = {}
        for c in ledger.claims("account_field"):
            acct_key, _, rest = str(c.value or "").partition("|")
            label, _, val = rest.partition("=")
            p_name, _, h = acct_key.partition(":")
            urls = c.urls()
            detail.setdefault((display_name(p_name).lower(), h.strip().lower()), []).append(
                (label.strip(), val.strip(), urls[0] if urls else ""))

        for fld in ("social", "network", "account"):
            acct: dict = {}
            for c in ledger.claims(fld):
                if not prints(fld, c):
                    continue
                platform, _, handle = c.value.partition(":")
                # Two arms name the same site differently ("youtube_user",
                # "youtube_user2"), and one platform described twice reads as two findings.
                key = display_name(platform.strip()).lower()
                row = acct.setdefault(key, {"platform": platform.strip(), "handle": "",
                                            "proofs": [], "tied": False})
                if handle.strip():
                    row["handle"] = handle.strip()
                if c.email_keyed or any(
                        getattr(p, "evidence", "") not in ("profile_page", "handle_only")
                        for p in c.independent):
                    row["tied"] = True
                for u in c.urls():
                    if u not in row["proofs"]:
                        row["proofs"].append(u)
            for key, row in sorted(acct.items(),
                                   key=lambda kv: display_name(kv[1]["platform"]).lower()):
                text = display_name(row["platform"]) + (
                    ": " + row["handle"] if row["handle"] else "")
                if not row["proofs"]:
                    # A registration check says an account exists for this address and
                    # nothing more. The line says that itself: sixteen bare platform names
                    # read as sixteen flat claims with nothing behind them.
                    text += " - an account is registered with this address" \
                            " (registration check, no public page)"
                # Section 7 is socials you can open. A registration with no URL is a
                # different kind of fact, so it goes to the account list with the other
                # registrations rather than sitting next to four lines that have links.
                target = SECTION_OF[fld]
                if fld in ("social", "network") and not row["proofs"]:
                    target = 9
                got = detail.get((key, row["handle"].strip().lower()), [])
                by_section.setdefault(target, []).append(
                    Line(text=text, proofs=row["proofs"], note="", fields=got,
                         rank=capability(row["platform"], got, row["tied"])))

        secs = []
        for num, title in SECTIONS:
            lines = by_section.get(num) or []
            if not lines:
                continue
            note = ""
            if num == 9:
                linked = sum(1 for ln in lines if ln.proofs)
                note = "%d account%s · %d with a public profile link" % (
                    len(lines), "" if len(lines) == 1 else "s", linked)
                if any(ln.fields for ln in lines):
                    note += " · strongest first"
            secs.append(Section(number=num, title=title, lines=lines, note=note))
        # Last, because it reads the sections above it: an impact line may only exist for
        # evidence that already printed.
        from .impact import impact_lines

        # Section 9 is one alphabetical list whatever section a line arrived from: a
        # registration that moved out of section 7 does not belong at the top of it.
        for sec in secs:
            if sec.number == 9:
                # What the account carries first, then name. Alphabetical order put a
                # registration for a cooking site above the account that reaches people.
                sec.lines.sort(key=lambda ln: (-getattr(ln, "rank", 0), ln.text.lower()))
            if sec.number == 12:
                # Total/summary breach lines appear first so the reader sees the exposure
                # count before the individual breach names.
                def _breach_sort_key(ln):
                    t = ln.text.upper()
                    if "TOTAL BREACHES" in t or t.startswith("BREACH: TOTAL"):
                        return (0, t)
                    return (1, t)
                sec.lines.sort(key=_breach_sort_key)
        built = cls(seed_email=seed_email, sections=secs, meta=dict(meta or {}),
                    leads_held=ledger.stats().get("leads", 0))
        hits = impact_lines(built)
        if hits:
            built.sections = secs + [Section(number=23, title="What this exposure enables",
                                             lines=hits)]
        st = ledger.stats()
        built.leads_held = st.get("leads", 0)
        built.conflicts = [c for c in st.get("conflicts", []) if c not in MULTI_FIELDS]
        return built

    def flat(self) -> list:
        """(number, title, lines) in order - what a renderer iterates."""
        return [(s.number, s.title, s.lines) for s in self.sections]

    def is_empty(self) -> bool:
        return not any(s.lines for s in self.sections)

    def counts(self) -> dict:
        return {"sections": len(self.sections),
                "lines": sum(len(s.lines) for s in self.sections),
                "proof_links": sum(len(ln.proofs) for s in self.sections for ln in s.lines),
                "leads_held": self.leads_held,
                "conflicts": len(self.conflicts)}

    def to_dict(self) -> dict:
        return {"seed_email": self.seed_email, "meta": self.meta,
                "counts": self.counts(),
                "sections": [s.to_dict() for s in self.sections]}


def render_text(d: "Dossier") -> str:
    """Plain text for a terminal that is not the interactive interface.

    Proof urls go on their own indented line: every line carries its proof, and the
    reader can check it without the tool asking to be trusted.
    """
    out = []
    out.append("THOUSAND EYES · dossier for " + (d.seed_email or "?"))
    c = d.counts()
    out.append("%d sections · %d proved lines · %d proof links · %d leads held back (unproved)"
               % (c["sections"], c["lines"], c["proof_links"], c["leads_held"]))
    # The four lanes, and how much of the clock each one used. A lane that ran out of time
    # says so with the estimate rather than letting a short dossier look like a quiet person.
    lanes = (d.meta or {}).get("lanes") or (d.meta or {}).get("domains") or {}
    if lanes:
        order = [n for n in ("personal", "social", "work", "biodata") if n in lanes]
        order += [n for n in lanes if n not in order]
        out.append("")
        out.append("lanes: " + " · ".join(
            "%s %d/%d jobs in %ss" % (n, lanes[n]["done"], lanes[n]["queued"],
                                      lanes[n]["seconds"]) for n in order))
        eta = (d.meta or {}).get("eta") or 0
        budget = ((d.meta or {}).get("budget") or {}).get("seconds")
        if eta and eta > 0.5:
            out.append("   about %ss of queued work did not fit%s"
                       % (int(round(eta)),
                          (" the %ss budget" % int(budget)) if budget else ""))
    # Account-type sections: social, professional networks, general accounts
    _ACCT_SECTIONS = {7, 8, 9}
    # Breach/credential section
    _BREACH_SECTION = 12

    for s in d.sections:
        out.append("")
        out.append("%d. %s" % (s.number, s.title.upper()))
        for ln in s.lines:
            # Determine prefix based on evidence in note
            note_low = (ln.note or "").lower()
            if s.number == _BREACH_SECTION:
                prefix = "  ⚠ "   # ⚠ for breaches/credentials/leaks
            elif "email_keyed" in note_low:
                prefix = "  ✓ "   # ✓ confirmed by email
            elif "handle_only" in note_low:
                prefix = "  ~ "        # ~ unconfirmed handle-only
            else:
                prefix = "   "

            # For account sections format heading with ► separator
            line_text = ln.text
            if s.number in _ACCT_SECTIONS and ": " in line_text:
                parts = line_text.split(": ", 1)
                line_text = parts[0] + " ► " + parts[1]   # ►

            out.append(prefix + line_text)

            # Show basis note only when it is not already expressed by the prefix
            if ln.note and "email_keyed" not in note_low and "handle_only" not in note_low:
                out.append("     basis: " + ln.note)

            # For account sections: show each page-field inline with its URL
            has_fields = bool(getattr(ln, "fields", None))
            if s.number in _ACCT_SECTIONS and has_fields:
                for label, value, url in (ln.fields or ()):
                    if url:
                        out.append("     %-24s· %s" % (label + ": " + value + "  ", url))
                    else:
                        out.append("     " + label + ": " + value)
                # Show proof URLs only when they weren't already shown via fields
                shown_urls = {fld[2] for fld in (ln.fields or ())}
                for u in ln.proofs:
                    if u not in shown_urls:
                        out.append("     proof: " + u)
            else:
                # Non-account sections: keep original format
                for label, value, url in (getattr(ln, "fields", ()) or ()):
                    out.append("     " + label + ": " + value)
                    if url:
                        out.append("       proof: " + url)
                for u in ln.proofs:
                    out.append("     proof: " + u)
    if d.is_empty():
        out.append("")
        out.append("Nothing is proved by two independent sources yet, so nothing is printed.")
    gaps = (d.meta or {}).get("gaps") or []
    if gaps:
        out.append("")
        out.append("gaps (a source that refused, never a negative): %d" % len(gaps))
        for g in gaps:
            out.append("   " + g)
    # LLM summary + impact analysis
    if not d.is_empty():
        try:
            from .llm import summarise_dossier, analyse_impact
            body = "\n".join(out[3:])  # skip header + counts
            summary = summarise_dossier(body)
            if summary and len(summary.strip()) > 10:
                out.append("")
                out.append("─" * 70)
                out.append("AI SUMMARY (LLM-generated interpretation, not evidence)")
                out.append("")
                for line in summary.strip().splitlines():
                    out.append("  " + line)
                out.append("─" * 70)
            # Hacker-view impact analysis
            impact = analyse_impact(body)
            if impact and len(impact.strip()) > 10:
                out.append("")
                out.append("─" * 70)
                out.append("AI IMPACT ANALYSIS (what an attacker sees — not evidence)")
                out.append("")
                for line in impact.strip().splitlines():
                    out.append("  " + line)
                out.append("─" * 70)
        except Exception:
            pass
    return "\n".join(out)


def save(d: "Dossier", directory: str = ".") -> dict:
    """Write the whole dossier to disk: plain text and json, named after the seed.

    A 3000-platform sweep is thousands of lines, and no terminal makes that readable. Every
    run can therefore be written out and opened instead of scrolled, whatever the interface
    does with it on screen.
    """
    import json
    import os
    import re
    os.makedirs(directory, exist_ok=True)
    stem = re.sub(r"[^A-Za-z0-9._-]+", "_", (d.seed_email or "dossier")).strip("_") or "dossier"
    txt = os.path.join(directory, "thousand-eyes-" + stem + ".txt")
    js = os.path.join(directory, "thousand-eyes-" + stem + ".json")
    with open(txt, "w") as fh:
        fh.write(render_text(d) + "\n")
    with open(js, "w") as fh:
        json.dump(d.to_dict(), fh, indent=1)
    return {"text": txt, "json": js}
