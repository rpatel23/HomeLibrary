# HLS — Home Library System

A local utility that catalogues a physical home library and prints its **info cards**
and **ID stickers**.

Each book gets a key identifier (`HLS 961-CAR-01`), an HLS call number (`961 CAR`)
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

`hls-add` reads the whole file to derive the identifier — the sequence number counts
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
uv run hls-labels data/books.csv --id "HLS 961-CAR-01"  # one named book; repeatable
uv run hls-labels data/books.csv                      # the whole library
uv run hls-labels data/books.csv --skip-stickers 12   # start at label 13 of a part-used sheet
uv run hls-labels data/books.csv --sticker-barcode    # tiny barcode on each sticker
uv run hls-labels data/books.csv --guides             # outline stickers for a plain-paper test
```

Writes `hls-cards.pdf` and `hls-stickers.pdf` to the current directory, both
gitignored.

**Everything lives in `data/books.csv`** — there are no scratch or per-batch files.
To print just what you've added, select it:

- `--recent N` takes the N most recently added, newest first, ordered by `added`.
- `--id ID` takes named books; pass it more than once for several.

`added` is an ISO 8601 timestamp (`2026-12-07T22:21:02`) so same-day additions still
order correctly and `--recent` can isolate a batch. Older date-only values sort fine
against it, and the card prints just the date either way.

The class and identifier checks always run over the **whole** file, not the selection
— a duplicate identifier added two batches ago still matters.

## books.csv

UTF-8 CSV. Quote any field containing a comma. Rows with a blank `id` are skipped.

| Column | Req | Example | Notes |
|---|---|---|---|
| `id` | ✓ | `HLS 961-CAR-01` | Key identifier: class, author code, sequence number |
| `title` | ✓ | `Slaughterhouse-Five` | Short form; this is what prints |
| `full_title` | | `Slaughterhouse-Five, or The Children's Crusade…` | With subtitles, for the catalogue; never printed |
| `author` | ✓ | `Vonnegut, Kurt` | "Surname, Forename". Romanised — only cp1252 prints |
| `hls` | ✓ | `813` | HLS class |
| `cutter` | | `VON` | Author code; defaults to first 3 letters of surname |
| `ddc` | | `813.087621` | Real Dewey number, from the ISBN lookup |
| `isbn` | | `9780394720241` | Of the copy on the shelf; re-runs a lookup later |
| `printed` | | `1975` | Year **this copy** was printed; goes with `isbn` |
| `edition` | | `Vintage pbk` | Printing or edition, where it matters |
| `publisher` | | `Vintage Books` | |
| `published` | | `1974` | Year the **work** first appeared. 1969 for a 1999 Slaughterhouse-Five |
| `location` | | `Study – Case B` | Blank leaves a write-in line on the card |
| `added` | | `2026-12-07T22:21:02` | ISO 8601 timestamp; drives `--recent`. Card shows the date only |

Only `id`, `title`, `author` and `hls` are needed to print. The rest is catalogue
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

It also checks the identifiers themselves, which needs no schedule:

```
warning: HLS 961-CAR-01 used by 2 rows:
  The Power Broker
  Working
warning: HLS 810-VON-01 says class 810 but the hls column says 961 (Drifted Class)
warning: HLS 810-VON-02 says author code VON but the row derives SMI (Drifted Cutter)
```

The last two catch the weak spot of a composite identifier: because it embeds the
class and author code, editing those columns leaves the identifier describing a book
it no longer matches — while it's already stuck inside the physical copy. Legacy
`HLS-000001` rows are tolerated and skipped by these two checks.

And it checks that the text can actually be printed:

```
warning: HLS 835.2-TOL-03 has characters in `author` that cannot be printed and
will come out as garbage: Т о л с т й Л е в
  romanise the name
```

The card's fonts are WinAnsi, so anything outside cp1252 draws as a row of `n` — and
the barcode encodes the same garbage. Open Library hands back Cyrillic and diacritics
(`Andreĭ`) routinely, so this is the check that stops a sheet printing wrong while
looking fine. `full_title` is exempt; it is never printed.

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
