# The HLS library handbook

How books are numbered, marked and shelved. For running the label printer, see
[README.md](README.md).

## Numbering

**Key identifier:** `HLS-` + a 6-digit sequence number — `HLS-000001`, `HLS-000002`, …

- Never reuse a number, even after a book leaves the library.
- Each physical copy gets its own, including duplicates.

**Call number:** `<HLS class> <author code>`, e.g. `810 VON`. The author code is the
first 3 letters of the surname, uppercase; the script derives it when the `cutter`
column is blank.

HLS is a **fork** of the Dewey Decimal Classification, not a renaming of it — HLS 200
is "Spirituality and Cosmology" where DDC 200 is Religion, and HLS 0.7 has no
351–359, so DDC 355 has no HLS equivalent. Valid classes come from the HLS schedule
(see [README](README.md#the-hls-schedule)); `hls-labels` warns about classes that
aren't in it.

Dates are ISO: `YYYY-MM-DD`.

## Adding a book

1. **Add to LibraryThing.** Scan the ISBN; LT fills in the DDC number.
2. **Classify.** Derive the HLS class from the DDC number (813.087621 → 810). This is
   a manual judgement — the schedule lists valid classes but records no DDC
   equivalents.
3. **Assign the next ID.** In LibraryThing, put it in **Barcode**, the call number in
   **Other call number**, and the location as a **Collection**.
4. **Add a row to `data/books.csv`.**
5. **Print** the card and sticker. Four books per cardstock sheet.
6. **Mark the book** — stamp the title page, sticker inside the front cover, tuck in
   the card.
7. **Shelve** it in HLS order within its bookcase.

## LibraryThing

LibraryThing is the **catalog of record**. This repo prints cards and stickers; it is
not a second database.

| Data | LibraryThing field | Example |
|---|---|---|
| HLS call number | **Other call number** | `810 VON` — no `HLS` prefix, so it sorts by number |
| Key identifier | **Barcode** | `HLS-000001` |
| Location | **Collections** | `📍 Study – Case B` — shared prefix keeps locations together |
| Real DDC number | **Dewey / DDC** | `813.087621` — leave as LT fills it |
| Subjects, condition, signed, 1st ed | **Tags** | Don't put locations here, or topic search gets cluttered |

In **Settings → Your books**, set the call number system to **"Personal or custom"**
so the Call number column uses Other call number.

Limitations, as of November 2026:

- **No bulk edit** for Other call number — set it when you add the book.
- **Use the JSON export** for scripting; TSV and Excel omit fields.
- **MARC import** can map to Other call number and Barcode, useful for batches.
- **ISBN scanning** works in the website search with a USB or Bluetooth scanner. The
  app's scanner is mainly for *adding* books.

## Marking

Three marks. **None go on the spine or outside cover.**

| Mark | Where |
|---|---|
| Ownership stamp | Title page, bottom outer corner |
| ID sticker (`HLS 000001`) | Inside front cover, top outer corner |
| Info card (4.25″ × 5.5″) | Tucked in the book |

### The stamp

**Decided: a custom round ink stamp with Ranger Archival Ink, Jet Black.** Not an
embosser, not adhesive bookplates. No glue or cutting, fast enough to do a shelf in
minutes, and archival ink won't fade, bleed through or harm the paper.

- Custom **round seal** from `assets/seal.png`.
- **Wood-mounted rubber, not self-inking** — self-inkers use dye ink and clog on
  archival ink.
- About **1.625″–2″** diameter. Order **with no ink pad**.
- Suppliers considered: Simply Stamps, Zazzle, RubberStamps.net, ExlibrisGallery on
  Etsy (sends a proof first).

**Artwork** must be pure black on white (no grey or gradients), SVG/PDF or 600+ dpi
PNG, bold lines, no tiny text — or the engraving loses detail.

**Ink:** Ranger Archival Ink, Jet Black — acid-free, permanent, waterproof,
fade-resistant. The 2″ × 3″ pad fits a 1.625″ stamp; get the jumbo (4.25″ × 6.25″)
for a 2″ stamp. Re-inkers available. Sepia works for a warmer look but blurs fine
detail.

**Technique:** tap lightly on the pad, press **straight down without rocking**,
cardstock behind the page, let it dry a few seconds before closing. Avoid glossy
inside covers. Test on scrap and a cheap paperback first. Wipe with a damp cloth
after use — staining of the rubber is normal.

### Placement

Use the **title page**, not "the first blank page" — every book has a title page,
while blank pages and endpapers vary.

1. **Default:** bottom outer corner, ½–¾″ from both edges. The publisher's logo is
   usually bottom centre, so the corner is clear.
2. **If taken** (decoration, or a two-page title spread): the **half-title page**,
   same corner.
3. **Last resort:** the **copyright page**, bottom margin.

Keep it off text and away from the gutter; overlapping printed margin is fine. Same
spot every time, so it looks deliberate. **Avoid the front free endpaper** — many
paperbacks lack one, and it's the page most often torn out.

### Sticker

Inside front cover, **top outer corner**, ½″ from the edges. **Keep clear of the
hinge**, where the cover flexes and stickers lift. If a bookplate or inscription is
there, use the bottom corner.

### Books not to mark

**Rare, old, signed or collectible: no stamp, no sticker.** Write the ID in **soft
pencil** in the top outer corner of the first free page (`HLS 000001`) — the
booksellers' convention, and reversible.

## Shelving

- Shelve in **HLS call-number order**.
- Track location at **bookcase level** (room + case), not shelf level.
- Ideally each bookcase holds a continuous range, e.g. *Study – Case B = 800–849*. A
  book's place then follows from its number, and you only update the location when it
  leaves that range.

## Not built yet

**DDC to HLS mapping** — the biggest gap. The schedule records only `code`, `title`
and `subcategories`, no DDC equivalents, so step 2 above stays manual. Adding a `ddc`
field to the schedule nodes would let the script suggest a class from the DDC number
LibraryThing already supplies.

**Audit report** — read the LibraryThing JSON export and list books with no HLS
number, no location, or a location outside its bookcase's range.

**Shelf-edge labels** showing each shelf's HLS range.

**Loose card bookplates** — printed cards laid in a book, no adhesive, for the
collectible books that won't be stamped. Acid-free cardstock, pigment or laser ink.
The info card is close to this already; it may just need a variant without the
location and notes lines.

**NFC stickers** (NTAG213) inside the back cover holding the LibraryThing record URL.
Mainly useful for books without an ISBN.
