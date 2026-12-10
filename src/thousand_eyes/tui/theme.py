"""Terminal capability and palette.

Nothing about a subject lives here. This module answers one question - what can
this terminal actually do - so every other module can ask it instead of guessing.
The three degradations the brief asks for all resolve here: a narrow window, a
dumb terminal, and a terminal with no colour (NO_COLOR, or stdout not a tty)
each land on the same plain-text renderer.
"""

from __future__ import annotations

import os
import shutil
import sys
from dataclasses import dataclass

# The palette. One accent, one body colour, everything else dim: a report is
# read for its facts, so the facts get the contrast and the chrome does not.
ACCENT = "#c9a227"     # muted gold - wordmark, section numbers
BODY = "#e8e2d4"       # warm ivory - the findings themselves
QUIET = "grey50"       # rules, proofs, counts
ALERT = "#b4543a"      # a conflict, and nothing else

# Layout thresholds, in columns.
WIDE = 92      # at or above: finding and proofs share one line
NARROW = 64    # below: plain text, no layout at all


@dataclass(frozen=True)
class Caps:
    """What the terminal on the other end can be trusted with."""

    width: int = 80
    height: int = 24
    color: bool = True       # ANSI styling may be emitted
    interactive: bool = True  # stdin is a terminal, so we may prompt
    tty: bool = True         # stdout is a terminal

    @property
    def plain(self) -> bool:
        """True when the output must be plain ASCII with no styling.

        A terminal that is not a tty gets this because its output is going into
        a file or a pipe, where escape codes are noise. NO_COLOR gets it because
        the user asked for it. A dumb terminal gets it because it has no idea
        what a cursor is. A narrow window gets it because a two-column layout
        at 52 columns is worse than a list.
        """
        return (not self.color) or (not self.tty) or self.width < NARROW

    @property
    def wide(self) -> bool:
        """True when a finding and its proofs can share a line."""
        return (not self.plain) and self.width >= WIDE


def _truthy_env(name: str) -> bool:
    return name in os.environ


def detect(stream=None, env=None, columns=None) -> Caps:
    """Read the terminal once, at startup. Never raises, never touches a socket."""
    env = os.environ if env is None else env
    stream = sys.stdout if stream is None else stream
    try:
        tty = bool(stream.isatty())
    except Exception:
        tty = False
    try:
        interactive = bool(sys.stdin.isatty())
    except Exception:
        interactive = False
    if columns is None:
        try:
            columns = shutil.get_terminal_size((80, 24)).columns
        except Exception:
            columns = 80
    term = str(env.get("TERM", "")).lower()
    dumb = term in ("dumb", "unknown") or _truthy_env("TE_TUI_PLAIN")
    # NO_COLOR is honoured for any value, including empty: the spec says presence
    # is the signal, and a user who exports it empty still means it.
    no_color = "NO_COLOR" in env
    color = tty and not dumb and not no_color
    height = 24
    try:
        height = shutil.get_terminal_size((80, 24)).lines
    except Exception:
        pass
    return Caps(width=max(20, int(columns)), height=max(8, int(height)),
                color=color, interactive=interactive, tty=tty)
