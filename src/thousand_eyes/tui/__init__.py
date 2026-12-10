"""The interactive interface.

`thousand-eyes` with no arguments opens this: a title, one prompt for an email,
the run drawn while it happens, then the dossier. Everything it shows comes out
of a `Dossier`; see `render` for the rule that keeps it that way.

    from .tui import run
    run()                  # prompt for the email
    run("a@b.com")         # already have one
"""

from __future__ import annotations

from .app import run

__all__ = ["run"]
