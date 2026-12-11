# HLS — Home Library System

A local utility that catalogues a physical home library and prints its **info cards**
and **ID stickers**.

Each book gets an accession number (`HLS-000007`), an HLS call number (`835.2 TOL 1899`)
and a location. **`data/books.csv` is the catalog of record** — a flat, diffable file
under git, with the history of every book that entered the library. The only outside
service used is an ISBN lookup, to save typing titles and dates by hand.

**[LIBRARY.md](LIBRARY.md)** covers the numbering, marking and shelving conventions,
and the workflow for adding a book.

## Setup

```bash
uv sync
```

Optionally create `.env` to enable HLS class checking:

```
HLS_SCHEDULE_PATH="C:/Users/rajpa/Codespace/projects/MediaAnnex/HLS 0.7.json"
```

Forward slashes, and quote it — the filename contains a space. `.env` is gitignored.

## Usage

### Adding a book

```bash
uv run hls-add --interactive                          # prompts through every field
uv run hls-lookup 9780394720241                       # ISBN -> title, author, dates, DDC
uv run hls-lookup "power broker caro"                 # title search, lists candidates
uv run hls-add --isbn 9780394720241 --hls 961         # lookup fills the rest, appends
uv run hls-add --title … --author "Caro, Robert A." --hls 961 --dry-run
```

`hls-add` reads the whole file to derive the accession number — it counts
within a class and author code — then validates and appends. It prints the row
exactly as written, and `--dry-run` prints it without writing.

`--interactive` needs a real terminal; it can't be driven by another program.

The HLS class is never guessed: `hls-add` prints the schedule's title for the class
you give (`961 = Modern American history`) so a typo is obvious, and warns if the
class isn't in the schedule — without refusing, since you may be classifying ahead
of it.

### Printing

```bash
uv run hls-labels data/books.csv --recent 3           # the 3 most recently added
uv run hls-labels data/books.csv --id HLS-000007        # one named book; repeatable
uv run hls-labels data/books.csv                      # the whole library
uv run hls-labels data/books.csv --skip-stickers 12   # start at label 13 of a part-used sheet
uv run hls-labels data/books.csv --sticker-barcode    # tiny barcode on each sticker
uv run hls-labels data/books.csv --guides             # outline stickers for a plain-paper test
```

Writes `hls-cards.pdf` and `hls-stickers.pdf` to the current directory, both
gitignored.

**Everything lives in `data/books.csv`** — there are no scratch or per-batch files.
To print just what you've added, select it:

- `--recent N` takes the N most recently added, ordered by `added`, newest batch
  first. Rows sharing a second keep the file's order, so one batch prints
  oldest-first within itself — the order you want on a sheet. Which rows you get
  is the same either way.
- `--id ID` takes named books; pass it more than once for several.

`added` is an ISO 8601 timestamp (`2026-12-07T22:21:02`) so same-day additions still
order correctly and `--recent` can isolate a batch. Older date-only values sort fine
against it.

**`--recent` sorts on `added`, so don't backdate it.** Put an old date there and the
row stops being recent: `--recent 1` after adding a book you've owned since 2009
selects some *other* row and you print the wrong card. Backdate `acquired` instead —
nothing sorts on it, and it is what the card shows.

The class and identifier checks always run over the **whole** file, not the selection
— a duplicate identifier added two batches ago still matters.

## books.csv

UTF-8 CSV. Quote any field containing a comma. Rows with a blank `id` are skipped.

| Column | Req | Example | Notes |
|---|---|---|---|
| `id` | ✓ | `HLS-000007` | Accession number. Immutable; the barcode encodes it |
| `title` | ✓ | `Slaughterhouse-Five` | Short form; this is what prints |
| `full_title` | | `Slaughterhouse-Five, or The Children's Crusade…` | With subtitles, for the catalogue; never printed |
| `author` | ✓ | `Vonnegut, Kurt` | "Surname, Forename", or one word for a mononym (`Virgil`). Romanised — only cp1252 prints |
| `translator` | | `David Ferry` | Natural order. Printed under the author; never part of the call number |
| `hls` | ✓ | `813` | HLS class |
| `cutter` | | `VON` | Author code; defaults to first 3 letters of surname |
| `ddc` | | `813.087621` | Real Dewey number, from the ISBN lookup |
| `isbn` | | `9780394720241` | Of the copy on the shelf; re-runs a lookup later |
| `printed` | | `1975` | Year **this copy** was printed; goes with `isbn` |
| `edition` | | `Vintage pbk` | Printing or edition, where it matters |
| `publisher` | | `Vintage Books` | |
| `published` | | `1974` | Year the **work** first appeared. 1969 for a 1999 Slaughterhouse-Five. Zero-padded for antiquity: `-0029`, `0400` |
| `location` | | `Study – Case B` | Blank leaves a write-in line on the card |
| `added` | | `2026-12-07T22:21:02` | ISO 8601 timestamp, written for you; drives `--recent`. Never backdate it |
| `acquired` | | `2009`, `2009-06`, `2009-06-14` | When the book arrived — as much of it as you know. Defaults to `added`; **this** is the one to hand-edit, and the card prints it |

