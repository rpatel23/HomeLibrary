---
description: Add a book to data/books.csv following the HLS conventions, then print its card and sticker
argument-hint: [title, or ISBN, or "title — author"]
---

Add a new book to the HLS library: $ARGUMENTS

Follow the workflow in `docs/conventions.md`. Specifically:

1. **Read `data/books.csv`** and find the highest existing `id`. The new book gets
   the **next** number in sequence, zero-padded to 6 digits (`HLS-000007`).
   Never reuse a retired number, and never renumber existing rows.

2. **Work out the HLS class.** If I gave you a DDC number, derive the HLS class from
   it (e.g. DDC 813.087621 → HLS 810). If you don't have a DDC number, ask me for
   it rather than guessing — the number ends up stamped on a physical card.

3. **Derive the author code** as the first 3 letters of the surname, uppercase. Only
   fill the `cutter` column if it differs from that default; the script computes it
   otherwise.

4. **Append the row** to `data/books.csv`. Use "Surname, Forename" for `author`, and
   quote any field containing a comma. `added` is today's date in `YYYY-MM-DD`.
   Leave `location` blank if I haven't told you where it's shelved — the card prints
   a write-in line for it.

5. **Confirm the row with me before printing.** Show me the row you added.

6. **Print just this book**, not the whole library — write a one-row CSV to
   `data/new.csv` and run:

   ```
   uv run hls-labels data/new.csv
   ```

   Then remind me to print at **100% / Actual size**, and to check which sticker
   slots are already used on the sheet (`--skip-stickers N`).

Do not update LibraryThing — I do that by hand, and it's the catalog of record.
