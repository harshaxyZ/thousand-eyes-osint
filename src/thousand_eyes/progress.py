"""Live progress - stage-based TUI with per-sweep counters and real ETA.

Stage model:
  Stage 1  Email Intelligence   (breach, identity, email APIs)
  Stage 2  Platform Sweep       (wmn + sherlock + maigret, concurrent)
  Stage 3  Cascade              (name/handle leads -> records/accounts)
  Stage 4  Dorks & Dark Web     (search, ahmia, dorking)
"""

from __future__ import annotations

import re
import sys
import time
from dataclasses import dataclass, field
from typing import Dict

try:
    from rich.live import Live
    from rich.table import Table
    from rich.text import Text
    from rich.panel import Panel
    from rich.columns import Columns
    from rich.progress import Progress, BarColumn, TextColumn, SpinnerColumn, TimeRemainingColumn
    from rich.console import Console
    from rich.layout import Layout
    from rich.align import Align
    from rich.rule import Rule
    from rich.style import Style
    RICH = True
except Exception:
    RICH = False

_TERM_CTRL = re.compile(r"[\x00-\x08\x0b-\x1f\x7f\x80-\x9f]")


def _safe(text):
    return _TERM_CTRL.sub("", text) if isinstance(text, str) else text


STAGE_NAMES = {
    "email":    "Stage 1 · Email Intelligence",
    "sweep":    "Stage 2 · Platform Sweep",
    "cascade":  "Stage 3 · Cascade & Records",
    "dorks":    "Stage 4 · Dorks & Dark Web",
}
STAGE_ORDER = ["email", "sweep", "cascade", "dorks"]


@dataclass
class SweepCounter:
    name: str
    total: int = 0
    checked: int = 0
    found: int = 0
    done: bool = False

    def pct(self) -> float:
        return 100.0 * self.checked / max(1, self.total)


@dataclass
class Stats:
    total_modules: int = 1
    done: int = 0
    ok: int = 0
    failed: int = 0
    skipped: int = 0
    ghost: int = 0
    findings: int = 0
    requests: int = 0
    cached: int = 0
    started: float = field(default_factory=time.time)
    stage: str = "email"
    current_op: str = ""
    # per-sweep counters
    sweeps: Dict[str, SweepCounter] = field(default_factory=dict)
    # per-kind finding counts
    by_kind: Dict[str, int] = field(default_factory=dict)
    # leads discovered
    leads: list = field(default_factory=list)

    def __post_init__(self):
        self.total = max(1, self.total_modules)
        for s in ("wmn", "sherlock", "maigret"):
            self.sweeps[s] = SweepCounter(s)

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
        return 100.0 * self.done / max(1, self.total)

    def sites_checked(self) -> int:
        return sum(s.checked for s in self.sweeps.values())

    def sites_per_min(self) -> float:
        t = self.elapsed()
        sc = self.sites_checked()
        return (sc / t * 60.0) if t > 1.0 and sc > 0 else 0.0


