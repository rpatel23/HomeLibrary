# HLS — Home Library System

A system for tagging, locating and classifying the books in a physical home library, linked to a **LibraryThing** catalog.

- **HLS** is a custom fork of the Dewey Decimal Classification (DDC), adapted for a home library.
- Each book gets a **key identifier** (e.g. `HLS-000001`), an **HLS call number** (e.g. `810 VON`) and a **location**.
- LibraryThing is the catalog of record. This package prints the physical cards and stickers.

---

## 1. What's in this package

| File | What it is |
|---|---|
| `make_labels.py` | Generates the printable PDFs from `books.csv` |
| `books.csv` | Book list (sample row: Slaughterhouse-Five) |
| `hls-cards.pdf` | Sample output: info cards / bookmarks |
| `hls-stickers.pdf` | Sample output: small ID stickers |
| `requirements.txt` | Python dependency (`reportlab`), kept for plain `pip` users |
| `pyproject.toml` | Project metadata, dependencies and lint config (uv) |
| `uv.lock` | Exact pinned versions, so every machine builds the same |
| `home-library-bookplate-plan.txt` | Notes on the stamp / ink decision for the ownership mark |
| `Raj_Patel_Home_Library_seal.png` | Seal artwork used for the stamp |

---

## 2. How each book is marked

Every book gets three marks. None of them go on the spine or the outside cover.

| # | Mark | Where | Purpose |
|---|---|---|---|
| 1 | **Embossed seal** | Title page, bottom outer corner | Permanent proof of ownership |
| 2 | **ID sticker** (`HLS 000001`) | Inside front cover, top outer corner | Permanent link from the book to its record |
| 3 | **Info card / bookmark** (4.25″ × 5.5″) | Tucked in the book | Shows ID, HLS/DDC numbers, location, notes and barcode |

### Embossing placement (works for every book)

Use the **title page**, not "the first blank page". Every book has a title page, while blank pages and endpapers vary.

1. **Default:** title page, **bottom outer corner**, about ½–¾″ from both edges. The publisher's name or logo is usually at the bottom centre, so the corner is clear. Emboss from the front so the seal is raised on the visible side.
2. **If that corner is taken** (decorations, or a two-page title spread): use the **half-title page** (the page before the title page that shows only the title), same corner.
3. **Last resort:** the **copyright page**, bottom margin.

Tips:
- Emboss the same spot in every book so it looks deliberate.
- Keep the seal off actual text and away from the gutter, where the page curves.
- Embossing over a bit of printed margin is fine.
- A bottom-edge embosser reaches title-page corners most easily.
- Put scrap card behind the page so the impression doesn't go through to the next page.
- Avoid the front free endpaper. Many paperbacks don't have one, and it's the page most often torn out or replaced.

### Sticker placement

- **Default:** inside front cover, **top outer corner**, about ½″ from the edges.
- **Keep away from the hinge**, the fold where the cover meets the pages. The cover flexes there and stickers lift.
- If there's a bookplate or inscription there, use the **bottom** outer corner instead.
- **Rare or collectible books:** don't use a sticker. Write the ID in **soft pencil** in the top outer corner of the first free page (`HLS 000001`). That's the booksellers' convention, and it's reversible.

### Shelving

- Shelve in **HLS call-number order**.
- Track **location at bookcase level** (room + case), not shelf level.
- Ideally each bookcase holds a continuous HLS range, e.g. *Study – Case B = 800–849*. A book's place on the shelf then follows from its number, and you only update its location when it leaves its range.
- Optional: put shelf-edge labels showing each shelf's HLS range.

---

## 3. LibraryThing field mapping

| Data | LibraryThing field | Example | Notes |
|---|---|---|---|
| HLS call number | **Other call number** | `810 VON` | Leave off the "HLS" prefix so the catalog sorts by number. In Settings → Your books, set the default call number system to **"Personal or custom"** so the *Call number* column and sorting use it. |
| Key identifier | **Barcode** | `HLS-000001` | Matches the barcode on the card |
| Location | **Collections** | `📍 Study – Case B` | Use a shared prefix so location collections sort together |
| Real DDC number | **Dewey / DDC** (leave as LT fills it) | `813.087621` | Reference, and the starting point for working out the HLS number |
| Subjects, condition, signed, first edition | **Tags** | `signed`, `1st ed` | Don't put locations in tags, or topic searching gets cluttered |

