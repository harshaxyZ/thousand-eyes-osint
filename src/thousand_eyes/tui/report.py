"""Keep a long dossier as a file, next to where the run was started.

A report of thirty findings is read on the screen. A report of three thousand is
not: paging it is pressing space for ten minutes. So past a few screens the app
writes the whole thing out, prints the cover and the first screen, and says where
the rest is.

The file is named after the address the dossier is about, so the name is
predictable without reading any help: `subject12345-at-gmail.com.txt` and the
same name as `.json`, which `--from-json` can read straight back. An earlier run
of the same address is never overwritten; this one takes a number and the screen
says where the earlier file is.
"""

from __future__ import annotations

import json
import os
import re


def _slug(seed: str) -> str:
    s = (seed or "").strip().lower().replace("@", "-at-")
    s = re.sub(r"[^a-z0-9._-]+", "-", s)
    return s.strip("-.") or "dossier"


def paths(seed: str, folder: str = "") -> tuple:
    """(txt, json, earlier) - names that do not exist yet, and the one that did."""
    folder = folder or os.getcwd()
    stem = os.path.join(folder, _slug(seed))
    txt, js = stem + ".txt", stem + ".json"
    if not (os.path.exists(txt) or os.path.exists(js)):
        return txt, js, ""
    n = 2
    while True:
        cand = "%s-%d" % (stem, n)
        t2, j2 = cand + ".txt", cand + ".json"
        if not (os.path.exists(t2) or os.path.exists(j2)):
            return t2, j2, txt
        n += 1


def write(dossier, doc, folder: str = "") -> dict:
    """Write the report and its json. Returns the paths, or the reason it failed."""
    from . import render

    txt, js, earlier = paths(getattr(dossier, "seed_email", ""), folder)
    body = render.to_plain(doc)
    try:
        with open(txt, "w", encoding="utf-8") as fh:
            fh.write(body if body.endswith("\n") else body + "\n")
    except OSError as exc:
        return {"txt": "", "json": "", "earlier": earlier,
                "error": type(exc).__name__ + ": " + str(exc)}

    written_json = ""
    try:
        data = dossier.to_dict()
    except Exception:
        data = None
    if data is not None:
        try:
            with open(js, "w", encoding="utf-8") as fh:
                json.dump(data, fh, indent=2, ensure_ascii=False)
                fh.write("\n")
            written_json = js
        except OSError:
            written_json = ""
    return {"txt": txt, "json": written_json, "earlier": earlier, "error": ""}
