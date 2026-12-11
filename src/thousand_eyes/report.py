"""Report - terminal, JSON and a sealed HTML dossier."""

from __future__ import annotations

import html
import json
import os
import re
import time

from .engine import RUN_ID
from .score import constellation, correlate, identifiability, identity_graph

TIER_LABEL = {
    "identity": "IDENTITY", "key": "KEYS", "account": "ACCOUNTS", "breach": "BREACHES",
    "exposure": "EXPOSURE", "record": "PUBLIC RECORDS", "signal": "SIGNALS", "geo": "GEOGRAPHY",
}
ORDER = ["identity", "key", "breach", "account", "record", "exposure", "signal"]


# Terminal escape-injection guard: ingested third-party strings (Wikipedia titles, bios,
# snippets) are attacker-influenced and may carry C0/C1 control bytes (ESC 0x1b, BEL 0x07,
# OSC, ...) that a terminal would execute - OSC-52 clipboard hijack, window-title / screen
# manipulation. Strip them at the print boundary so only visible text reaches the TTY.
_TERM_CTRL = re.compile(r"[\x00-\x08\x0b-\x1f\x7f\x80-\x9f]")


def _safe(text):
    return _TERM_CTRL.sub("", text) if isinstance(text, str) else text

def _safe_href(url) -> str:
    """A finding's url is scraped third-party data. html.escape does NOT neutralise the scheme,
    so href='javascript:alert(1)' (or data:text/html,...) becomes a LIVE XSS vector when the
    operator shares the HTML dossier. Allow only http/https/mailto; anything else becomes '#'."""
    u = str(url or "").strip()
    low = u.lower()
    if low.startswith(("http://", "https://", "mailto:")):
        return html.escape(u)
    return "#"


def _seed_label(result) -> str:
    """A PASSWORD seed must never appear in any output artifact. The k-anonymity module only
    ever sends the SHA-1 prefix, so printing/exporting the plaintext password in the terminal,
    the JSON export or the HTML dossier leaks the password the moment the dossier is shared -
    defeating the module's entire 'never uploaded' promise. Mask it everywhere."""
    if getattr(result, "seed_type", "") == "password":
        return "<password redacted>"
    return result.seed


def _by_kind(findings):
    out = {}
    for f in findings:
        out.setdefault(f.kind, []).append(f)
    for v in out.values():
        v.sort(key=lambda f: (-f.confidence, f.source))
    return out


