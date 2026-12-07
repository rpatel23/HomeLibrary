# Printing cards and stickers

```bash
uv run hls-labels data/books.csv
```

Writes `hls-cards.pdf` and `hls-stickers.pdf` into the current directory. Both are
gitignored; the copies in [`samples/`](../samples) are committed as a reference for
print alignment.

## books.csv columns

`data/books.csv` is the master list. Save it as **UTF-8 CSV**. If a title or author
contains a comma, quote the field.

| Column | Required | Example | Notes |
|---|---|---|---|
| `id` | yes | `HLS-000001` | Key identifier |
| `title` | yes | `Slaughterhouse-Five` | |
| `author` | yes | `Vonnegut, Kurt` | Use "Surname, Forename" |
| `hls` | yes | `810` | HLS class number |
| `cutter` | no | `VON` | Author code; defaults to the first 3 letters of the surname |
| `ddc` | no | `813.087621` | From LibraryThing |
| `location` | no | `Study – Case B` | Left as a write-in line on the card if blank |
| `added` | no | `2026-11-13` | Left as a write-in line if blank |

Rows with a blank `id` are skipped.

## Commands

```bash
uv run hls-labels data/books.csv                      # cards + stickers
uv run hls-labels data/books.csv --skip-stickers 12   # start at label 13 of a part-used sheet
uv run hls-labels data/books.csv --sticker-barcode    # add a tiny barcode to each sticker
uv run hls-labels data/books.csv --guides             # outline stickers for a plain-paper test
uv run hls-labels data/new.csv --cards batch3-cards.pdf --stickers batch3-stickers.pdf
```

Keep the master list in `data/books.csv` and put only new books in a small CSV
(e.g. `data/new.csv`) to print each batch. `data/new.csv` and `data/batch*.csv` are
gitignored as scratch files.

## Print settings

- Always print at **100% / Actual size**, never "Fit to page". This is the single
  most common cause of misaligned stickers.
- **Cards:** US Letter cardstock (65–110 lb). Four per sheet; cut along the dashed
  lines — one cut down, one across.
- **Stickers:** Avery **5167 / 8167** return-address labels (½″ × 1¾″, 80 per
  sheet).

### Checking sticker alignment

Do a test print on plain paper with `--guides` and hold it up to a window with a
label sheet behind it. Worth redoing whenever you open a new box of label stock.

To change the sticker stock, edit the `STICKER` dict near the top of
[`src/hls/labels.py`](../src/hls/labels.py): columns, rows, label size, margins and
pitch, all in inches, taken from the label maker's template.
