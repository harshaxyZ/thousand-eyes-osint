"""`python -m thousand_eyes.tui` - the interface, without going through the CLI.

Flags here are for the interface itself, not for the tool: --sample draws a
hand-made dossier so the layout can be seen without a live run, --plain forces
the plain render, --seed skips the prompt.
"""

from __future__ import annotations

import argparse
import sys

from . import theme
from .app import run


def main(argv=None) -> int:
    p = argparse.ArgumentParser(prog="thousand-eyes.tui", add_help=True)
    p.add_argument("--seed", default=None, help="email to audit (skips the prompt)")
    p.add_argument("--sample", nargs="?", const="full", default=None,
                   choices=["full", "thin", "long"],
                   help="draw a hand-made dossier (full, or thin for the two-line real shape)")
    p.add_argument("--plain", action="store_true", help="plain text, no colour")
    p.add_argument("--width", type=int, default=0, help="override the width in columns")
    p.add_argument("--from-json", default="", metavar="PATH",
                   help="render a dossier saved with Dossier.to_dict()")
    p.add_argument("--budget", type=float, default=180.0)
    args = p.parse_args(argv)

    caps = theme.detect(columns=args.width or None)
    if args.plain:
        caps = theme.Caps(width=caps.width, height=caps.height, color=False,
                          interactive=caps.interactive, tty=False)
    if args.from_json:
        import json

        from .loader import dossier_from_dict

        with open(args.from_json, "r", encoding="utf-8") as fh:
            dossier = dossier_from_dict(json.load(fh))

        async def _loaded(seed, progress):
            progress.total = 1
            progress.advance(0)
            progress.finished = True
            return dossier

        return run(args.seed or dossier.seed_email, caps=caps, runner=_loaded,
                   show_progress=False)

    return run(args.seed, caps=caps, sample=args.sample, budget=args.budget)


if __name__ == "__main__":
    sys.exit(main())