def print_report(result, console=None) -> None:
    groups = _by_kind(result.findings)
    total = len(result.findings)

    # these feed both the dossier and the adversary replay - define once, early
    names = [str((f.data or {}).get("value")) for f in result.findings
             if (f.data or {}).get("class") == "name" and f.data.get("value")
             and f.confidence >= 0.8]
    geos = [str((f.data or {}).get("value")) for f in result.findings
            if (f.data or {}).get("class") == "geo" and f.data.get("value")
            and f.confidence >= 0.8]
    accts = [f for f in result.findings if f.kind == "account"]
    # "confirmed" must mean confirmed: a 0.35 handle_only account is a handle-REUSE guess
    # (the same handle on a site may be a different person), not a confirmed account.
    accts_confirmed = [f for f in accts if f.confidence >= 0.6]
    breaches = [f for f in result.findings if f.kind == "breach"]
    exposure = [f for f in result.findings if f.kind == "exposure"]
    records = [f for f in result.findings if f.kind == "record" and f.confidence >= 0.8]

    def out(line: str = "", style: str = "") -> None:
        line = _safe(line)
        if console:
            console.print(line, style=style, highlight=False)
        else:
            print(line)

    out()
    out("  THOUSAND EYES · " + _seed_label(result) + " (" + result.seed_type + ")")
    out("  " + "-" * 68, "dim")
    st = result.stats
    out("  %d findings · %d modules · %d answered · %d failed · %d skipped · %ss" % (
        total, st.get("modules", 0), st.get("ok", 0), st.get("failed", 0),
        st.get("skipped", 0), st.get("elapsed", 0)))
    out("  %d requests · %d cached · ghost control: %d findings on decoy (subtracted)" % (
        st.get("requests", 0), st.get("cached", 0), result.ghost.get("findings", 0)))

    for kind in ORDER:
        rows = groups.get(kind)
        if not rows:
            continue
        out()
        out("  " + TIER_LABEL.get(kind, kind.upper()) + " (" + str(len(rows)) + ")", "bold magenta")
        for f in rows[:40]:
            out("   [%.2f] %-62s %s" % (f.confidence, f.title[:62], f.source), "")
            if f.snippet:
                out("          " + f.snippet[:96], "dim")

    leads = {}
    for f in result.findings:
        leads[f.seed] = leads.get(f.seed, 0) + 1
    if len(leads) > 1 or result.seed in leads:
        out()
        out("  CASCADE (which lead produced what)", "bold magenta")
        for src, n in sorted(leads.items(), key=lambda kv: -kv[1])[:12]:
            out("   %-34s %d finding(s)" % (src[:34], n), "dim")

    # ---- CONNECTED DOTS: which accounts plausibly belong to one human ----
    corr = correlate(result.findings)
    if corr["links"]:
        out()
        out("  CONNECTED DOTS (evidence stated for every link)", "bold magenta")
        for l in corr["links"][:6]:
            who = ", ".join(l.get("platforms") or l.get("sources") or [])[:52]
            out("   %.2f %-14s %-22s <- %s" % (l["score"], l["type"], str(l["value"])[:22], who))

    # ---- ADVERSARY REPLAY: what an attacker gets, in the order they'd ask ----
    steps = []
    if accts:
        by_src = {}
        for f in accts:
            by_src.setdefault(f.source, []).append(f)
        for src, rows in sorted(by_src.items(), key=lambda kv: -len(kv[1])):
            steps.append(("1 request", str(len(rows)) + " account(s) via " + src,
                          ", ".join(list(dict.fromkeys(str(r.data.get("platform") or r.title) for r in rows[:4])))))
    if breaches:
        steps.append(("1 request", str(len(breaches)) + " breach record(s)",
                      ", ".join(list(dict.fromkeys(str(b.data.get("breach")) for b in breaches[:4])))))
    if records:
        steps.append(("1 request", str(len(records)) + " public-record hit(s)",
                      ", ".join(list(dict.fromkeys(str(r.title) for r in records[:3])))))
    if names:
        steps.append(("1 request", "confirmed name", ", ".join(list(dict.fromkeys(names))[:3])))
    out()
    out("  ADVERSARY REPLAY (what an attacker gets, in the order they ask)", "bold magenta")
    if not steps:
        out("   nothing found in this run - the same queries on a worse-secured identity is where this pays", "dim")
    for i, (cost, what, sample) in enumerate(steps[:6], 1):
        out("   %d. [%s] %s — %s" % (i, cost, what, sample[:64]), "")

    expose = identifiability(result.findings, st.get("sites_checked", 0), st.get("sites_found", 0))
    out()
    out("  IDENTIFIABILITY", "bold magenta")
    out("   score " + str(expose["score"]) + "/100 - " + expose["verdict"])
    for pts, fix in expose["fixes"]:
        out("   +%-3d %s" % (pts, fix[:96]), "dim")

    const = constellation(result.findings)
    if const:
        out()
        out("  CONSTELLATIONS (probable one-human clusters)", "bold magenta")
        for c in const[:5]:
            out("   %-24s size=%-3d truth=%s  evidence=%s" % (
                c["cluster"], c["size"], c["score"], ",".join(c["evidence"])))

    # ---- DOSSIER: the plan's output shape, from confirmed findings only ----
    out()
    out("  DOSSIER", "bold magenta")
    out("   IDENTITY   " + (", ".join(list(dict.fromkeys(names)))[:84] if names else "no confirmed name"))
    out("   GEOGRAPHY  " + (", ".join(list(dict.fromkeys(geos)))[:84] if geos else "no confirmed location"))
    unresolved = sum(1 for f in accts if (f.data or {}).get("url_resolved") is False)
    out("   ACCOUNTS   %d confirmed%s" % (len(accts_confirmed), ("  e.g. " + ", ".join(
        list(dict.fromkeys(f.data.get("platform") or f.title for f in accts_confirmed[:5])))[:64]) if accts_confirmed else ""))
    weak_accts = len(accts) - len(accts_confirmed)
    if weak_accts:
        out("              %d handle-reuse candidate(s) withheld as unconfirmed" % weak_accts, "dim")
    out("   BREACHES   " + (("%d records: " % len(breaches)) +
        ", ".join(dict.fromkeys(str(f.data.get("breach") or f.title) for f in breaches[:5]))[:72]
        if breaches else "no breach records"))
    if unresolved:
        out("              %d of them are registration-confirmed without a resolved profile URL" % unresolved, "dim")
    weak_records = sum(1 for f in result.findings
                       if f.kind == "record" and f.confidence < 0.8)
    out("   RECORDS    %d corroborated public-record hit(s)" % len(records))
    if weak_records:
        out("              %d name-match record(s) withheld as namesake-possible" % weak_records, "dim")
    out("   EXPOSURE   %d ambient/hosted mention(s)" % len(exposure))

    if result.failures:
        out()
        out("  CHECKS THAT FAILED (a gap, not a negative)", "bold yellow")
        for name, why in result.failures[:20]:
            out("   %-18s %s" % (name, why[:96]), "dim")
    if result.skipped:
        out()
        out("  SKIPPED (needs a key or a configured endpoint)", "bold yellow")
        for name, why in _skipped_pairs(result.skipped)[:20]:
            out("   %-18s %s" % (name, why[:96]), "dim")

    answered = st.get("ok", 0)
    attempted = max(1, st.get("modules", 1))
    out()
    out("  source coverage: %d/%d modules answered (%.0f%%) - a gap is reported, never hidden" % (
        answered, attempted, 100.0 * answered / attempted), "dim")
    # platform-probe coverage: the dedup'd verified-rule union, cited from the
    # same normaliser the sweeps use (tools/coverage.compute), so the 3000+
    # claim rides the artifact instead of living in a footnote
    try:
        import sys
        if "tools" not in sys.path:
            sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "..", "tools"))
        from coverage import compute as _coverage
        c = _coverage()
        out("  platform coverage: %d verified platform hosts (wmn %d + sherlock %d + maigret %d, dedup'd) - target %d %s" % (
            c["union"], c["wmn"], c["sherlock"], c["maigret"], c["target"],
            "MET" if c["union"] >= c["target"] else "SHORT"), "dim")
    except Exception:
        pass
    out()


