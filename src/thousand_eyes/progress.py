"""Live progress + honest ETA (measured, recomputed every tick)."""

from __future__ import annotations

import re
import sys
import time

try:
    from rich.live import Live
    from rich.table import Table
    from rich.text import Text
    RICH = True
except Exception:
    RICH = False


class Stats:
    def __init__(self, total_modules: int):
        self.total = max(1, total_modules)
        self.done = self.ok = self.failed = self.skipped = self.ghost = 0
        self.findings = 0
        # Module name -> best status across every arm that ran it. The tool has 60
        # modules but a cascading run executes them once per derived seed, so the raw
        # attempt count is not a module count. Reported separately (defect #43).
        self.by_name: dict[str, str] = {}
        self.requests = 0
        self.cached = 0
        self.started = time.time()
        self.stage = "starting"

    def module_done(self, name: str, elapsed: float, n_findings: int, status: str) -> None:
        self.done += 1
        if status != "ghost":
            base = name[:-6] if name.endswith("~ghost") else name
            rank = {"ok": 3, "skipped": 2, "error": 1}
            if rank.get(status, 0) > rank.get(self.by_name.get(base, ""), 0):
                self.by_name[base] = status
        self.findings += n_findings
        if status == "ok":
            self.ok += 1
        elif status == "ghost":
            self.ghost += 1
        elif status == "skipped":
            self.skipped += 1
        else:
            self.failed += 1

    def eta(self) -> float:
        if self.done == 0:
            return 0.0
        per = (time.time() - self.started) / self.done
        return max(0, self.total - self.done) * per

    def elapsed(self) -> float:
        return time.time() - self.started

    def percent(self) -> float:
        return 100.0 * self.done / self.total


def fmt(sec: float) -> str:
    sec = max(0, int(sec))
    return str(sec) + "s" if sec < 60 else str(sec // 60) + "m" + str(sec % 60).zfill(2) + "s"


_TERM_CTRL = re.compile(r"[\x00-\x08\x0b-\x1f\x7f\x80-\x9f]")


def _safe(text):
    # Terminal escape-injection guard (sibling of the print_report/#25 fix): the
    # progress line carries `last` = "lead " + cur_seed, and cur_seed can be a
    # third-party-derived string. Strip C0/C1 control bytes before they reach a TTY.
    return _TERM_CTRL.sub("", text) if isinstance(text, str) else text


def render(stats: Stats, last: str = ""):
    last = _safe(last)
    if not RICH:
        return Text("[" + str(stats.done) + "/" + str(stats.total) + "] " + last)
    w = 28
    filled = int(w * stats.done / stats.total)
    bar = "=" * filled + "." * (w - filled)
    t = Table.grid(padding=(0, 1))
    t.add_row(Text.from_markup(
        "[bold magenta]" + bar + "[/] [white]" + format(stats.percent(), ".1f") + "%[/]  "
        "[cyan]" + str(stats.done) + "/" + str(stats.total) + "[/] modules  "
        "[green]" + str(stats.findings) + "[/] findings  "
        "[yellow]eta " + fmt(stats.eta()) + "[/]  "
        "[dim]" + str(stats.requests) + " req · " + str(stats.cached) + " cached[/]"))
    if last:
        t.add_row(Text("  " + last[:150], style="dim"))
    return t


class Tracker:
    def __init__(self, stats: Stats, quiet: bool = False):
        self.stats = stats
        self.quiet = quiet or not sys.stdout.isatty()
        self.live = None

    def __enter__(self):
        if RICH and not self.quiet:
            self.live = Live(render(self.stats), refresh_per_second=8)
            self.live.start()
        return self

    def __exit__(self, *exc):
        if self.live:
            self.live.update(render(self.stats))
            self.live.stop()

    def update(self, last: str = "") -> None:
        last = _safe(last)
        if self.live:
            self.live.update(render(self.stats, last))
        elif not self.quiet:
            print("[%d/%d] %.0f%% eta %s · %d findings · %s" %
                  (self.stats.done, self.stats.total, self.stats.percent(),
                   fmt(self.stats.eta()), self.stats.findings, last[:90]))
