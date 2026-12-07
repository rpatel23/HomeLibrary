# Conventions

## Key identifier

`HLS-` + a 6-digit sequence number, assigned in order: `HLS-000001`, `HLS-000002`, …

- **Never reuse a number**, even if a book leaves the library.
- **Each physical copy gets its own ID**, including duplicates.
- Goes in LibraryThing's **Barcode** field, and is the barcode printed on the card.

## Call number

`<HLS class> <author code>` — e.g. `810 VON`.

- **Author code** = first 3 letters of the author's surname, uppercase. The script
  derives this from the `author` column when the `cutter` column is blank.
- The valid class numbers are defined by the **HLS schedule** — see
  [schedule.md](schedule.md). `hls-labels` warns when a `books.csv` class isn't in
  it.

HLS is a custom fork of the Dewey Decimal Classification, adapted for a home
library. The real DDC number from LibraryThing is the starting point for working out
the HLS number, and is kept on the record for reference.

## Dates

ISO format, `YYYY-MM-DD`.

---

## Workflow for a new book

1. **Add to LibraryThing.** Scan the ISBN; LT fills in the DDC number.
2. **Classify.** Work out the HLS class from the DDC number
   (example: DDC 813.087621 → HLS 810).
3. **Assign the next ID.** Enter it in LT's **Barcode** field, the call number in
   **Other call number**, and the location as a **Collection**.
   See [catalog.md](catalog.md) for the full field mapping.
4. **Add a row to `data/books.csv`.** Columns are documented in
   [printing.md](printing.md#bookscsv-columns).
5. **Print** the card and sticker — see [printing.md](printing.md). Batching four
   books at a time uses full cardstock sheets.
6. **Mark the book** — see [marking-books.md](marking-books.md):
   - ownership seal on the title page
   - ID sticker (or pencilled ID) inside the front cover
   - tuck in the card
7. **Shelve** it in HLS order within its bookcase.
