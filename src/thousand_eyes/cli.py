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
    p.add_argument("--save", dest="save_dir", default="",
                   help="write the whole dossier to DIR as .txt and .json")
    p.add_argument("--include-adult", dest="include_adult", action="store_true",
                   help="also report adult platforms, which are left out by default")
    p.add_argument("--html", dest="html_path", default="")
    p.add_argument("--url-log", default="")
    p.add_argument("--full", action="store_true", help="verbose grouped report instead of the clean summary")
    p.add_argument("--dossier", action="store_true",
                   help="the 12-section structured person autopsy (confirmed facts only, silent where unproven)")
    # v2 is the default: it is the engine with the graph, the four lanes and the estimate,
    # and on the same address and budget it prints what classic prints. Classic stays
    # available for one more release so a surprising result can be compared against it.
    p.add_argument("--engine", default="v2", choices=("classic", "v2"),
                   help="which engine runs the investigation (v2 is the graph-driven one, "
                        "and the default; classic is kept for comparison")
    p.add_argument("--no-banner", action="store_true")
    p.add_argument("--no-ghost", action="store_true")
    p.add_argument("--quiet", action="store_true")
    p.add_argument("--verify", metavar="LEDGER", default="",
                   help="recompute the sha256 of every finding in a ledger file")
    p.add_argument("--version", action="version", version="thousand-eyes " + __version__)
    return p


def _run_and_exit(coro) -> int:
    """Run to completion, then leave without waiting for abandoned name lookups.

    asyncio.run() waits for the default executor before it returns, and a sweep that the
    budget stops leaves DNS lookups in flight in that executor. Measured on a real address:
    the dossier was finished at 82.5s and the process did not exit until 96-100s - every
    second of it after the person had already read their results. That work is abandoned by
    definition (the run is over), so the CLI flushes and leaves instead of sitting there.
    """
    loop = asyncio.new_event_loop()
    try:
        asyncio.set_event_loop(loop)
        code = loop.run_until_complete(coro)
    finally:
        try:
            loop.close()
        finally:
            asyncio.set_event_loop(None)
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.flush()
        except Exception:
            pass
    os._exit(int(code or 0))


async def _run_dossier(args, seed: str, budget: float) -> int:
    """The dossier path: the same run and the same object the interface renders.

    The scripted command used to take a different road to a different report, so the tool
    printed an older scan for `thousand-eyes someone@example.com` while the interface
    printed the dossier. One input, one dossier.
    """
    import json as _json

    from .dossier_model import render_text, save as save_dossier
    if getattr(args, "engine", "v2") == "v2":
        from .core.run import investigate as run_email
    else:
        from .pipeline import run_email

    dossier = await run_email(seed, budget=budget,
                              include_adult=bool(getattr(args, "include_adult", False)))
    print(render_text(dossier))
    if getattr(args, "save_dir", None):
        paths = save_dossier(dossier, args.save_dir)
        _say("  saved  -> " + paths["text"] + "  and  " + paths["json"], "dim")
    if getattr(args, "json_path", ""):
        with open(args.json_path, "w") as fh:
            _json.dump(dossier.to_dict(), fh, indent=1)
        _say("  json  -> " + os.path.abspath(args.json_path), "dim")
    return 0


async def _run(args, seed: str, seed_type: str) -> int:
    # An address always takes the dossier path. It used to take the v1 scan path unless a
    # dossier flag was passed, so `thousand-eyes someone@example.com` and the interactive
    # interface printed different reports for the same input. One input, one dossier; the
    # old scan route is no longer reachable for an address at all.
    if seed_type == "email":
        # 120s is his number: the whole footprint, dossier on screen by 110.
        budget = args.budget or (45.0 if args.quick else 240.0 if args.deep else 120.0)
        return await _run_dossier(args, seed, budget)
    budget = args.budget or (45.0 if args.quick else 900.0 if args.deep else 180.0)
    eng = Engine(budget=budget, quiet=args.quiet, tor=args.tor, url_log=args.url_log,
                 only=[m.strip() for m in args.only.split(",") if m.strip()] or None,
                 ghost=not args.no_ghost)
    result = await eng.run(seed, seed_type)
    if args.dossier:
        print_dossier(result, console)
    elif args.full:
        print_report(result, console)
    else:
        print_summary(result, console)
    if getattr(args, "save_dir", None):
        from .dossier_model import Dossier, save as save_dossier
        if not isinstance(result, Dossier):
            # The scan-report path and the dossier pipeline are different runs; writing a
            # report as if it were a dossier would invent sections. Say so instead.
            _say("  --save needs a dossier run: this run produced a scan report, so nothing"
                 " was written", "red")
        else:
            paths = save_dossier(result, args.save_dir)
            _say("  saved  -> " + paths["text"] + "  and  " + paths["json"], "dim")
    if args.json_path:
        write_json(result, args.json_path)
        _say("  json  -> " + os.path.abspath(args.json_path), "dim")
    if args.html_path:
        write_html(result, args.html_path)
        _say("  html  -> " + os.path.abspath(args.html_path), "dim")
    return 0


def _read_password():
    """Read a password without ever taking it from argv.

    Hidden prompt on a terminal. When stdin is a pipe (CI, a test, `echo pw | tool --password`)
    read one line from it instead: getpass raises termios.error and dies with a traceback on a
    box with no TTY (defect #44, found by running the arm with stdin redirected). Returns None
    when there is nothing to read, so the caller prints one plain sentence instead of a stack.
    """
    if not sys.stdin.isatty():
        line = sys.stdin.readline()
        if not line:
            _say("  --password needs a terminal for the hidden prompt, or the password on stdin:"
                 "  echo 'pw' | thousand-eyes --password", "red")
            return None
        return line.rstrip("\r\n")
    import getpass
    try:
        return getpass.getpass("\n  password (hidden, only a SHA-1 prefix leaves this box) \u25b8 ")
    except Exception:
        _say("  could not open the hidden prompt here. Pipe it instead:"
             "  echo 'pw' | thousand-eyes --password", "red")
        return None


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
    if args.password:
        seed = _read_password()
        if seed is None:
            return 2
        if not seed:
            _say("  no password given. bye.", "dim")
            return 1
        seed_type = "password"
    else:
        seed = args.seed
        if not seed:
            # No seed, no password, a real terminal: this is the interactive product.
            # The interface is a separate layer, so a broken or absent TUI must not stop
            # the tool - it falls back to the plain prompt with one plain sentence.
            try:
                from .tui import run as run_tui
                return run_tui(None)
            except ImportError:
                _say("  the interactive interface is not installed; enter a seed instead.", "dim")
            except Exception as exc:
                _say("  the interface could not start (" + type(exc).__name__ +
                     "); enter a seed instead.", "yellow")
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
    _say("\n  auditing " + _shown + " as " + seed_type + "\n", "bold")
    try:
        return _run_and_exit(_run(args, seed, seed_type))
    except KeyboardInterrupt:
        _say("\n  interrupted", "yellow")
        return 130


if __name__ == "__main__":
    raise SystemExit(main())
