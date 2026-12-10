# tui full files - state as of 8:40pm Dec 10

Base: ref `instinct` (8b4e4a3), files fetched one by one with get-file-content.
Drop-in: 10 files under src/thousand_eyes/tui/ plus both tests.

## What the branch already had
Branch tui/ = my delta1 + delta2 exactly. Diffing every branch file against mine
showed only trailing-newline differences: the merge changed nothing in my files
and broke no guarantee.

The branch does NOT have delta3 or delta4. Checked three ways:
- `src/thousand_eyes/tui/loader.py` returns HTTP 404 at ref instinct
- no file under tui/ contains "from_json" or "from-json"
- branch render.py is 288 lines, no `marker`/`pad` fields, no `_url_chunks`,
  no `_shared_proofs`, no dagger, no cover header

So the branch has 8 files under tui/. These files restore delta3 and delta4 and
add delta5 (closing block), delta6 (pager) and delta7 (long reports to a file).

## What these files add on top of the branch

render.py
- `DocLine.marker` / `.pad`: one non-numeric marker per line with no public
  link (dagger in colour, `*` in plain), right-aligned into a column
- the marker's explanation printed once, at the foot, never repeated
- `URL_BREAKS` / `_url_chunks`: a url that does not fit continues at `& ? # / =`,
  byte-identical, never ellipsized or decoded
- `SHARED_PROOF_THRESHOLD` / `_shared_proofs`: a url under more than five
  findings is printed under every one of them and named once in the footer
- cover header: title / seed / "N sections . M findings"; the section heading
  carries its own count
- `_add_closing` + kinds `closing_title` / `closing`: the closing block
- `_wrap_text`: the closing block wraps at spaces so narrow plain output fits
- the footer no longer repeats a proof total; the closing block carries the
  link count and says what it counts
- `to_rich_lines(doc)`: one renderable per line, so the pager can cut the page
- `sub(doc, lines)`: the same page settings around a slice
- `add_file_note(doc, more, txt, js, earlier)`: where the rest of a long
  report is, in the closing block's own voice

pager.py (new)
- `needed(total, caps)`: true only for a real terminal too short for the
  document. A pipe, a dumb terminal, NO_COLOR and a narrow window keep the
  single-print path.
- `long(total, caps)`: true past MAX_PAGES = 3 screens. Three screens is two
  presses past the first one - still a report you read. Four is where pressing
  space stops being reading and a file wins.
- `show()`: one screen at a time, foot says "page 1 of 2  space: more  b: back
  q: quit" and "end of report" on the last. cbreak, never raw, so Ctrl-C still
  raises KeyboardInterrupt; q returns 0, Ctrl-C returns 130, cursor restored.

report.py (new)
- `paths(seed)`: `subject12345-at-gmail.com.txt` and `.json` beside the run.
  Predictable from the address alone, no help needed. An earlier run of the same
  address is never overwritten: the next free name is `-2`, and the screen says
  where the earlier file is.
- `write(dossier, doc)`: the full plain report and the dossier JSON, which
  `--from-json` reads straight back.

loader.py (new)
- `dossier_from_dict`: a saved `Dossier.to_dict()` back into a Dossier. It reads
  sections/lines/proofs/note/leads_held and nothing else; `counts.conflicts` is
  a number, not a list, so no conflict is invented from it

__main__.py
- `--from-json PATH`: renders a saved dossier through `run()` with
  `show_progress=False`, because nothing ran

app.py
- `run(..., show_progress=True)`: the progress view is skipped for a loaded
  dossier
- `_render_dossier`: a short report prints whole, a two-or-three-screen report
  pages, a report past three screens is written to a file and summarised
- `_long_dossier`: writes the file, prints the cover and the first screen, then
  the closing block and one line saying how many findings are missing and which
  file has them. Falls back to paging if the file cannot be written, rather than
  dropping findings off the end.

model.py, runner.py, theme.py, __init__.py: unchanged from the branch apart
from the trailing newline.

tests/test_tui_render.py, tests/test_tui_app.py: supersets of the branch
versions. 73 tests pass.

## The closing block
Computed only from the page above it: the number of findings printed, how many
of those carry a public link, and the leads the dossier held back. Three lines
on the real dossier, two on a nearly-empty one, none at all when nothing is on
the page. Singular is singular: one finding gets "It can be opened and checked."
No advice, no risk score, no claim the page does not support.

    what this adds up to
    ----------------------------------------
    17 findings, all from the one address on the cover.
    2 carry a public link; 15 do not.
    35 more leads were held back, unproved.
