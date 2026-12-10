"""The app's contract: prompt, run, render, and leave the terminal clean.

The tests that matter here are the ones about honesty and exit: the estimate is
measured and says "estimating" until it can be measured, one arm is counted once,
and Ctrl-C ends the process with the cursor restored and no traceback printed at
a user who only wanted to stop.
"""

import fcntl
import os
import pty
import select
import struct
import sys
import termios
import time

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

import pytest

from thousand_eyes.dossier_model import Dossier, Line, Section
from thousand_eyes.tui import app, theme
from thousand_eyes.tui.model import Progress, fmt_duration
from thousand_eyes.tui.runner import NotWired

PLAIN = theme.Caps(width=100, height=30, color=False, interactive=True, tty=False)


def fixture_dossier():
    return Dossier(seed_email="subject@example.org", sections=[
        Section(1, "Who they are", [Line("Full name: Asha Rao",
                                         ["https://a.example/1", "https://b.example/1"])]),
        Section(9, "Accounts", [Line("GitHub: asha", ["https://github.com/asha"])]),
    ], leads_held=1)


async def _ok_runner(seed, progress):
    progress.total = 2
    progress.observe("gravatar", "ok", 2)
    progress.advance(2)
    progress.observe("github_user", "ok", 1)
    progress.advance(1)
    progress.finished = True
    return fixture_dossier()


# -- the clock ---------------------------------------------------------------

def test_no_estimate_before_the_first_arm_finishes():
    p = Progress()
    p.total = 68
    assert p.eta() is None          # not 0, not a guess


def test_estimate_is_measured_from_finished_arms():
    p = Progress()
    p.total = 10
    p.started -= 20.0               # 20s of work
    p.done = 4                      # 4 arms in
    assert p.eta() == pytest.approx(30.0, abs=1.0)


def test_estimate_disappears_when_the_run_is_done():
    p = Progress()
    p.total = 4
    p.done = 4
    p.finished = True
    assert p.eta() is None


def test_a_stalled_arm_is_reported_not_hidden():
    p = Progress()
    p.total = 20
    p.done = 3
    p.current = "wmn_sweep"
    assert p.stalled() is False
    p.last_change -= 90.0          # nothing has moved for a minute and a half
    assert p.stalled() is True
    line = app._progress_plain(p, None)
    assert "still on wmn_sweep" in line


def test_a_finished_run_is_never_reported_as_stalled():
    p = Progress()
    p.total = 4
    p.done = 4
    p.finished = True
    p.last_change -= 600.0
    assert p.stalled() is False


def test_percent_never_leaves_the_bar():
    p = Progress()
    p.total = 3
    p.done = 9
    assert p.percent() == 100.0


def test_one_arm_is_counted_once():
    p = Progress()
    p.total = 10
    p.observe("gravatar", "ok", 2)
    p.advance(2)
    p.observe("gravatar", "ok", 2)   # the same arm observed again
    assert p.done == 1
    assert p.findings == 2


def test_sync_does_not_double_count_with_advance():
    class Stats:
        done, total, findings, requests, stage = 7, 20, 12, 40, "seed"

    p = Progress()
    p.sync(Stats())
    p.observe("github_user", "ok", 1)   # an arm observed must not move the counters
    assert (p.done, p.total, p.findings) == (7, 20, 12)


@pytest.mark.parametrize("seconds,shown", [
    (0, "0s"), (9, "9s"), (59, "59s"), (60, "1m 00s"), (3661, "1h 01m"),
])
def test_durations_read_like_a_clock(seconds, shown):
    assert fmt_duration(seconds) == shown


# -- the flow ----------------------------------------------------------------

def test_run_renders_the_dossier_and_exits_zero(capsys):
    code = app.run("subject@example.org", caps=PLAIN, runner=_ok_runner)
    out = capsys.readouterr().out
    assert code == 0
    assert "THOUSAND EYES" in out
    assert "Full name: Asha Rao" in out
    assert "https://github.com/asha" in out
    assert "\x1b" not in out          # a piped terminal gets no escape codes


