# HLS — Home Library System

A system for tagging, locating and classifying the books in a physical home library,
linked to a **LibraryThing** catalog.

- **HLS** is a custom fork of the Dewey Decimal Classification (DDC), adapted for a
  home library.
- Each book gets a **key identifier** (`HLS-000001`), an **HLS call number**
  (`810 VON`) and a **location**.
- **LibraryThing is the catalog of record.** This repo prints the physical cards and
  stickers; it is not a second database.

## Quick start

```bash
uv sync                                 # installs Python 3.12 + reportlab into .venv
uv run hls-labels data/books.csv        # writes hls-cards.pdf + hls-stickers.pdf
```

Print both at **100% / Actual size** — never "Fit to page". Cards go on US Letter
cardstock, four per sheet; stickers on Avery 5167 / 8167.

## Documentation

| Doc | What's in it |
|---|---|
| [docs/conventions.md](docs/conventions.md) | ID and call-number rules, and the **workflow for adding a new book** |
| [docs/marking-books.md](docs/marking-books.md) | Ownership seal, ID sticker and card placement; shelving; which books not to mark |
| [docs/catalog.md](docs/catalog.md) | LibraryThing field mapping and its known limitations |
| [docs/printing.md](docs/printing.md) | `books.csv` columns, all CLI options, print settings and sticker alignment |
| [docs/roadmap.md](docs/roadmap.md) | Ideas not built yet |

> **One open decision:** whether the ownership mark is an ink stamp or a blind
> embosser is still unresolved — the two source documents disagreed. See
> [docs/marking-books.md](docs/marking-books.md#-open-decision-stamp-or-embosser).
> Settle it before marking any book.

## Repo layout

```
data/books.csv      Master book list (the script's input)
src/hls/labels.py   Card + sticker PDF generator
docs/               Conventions, workflow, printing and LibraryThing notes
assets/seal.png     Seal artwork, for ordering the stamp or embosser
samples/            Committed sample output, as a print-alignment reference
```

Generated PDFs are gitignored except the two in `samples/`.

## Development

```bash
uv sync
uv run ruff check .     # or --fix
uv run ruff format .
```

The project is managed with [uv](https://docs.astral.sh/uv/); `uv.lock` pins exact
versions. Dependencies live in `pyproject.toml` — there is no `requirements.txt`.

**If you change the drawing code in `src/hls/labels.py`,** regenerate the PDFs
before and after and compare them. The output is the product here, and a stray
coordinate change is invisible in a diff but obvious on paper. A 7-book CSV is
enough to cover the partial-last-sheet path.
