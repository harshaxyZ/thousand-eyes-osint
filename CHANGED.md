# tui full files - state as of 8:35pm Dec 10

Base: ref `instinct` (8b4e4a3), files fetched one by one with get-file-content.

## What the branch already had
Branch tui/ = my delta1 + delta2 exactly. Diffing every branch file against mine
showed only trailing-newline differences: the merge changed nothing in my files
and broke no guarantee.

The branch does NOT have delta3 or delta4. Checked three ways:
- `src/thousand_eyes/tui/loader.py` returns HTTP 404 at ref instinct
- no file under tui/ contains "from_json" or "from-json"
- branch render.py is 288 lines, no `marker`/`pad` fields, no `_url_chunks`,
  no `_shared_proofs`, no dagger, no cover header

So the branch has 8 files under tui/, not 9. The ninth is loader.py, which
delta3 introduced and which never landed. These full files restore it.

## What these files add on top of the branch
delta3 (loader + unlinked markers), delta4 (dagger marker, cover header,
proof total moved to the footer), delta5 (the closing block).

render.py
- `DocLine.marker` / `.pad`: one non-numeric marker per line with no public
  link (dagger in colour, `*` in plain), right-aligned into a column
- the marker's explanation printed once, at the foot, never repeated
- `URL_BREAKS` / `_url_chunks`: a url that does not fit continues at `& ? # / =`,
  byte-identical, never ellipsized or decoded
- `SHARED_PROOF_THRESHOLD` / `_shared_proofs`: a url under more than five
  findings is printed under every one of them and named once in the footer
- cover header: title / seed / "N sections · M findings"; the section heading
  carries its own count; proof totals and leads held back moved to the footer
- `_add_closing` + kinds `closing_title` / `closing`: the closing block
- `_wrap_text`: the closing block wraps at spaces so narrow plain output fits

loader.py (new)
- `dossier_from_dict`: a saved `Dossier.to_dict()` back into a Dossier. It reads
  sections/lines/proofs/note/leads_held and nothing else; `counts.conflicts` is
  a number, not a list, so no conflict is invented from it

__main__.py
- `--from-json PATH`: renders a saved dossier through `run()` with
  `show_progress=False`, because nothing ran

app.py
- `run(..., show_progress=True)`: the progress view is skipped when a dossier
  is loaded rather than computed

model.py, runner.py, theme.py, __init__.py: unchanged from the branch apart
from the trailing newline.

tests/test_tui_render.py, tests/test_tui_app.py: supersets of the branch
versions. 61 tests pass.

## The closing block
Computed only from the page above it: the number of findings printed, how many
of those carry a public link, and the leads the dossier held back. Three lines
on the real dossier, two on a nearly-empty one, none at all when nothing is on
the page. No advice, no risk score, no claim the page does not support.

    what this adds up to
    ----------------------------------------
    17 findings, all from the one address on the cover.
    2 carry a public link; 15 do not.
    35 more leads were held back, unproved.