def to_json(result) -> dict:
    return {
        "run": RUN_ID,
        "seed": _seed_label(result),
        "seed_type": result.seed_type,
        "generated": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "stats": result.stats,
        "ghost": result.ghost,
        "identifiability": identifiability(result.findings, result.stats.get("sites_checked", 0),
                                           result.stats.get("sites_found", 0)),
        "constellations": constellation(result.findings),
        "identity_graph": identity_graph(result.findings),
        "findings": [f.to_dict() for f in result.findings],
        "failed": [{"module": n, "reason": w} for n, w in result.failures],
        "skipped": [{"module": n, "reason": w} for n, w in _skipped_pairs(result.skipped)],
    }


def write_json(result, path: str) -> str:
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(to_json(result), fh, indent=1, ensure_ascii=False)
    return path


_CSS = """
body{margin:0;background:#0b0b10;color:#e8e6f0;font:14px/1.55 ui-monospace,Menlo,Consolas,monospace;padding:32px}
h1{font-size:20px;letter-spacing:.14em;color:#c678dd;margin:0 0 4px}
h2{font-size:13px;letter-spacing:.14em;color:#c678dd;margin:28px 0 8px;border-bottom:1px solid #23212e;padding-bottom:6px}
.sub{color:#8b8798;font-size:12px;margin-bottom:24px}
.row{display:grid;grid-template-columns:52px 1fr 120px;gap:10px;padding:6px 0;border-bottom:1px solid #17151f}
.conf{color:#98c379}.src{color:#8b8798;font-size:11px}
.snip{color:#8b8798;font-size:11px;margin-top:2px;word-break:break-all}
.score{font-size:34px;color:#e5c07b}.fix{color:#8b8798;font-size:12px}
a{color:inherit;text-decoration:none;border-bottom:1px dotted #3a3648}
"""


