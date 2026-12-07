# CLAUDE.md

A lightweight local utility that prints info cards and ID stickers for a home
library. LibraryThing is the catalog of record — this repo is not a database and
shouldn't become one. **Keep it lightweight**: resist adding dependencies, layers,
config or abstraction. The deliverable is ink on paper, so a change that looks fine
in a diff can still ruin a sheet of label stock.

## How to work here

**This is an interactive, closely-monitored workflow. Ask instead of assuming.** At a
genuine ambiguity, stop and ask rather than picking a plausible default — a wrong
guess gets stamped onto paper or printed onto label stock, where it costs money and
can't be undone. Specifically ask when:

- an HLS class isn't derivable from the DDC number you were given
- the next key identifier isn't unambiguous from `data/books.csv`
- a change would alter the printed output and I haven't said that's intended
- a doc records a decision and the request seems to cut against it

Prefer one well-aimed question to a list. Don't ask what you can check — read the
file, run the command, look at the git history. Don't silently resolve a documented
decision; say so and ask.

**Report what actually happened.** If you generated PDFs, say whether you compared
them. If you skipped a step, say which. Don't call work verified when it was only
written.

## Commands

```bash
uv sync
uv run hls-labels data/books.csv
uv run ruff check .      # or --fix
uv run ruff format .
```

Use `uv run`; don't activate the venv or call `pip`. There is no `requirements.txt`.
On Windows `uv` may be missing from `PATH` in a shell that predates its install.

## Layout

```
data/books.csv       Master book list — the only input
src/hls/labels.py    All PDF drawing code
src/hls/schedule.py  Loads the HLS class schedule from HLS_SCHEDULE_PATH
.env                 Machine-specific paths, gitignored
README.md            Running the tool
LIBRARY.md           Numbering, marking, shelving, LibraryThing conventions
```

Two prose files, deliberately. Put new prose in whichever fits rather than adding a
third or reinstating `docs/`.

## Verifying a change to the drawing code

**Always, when touching `labels.py`.** Generate PDFs before and after and compare,
normalising the bits that change every run:

```python
re.sub(rb"/(CreationDate|ModDate)\s*\([^)]*\)", b"/DATE()", pdf_bytes)
re.sub(rb"/ID\s*\[\s*<[0-9A-Fa-f]*>\s*<[0-9A-Fa-f]*>\s*\]", b"/ID[]", pdf_bytes)
```

A 1-book CSV misses most paths. Cover: a **7-book** CSV (partial last card sheet,
exercising the `zip` in `make_cards`), `--sticker-barcode`, `--guides`,
`--skip-stickers 12`, a very long title (3-line shrink), and blank `ddc`/`location`/
`added` (write-in lines).

If a refactor is meant to preserve behaviour, say so and state that the PDFs came
out byte-identical. If output *should* change, say what and why.

## Things that bite

- **Key identifiers are never reused**, even when a book leaves. Don't renumber
  `data/books.csv`.
- **Coordinates are points from the bottom-left** (reportlab's origin). Use the
  imported `inch`, not raw point values.
- **`.gitattributes` must keep marking `*.pdf` and `*.png` binary.** `core.autocrlf`
  is on here, and without it git corrupts `assets/seal.png`.
- **Class checking is advisory and must stay that way.** `check_classes()` warns on
  stderr before any PDF is written, never changing the exit code or blocking output.
  Classifying a book ahead of the schedule is legitimate. Don't turn it into a hard
  failure unless asked.
- **The schedule holds no DDC numbers** — only `code`, `title`, `subcategories`. It
  can't map DDC to HLS, and HLS is a fork of DDC rather than a renaming, so don't
  write code assuming they correspond.
- **`labels.py` is ruff-formatted**; keep it so. `E741` is ignored on purpose.

## Git

`main`, pushed to a private GitHub repo. Force-pushing is expected and unblocked —
`git pushf` is `push --force-with-lease`.
