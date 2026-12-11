"""The scripted command and the interface must produce the same dossier."""
import asyncio
import json
from types import SimpleNamespace

from thousand_eyes import cli, pipeline
from thousand_eyes.dossier_model import Dossier, Line, Section


def _fake_dossier():
    return Dossier(seed_email="asha@example.com",
                   sections=[Section(number=1, title="Who they are",
                                     lines=[Line(text="Full name: Asha N",
                                                 proofs=["https://github.com/asha"])])])


def test_the_scripted_command_runs_the_pipeline_not_the_old_scan(monkeypatch, tmp_path, capsys):
    seen = {}

    async def fake_run_email(email, budget=90.0, deep=False, emit=None, on_progress=None,
                             include_adult=False):
        seen["email"] = email
        seen["budget"] = budget
        return _fake_dossier()

    monkeypatch.setattr(pipeline, "run_email", fake_run_email)
    args = SimpleNamespace(engine="classic", budget=30.0, quick=False, deep=False, dossier=True,
                           save_dir=str(tmp_path), json_path="", include_adult=False)
    rc = asyncio.run(cli._run(args, "asha@example.com", "email"))
    out = capsys.readouterr().out
    assert rc == 0 and seen["email"] == "asha@example.com"
    assert "Full name: Asha N" in out and "proof: https://github.com/asha" in out
    saved = json.load(open(tmp_path / "thousand-eyes-asha_example.com.json"))
    assert saved["counts"]["lines"] == 1


def test_a_bare_address_takes_the_dossier_path(monkeypatch, capsys):
    """The first thing anyone types is the address alone, with no flags at all."""
    seen = {}

    async def fake_run_email(email, budget=90.0, deep=False, emit=None, on_progress=None,
                             include_adult=False):
        seen["budget"] = budget
        return _fake_dossier()

    monkeypatch.setattr(pipeline, "run_email", fake_run_email)
    args = SimpleNamespace(engine="classic", budget=None, quick=False, deep=False, dossier=False,
                           save_dir="", json_path="", include_adult=False)
    rc = asyncio.run(cli._run(args, "asha@example.com", "email"))
    out = capsys.readouterr().out
    assert rc == 0 and "Full name: Asha N" in out
    # the same budget the interface uses, so both paths produce the same dossier
    assert seen["budget"] == 120.0


def test_the_interface_and_the_command_ask_for_the_same_run(monkeypatch):
    """Both paths must call the SAME engine with the same arguments.

    The interface used to run the old pipeline while the command ran the graph engine, so
    every improvement in the new engine was invisible at the one door most people use.
    """
    from thousand_eyes.core import run as core_run
    from thousand_eyes.tui import runner

    calls = []

    async def fake_investigate(email, budget=120.0, deep=False, emit=None, on_progress=None,
                               include_adult=False, **kwargs):
        calls.append(("investigate", email, budget))
        return _fake_dossier()

    monkeypatch.setattr(core_run, "investigate", fake_investigate)

    class P:
        current = ""
        total = 0

        def observe(self, *a, **k):
            pass

        def advance(self, *a, **k):
            pass

    asyncio.run(runner.resolve("asha@example.com", P()))

    args = SimpleNamespace(engine="v2", budget=None, quick=False, deep=False, dossier=False,
                           save_dir="", json_path="", include_adult=False)
    asyncio.run(cli._run(args, "asha@example.com", "email"))

    assert calls == [("investigate", "asha@example.com", 120.0),
                     ("investigate", "asha@example.com", 120.0)]