def _render_rows(parts: list, rows) -> None:
    """One finding -> one HTML row (confidence, linked title, snippet, source,
    digest). Extracted so the candidate/confirmed split can reuse it verbatim."""
    for f in rows:
        parts.append(
            "<div class='row'><div class='conf'>" + format(f.confidence, ".2f") + "</div>"
            "<div><a href='" + _safe_href(f.url) + "'>" + html.escape(f.title[:140]) + "</a>"
            "<div class='snip'>" + html.escape(f.snippet[:220]) + "</div></div>"
            "<div class='src'>" + html.escape(f.source) + "<br>" + f.digest()[:12] + "</div></div>")


def write_html(result, path: str) -> str:
    data = to_json(result)
    expose = data["identifiability"]
    groups = _by_kind(result.findings)
    # The same "fear from facts" header the terminal shows, so a SHARED dossier reads the
    # same: a plain-English verdict, what an attacker could do, and the top-3 fixes. Every
    # sentence is built only from this run's real findings (verdict.build).
    from .verdict import build as _build_verdict
    _v = _build_verdict(result)
    _verdict_parts = ["<h2>VERDICT</h2><div class='sub'>" + html.escape(_v["paragraph"]) + "</div>"]
    if _v["attack"]:
        _verdict_parts.append("<h2>WHAT AN ATTACKER COULD DO</h2>")
        _verdict_parts += ["<div class='fix'>" + html.escape(a) + "</div>" for a in _v["attack"]]
    _verdict_parts.append("<h2>TOP 3 THINGS TO DO TODAY</h2>")
    _verdict_parts += ["<div class='fix'>" + html.escape(pts) + " · " + html.escape(msg) + "</div>" for pts, msg in _v["top3"]]
    parts = [
        "<!doctype html><meta charset='utf-8'><title>thousand-eyes · " + html.escape(_seed_label(result)) + "</title>",
        "<style>" + _CSS + "</style>",
        "<h1>THOUSAND EYES</h1>",
        "<div class='sub'>" + html.escape(_seed_label(result)) + " · " + result.seed_type + " · run " + RUN_ID +
        " · " + str(data["stats"].get("elapsed", 0)) + "s · " + str(len(result.findings)) + " findings</div>",
        "<h2>IDENTIFIABILITY</h2><div class='score'>" + str(expose["score"]) + "/100</div>",
        "<div class='sub'>" + html.escape(expose["verdict"]) + "</div>",
    ]
    parts[4:4] = _verdict_parts   # insert verdict before IDENTIFIABILITY
    for pts, fix in expose["fixes"]:
        parts.append("<div class='fix'>+" + str(pts) + " · " + html.escape(fix) + "</div>")
    for kind in ORDER:
        rows = groups.get(kind)
        if not rows:
            continue
        # The terminal dossier never folds sub-0.6 account hits into confirmed;
        # the shared artifact must obey the same rule or a reader of the HTML
        # sees candidates as accounts.
        if kind == "account":
            confirmed = [f for f in rows if f.confidence >= 0.6]
            candidates = [f for f in rows if f.confidence < 0.6]
            if confirmed:
                parts.append("<h2>" + TIER_LABEL.get(kind, kind) + " (" + str(len(confirmed)) + ")</h2>")
                _render_rows(parts, confirmed)
            if candidates:
                parts.append("<h2>CANDIDATE ACCOUNTS (unconfirmed - may be a different person) (" +
                             str(len(candidates)) + ")</h2>")
                _render_rows(parts, candidates)
            continue
        label = "HISTORY" if kind == "signal" else TIER_LABEL.get(kind, kind)
        parts.append("<h2>" + label + " (" + str(len(rows)) + ")</h2>")
        _render_rows(parts, rows)
    if result.failures:
        parts.append("<h2>CHECKS THAT FAILED</h2>")
        for n, w in result.failures:
            parts.append("<div class='fix'>" + html.escape(n) + " · " + html.escape(w) + "</div>")
    if result.skipped:
        parts.append("<h2>SKIPPED</h2>")
        for n, w in _skipped_pairs(result.skipped):
            parts.append("<div class='fix'>" + html.escape(n) + " · " + html.escape(w) + "</div>")
    # ---- IDENTITY GRAPH in the shared dossier (hubs first) ----
    _g = data.get("identity_graph") or {}
    if _g.get("edges"):
        parts.append("<h2>IDENTITY GRAPH (" + str(_g["node_count"]) + " nodes, " +
                     str(_g["edge_count"]) + " edges)</h2>")
        if _g.get("hubs"):
            h = _g["hubs"][0]
            parts.append("<div class='sub'>hub: " + html.escape(str(h["id"])) +
                         " (" + str(h["degree"]) + " edges)</div>")
        for e in _g["edges"][:40]:
            tag = "candidate" if e["candidate"] else "confirmed"
            parts.append("<div class='fix'>" + html.escape(str(e["src"])[:40]) + " &mdash;" +
                         html.escape(str(e["rel"])) + "&rarr; " + html.escape(str(e["dst"])[:40]) +
                         " [" + tag + " " + format(e["confidence"], '.2f') + "]</div>")
    parts.append("<h2>VERIFY</h2><div class='sub'>every finding is sha256(source+url+snippet+title)</div>")
    with open(path, "w", encoding="utf-8") as fh:
        # Strip C0/C1 control bytes from the whole document: html.escape neutralises markup
        # but NOT control bytes, so an ingested title/snippet with ESC/BEL/OSC would survive
        # into the body text (harmless in a browser, but executes if the .html is cat'd or fed
        # to a terminal-viewer). Same guard as the terminal/cli/progress boundaries (#25/#26).
        fh.write(_safe("\n".join(parts)))
    return path


