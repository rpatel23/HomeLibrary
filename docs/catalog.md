# LibraryThing field mapping

LibraryThing is the **catalog of record**. This repo only prints the physical cards
and stickers; it is not a second database.

| Data | LibraryThing field | Example | Notes |
|---|---|---|---|
| HLS call number | **Other call number** | `810 VON` | Leave off the `HLS` prefix so the catalog sorts by number |
| Key identifier | **Barcode** | `HLS-000001` | Matches the barcode on the printed card |
| Location | **Collections** | `📍 Study – Case B` | Use a shared prefix so location collections sort together |
| Real DDC number | **Dewey / DDC** | `813.087621` | Leave as LT fills it. Reference, and the starting point for the HLS number |
| Subjects, condition, signed, first edition | **Tags** | `signed`, `1st ed` | Don't put locations in tags, or topic searching gets cluttered |

In **Settings → Your books**, set the default call number system to
**"Personal or custom"** so the *Call number* column and sorting use Other call
number.

## Known LibraryThing limitations

Recorded as of **November 2026** — worth re-checking before relying on any of these.

- **No bulk edit for Other call number.** It's set one book at a time, so set it
  when you add the book.
- **Export formats differ.** The **JSON** export is the most complete; TSV and Excel
  leave out some fields. Use JSON for any scripting.
- **MARC import** can map fields to Other call number and Barcode, which helps for
  batches of new books.
- **ISBN scanning** in the LT website search works with a USB or Bluetooth scanner.
  The mobile app's scanner is mainly for *adding* books.