Only `id`, `title`, `author` and `hls` are needed to print (`translator` prints when set). The rest is catalogue
detail, which matters now that this file is the record rather than a print queue.

## Printing

- **100% / Actual size**, never "Fit to page". This is the usual cause of
  misaligned stickers.
- **Cards:** US Letter cardstock (65–110 lb), four per sheet. Cut once down, once
  across along the dashed lines.
- **Stickers:** Avery **5167 / 8167** return-address labels (½″ × 1¾″, 80 per
  sheet). Test with `--guides` on plain paper, held up to a window against a label
  sheet, when opening a new box of stock.

To change label stock, edit the `STICKER` dict at the top of
[`src/hls/labels.py`](src/hls/labels.py) — columns, rows, size, margins and pitch,
in inches, from the label maker's template.

## Browsing the catalogue

[`index.html`](index.html) is a read-only viewer for the catalogue: one static file,
no build step, no dependencies. It **fetches `data/books.csv` directly**, so there is
no second copy to keep in step and the page cannot contradict what is printed on the
stickers. It reproduces `labels.py`'s call number and accession number rather than
storing them.

A browser refuses `fetch` over `file://`, so opening the file by double-clicking it
shows an error. Serve the folder instead:

```bash
python -m http.server -d . 8000     # then open http://localhost:8000/
```

Class **titles** are the one thing a static page can't reach: the schedule lives
outside this repo. `classes.json` holds the titles for the classes in use, written by

```bash
uv run hls-viewer
```

Re-run it after filing a book into a class the file doesn't cover yet. Forgetting is
harmless — the sidebar falls back to the bare code. The output carries no timestamp
and is sorted, so a re-run that finds nothing new leaves the file byte-identical.

The sidebar filters by class *and everything beneath it*: picking `800 Literature`
includes `835.2`. To see only the books filed at exactly one class, search
`class:800`. The search box takes `author:`, `title:`, `publisher:`, `isbn:`,
`class:`, `translator:`, `id:`, `year:` and `acquired:` prefixes, `"quoted phrases"`,
and bare words that match anything — including a parent class title, so `russian`
finds the books under `835` whose own class is called *Age of the realist novel*.
Terms are ANDed. Sorting by **shelf order** groups the list by class, which is how
the shelf itself is arranged.

### Sharing a link

The hash is the route. Pages serves one static file and cannot rewrite paths, so
`/book/HLS-000007` would 404 on a reload; `#HLS-000007` can't.

| Link | Opens |
|---|---|
| `#HLS-000007` | that book's details |
| `#class=835.2` | one class and everything beneath it |
| `#q=tolstoy` | a search |
| `#q=tolstoy&sort=title` | a search, sorted by title |

**A book is addressed by its bare accession number**, which is the one thing about it
that never changes: reclassify it, move it, reprint its sticker, and the link still
resolves. Copy the link out of the address bar. Back and Forward work; typing in the
search box replaces the history entry instead of adding one, so Back doesn't need a
dozen presses.

A link naming a book the catalogue doesn't hold says so rather than quietly showing
everything. Since accession numbers are never reused and rows are never deleted, a
link that worked once keeps working.

### Publishing it on GitHub Pages

Settings → Pages → Source: **Deploy from a branch**, branch `main`, folder **`/ (root)`**.
`.nojekyll` is committed so Pages serves the files verbatim instead of running them
through Jekyll — without it `data/books.csv` is not reliably served.

**Pages from a private repo needs a paid plan, and a public Pages site publishes
everything committed**, not just the viewer: the full catalogue, both prose docs, the
source, the PDFs and the whole git history — including the email address on every
commit. Decide that before enabling it, not after.

## Printing a catalogue

```bash
uv run hls-catalog data/books.csv          # -> hls-catalog.pdf
uv run hls-catalog data/books.csv --no-index
```

The viewer's listing, as paper — for keeping in the library, where there is no
search box. Three sequences:

1. **The classified shelf list**, grouped by HLS class in call-number order, so it
   matches the shelf and you can walk along with it in hand. Each book gets a short
   block: title, author and translator, then first publication, imprint, edition,
   ISBN and acquisition date, with the accession number out to the right so you can
   go from a sticker in a book straight to its entry.
2. **The author index**, A–Z, one line per book with a dot leader to its call
   number. This is what replaces the search box. An author filed in two classes
   appears once here and twice in the shelf list.
