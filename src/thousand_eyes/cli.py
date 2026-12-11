"""thousand-eyes - the CLI."""

from __future__ import annotations

import re

import argparse
import asyncio
import os
import sys

from . import __version__
from .engine import Engine
from .report import print_dossier, print_report, print_summary, write_html, write_json

try:
    from rich.console import Console
    console = Console()
except Exception:
    console = None


_TERM_CTRL = re.compile(r"[\x00-\x08\x0b-\x1f\x7f\x80-\x9f]")


def _say(text: str, style: str = "") -> None:
    text = _TERM_CTRL.sub("", text) if isinstance(text, str) else text
    if console:
        console.print(text, style=style, highlight=False)
    else:
        print(text)


def detect(seed: str) -> str:
    s = seed.strip()
    import re as _re
    # a phone: optional +, then digits/spaces/dashes/parens, >=7 digits, no dot/at
    if _re.fullmatch(r"\+?[\d][\d\s().-]{5,}", s) and sum(c.isdigit() for c in s) >= 7 and "@" not in s:
        return "phone"
    if "@" in s and "." in s.split("@")[-1]:
        return "email"
    if s.startswith("http://") or s.startswith("https://"):
        return "handle"
    if s.count(".") == 1 and not s.startswith("."):
        return "domain"
    return "handle"


def banner_result() -> None:
    try:
        from .banner import show_banner
        show_banner(loops=1)
    except Exception as exc:
        _say("  ██ THOUSAND EYES ██", "bold magenta")
        _say("  (banner unavailable: " + type(exc).__name__ + " — pip install 'thousand-eyes[banner]')", "dim")


def prompt_seed() -> str:
    try:
        return input("\n  input the email ▸ ").strip()
    except (EOFError, KeyboardInterrupt):
        return ""


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="thousand-eyes",
                                description="Evidence-only OSINT self-audit. One seed in, your public footprint out.")
    p.add_argument("seed", nargs="?", help="email, handle, or domain")
    p.add_argument("--handle", action="store_true")
    p.add_argument("--domain", action="store_true")
    p.add_argument("--name", action="store_true")
    p.add_argument("--phone", action="store_true")
    p.add_argument("--password", action="store_true", help="check a password via k-anonymity (never uploaded)")
    p.add_argument("--quick", action="store_true")
    p.add_argument("--deep", action="store_true")
    p.add_argument("--budget", type=float, default=0)
    p.add_argument("--only", default="", help="comma-separated module names")
    p.add_argument("--tor", default="", metavar="SOCKS")
    p.add_argument("--json", dest="json_path", default="")
    p.add_argument("--html", dest="html_path", default="")
    p.add_argument("--url-log", default="")
    p.add_argument("--full", action="store_true", help="verbose grouped report instead of the clean summary")
    p.add_argument("--dossier", action="store_true",
                   help="the 12-section structured person autopsy (confirmed facts only, silent where unproven)")
    p.add_argument("--no-banner", action="store_true")
    p.add_argument("--no-ghost", action="store_true")
    p.add_argument("--quiet", action="store_true")
    p.add_argument("--verify", metavar="LEDGER", default="",
                   help="recompute the sha256 of every finding in a ledger file")
    p.add_argument("--version", action="version", version="thousand-eyes " + __version__)
    return p


async def _run(args, seed: str, seed_type: str) -> int:
    budget = args.budget or (45.0 if args.quick else 900.0 if args.deep else 300.0)
    eng = Engine(budget=budget, quiet=args.quiet, tor=args.tor, url_log=args.url_log,
                 only=[m.strip() for m in args.only.split(",") if m.strip()] or None,
                 ghost=not args.no_ghost)
    result = await eng.run(seed, seed_type)
    # Default to dossier for email seeds (the structured 12-section view)
    if args.dossier or (seed_type == "email" and not args.full):
        print_dossier(result, console)
    elif args.full:
        print_report(result, console)
    else:
        print_summary(result, console)
    if args.json_path:
        write_json(result, args.json_path)
        _say("  json  -> " + os.path.abspath(args.json_path), "dim")
    if args.html_path:
        write_html(result, args.html_path)
        _say("  html  -> " + os.path.abspath(args.html_path), "dim")
    # Final summary line
    st = result.stats
    _say("  ─" + "─" * 68, "dim")
    _say("  scan complete: %ds · %d modules · %d sites · %d findings · %d accounts" % (
        st.get("elapsed", 0), st.get("modules", 0),
        st.get("sites_checked", 0), st.get("findings", 0),
        sum(1 for f in result.findings if f.kind == "account" and f.confidence >= 0.6)),
        "bold green")
    return 0


def main(argv=None) -> int:
    args = build_parser().parse_args(argv)
    if args.verify:
        from .ledger import verify
        ok, bad, legacy, total = verify(args.verify)
        _say("  ledger " + args.verify)
        _say("  " + str(ok) + " verified · " + str(bad) + " tampered · " +
             str(legacy) + " legacy (pre-v2, not recomputable) · " + str(total) + " total",
             "green" if bad == 0 else "red")
        return 0 if bad == 0 else 1
    if not args.no_banner and sys.stdout.isatty():
        banner_result()
    # A password is NEVER taken from argv (it would land in shell history / process list).
    # --password always reads it from a hidden prompt.
    if args.password:
        import getpass
        seed = getpass.getpass("\n  password (hidden, only a SHA-1 prefix leaves this box) \u25b8 ")
        if not seed:
            _say("  no password given. bye.", "dim")
            return 1
        seed_type = "password"
    else:
        seed = args.seed
        if not seed:
            if not sys.stdin.isatty():
                _say("  no seed given. usage: thousand-eyes you@example.com", "red")
                return 2
            seed = prompt_seed()
        if not seed:
            _say("  no seed given. bye.", "dim")
            return 1
        seed_type = ("name" if args.name else "domain" if args.domain else
                     "phone" if args.phone else "handle" if args.handle else detect(seed))
    _shown = "<password redacted>" if seed_type == "password" else seed
    _budget = args.budget or (60.0 if args.quick else 1200.0 if args.deep else 420.0)
    _say("\n  THOUSAND EYES  ·  v19", "bold magenta")
    _say("  " + "─" * 68, "dim")
    _say("  target   : " + _shown + "  (" + seed_type + ")", "bold")
    _say("  budget   : " + str(int(_budget)) + "s  ·  cascade: depth 3  ·  12000+ platforms  ·  192 modules", "dim")
    _say("  " + "─" * 68, "dim")
    _say("")
    try:
        return asyncio.run(_run(args, seed, seed_type))
    except KeyboardInterrupt:
        _say("\n  interrupted", "yellow")
        return 130


if __name__ == "__main__":
    raise SystemExit(main())
