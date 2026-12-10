"""The dossier as data: 12 sections, proved lines only, each line with its proof.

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


# The caveat an account line carries when the page proves the account exists at a handle
# this run proved, and nothing on the page says the account is theirs.
AT_HANDLE = " (at this handle; not confirmed his)"


def display_name(platform: str) -> str:
    p = " ".join(str(platform or "").split()).strip()
    return _DISPLAY.get(p.lower(), p[:1].upper() + p[1:] if p else p)


@dataclass
class Line:
    text: str
    proofs: list = field(default_factory=list)   # urls, strongest first
    note: str = ""

    def to_dict(self) -> dict:
        return {"text": self.text, "proofs": list(self.proofs), "note": self.note}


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
                if row["handle"] and not row["tied"]:
                    # The account is there; nothing on its page says it is his. On a real
                    # run the display names of profiles sharing one handle disagreed, so
                    # the line says what is known instead of implying the rest.
                    text += AT_HANDLE
                # Section 7 is socials you can open. A registration with no URL is a
                # different kind of fact, so it goes to the account list with the other
                # registrations rather than sitting next to four lines that have links.
                target = SECTION_OF[fld]
                if fld in ("social", "network") and not row["proofs"]:
                    target = 9
                by_section.setdefault(target, []).append(
                    Line(text=text, proofs=row["proofs"], note=""))

        secs = []
        for num, title in SECTIONS:
            lines = by_section.get(num) or []
            if not lines:
                continue
            note = ""
            if num == 9:
                linked = sum(1 for ln in lines if ln.proofs)
                bits = ["%d account%s" % (len(lines), "" if len(lines) == 1 else "s"),
                        "%d with a public profile link" % linked]
                if linked < len(lines):
                    bits.append("%d from a registration check keyed on this address"
                                % (len(lines) - linked))
                note = " · ".join(bits)
            secs.append(Section(number=num, title=title, lines=lines, note=note))
        st = ledger.stats()
        return cls(seed_email=seed_email, sections=secs,
                   meta=dict(meta or {}),
                   leads_held=st.get("leads", 0),
                   conflicts=[c for c in st.get("conflicts", [])
                              if c not in MULTI_FIELDS])

    def flat(self) -> list:
        """(number, title, lines) in order - what a renderer iterates."""
        return [(s.number, s.title, s.lines) for s in self.sections]

    def is_empty(self) -> bool:
        return not any(s.lines for s in self.sections)

    def counts(self) -> dict:
        lines = [ln for s in self.sections for ln in s.lines]
        at_handle = [ln for ln in lines if AT_HANDLE in ln.text]
        return {"sections": len(self.sections),
                "lines": len(lines),
                "proof_links": sum(len(ln.proofs) for ln in lines),
                # The two tiers, counted apart so a reader sees the split without reading
                # every caveat: facts about him, and accounts that exist at his handle.
                "proved_about_them": len(lines) - len(at_handle),
                "at_their_handle": len(at_handle),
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
    for s in d.sections:
        out.append("")
        out.append("%d. %s" % (s.number, s.title.upper()))
        for ln in s.lines:
            out.append("   " + ln.text)
            if ln.note:
                out.append("     basis: " + ln.note)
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