3. **The publisher list**, A–Z, titles run together beside each name at 7.5pt with
   no call numbers — the densest thing in the document and the least complete on
   purpose. It answers what else came from one house and sends you to the shelf
   list for anything more. Imprints are **not** merged: `Vintage` and `Vintage
   Books` stay apart because `data/books.csv` holds them apart, and deciding they
   are one publisher is a change to the catalogue, not to its printing.

48 books come to 8 pages, with all 38 publishers on the last one. `--no-index`
drops both indexes, leaving the shelf list alone.

**A class heading and a book look nothing alike**, which takes three cues, because
a class code and a call number are both short bold monospace strings beginning with
the same digits:

- **shape** — the class code is reversed out of a solid navy chip on a tinted band.
  It is the only white text in the document; a call number is never in a box.
- **position** — the heading starts at the left margin and the books are indented
  inside it, so the two never share a column. This is the cue that survives a
  photocopier.
- **colour** — navy for the classification, black for the book, using the viewer's
  own `#000080` accent so page and screen agree.

Navy rather than something brighter because this gets printed: it stays near-black
in greyscale, where a lighter colour would come out weaker than the body text and
invert the hierarchy it was meant to create.

Unlike the viewer, this runs in Python, so it reads `HLS_SCHEDULE_PATH` directly and
titles each section with its whole trail — `100 Philosophy, Psychology, and Samskara
› 130 Philosophy and philosophical thought`. Without the schedule it prints bare
codes and says so in the footer.

**Every page carries the date it was printed.** A shelf list with no date is a trap:
there is no way to tell a current one from one printed before the last nine books
went in. Reprint after adding books and the old copy is visibly older, not just
quietly wrong.

`*.pdf` is gitignored, so the catalogue is a build output like the cards and
stickers — it is not committed and does not appear on the Pages site.

## The HLS schedule

The list of valid class codes and titles, maintained **outside this repo** (in
MediaAnnex) and found via `HLS_SCHEDULE_PATH`. There's deliberately no copy here:
one source of truth.

When configured, `hls-labels` checks every `hls` value *before* writing any PDF:

```
warning: 2 HLS class(es) not in schedule 0.7: 8100, 999
  HLS 8100-TYP-01  8100  Typo'd Class
  HLS 999-ANO-01   999   Another Typo
```

It also checks the numbers themselves, which needs no schedule:

```
warning: HLS-000007 used by 2 rows:
  The Power Broker
  Working
warning: call number '835.2 TOL 1869' covers 2 different works:
  The Cossacks
  War and Peace
  set `published`, or give one a `cutter` override
warning: HLS-000005 has no `published`, so its call number is '835.4 PLA'
with no work mark (Soul)
```

The accession number can't drift out of step with its row, because it holds nothing
that could change — that is what separating it from the call number buys. What can
go wrong is a **call number that stops picking out one work**: either `published` is
missing, so there is no work mark, or two works share class, author and year. Two
*copies* of one work sharing a call number is correct and draws no warning — the
check compares titles, not row counts.

And it checks that the text can actually be printed:

```
warning: HLS-000007 has characters in `author` that cannot be printed and
will come out as garbage: Т о л с т й Л е в
  romanise the name
```

The card's fonts are WinAnsi, so anything outside cp1252 draws as a row of `n` — and
the barcode encodes the same garbage. Open Library hands back Cyrillic and diacritics
(`Andreĭ`) routinely, so this is the check that stops a sheet printing wrong while
looking fine. `full_title` is exempt; it is never printed.

And it checks the one column you fill in by hand:

```
warning: HLS-000031 has `acquired` = 'March 2024', which is not a date
  write only the precision you have: 2009, 2009-06 or 2009-06-14. Leave it
  blank if you don't know
```

`acquired` is read with a slice, not a parser — the first ten characters go on the
card — so a value this tool can't read fails quietly rather than loudly: `March
2024` prints as written, and `bought circa 2009` prints as `bought cir`. The check
also catches a date that is well-formed but impossible (`2024-02-30`) or still in
the future, both of which are typos in practice. A **blank** draws no warning: it
means the date is unknown, which is a better answer than a year you made up.

All of these are **advisory** — they never block printing or change the exit code,
since you may be classifying a book ahead of the schedule. But a warning is nearly
always a typo. If `HLS_SCHEDULE_PATH` is unset the class check is skipped silently;
if it's set but broken you get a warning naming the problem.

It records **no DDC numbers**, so it can say a class is wrong but not which is right.

```python
from hls import schedule

sched = schedule.load()  # None if HLS_SCHEDULE_PATH isn't set
sched.version  # "0.7"
sched.codes["810"]  # "American literature"
```

## Development

```bash
uv run ruff check .   # or --fix
uv run ruff format .
```

**If you change the drawing code, regenerate the PDFs before and after and compare
them** — normalising the PDF `/CreationDate`, `/ModDate` and `/ID`, which change
every run. The output is the product, and a stray coordinate is invisible in a diff
but obvious on paper. Use a 7-book CSV so the last card sheet is partial.
