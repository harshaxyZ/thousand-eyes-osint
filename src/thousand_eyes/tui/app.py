"""The interactive interface: one email in, one dossier out.

Nothing here decides what is true. The app collects a seed, asks the runner for a
Dossier, draws the run while it happens, and renders what came back. Every fact
on screen came out of the Dossier.

Exit is clean by construction: the progress view lives in a context manager that
always restores the cursor, Ctrl-C is caught and turned into a quiet line and
status 130, and the terminal is never left in an alternate screen because the
interface never enters one.
"""

from __future__ import annotations

import asyncio
import os
import sys
import time

from . import pager, render, report, theme
from .model import Progress, fmt_duration
from .theme import QUIET
from .runner import NotWired, resolve

PROMPT = "an email"
FOOTNOTE = "two independent sources, or it is not shown"


# ---------------------------------------------------------------------------
# The views
# ---------------------------------------------------------------------------

def _console(caps):
    """A console only when the terminal can render one; None means plain text."""
    if caps.plain:
        return None
    try:
        from rich.console import Console
        return Console(highlight=False, width=caps.width, soft_wrap=False,
                       color_system="truecolor", force_terminal=True)
    except Exception:
        return None


def title_lines(caps) -> list:
    if caps.plain:
        return ["", "THOUSAND EYES - evidence-only self audit",
                "-" * min(46, caps.width), "",
                "One email. What can be proved about the person who owns it.", ""]
    return ["", "THOUSAND EYES", "evidence-only self audit", "", "",
            "─" * min(46, caps.width), "",
            "One email. What can be proved about the",
            "person who owns it.", ""]


def show_title(console, caps) -> None:
    lines = title_lines(caps)
    if console is None:
        print("\n".join(lines))
        return
    from rich.text import Text
    for i, line in enumerate(lines):
        if line.strip() in ("THOUSAND EYES",):
            console.print(Text("   " + line, style="bold " + theme.ACCENT))
        elif line.strip() == "evidence-only self audit":
            console.print(Text("   " + line, style=theme.QUIET))
        elif line.startswith("─"):
            console.print(Text("   " + line, style=theme.QUIET))
        elif line.strip():
            console.print(Text("   " + line, style=theme.BODY))
        else:
            console.print("")


def progress_view(progress: Progress, caps):
    """The running view: what is happening, what has finished, how long is left."""
    if caps.plain:
        return _progress_plain(progress, caps)

    from rich.console import Group
    from rich.padding import Padding
    from rich.text import Text

    bar_w = max(16, min(34, caps.width - 46))
    filled = int(round(bar_w * progress.percent() / 100.0))

    line = Text()
    line.append("█" * filled, style=theme.ACCENT)
    line.append("░" * (bar_w - filled), style=QUIET)
    line.append("  ")
    line.append("%3.0f%%" % progress.percent(), style="bold " + theme.BODY)
    if progress.total and not progress.finished:
        line.append("   %d/%d arms" % (progress.done, progress.total), style=theme.QUIET)
    eta = progress.eta()
    if eta is not None:
        line.append("   eta " + fmt_duration(eta), style=theme.QUIET)
    elif not progress.finished:
        line.append("   eta estimating", style=theme.QUIET)

    if progress.finished:
        # the run is over: one line of record, then the dossier gets the screen
        done = Text(str(progress.done) + " arms", style=theme.BODY)
        done.append("   " + str(progress.findings) + " findings", style=QUIET)
        done.append("   " + fmt_duration(progress.elapsed()), style=QUIET)
        return Padding(Group(Text(""), line, done, Text("")), (0, 0, 0, 3))

    rows = [Text(""), line, Text("")]
    if progress.current and not progress.finished:
        t = Text("running   ", style=theme.QUIET)
        t.append(progress.current[:max(10, caps.width - 14)], style=theme.BODY)
        rows.append(t)
    if progress.stalled():
        # a bar that has not moved is not the same as a bar that is working
        t = Text("waiting   ", style=theme.QUIET)
        t.append("still on " + (progress.current or "the current arm")[:max(10, caps.width - 30)]
                 + " for " + fmt_duration(progress.idle()), style=theme.ALERT)
        rows.append(t)
    found = Text("found     ", style=theme.QUIET)
    found.append(str(progress.findings), style=theme.BODY)
    found.append("   elapsed " + fmt_duration(progress.elapsed()), style=theme.QUIET)
    rows.append(found)

    recent = [w for w in progress.workers if w.status != "running"][-5:]
    if recent:
        rows.append(Text(""))
        rows.append(Text("recent", style=theme.QUIET))
        for w in recent:
            t = Text(" " + w.mark.ljust(5), style=theme.QUIET)
            t.append(w.name[:28].ljust(30), style=theme.BODY)
            t.append(str(w.found) if w.found else "", style=theme.QUIET)
            rows.append(t)
    rows.append(Text(""))
    return Padding(Group(*rows), (0, 0, 0, 3))


def _progress_plain(progress: Progress, caps) -> str:
    eta = progress.eta()
    bits = ["[%d/%d]" % (progress.done, progress.total) if progress.total else "[%d]" % progress.done,
            "%3.0f%%" % progress.percent()]
    if eta is not None:
        bits.append("eta " + fmt_duration(eta))
    elif not progress.finished:
        bits.append("eta estimating")
    if progress.current and not progress.finished:
        bits.append(progress.current[:60])
    if progress.findings:
        bits.append(str(progress.findings) + " found")
    if progress.stalled():
        bits.append("still on " + (progress.current or "current arm")[:40]
                    + " for " + fmt_duration(progress.idle()))
    return "  " + "  ".join(bits)