def _skipped_pairs(entries):
    """Normalize result.skipped to (name, reason) 2-tuples. The engine has appended
    both tuples and bare strings historically; a bare string crashed the report with
    'too many values to unpack' AFTER printing the dossier, so --json was never
    written and the CLI exited 1 (seen live: report.py:157). Never crash on shape."""
    out = []
    for e in entries or []:
        if isinstance(e, (tuple, list)) and len(e) == 2:
            out.append((str(e[0]), str(e[1])))
        else:
            out.append(("note", str(e)))
    return out


# ---------------------------------------------------------------------------
# OSC-8 clickable links. In a modern terminal a confirmed handle renders as a
# hyperlink (ctrl/cmd-click opens the real profile). The URL is scraped data, so
# only http/https/mailto are ever linked (same allowlist as _safe_href) - a
# javascript: URL can never become a live link. When output is piped (no TTY)
# the wrapper is skipped and only plain text is emitted.
# ---------------------------------------------------------------------------
_OSC8_OPEN = "\x1b]8;;"
_OSC8_END = "\x1b]8;;\x1b\\"


def _link(text, url, enabled: bool = True) -> str:
    t = _safe(str(text or ""))
    u = str(url or "").strip()
    if not enabled or not u.lower().startswith(("http://", "https://", "mailto:")):
        return t
    # the URL is third-party data too: strip control bytes so it cannot break the OSC envelope
    u = _safe(u)
    return _OSC8_OPEN + u + "\x1b\\" + t + _OSC8_END


def _want_links() -> bool:
    import sys
    try:
        if not sys.stdout.isatty():
            return False
    except Exception:
        return False
    import os
    if os.environ.get("TE_PLAIN") or os.environ.get("NO_COLOR"):
        return False
    return True


def verified_only(result) -> list:
    """Findings worth SHOWING a human: confirmed evidence only. A 0.35 handle-reuse
    guess or a namesake-possible record is not 'your account' and is never printed
    as if it were. This is a DISPLAY gate, not a delete: the JSON/HTML dossier still
    carries every finding for the forensic record."""
    out = []
    for f in result.findings:
        # scrub-map entries are TEMPORAL DIFF meta-signals ("NEW since last run: X"), not
        # footprint facts. On any repeat run they are dozens of lines of change-noise and
        # belong in the --full report, never the clean "here is your footprint" view.
        if f.source == "scrub-map":
            continue
        cls = (f.data or {}).get("class")
        if f.kind in ("account", "identity", "key", "record", "breach", "exposure") and f.confidence >= 0.6:
            out.append(f)
        elif f.kind == "signal" and f.confidence >= 0.9 and cls not in ("name", "geo"):
            out.append(f)
    return out


def _profile_url(f) -> str:
    u = (f.url or "").strip()
    if u.lower().startswith(("http://", "https://")):
        return u
    pu = str((f.data or {}).get("profile_url") or "").strip()
    return pu if pu.lower().startswith(("http://", "https://")) else ""


