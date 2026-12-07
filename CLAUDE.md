# CLAUDE.md

## What this is

HLS (Home Library System) prints physical **info cards** and **ID stickers** for the
books in a home library. LibraryThing is the catalog of record; this repo is not a
database and should not become one.

The deliverable is **ink on paper**. A change that looks fine in a diff can still
ruin a sheet of label stock, so correctness here means *the PDF still lands in the
right place*, not just *the tests pass*.

## How to work here

**This is an interactive, closely-monitored workflow. I am watching each step.**

**Ask instead of assuming.** When you hit a genuine ambiguity, stop and ask a
clarifying question rather than picking a plausible default and carrying on. A wrong
guess here gets stamped onto paper or printed onto a sheet of label stock, where it
costs real money and can't be undone. Specifically, ask when:

- an HLS class number isn't derivable from a DDC number you were given
- the next key identifier isn't unambiguous from `data/books.csv`
- you can't tell which books a batch is meant to cover
- a change would alter the printed output and I haven't said that's intended
- a doc records a decision and the request seems to cut against it

Prefer one well-aimed question over a long list. Don't ask about things you can
check — read the file, run the command, look at the git history first.

**Don't silently resolve a documented decision.** `docs/` records settled choices
and the reasoning. If something I ask conflicts with one, say so in a sentence and
ask, rather than quietly changing the doc.

**Report what actually happened.** If you generated PDFs, say whether you compared
them. If you skipped a step, say which. Don't describe work as verified when it was
only written.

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
src/hls/labels.py   All the PDF drawing code (single module)
src/hls/schedule.py Loads the HLS class schedule from HLS_SCHEDULE_PATH
.env                Machine-specific paths, gitignored (.env.example is committed)
docs/               Conventions, workflow, printing, LibraryThing notes
assets/seal.png     Seal artwork for ordering the stamp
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

## The HLS schedule

`src/hls/schedule.py` loads the class schedule from `HLS_SCHEDULE_PATH` in `.env`.
The file lives in **another project** (MediaAnnex) and is deliberately not copied
here.

- **The schedule is optional.** `schedule.load()` returns `None` when the env var
  isn't set. A fresh clone has no `.env`, so everything must still work without it.
- **Class checking is advisory and must stay that way.** It warns on stderr before
  any PDF is written, and never changes the exit code or blocks output. Raj may
  classify a book ahead of the schedule, and a card needed today shouldn't be
  blocked by a lint. Don't "improve" this into a hard failure without being asked.
- **The schedule records no DDC numbers** — only `code`, `title`, `subcategories`.
  It cannot map DDC to HLS, and HLS is a fork of DDC rather than a renaming, so
  don't write code that assumes they correspond.

See `docs/schedule.md`.

## Style

`src/hls/labels.py` is ruff-formatted; keep it that way. `E741` is ignored on
purpose, because `L` and `R` read naturally as the card's left and right margins.
Don't widen the lint config to "fix" that.

## Docs

Reference material lives in `docs/`, and `README.md` is a thin entry point that
links to it. Put new prose in the right `docs/` file rather than growing the README.

## Git

`main`, pushed to a private GitHub repo. Force-pushing is expected and unblocked —
`git pushf` is aliased to `push --force-with-lease`.
