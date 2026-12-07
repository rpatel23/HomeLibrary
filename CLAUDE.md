# CLAUDE.md

## What this is

HLS (Home Library System) prints physical **info cards** and **ID stickers** for the
books in a home library. LibraryThing is the catalog of record; this repo is not a
database and should not become one.

The deliverable is **ink on paper**. A change that looks fine in a diff can still
ruin a sheet of label stock, so correctness here means *the PDF still lands in the
right place*, not just *the tests pass*.

## Commands

```bash
uv sync                               # set up .venv (Python 3.12 + reportlab)
uv run hls-labels data/books.csv      # generate hls-cards.pdf + hls-stickers.pdf
uv run ruff check .                   # lint; --fix for the autofixable
uv run ruff format .                  # format
```

Use `uv run`; don't activate the venv and don't call `pip`. There is no
`requirements.txt` — dependencies live in `pyproject.toml`, pinned by `uv.lock`.

On Windows, `uv` may not be on `PATH` in a shell that predates its install.

## Layout

```
data/books.csv      Master book list — the script's only input
src/hls/labels.py   All the PDF drawing code (~235 lines, single module)
docs/               Conventions, workflow, printing, LibraryThing notes
assets/seal.png     Seal artwork for ordering the stamp/embosser
samples/            Committed sample output; print-alignment reference
```

## Verifying a change to the drawing code

**Always do this when touching `src/hls/labels.py`.** Generate PDFs before and
after and compare them, normalising the PDF `/CreationDate`, `/ModDate` and `/ID`
(they change every run):

```python
re.sub(rb"/(CreationDate|ModDate)\s*\([^)]*\)", b"/DATE()", pdf_bytes)
re.sub(rb"/ID\s*\[\s*<[0-9A-Fa-f]*>\s*<[0-9A-Fa-f]*>\s*\]", b"/ID[]", pdf_bytes)
```

Cover these cases — a 1-book CSV misses most of the interesting paths:

- a **7-book** CSV, so the last card sheet is partial (exercises the `zip` in
  `make_cards`) and stickers spill past one row
- `--sticker-barcode`, `--guides`, and `--skip-stickers 12`
- a very long title (triggers the 3-line shrink in `draw_card`) and a blank `ddc`,
  `location` and `added` (triggers the write-in lines)

If a refactor is meant to be behaviour-preserving, say so in the commit message and
state that the PDFs came out byte-identical. If output *should* change, say what
changed and why.

## Conventions that bite

- **Key identifiers are never reused**, even when a book leaves the library. Each
  physical copy gets its own. Don't renumber `data/books.csv`.
- **Coordinates are in points from the bottom-left**, reportlab's origin. `inch` is
  imported for conversion; keep using it rather than writing raw point values.
- **`.gitattributes` marks `*.pdf` and `*.png` as `binary`.** `core.autocrlf` is on
  for this user, and without that marking git corrupts the sample PDFs — they're
  small enough that git doesn't auto-detect them as binary. Don't remove it.
- Generated PDFs are gitignored; the two in `samples/` are the exception.
- `data/new.csv` and `data/batch*.csv` are gitignored scratch files for per-batch
  printing.

## Style

`src/hls/labels.py` is ruff-formatted; keep it that way. `E741` is ignored on
purpose, because `L` and `R` read naturally as the card's left and right margins.
Don't widen the lint config to "fix" that.

## Docs

Reference material lives in `docs/`, and `README.md` is a thin entry point that
links to it. Put new prose in the right `docs/` file rather than growing the README.

There is **one unresolved decision** flagged in
`docs/marking-books.md`: ink stamp vs blind embosser for the ownership mark. Leave
both options documented until the user picks one; don't quietly resolve it.

## Git

`main`, pushed to a private GitHub repo. Force-pushing is expected and unblocked —
`git pushf` is aliased to `push --force-with-lease`.