def fmt(sec: float) -> str:
    sec = max(0, int(sec))
    return str(sec) + "s" if sec < 60 else str(sec // 60) + "m" + str(sec % 60).zfill(2) + "s"


def _bar(pct: float, width: int = 20, filled_char: str = "█", empty_char: str = "░") -> str:
    n = int(width * pct / 100.0)
    return filled_char * n + empty_char * (width - n)


def render(stats: Stats, last: str = ""):
    last = _safe(last)
    if not RICH:
        sc = stats.sites_checked()
        return Text("[%d/%d] %d sites · +%d found · %s" % (
            stats.done, stats.total, sc, stats.findings, last[:80]))

    lines = []

    # ── header ────────────────────────────────────────────────────────────
    op = _safe(stats.current_op or last)

    # ── stage indicators ──────────────────────────────────────────────────
    cur_stage_idx = STAGE_ORDER.index(stats.stage) if stats.stage in STAGE_ORDER else 0
    stage_lines = []
    for i, sk in enumerate(STAGE_ORDER):
        sname = STAGE_NAMES[sk]
        if i < cur_stage_idx:
            stage_lines.append(Text.from_markup("  [bold green]✓[/] [dim]" + sname + "[/]"))
        elif i == cur_stage_idx:
            pct = stats.percent() if sk != "sweep" else 0.0
            if sk == "sweep":
                total_sites = sum(s.total for s in stats.sweeps.values())
                checked_sites = stats.sites_checked()
                pct = 100.0 * checked_sites / max(1, total_sites)
            bar = _bar(pct, 18)
            stage_lines.append(Text.from_markup(
                "  [bold cyan]▶[/] [bold white]" + sname + "[/]  "
                "[cyan]" + bar + "[/]  [bold]" + format(pct, ".0f") + "%[/]"))
        else:
            stage_lines.append(Text.from_markup("  [dim]○[/] [dim]" + sname + "[/]"))

    # ── sweep sub-bars (only while in sweep stage) ────────────────────────
    sweep_lines = []
    if stats.stage == "sweep":
        for sname in ("wmn", "sherlock", "maigret"):
            sc = stats.sweeps.get(sname)
            if not sc or sc.total == 0:
                continue
            pct = sc.pct()
            bar = _bar(pct, 14)
            status = "[bold green]✓[/]" if sc.done else "[cyan]▶[/]"
            sweep_lines.append(Text.from_markup(
                "    " + status + " [dim]" + sname.ljust(10) + "[/]"
                "[cyan]" + bar + "[/]  "
                "[white]" + str(sc.checked) + "/" + str(sc.total) + "[/]"
                "  [green]+" + str(sc.found) + "[/]"))

    # ── live findings by kind ─────────────────────────────────────────────
    bk = stats.by_kind
    kind_parts = []
    for kind, label, color in (
        ("account",  "accounts",  "bold cyan"),
        ("breach",   "breaches",  "bold red"),
        ("identity", "identity",  "bold yellow"),
        ("exposure", "mentions",  "white"),
        ("record",   "records",   "white"),
    ):
        n = bk.get(kind, 0)
        if n:
            kind_parts.append("[" + color + "]+" + str(n) + " " + label + "[/]")

    # ── stats bar ─────────────────────────────────────────────────────────
    sc_total = stats.sites_checked()
    spm = stats.sites_per_min()
    eta_str = fmt(stats.eta()) if stats.done > 0 else "..."
    elapsed_str = fmt(stats.elapsed())

    t = Table.grid(padding=(0, 0))
    for ln in stage_lines:
        t.add_row(ln)
    for ln in sweep_lines:
        t.add_row(ln)

    # divider
    t.add_row(Text.from_markup("  [dim]" + "─" * 60 + "[/]"))

    # findings row
    if kind_parts:
        t.add_row(Text.from_markup("  " + "  ·  ".join(kind_parts)))
    else:
        t.add_row(Text.from_markup("  [dim]scanning...[/]"))

    # stats row
    t.add_row(Text.from_markup(
        "  [dim]⏱ " + elapsed_str + "  ·  "
        "eta " + eta_str + "  ·  "
        + str(sc_total) + " sites  ·  "
        + (format(spm, ".0f") + "/min  ·  " if spm > 0 else "")
        + str(stats.requests) + " req[/]"))

    # current op
    if op:
        t.add_row(Text.from_markup("  [dim italic]▶ " + op[:160] + "[/]"))

    return Panel(t, title="[bold magenta]THOUSAND EYES[/]  [dim]v19 · 239 modules · 12400+ platforms[/]",
                 border_style="bright_magenta", padding=(0, 1))


class Tracker:
    def __init__(self, stats: Stats, quiet: bool = False):
        self.stats = stats
        self.quiet = quiet or not sys.stdout.isatty()
        self.live = None

    def __enter__(self):
        if RICH and not self.quiet:
            self.live = Live(render(self.stats), refresh_per_second=6, transient=False)
            self.live.start()
        return self

    def __exit__(self, *exc):
        if self.live:
            self.live.update(render(self.stats, "complete"))
            self.live.stop()

    def update(self, op: str = "") -> None:
        op = _safe(op)
        self.stats.current_op = op
        if self.live:
            self.live.update(render(self.stats, op))
        elif not self.quiet:
            sc = self.stats.sites_checked()
            print("[%d/%d] %d sites · +%d found · %s" % (
                self.stats.done, self.stats.total, sc, self.stats.findings, op[:80]))

    def set_stage(self, stage: str) -> None:
        self.stats.stage = stage
        self.update("entering " + STAGE_NAMES.get(stage, stage))

    def add_finding_kind(self, kind: str, n: int = 1) -> None:
        self.stats.by_kind[kind] = self.stats.by_kind.get(kind, 0) + n

    def update_sweep(self, name: str, checked: int = 0, found: int = 0,
                     total: int = 0, done: bool = False) -> None:
        sc = self.stats.sweeps.get(name)
        if sc is None:
            self.stats.sweeps[name] = SweepCounter(name)
            sc = self.stats.sweeps[name]
        if total:
            sc.total = max(sc.total, total)
        sc.checked = min(sc.checked + checked, sc.total)
        sc.found += found
        sc.done = done or (sc.checked >= sc.total > 0)
        if self.live:
            self.live.update(render(self.stats, self.stats.current_op))

    def install_sweep_callback(self) -> None:
        """Register this tracker as the sweep progress target via contextvars."""
        from .models import _SWEEP_PROGRESS
        tracker = self

        def _cb(name: str, checked: int, found: int, total: int, done: bool = False):
            tracker.update_sweep(name, checked=checked, found=found,
                                 total=total, done=done)
            if found > 0 and tracker.stats.stage == "sweep":
                tracker.stats.by_kind["account"] = (
                    tracker.stats.by_kind.get("account", 0) + found)
            if tracker.live:
                tracker.live.update(render(tracker.stats, tracker.stats.current_op))

        _SWEEP_PROGRESS.set(_cb)
