"""Read a finished dossier one screen at a time.

A report taller than the window used to end with its first lines already gone:
at 100x30 the cover and the name were off-screen before the reader had seen
them. This pages the document instead. Nothing is dropped, nothing is
shortened, and the foot of each screen says where in the report it sits.

It engages only on a real terminal that is too short for the document. A pipe,
a dumb terminal, NO_COLOR and a narrow window all keep the single-print path,
because in those cases the reader is a file or a scrollback, not a person
looking at a fixed window.
"""

from __future__ import annotations

import os
import sys

FOOT = "page {page} of {pages}   space: more   b: back   q: quit"
# Past this many screens a pager stops being reading and becomes a space bar.
# Three is two presses past the first screen: still a report you read, not a file
# you keep. Four is where the file wins.
MAX_PAGES = 3
END = "end of report   b: back   q: quit"


def rows(caps) -> int:
    """How many lines of report fit, leaving one for the foot."""
    return max(6, int(getattr(caps, "height", 0) or 0) - 1)


def pages(total: int, per: int) -> int:
    return max(1, -(-total // max(1, per)))


def needed(total: int, caps) -> bool:
    """True only when a person is looking at a window too short for the page."""
    return (bool(getattr(caps, "interactive", False))
            and bool(getattr(caps, "tty", False))
            # plain output is a file, a dumb terminal or NO_COLOR: no clearing,
            # no cursor moves, so the document is printed whole instead
            and not bool(getattr(caps, "plain", False))
            and int(getattr(caps, "height", 0) or 0) > 0
            and total > rows(caps))


def long(total: int, caps) -> bool:
    """True when the document is too long to read on screen at all."""
    return needed(total, caps) and pages(total, rows(caps)) > MAX_PAGES


def _read_key() -> str:
    """One keypress, in cbreak so a stray escape cannot leave the terminal raw.

    Signals stay on, so Ctrl-C still arrives as KeyboardInterrupt and the app's
    existing handler restores the terminal.
    """
    import termios
    import tty as tty_mod

    fd = sys.stdin.fileno()
    old = termios.tcgetattr(fd)
    try:
        tty_mod.setcbreak(fd)
        ch = os.read(fd, 1)
        if ch == b"\x1b":
            # An arrow key is escape, bracket, letter. Anything else is a quit.
            import select

            rest = b""
            while len(rest) < 2 and select.select([fd], [], [], 0.02)[0]:
                rest += os.read(fd, 1)
            if rest in (b"[A", b"[D"):
                return "back"
            if rest in (b"[B", b"[C"):
                return "more"
            return "quit"
    finally:
        termios.tcsetattr(fd, termios.TCSADRAIN, old)

    if ch in (b" ", b"\r", b"\n", b"j", b"\x0e"):
        return "more"
    if ch in (b"b", b"k", b"\x10", b"\x7f", b"\x08"):
        return "back"
    return "quit" if ch in (b"q", b"\x04") else ""


def show(console, items, caps, read=_read_key) -> bool:
    """Page `items` (rich renderables, one per line). Returns True if it ran."""
    per = rows(caps)
    total = len(items)
    count = pages(total, per)
    page = 0
    try:
        from rich.text import Text

        from .theme import QUIET
    except Exception:  # no rich: nothing to page with, print everything
        return False

    while True:
        try:
            console.clear()
        except Exception:
            pass
        first = page * per
        for item in items[first:first + per]:
            console.print(item)
        if page + 1 < count:
            foot = FOOT.format(page=page + 1, pages=count)
        else:
            foot = END
        console.print(Text("  " + foot, style=QUIET))

        key = read()
        if key == "more" and page + 1 < count:
            page += 1
        elif key == "back" and page:
            page -= 1
        elif key in ("quit", "more", "back"):
            return True
