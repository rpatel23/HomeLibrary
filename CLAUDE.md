# CLAUDE.md

A lightweight local utility that prints info cards and ID stickers for a home
library. `data/books.csv` is the catalog of record; an outside service is used only
to look an ISBN up. Keep that file a flat, diffable CSV — it is not a database and
shouldn't become one. **Keep it lightweight**: resist adding dependencies, layers,
config or abstraction. The deliverable is ink on paper, so a change that looks fine
in a diff can still ruin a sheet of label stock.

## Status: LIVE

**Printing has begun as of 2026-12-11.** Stickers are going inside books. The window
in which anything could be renumbered is closed, and the rules below are no longer
suspended — they are absolute:

- **Never reuse an accession number**, and **never delete a row.** A number that is
  glued inside a book cannot be corrected, and the next number is derived from the
  rows present, so removing the highest one frees it for silent reuse.
- **Never renumber.** `data/books.csv` row order and `id` values are now fixed.

What is *still* free to change is the **call number** — `hls`, `cutter`, `published`.
Reclassifying never breaks a book's identity, which is the whole reason the two
numbers are separate. But it is no longer free: the sticker prints the call number
as well as the id, so a book already stickered needs that sticker reprinted and
replaced. Say so when proposing a reclassification, and give the
`uv run hls-labels data/books.csv --id …` line to reprint it.

A sticker printed at any point may carry a stale call number if its row changed
afterwards. When a physical book and the catalogue disagree, the `id` is
authoritative and the printed call number is not.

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
uv run hls-labels data/books.csv --recent 1       # print just what was added
uv run hls-labels data/books.csv --id HLS-000007
uv run ruff check .      # or --fix
uv run ruff format .

uv run hls-lookup 9780394720241                  # ISBN -> title, author, dates, DDC
uv run hls-add --isbn … --hls 961 --dry-run      # derive the id, print, write nothing
uv run hls-add --isbn … --hls 961                # append the row

uv run hls-viewer                                # class titles for index.html
uv run hls-catalog data/books.csv                # printable shelf catalogue
```

Use `uv run`; don't activate the venv or call `pip`. There is no `requirements.txt`.
On Windows `uv` may be missing from `PATH` in a shell that predates its install.

**`hls-add --interactive` cannot be driven from a tool call** — stdin is the null
device here, so `input()` raises `EOFError`. That mode is for the user's own
terminal. Use the flags, and `--dry-run` to show a row before writing it.

## Layout

```
data/books.csv       The catalog of record — and the only input to printing
src/hls/labels.py    All PDF drawing code
src/hls/add.py       Derives the identifier and appends a row
src/hls/lookup.py    ISBN metadata from Open Library, then Google Books
src/hls/schedule.py  Loads the HLS class schedule from HLS_SCHEDULE_PATH
src/hls/catalog.py   Printable shelf catalogue + author index (its own PDF code)
src/hls/viewer.py    Writes classes.json for the viewer
index.html           Static read-only viewer, served by GitHub Pages from the root
classes.json         Generated: class titles for the classes in use. Not hand-edited
.env                 Machine-specific paths, gitignored
README.md            Running the tool
LIBRARY.md           Numbering, marking, shelving, metadata lookup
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
`added`/`acquired` (write-in lines).

If a refactor is meant to preserve behaviour, say so and state that the PDFs came
out byte-identical. If output *should* change, say what and why.

## Things that bite

- **Two numbers, two jobs — don't merge them.** `id` is an accession number
  (`HLS-000007`): immutable, meaningless, what the barcode encodes. The call number
  (`835.2 TOL 1899`, from `hls` + `cutter` + `published`) says where the book
  shelves and may still change. An earlier scheme put the class and author code
  *in* the identifier; reclassifying then destroyed the identity of a book already
  stickered. Don't reintroduce that. Note what separating them does and does not
  buy now that printing has started: reclassifying leaves the id, the barcode and
  the book's identity intact, but the sticker prints the **call number too**, so
  that line goes stale and the sticker needs replacing. Cheap, not free.
- **Accession numbers are never reused**, even when a book leaves. Don't renumber
  `data/books.csv`, and **never delete a row** — the next number is derived from the
  rows present, so deleting the highest one frees it for silent reuse. The system is
  live; this is absolute, not advisory.