# ---------------------------------------------------------------------------
# The run
# ---------------------------------------------------------------------------

async def _drive(seed: str, progress: Progress, runner, caps, console) -> object:
    """Run the scan under a live view. The view never blocks the scan."""
    if console is None:
        return await _drive_plain(seed, progress, runner)

    from rich.live import Live
    live = Live(progress_view(progress, caps), console=console,
                refresh_per_second=12, transient=False, vertical_overflow="visible")
    live.start()
    try:
        task = asyncio.ensure_future(runner(seed, progress))
        while not task.done():
            await asyncio.sleep(0.12)
            live.update(progress_view(progress, caps))
        live.update(progress_view(progress, caps))
        return await task
    finally:
        live.stop()
        try:
            console.show_cursor(True)
        except Exception:
            pass


async def _drive_plain(seed: str, progress: Progress, runner) -> object:
    """No tty, or no colour: one line at a time, no cursor tricks, no escape codes."""
    task = asyncio.ensure_future(runner(seed, progress))
    last = None
    while not task.done():
        await asyncio.sleep(0.25)
        line = _progress_plain(progress, None)
        if line != last:
            print(line, flush=True)
            last = line
    return await task


def read_seed(console, caps) -> str:
    """One question, asked once."""
    if console is None:
        sys.stdout.write(PROMPT + ": ")
        sys.stdout.flush()
        try:
            return (sys.stdin.readline() or "").strip()
        except KeyboardInterrupt:
            raise
    from rich.text import Text
    console.print(Text("   " + FOOTNOTE, style=theme.QUIET))
    console.print("")
    try:
        value = input("   " + PROMPT + "  ▸ ")
    except EOFError:
        return ""
    return value.strip()


def run(seed: str | None = None, *, caps=None, runner=None, sample: bool = False,
        budget: float = 120.0, engine: str = "v2", show_progress: bool = True) -> int:
    """Open the interface. Returns a process exit status."""
    caps = caps or theme.detect()
    console = _console(caps)
    runner = runner or (lambda s, p: resolve(s, p, sample=sample, budget=budget,
                                             engine=engine))

    try:
        typed = seed is None
        if typed:
            show_title(console, caps)
            seed = read_seed(console, caps)
        if not seed:
            _quiet(console, "no email given")
            return 1

        progress = Progress()
        if not typed and show_progress:
            # the prompt line already shows what was typed; only say it when it came
            # from the command line and the user has not seen it on screen yet
            if console is not None:
                from rich.text import Text
                console.print(Text("   " + seed, style=theme.BODY))
            else:
                print("")
                print("auditing " + seed)

        if show_progress:
            dossier = asyncio.run(_drive(seed, progress, runner, caps, console))
        else:
            # nothing is running: a progress view here would be theatre
            dossier = asyncio.run(runner(seed, progress))
        _render_dossier(dossier, caps, console)
        return 0
    except KeyboardInterrupt:
        _restore(console)
        _quiet(console, "interrupted")
        return 130
    except NotWired as exc:
        _restore(console)
        _quiet(console, "nothing to render yet: " + str(exc))
        return 3
    except Exception as exc:  # a bug in the run must not cost the user their terminal
        _restore(console)
        _quiet(console, "the run stopped: " + type(exc).__name__ + ": " + str(exc)[:200])
        return 4
    finally:
        _restore(console)


def _render_dossier(dossier, caps, console) -> None:
    doc = render.build(dossier, width=caps.width, plain=caps.plain)
    if console is None:
        sys.stdout.write(render.to_plain(doc))
        sys.stdout.flush()
        return
    items = render.to_rich_lines(doc)
    # A report far too long for the window is not read on it: write it out and
    # show the top. A report a screen or two long is paged, so the reader starts
    # at the cover instead of at the middle.
    if pager.long(len(items), caps) and _long_dossier(dossier, doc, caps, console):
        return
    if pager.needed(len(items), caps) and pager.show(console, items, caps):
        try:
            console.show_cursor(True)
        except Exception:
            pass
        return
    from rich.console import Group

    console.print(Group(*items))
    try:
        console.show_cursor(True)
    except Exception:
        pass


def _long_dossier(dossier, doc, caps, console, folder: str = "") -> bool:
    """Too long to read on screen: keep it, show the top, say where the rest is.

    Returns False when the file could not be written, so the caller falls back to
    paging rather than dropping findings off the end of the screen.
    """
    from rich.console import Group

    written = report.write(dossier, doc, folder or os.getcwd())
    if not written.get("txt"):
        return False

    lines = doc.lines
    cut = next((i for i, ln in enumerate(lines)
                if ln.kind in ("closing_title", "closing")), len(lines))
    body, closing = lines[:cut], lines[cut:]

    per = pager.rows(caps)
    head = body[:max(8, per - 8)]     # leave room for the closing block below it
    shown = sum(1 for ln in head if ln.kind == "item")
    total = sum(1 for ln in lines if ln.kind == "item")

    console.print(Group(*render.to_rich_lines(render.sub(doc, head))))
    note = render.add_file_note(
        render.sub(doc, closing),
        max(0, total - shown),
        os.path.basename(written["txt"]),
        os.path.basename(written["json"]) if written.get("json") else "",
        os.path.basename(written["earlier"]) if written.get("earlier") else "",
    )
    console.print(Group(*render.to_rich_lines(note)))
    return True


def _restore(console) -> None:
    """Leave the terminal the way we found it."""
    if console is None:
        return
    try:
        console.show_cursor(True)
    except Exception:
        pass


def _quiet(console, text: str) -> None:
    if console is None:
        print(text, file=sys.stderr)
        return
    from rich.text import Text
    console.print(Text("   " + text, style=theme.QUIET))