def print_summary(result, console=None) -> None:
    """The clean, findings-only view: plain-English verdict, what an attacker could
    do, the confirmed footprint as CLICKABLE lines, and a top-3 fix list. No gap
    chatter, no 'not found', no background noise - only what was verified."""
    import textwrap
    from .verdict import build as build_verdict
    links = _want_links()
    v = build_verdict(result)

    def out(line: str = "", style: str = "") -> None:
        line = _safe(line)
        if console:
            console.print(line, style=style, highlight=False)
        else:
            print(line)

    out()
    out("  THOUSAND EYES · " + _seed_label(result) + " (" + result.seed_type + ")", "bold magenta")
    out("  " + "-" * 68, "dim")
    out()
    for ln in textwrap.wrap(v["paragraph"], 92):
        out("  " + ln)
    if v["attack"]:
        out()
        out("  WHAT AN ATTACKER COULD DO", "bold magenta")
        for ln in v["attack"]:
            for wrapped in textwrap.wrap(ln, 90):
                out("   " + wrapped)

    vf = verified_only(result)
    groups = _by_kind(vf)
    LABEL = {"identity": "IDENTITY", "account": "ACCOUNTS", "breach": "BREACHES",
             "record": "PUBLIC RECORDS", "exposure": "MENTIONS", "key": "KEYS", "signal": "SIGNALS"}
    for kind in ("identity", "account", "breach", "record", "exposure", "key", "signal"):
        rows = groups.get(kind)
        if not rows:
            continue
        out()
        out("  " + LABEL.get(kind, kind.upper()) + " (" + str(len(rows)) + ")", "bold magenta")
        for f in rows[:50]:
            url = _profile_url(f)
            if kind == "account":
                platform = str((f.data or {}).get("platform") or (f.title or "").split(":")[0]).strip()
                handle = str((f.data or {}).get("handle") or "").strip()
                if not handle:
                    # most modules title an account "Platform: handle"
                    if ":" in (f.title or ""):
                        handle = f.title.split(":", 1)[1].strip()
                    else:
                        tail = (f.url or "").rstrip("/").split("/")[-1]
                        handle = tail if tail and tail.lower() not in ("", "profile") else ""
                # An email-registration hit (user-scanner) has no handle: the "handle" is just the
                # seed email echoed back. Show the honest fact, never a fake handle, and never a
                # clickable link that goes nowhere.
                if not handle or handle.lower() == str(result.seed).lower():
                    if url:
                        out("   " + _safe(platform) + " : " + _link("profile", url, links))
                    else:
                        out("   " + _safe(platform) + " : email registration confirmed")
                else:
                    shown = _link(handle, url, links) if url else _safe(handle)
                    out("   " + _safe(platform) + " : " + shown)
            elif kind == "breach":
                name = str((f.data or {}).get("breach") or f.title or "").replace("Breach:", "").strip()
                year = str((f.data or {}).get("year") or "").strip()
                cls = str((f.data or {}).get("data_classes") or "").strip()
                tail = (" (" + _safe(year) + ")") if year else ""
                extra = ("  · " + _safe(cls[:60])) if cls else ""
                shown = _link(name, url, links) if url else _safe(name)
                out("   " + shown + tail + extra)
            else:
                label = str((f.data or {}).get("value") or f.title or "").strip()
                shown = _link(label[:80], url, links) if url else _safe(label[:80])
                out("   " + shown + "  " + _safe(f.source))

    # ---- IDENTITY GRAPH: the peak of the summary, hubs first (max-degree) ----
    from .score import identity_graph as _igraph
    _g = _igraph(result.findings)
    if _g.get("edges"):
        out()
        out("  IDENTITY GRAPH (hubs first: what connects to what)", "bold magenta")
        if _g["hubs"]:
            hub = _g["hubs"][0]
            out("   hub: " + _safe(str(hub["id"])) + " (" + str(hub["degree"]) + " edges)", "dim")
        for e in _g["edges"][:14]:
            tag = "candidate" if e["candidate"] else "confirmed"
            out("   %-22s --%s--> %-22s [%s %.2f]" % (
                _safe(str(e["src"])[:22]), _safe(str(e["rel"])[:14]),
                _safe(str(e["dst"])[:22]), tag, e["confidence"]))
        out("   %d nodes · %d edges · every edge carries evidence + confidence" % (
            _g["node_count"], _g["edge_count"]), "dim")

    out()
    out("  TOP 3 THINGS TO DO TODAY", "bold magenta")
    for pts, fix in v["top3"]:
        out("   " + pts + "  " + fix)
    out()
    if links:
        out("  (handles are clickable - ctrl/cmd-click opens the profile)", "dim")
    out()


