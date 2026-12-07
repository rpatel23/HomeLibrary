# HLS — Home Library System

A local utility that prints **info cards** and **ID stickers** for the books in a
physical home library catalogued in [LibraryThing](https://www.librarything.com).

Each book gets a key identifier (`HLS-000001`), an HLS call number (`810 VON`) and a
location. LibraryThing is the catalog of record; this repo just prints the paper.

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

```bash
uv run hls-labels data/books.csv                      # cards + stickers
uv run hls-labels data/books.csv --skip-stickers 12   # start at label 13 of a part-used sheet
uv run hls-labels data/books.csv --sticker-barcode    # tiny barcode on each sticker
uv run hls-labels data/books.csv --guides             # outline stickers for a plain-paper test
uv run hls-labels data/new.csv --cards b3-cards.pdf --stickers b3-stickers.pdf
```

Writes `hls-cards.pdf` and `hls-stickers.pdf` to the current directory, both
gitignored. Keep the master list in `data/books.csv` and put each new batch in a
scratch file like `data/new.csv` (also gitignored).

## books.csv

UTF-8 CSV. Quote any field containing a comma. Rows with a blank `id` are skipped.

| Column | Req | Example | Notes |
|---|---|---|---|
| `id` | ✓ | `HLS-000001` | Key identifier |
| `title` | ✓ | `Slaughterhouse-Five` | |
| `author` | ✓ | `Vonnegut, Kurt` | "Surname, Forename" |
| `hls` | ✓ | `810` | HLS class |
| `cutter` | | `VON` | Author code; defaults to first 3 letters of surname |
| `ddc` | | `813.087621` | From LibraryThing |
| `location` | | `Study – Case B` | Blank leaves a write-in line on the card |
| `added` | | `2026-11-13` | Blank leaves a write-in line |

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
  HLS-000011  8100  Typo'd Class
  HLS-000012  999  Another Typo
```

The check is **advisory** — it never blocks printing or changes the exit code, since
you may be classifying a book ahead of the schedule. But a warning is nearly always
a typo. If `HLS_SCHEDULE_PATH` is unset the check is skipped silently; if it's set
but broken you get a warning naming the problem.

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