def test_run_without_a_seed_and_no_input_exits_cleanly(monkeypatch, capsys):
    monkeypatch.setattr(sys, "stdin", type("S", (), {"readline": lambda self: ""})())
    code = app.run(None, caps=PLAIN, runner=_ok_runner)
    assert code == 1
    assert "no email given" in capsys.readouterr().err


def test_ctrl_c_during_the_run_exits_130_without_a_traceback(capsys):
    async def interrupting(seed, progress):
        raise KeyboardInterrupt

    code = app.run("subject@example.org", caps=PLAIN, runner=interrupting)
    captured = capsys.readouterr()
    assert code == 130
    assert "interrupted" in captured.err
    assert "Traceback" not in captured.out + captured.err


def test_a_pipeline_that_is_not_wired_says_so_and_does_not_fake_a_report(capsys):
    async def unwired(seed, progress):
        raise NotWired("pipeline.run_email is not defined")

    code = app.run("subject@example.org", caps=PLAIN, runner=unwired)
    captured = capsys.readouterr()
    assert code == 3
    assert "nothing to render yet" in captured.err
    assert "DOSSIER" not in captured.out


def test_an_unexpected_failure_does_not_print_a_traceback(capsys):
    async def boom(seed, progress):
        raise ValueError("something broke")

    code = app.run("subject@example.org", caps=PLAIN, runner=boom)
    captured = capsys.readouterr()
    assert code == 4
    assert "Traceback" not in captured.out + captured.err
    assert "ValueError" in captured.err


# -- the real terminal -------------------------------------------------------

pytestmark_pty = pytest.mark.skipif(sys.platform.startswith("win"), reason="pty is POSIX-only")


@pytestmark_pty
def test_ctrl_c_at_the_prompt_restores_the_cursor_and_exits_130(tmp_path):
    cmd = [sys.executable, "-m", "thousand_eyes.tui", "--sample"]
    env = dict(os.environ)
    env["PYTHONPATH"] = os.path.join(os.path.dirname(__file__), "..", "src")
    env.pop("NO_COLOR", None)
    pid, fd = pty.fork()
    if pid == 0:                       # child
        os.environ.update(env)
        os.environ["TERM"] = "xterm-256color"
        os.execvp(cmd[0], cmd)
    # a real window size, so this exercises the colour path and not just the fallback
    fcntl.ioctl(fd, termios.TIOCSWINSZ, struct.pack("HHHH", 30, 100, 0, 0))
    out = b""
    sent = False
    deadline = time.time() + 30
    while time.time() < deadline:
        r, _, _ = select.select([fd], [], [], 0.3)
        if not r:
            continue
        try:
            chunk = os.read(fd, 4096)
        except OSError:
            break
        if not chunk:
            break
        out += chunk
        if b"an email" in out and not sent:
            os.write(fd, b"\x03")      # Ctrl-C at the prompt
            sent = True
    # read until the child is gone before closing: closing the master first would
    # hang the child up and make the exit status a SIGHUP instead of its own code
    while True:
        try:
            r, _, _ = select.select([fd], [], [], 2.0)
            if not r:
                break
            if not os.read(fd, 4096):
                break
        except OSError:
            break
    _, status = os.waitpid(pid, 0)
    try:
        os.close(fd)
    except OSError:
        pass
    text = out.decode("utf-8", "replace")
    assert sent, "the prompt never appeared: " + text[:400]
    assert os.waitstatus_to_exitcode(status) == 130, text[-600:]
    assert "Traceback" not in text
    assert "\x1b[?25h" in text          # the cursor was turned back on