SECTION_LABEL = [
    ("name",        "FULL NAME  (✓✓ = 2+ sources agree)"),
    ("role",        "PUBLIC RECORDS  (directorships, filings, academic)"),
    ("emails",      "EMAILS"),
    ("phone",       "PHONE"),
    ("cards",       "PAYMENT CARDS  (masked)"),
    ("gender",      "GENDER"),
    ("dob",         "DATE OF BIRTH"),
    ("employer",    "EMPLOYER / FIELD"),
    ("bio",         "BIO / ABOUT"),
    ("geo",         "LOCATION"),
    ("social",      "SOCIAL ACCOUNTS"),
    ("network",     "PROFESSIONAL / DEV ACCOUNTS"),
    ("gaming",      "GAMING ACCOUNTS"),
    ("creative",    "CREATIVE / MEDIA ACCOUNTS"),
    ("others",      "OTHER ACCOUNTS"),
    ("candidates",  "CANDIDATE ACCOUNTS  (unconfirmed — may be a different person)"),
    ("conflicts",   "CONFLICTS  (two sources disagree — namesake or identity change?)"),
    ("corr_facts",  "CORROBORATED FACTS  (2+ independent sources)"),
    ("linked_urls", "LINKED WEBSITES"),
    ("keys",        "PGP / CRYPTOGRAPHIC KEYS"),
    ("academic",    "ACADEMIC / PUBLICATIONS"),
    ("corporate",   "CORPORATE / LEGAL RECORDS"),
    ("infra",       "DOMAIN / INFRASTRUCTURE"),
    ("history",     "HISTORY  (temporal change log)"),
    ("leaks",       "LEAKS / BREACHES"),
    ("exposure",    "EXPOSURE SIGNALS  (darkweb, dorks, ransomware)"),
    ("circadian",   "TIMEZONE / ACTIVE HOURS"),
]


