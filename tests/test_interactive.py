"""End-to-end smoke test of the interactive path: banner -> prompt -> audit.

Runs under a pty so the prompt behaves exactly as it does in a terminal. This is
the only test that proves the first thing a user experiences actually works.
"""
import os
import pty
import select
import sys
import time

import pytest

pytestmark = pytest.mark.skipif(sys.platform.startswith("win"), reason="pty is POSIX-only")


def test_prompt_accepts_an_email_and_starts_the_audit(tmp_path):
    env_seed = "zzq998877nonexistent4412@zzqq-nowhere9988.invalid"
    cmd = [sys.executable, "-m", "thousand_eyes.cli", "--no-banner", "--budget", "25",
           "--only", "gravatar"]
    pid, fd = pty.fork()
    if pid == 0:  # child
        os.environ["TERM"] = "xterm-256color"
        os.execvp(cmd[0], cmd)
    out = b""
    sent = False
    deadline = time.time() + 40
    while time.time() < deadline:
        r, _, _ = select.select([fd], [], [], 0.5)
        if not r:
            continue
        try:
            chunk = os.read(fd, 4096)
        except OSError:
            break
        if not chunk:
            break
        out += chunk
        if (b"input the email" in out or b"an email" in out) and not sent:
            os.write(fd, env_seed.encode() + b"\n")
            sent = True
        if b"THOUSAND EYES" in out and b"auditing" in out:
            break
    text = out.decode("utf-8", "replace")
    assert sent, "the prompt never appeared: " + text[:400]
    # the interactive interface prompts "an email"; the plain prompt says "input the email"
    assert ("auditing" in text or "THOUSAND EYES" in text), (
        "the run did not start after the email was entered: " + text[:400])