@pytestmark_pty
def test_the_plain_flow_runs_end_to_end_over_a_pipe(tmp_path):
    import subprocess
    env = dict(os.environ)
    env["PYTHONPATH"] = os.path.join(os.path.dirname(__file__), "..", "src")
    env["NO_COLOR"] = "1"
    p = subprocess.run([sys.executable, "-m", "thousand_eyes.tui", "--sample"],
                       input=b"subject@example.org\n", capture_output=True, env=env, timeout=60)
    out = p.stdout.decode("utf-8", "replace")
    assert p.returncode == 0
    assert "THOUSAND EYES" in out
    assert "DOSSIER" in out
    assert "\x1b" not in out


# -- loading a saved dossier -------------------------------------------------

REAL_SHAPE = {
    "seed_email": "subject@example.org",
    "meta": {"elapsed": 49.7, "ledger": {"conflicts": ["account"]}},
    "counts": {"sections": 2, "lines": 3, "proof_links": 1, "leads_held": 35, "conflicts": 0},
    "sections": [
        {"number": 1, "title": "Who they are",
         "lines": [{"text": "Full name: Harsha N", "proofs": ["https://github.com/x"],
                    "note": "from a source tied to this email"}]},
        {"number": 9, "title": "Accounts",
         "lines": [{"text": "Account: Canva (registered with this email)", "proofs": [],
                    "note": "from a source tied to this email (no public link: local check)"},
                   {"text": "GitHub: harshaxyZ", "proofs": ["https://github.com/harshaxyZ"],
                    "note": ""}]},
    ],
}


def test_a_saved_dossier_loads_back_into_the_same_document():
    from thousand_eyes.tui.loader import dossier_from_dict

    d = dossier_from_dict(REAL_SHAPE)
    assert [s.number for s in d.sections] == [1, 9]
    assert d.leads_held == 35
    assert "local check" in d.sections[1].lines[0].note
    assert d.sections[1].lines[0].proofs == []
    # a conflict count is not a list of conflicts, so nothing is invented from it
    assert d.conflicts == []


def test_a_saved_dossier_renders_through_the_same_path(capsys):
    import json
    import tempfile

    from thousand_eyes.tui.loader import dossier_from_dict

    with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as fh:
        json.dump(REAL_SHAPE, fh)
        path = fh.name

    async def loaded(seed, progress):
        progress.total = 1
        progress.finished = True
        return dossier_from_dict(json.load(open(path)))

    code = app.run("subject@example.org", caps=PLAIN, runner=loaded)
    out = capsys.readouterr().out
    assert code == 0
    assert "1 of 2 with a public link" in out
    assert "https://github.com/harshaxyZ" in out
    assert "no public link: local check" in out


def test_a_report_too_long_to_page_becomes_a_file(tmp_path):
    import io

    from rich.console import Console

    from thousand_eyes.tui import render, report

    lines = [Line("Account: A%d (registered with this email)" % i) for i in range(1200)]
    d = Dossier(seed_email="subject12345@gmail.com")
    d.sections = [Section(9, "Accounts", lines)]
    doc = render.build(d, width=100, plain=False)
    console = Console(file=io.StringIO(), width=100, color_system=None,
                      force_terminal=False, highlight=False)

    caps = theme.Caps(width=100, height=30, color=True, interactive=True, tty=True)
    assert app._long_dossier(d, doc, caps, console, folder=str(tmp_path)) is True

    out = console.file.getvalue()
    assert "subject12345-at-gmail.com.txt" in out
    assert "the other " in out and "findings are in" in out
    assert "1200 findings, all from the one address on the cover." in out
    # the whole report is on disk, every finding of it
    text = open(tmp_path / "subject12345-at-gmail.com.txt").read()
    assert text.count("Account: A") == 1200
    assert "what this adds up to" in text
    assert report.paths("subject12345@gmail.com", str(tmp_path))[0].endswith("-2.txt")


def test_a_long_report_is_never_paged_and_a_short_one_never_written(tmp_path):
    from thousand_eyes.tui import pager

    caps = theme.Caps(width=100, height=30, color=True, interactive=True, tty=True)
    assert pager.long(pager.rows(caps) * 6, caps) is True
    assert pager.long(30, caps) is False
    assert list(tmp_path.iterdir()) == []