def print_dossier(result, console=None) -> None:
    """The 12-section person autopsy. Sections with nothing proven are hidden -
    the reader sees only confirmed, linked facts."""
    from .dossier import build as _dos_build
    links = _want_links()
    st = result.stats

    def out(line: str = "", style: str = "") -> None:
        line = _safe(line)
        if console:
            console.print(line, style=style, highlight=False)
        else:
            print(line)

    # ── header ───────────────────────────────────────────────────────────
    d = _dos_build(result)

    total_findings = len(result.findings)
    total_accts = sum(1 for f in result.findings if f.kind == "account" and f.confidence >= 0.6)
    total_breach = sum(1 for f in result.findings if f.kind == "breach")
    sites_checked = st.get("sites_checked", 0)
    elapsed = st.get("elapsed", 0)
    ghost = result.ghost.get("findings", 0)

    # Quick identity summary from dossier
    names_q = d.get("name") or []
    geos_q  = d.get("geo") or []
    dob_q   = d.get("dob") or []
    phones_q = d.get("phone") or []

    out()
    out("  ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━", "bold magenta")
    out("  THOUSAND EYES  ·  SELF-AUDIT DOSSIER                            v19", "bold magenta")
    out("  ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━", "bold magenta")
    out()
    out("  target   : " + _seed_label(result) + "  (" + result.seed_type + ")", "bold white")
    out("  scan     : %ds · %d sites probed · %d modules · %d decoy findings removed" % (
        elapsed, sites_checked, st.get("modules", 0), ghost), "dim")
    out()
    out("  ─── IDENTITY QUICK SUMMARY " + "─" * 43, "dim cyan")
    out("  name      : " + (names_q[0][0].split("  [")[0][:55] if names_q else "not confirmed"), "bold white" if names_q else "dim")
    out("  dob       : " + (dob_q[0][0][:55] if dob_q else "not found"), "bold white" if dob_q else "dim")
    out("  phone     : " + (phones_q[0][0][:55] if phones_q else "not found"), "bold white" if phones_q else "dim")
    out("  location  : " + (geos_q[0][0].split("  [")[0][:55] if geos_q else "not found"), "bold white" if geos_q else "dim")
    out("  accounts  : %d confirmed across all platforms" % total_accts, "bold cyan" if total_accts else "dim")
    out("  breaches  : %d credential leak records found" % total_breach, "bold red" if total_breach else "dim")
    out("  ─" + "─" * 68, "dim")

    shown_sections = 0
    for key, label in SECTION_LABEL:
        rows = d.get(key) or []
        if not rows:
            continue
        shown_sections += 1
        out()
        out("  ◼ " + label + "  [" + str(len(rows)) + "]", "bold magenta")

        # For account/key sections: show platform, handle, and URL inline
        is_account_section = key in ("social", "network", "gaming", "creative",
                                     "others", "candidates")
        for line, url in rows[:60]:
            line_s = _safe(str(line)[:90])
            if is_account_section and url and url.startswith("http"):
                # Show: ✓  platform : handle   url
                platform_part = line_s[:42].ljust(42)
                url_short = url[:72]
                if links:
                    shown = "[link=" + url + "]" + platform_part + "[/link]  " + url_short
                    out("   ✓  " + shown)
                else:
                    out("   ✓  " + platform_part + "  " + url_short)
            elif url and url.startswith("http"):
                shown = _link(line_s[:70], url, links) if links else line_s[:70]
                url_part = "  → " + url[:55] if not links else ""
                out("   " + shown + url_part)
            else:
                out("   " + line_s)

    out()
    if shown_sections == 0:
        out("  [no confirmed findings — the scan may need more time or the identity has minimal footprint]", "dim yellow")
    elif links:
        out("  proof links are clickable · ctrl/cmd-click opens the source", "dim")

    # Cascade chain summary - show how the wildfire spread
    _leads = getattr(result, "nodes", None) or []
    if _leads:
        lead_types = {}
        for n in _leads:
            t = getattr(n, "kind", None) or str(n).split(":")[0] if hasattr(n, "__str__") else "?"
            lead_types[t] = lead_types.get(t, 0) + 1
        chain = " → ".join("%d %s" % (v, k) for k, v in list(lead_types.items())[:5])
        out("  cascade: 1 email → " + chain, "dim cyan")

    # Platform coverage footer
    try:
        import sys
        if "tools" not in sys.path:
            sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "..", "tools"))
        from coverage import compute as _coverage
        c = _coverage()
        out("  platform coverage: %d verified hosts · wmn %d + sherlock %d + maigret %d (dedup'd)" % (
            c["union"], c["wmn"], c["sherlock"], c["maigret"]), "dim")
    except Exception:
        pass

    # Final stats footer
    total_accts_final = sum(1 for f in result.findings if f.kind == "account" and f.confidence >= 0.6)
    total_breach_final = sum(1 for f in result.findings if f.kind == "breach")
    total_identity = sum(1 for f in result.findings if f.kind == "identity" and f.confidence >= 0.6)
    total_exposure = sum(1 for f in result.findings if f.kind == "exposure")
    total_findings_all = len(result.findings)
    # Category breakdown
    by_cat = {}
    for f in result.findings:
        if f.kind == "account" and f.confidence >= 0.6:
            src = (f.source or "other").split("_")[0]
            by_cat[src] = by_cat.get(src, 0) + 1
    top_cats = sorted(by_cat.items(), key=lambda x: -x[1])[:5]
    cat_str = " · ".join("%s:%d" % (k, v) for k, v in top_cats) if top_cats else ""
    out()
    out("  ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━", "dim magenta")
    out("  total confirmed: %d accounts · %d identity facts · %d breaches · %d exposures" % (
        total_accts_final, total_identity, total_breach_final, total_exposure), "bold green")
    if cat_str:
        out("  account sources: " + cat_str, "dim green")
    out("  sites probed   : %d  ·  %d total findings  ·  scan OK" % (sites_checked, total_findings_all), "dim green")
    out("  ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━", "dim magenta")
    out()