Known LibraryThing limitations (as of Nov 2026):
- You can't bulk-edit Other call number; it's set one book at a time. Set it when you add the book.
- Export formats differ. The **JSON** export is the most complete; TSV and Excel leave out some fields. Use JSON for any scripting.
- The MARC import can map fields to Other call number and Barcode, which helps for batches of new books.
- ISBN scanning in the LT website search works with a USB or Bluetooth scanner. The mobile app's scanner is mainly for *adding* books.

---

## 4. Conventions

- **Key identifier:** `HLS-` + 6-digit sequence number, assigned in order (`HLS-000001`, `HLS-000002`, …). Never reuse a number, even if a book leaves the library. Each physical copy gets its own ID, including duplicates.
- **Call number:** `<HLS class> <author code>`, e.g. `810 VON`.
  - Author code = first 3 letters of the author's surname, uppercase.
  - For the rest of an HLS number's structure, see the HLS schedule (not part of this package yet).
- **Dates:** ISO format `YYYY-MM-DD`.

---

## 5. Workflow for a new book

1. **Add to LibraryThing.** Scan the ISBN; LT fills in the DDC number.
2. **Classify.** Work out the HLS class from the DDC number (example: DDC 813.087621 → HLS 810).
3. **Assign the next ID** and enter it in LT's **Barcode** field. Enter the call number in **Other call number** and add the location **Collection**.
4. **Add a row to `books.csv`.**
5. **Print** cards and stickers (see below). Batching four books at a time uses full cardstock sheets.
6. **Mark the book:**
   - emboss the title page
   - put the ID sticker (or pencilled ID) inside the front cover
   - tuck in the card
7. **Shelve** it in HLS order within its bookcase.

---

## 6. Using the script

### Setup

This project uses [uv](https://docs.astral.sh/uv/). It installs Python 3.12 and the
dependencies for you, into a `.venv` in the project folder:

```bash
uv sync
```

Nothing to activate — prefix commands with `uv run` and uv uses that environment.

<details>
<summary>Without uv (plain pip)</summary>

```bash
python3 -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt  # just reportlab
```

`requirements.txt` is kept in step with `pyproject.toml` by hand. To regenerate it:

```bash
uv export --no-dev --no-hashes --no-emit-project -o requirements.txt
```
</details>

### books.csv columns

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

Save the file as UTF-8 CSV. If a title or author contains a comma, put it in quotes.

### Commands

```bash
uv run hls-labels books.csv                        # writes hls-cards.pdf + hls-stickers.pdf
uv run hls-labels books.csv --skip-stickers 12     # start at label 13 of a partly-used sheet
uv run hls-labels books.csv --sticker-barcode      # add a tiny barcode to each sticker
uv run hls-labels books.csv --guides               # outline stickers for a plain-paper test
uv run hls-labels new.csv --cards batch3-cards.pdf --stickers batch3-stickers.pdf
```

`hls-labels` is an alias for the script, so `uv run make_labels.py books.csv` works too.
With a plain pip venv activated, use `python3 make_labels.py books.csv`.

Lint and format the script with:

```bash
uv run ruff check .      # or --fix
uv run ruff format .
```

Tip: keep the master list in `books.csv`, and put only new books in a small CSV (e.g. `new.csv`) to print each batch.

### Printing

- Always print at **100% / Actual size**, never "Fit to page".
- **Cards:** US Letter cardstock (65–110 lb). Four per sheet; cut along the dashed lines (one cut down, one across).
- **Stickers:** Avery **5167 / 8167** return-address labels (½″ × 1¾″, 80 per sheet). Do a test print on plain paper with `--guides` and hold it against a label sheet to check alignment.
- To change the sticker stock, edit the `STICKER` dictionary near the top of `make_labels.py`: columns, rows, label size, margins and pitch in inches, taken from the label maker's template.

---

## 7. Ideas not built yet

- **HLS schedule file:** write down the HLS classes and their DDC equivalents, so the script can suggest an HLS number from LT's DDC number.
- **Audit report:** read the LibraryThing JSON export and list books with no HLS number, no location, or a location that doesn't match the bookcase's HLS range.
- **Shelf-edge labels** showing each shelf's HLS range.
- **NFC stickers** inside the back cover (NTAG213) holding the LT record URL. Optional; mainly useful for books without an ISBN.