- **`published` is load-bearing.** It is the call number's work mark; without it
  `835.2 TOL` covers every Tolstoy in the class. `check_ids()` warns when it's
  missing and when one call number covers two titles. For antiquity it is a
  zero-padded era year — `-0029` for the Georgics, `0400` for Kumarasambhavam.
- **Never backdate `added`.** It records when the *row* was written and `--recent N`
  sorts on it, so an old date there silently takes the row out of the batch you are
  about to print — you get another book's card on the label stock. The date a book
  *arrived* is `acquired`, which nothing sorts on and which the card prints. It holds
  only the precision there is (`2009`, `2009-06`, `2009-06-14`) and defaults to
  `added`; blank means unknown and is a better answer than an invented year.
- **A translation shelves under its original author.** The translator lives in its
  own `translator` column, prints under the author on the card, and is deliberately
  **not** part of the call number. Open Library routinely returns the translator *in
  the author field* — it gave "Ferry, David" for the Georgics — so check that before
  it reaches a row. Mononyms (`Virgil`, `Kalidasa`) are valid authors: `hls-add`
  demands `Surname, Forename` only for names of more than one word.
- **Lookup records are not authoritative.** Open Library is user-edited; some entries
  carry the wrong author or a placeholder title. Show what came back and let the user
  confirm it before it reaches a card. A `ddc` with `ddc_from == "work"` was **voted
  on** from the work's editions rather than read off this one — always show it and the
  `ddc_candidates` beside it.
- **Only cp1252 text can be printed.** reportlab's standard fonts use WinAnsi, so a
  Cyrillic author draws as a row of `n` and a Code128 of it encodes that garbage —
  with no error raised. Open Library returns Cyrillic and transliterations with
  diacritics (`Andreĭ`) routinely, so romanise a name before it reaches a row.
  `hls-add` refuses a non-ASCII author code outright, because it would be stamped
  into an identifier and a barcode; `check_text()` warns about the rest at print
  time.
- **`index.html` reimplements three functions from `labels.py`** — `call_number`,
  `cutter_for` and `split_id`, in JavaScript, because a static page can't import
  Python. Change any of them and the viewer starts disagreeing with the stickers,
  which is worse than it sounds: the sticker is the authority and the page would be
  quietly wrong. The three are marked as such in `index.html`, and this entry is
  the warning on the `labels.py` side. `catalog.py` has the same duty and meets it
  the easy way — it **imports** them, and the checks, from `labels.py`. Only the
  era-year wording (`-0441` -> `441 BCE`) is written twice, in `catalog.py` and
  `index.html`, because neither runtime can call the other. The viewer fetches `data/books.csv`
  itself for the same reason — so there is no copy of the catalogue to drift.
- **Coordinates are points from the bottom-left** (reportlab's origin). Use the
  imported `inch`, not raw point values.
- **`.gitattributes` must keep marking `*.pdf` and `*.png` binary.** `core.autocrlf`
  is on here, and without it git corrupts `assets/seal.png`.
- **Checking is advisory and must stay that way.** `check_classes()`, `check_ids()`,
  `check_text()`, `check_translator()` and `check_acquired()` warn on stderr before
  any PDF is written, never changing the exit code or blocking output. Classifying a
  book ahead of the schedule is legitimate, and so is a blank date. Don't turn any
  of them into a hard failure unless asked.
- **The schedule holds no DDC numbers** — only `code`, `title`, `subcategories`. It
  can't map DDC to HLS, and HLS is a fork of DDC rather than a renaming, so don't
  write code assuming they correspond.
- **`labels.py` is ruff-formatted**; keep it so. `E741` is ignored on purpose.

## Git

`main`, pushed to a **public** GitHub repo — public since 2026-12-11, so that Pages
could serve `index.html`. Everything committed here is world-readable, git history
included; say so before adding anything that looks private. Force-pushing is
expected and unblocked — `git pushf` is `push --force-with-lease`.

**Pushing `main` is permitted — do it without asking** when the work is committed.
`Bash(git push)` and `Bash(git push *)` are in `.claude/settings.json`'s allow
list, so a refusal is a transient classifier call, not a policy; retry it once.
This permits the push, not the commit: still commit only what was asked for, and
report afterwards what went up.
