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
        self.requests = 0
        self.cached = 0
        self.started = time.time()
        self.stage = "starting"

    def module_done(self, name: str, elapsed: float, n_findings: int, status: str) -> None:
        self.done += 1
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
    w = 32
    filled = int(w * stats.done / max(1, stats.total))
    bar = "█" * filled + "░" * (w - filled)
    elapsed = fmt(stats.elapsed())
    eta_str = fmt(stats.eta()) if stats.done > 0 else "..."
    t = Table.grid(padding=(0, 1))
    t.add_row(Text.from_markup(
        "[bold cyan]" + bar + "[/]  "
        "[bold white]" + format(stats.percent(), ".0f") + "%[/]  "
        "[dim]" + str(stats.done) + "/" + str(stats.total) + " modules[/]  "
        "[bold green]+" + str(stats.findings) + " found[/]  "
        "[yellow]⏱ " + elapsed + "[/]"
        "  [dim]eta " + eta_str + "[/]"
        "  [dim]" + str(stats.requests) + " req[/]"))
    if last:
        t.add_row(Text.from_markup("  [dim italic]▶ " + last[:160] + "[/]"))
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
