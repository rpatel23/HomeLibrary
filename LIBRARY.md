# The HLS library handbook

How books are numbered, marked and shelved. For running the label printer, see
[README.md](README.md).

## Numbering

Two numbers, two jobs. Keeping them apart is the whole design: one says *which
object*, the other says *where it goes*, and only the second is allowed to change.

| | Accession number | Call number |
|---|---|---|
| Example | `HLS-000007` | `835.2 TOL 1899` |
| Answers | which physical object is this | where does it shelve, what is it |
| Stored in | the `id` column | derived from `hls`, `cutter`, `published` |
| Changes | **never** | whenever you reclassify — then reprint the sticker |
| On the sticker | the barcode | the printed line |

**The library is live as of 2026-12-11** — stickers are going into books. "Never" in
the first column now means never, and a change in the second column has a physical
cost. See [Reclassifying a marked book](#reclassifying-a-marked-book).

### Accession number

`HLS-000007` — one past the highest in the file, zero-padded to 6 digits.

- **It encodes nothing on purpose.** An earlier scheme put the class and author
  code in the identifier; that made it readable but also made it wrong the moment
  a book was reclassified, while already stuck inside the book. Nothing in
  `HLS-000007` can go stale.
- Never reuse a number, even after a book leaves the library.
- **Never delete a row.** The next number is derived from the rows present, so
  deleting the highest one makes the next book silently reuse it. Retire a book by
  marking it, not by removing it.
- Each physical copy gets its own, including duplicates of one work.
- Numbers follow acquisition order, so the sequence doubles as the order things
  joined the library.

### Call number

`<HLS class> <author code> <work mark>` — `835.2 TOL 1899`.

| Part | Example | From |
|---|---|---|
| class | `835.2` | the `hls` column; 3 digits, optionally 1–3 decimals (`958.2`, `770.161`) |
| author code | `TOL` | first 3 letters of the surname, uppercase; the `cutter` column overrides it |
| work mark | `1899` | the `published` column — the year the **work** first appeared, not this printing |

A work older than the Common Era, or one only datable to a century, is written as a
zero-padded era year: the *Georgics* is `838 VIR -0029` and Kalidasa's
*Kumarasambhavam* is `871.2 KAL 0400`. Four digits keep CE years sorting correctly as
text; the handful of BCE ones sort backwards among themselves, which is a price worth
paying to keep one format for the column.

The work mark is what makes a call number pick out one work. Without it `835.2 TOL`
covers every Tolstoy novel in the class; with it, *Anna Karenina* is `835.2 TOL 1878`
and *Resurrection* is `835.2 TOL 1899`, and an author's shelf runs in the order they
wrote. `hls-labels` warns when one call number covers two different titles, and when
`published` is blank so there is no work mark at all.

**Two copies of one work share a call number.** That is correct — they belong in the
same place. Their accession numbers tell them apart.

HLS is a **fork** of the Dewey Decimal Classification, not a renaming of it — HLS 200
is "Spirituality and Cosmology" where DDC 200 is Religion, and HLS 0.7 has no
351–359, so DDC 355 has no HLS equivalent. Valid classes come from the HLS schedule
(see [README](README.md#the-hls-schedule)); `hls-labels` warns about classes that
aren't in it.

Dates are ISO 8601. `added` is a timestamp (`2026-12-07T22:21:02`) so that
`hls-labels --recent N` can pick out a batch without a scratch file. Older date-only
values still sort correctly against it. The date the card prints is `acquired`, not
`added` — see [Added and acquired](#added-and-acquired).

**Titles are stored twice.** `title` is the short form that goes on the card and
sticker; `full_title` is the complete one with subtitles, for the catalogue. For
*Slaughterhouse-Five* those are `Slaughterhouse-Five` and `Slaughterhouse-Five, or
The Children's Crusade: A Duty-Dance with Death`. Only `title` is printed — a full
title would blow the card's three-line budget.

### Reclassifying a marked book

Moving a book to a different class is still allowed and always will be — that is why
the two numbers are separate. What changed when printing began is the cost.

The `id`, the barcode and the book's identity are untouched by a reclassification;
nothing about `HLS-000007` can go stale. But the sticker carries the call number as
well, in the large line under the barcode, so after changing `hls`, `cutter` or
`published` that line is wrong on a sticker already inside the book.

```
uv run hls-labels data/books.csv --id HLS-000007    # reprint just that one
```

Then replace the sticker. The old one lifts with a little heat; if it tears, put the
new one in the bottom outer corner rather than fighting the residue.

So: reclassify when the classification is wrong, and don't contort the catalogue to
avoid it. Just don't do it casually in batches — each one is a label and a minute
with a book in your hands.

### Translations

**A translation shelves under its original author**, never the translator. Ferry's
*Georgics* is `838 VIR -0029`, not `838 FER 2005` — you look for Virgil on the shelf,
and a second translation of the same poem belongs beside the first.

So the translator gets its own column rather than going in `author`. `translator` is
display-only: it prints under the author on the card ("translated by David Ferry")
and takes no part in the call number. Store it in natural order, since nothing sorts
on it.

Watch for this in a lookup. Open Library frequently returns **the translator in the
author field** — it gave "Ferry, David" for the Georgics and "Heifetz, Hank" for the
Kumarasambhavam, with the actual poets nowhere in the record. Left uncorrected, that
sends a book to the wrong shelf permanently.

Classical authors are often mononyms. `hls-add` requires `Surname, Forename` for any
name of more than one word, but lets a single word through unchanged, so `Virgil` and
`Kalidasa` are valid authors and give author codes `VIR` and `KAL`.

**`translator` holds the person; `edition` holds the edition.** Before this column
existed the only place for a translator was `edition`, which is why the Karamazov row
once read `edition = "Michael R. Katz translation"` — a spelling that keeps the name
off the card and out of the column meant to hold it. Naming a translation in
`edition` is still right *alongside* a filled-in `translator`, because which
translation a printing reproduces is a fact about that printing.

Sometimes there is no name to record. The Wordsworth *Monte Cristo* reprints an 1846
Chapman & Hall translation whose translator was never identified, so its `translator`
is blank and its `edition` says so. `hls-labels` warns when `edition` mentions a
translation and `translator` is empty, but stays quiet when the edition explains the
blank ("never named", "unattributed", "anonymous", "unknown").

## Adding a book

`data/books.csv` is the **catalog of record** — there is no second system to keep in
step with it.

1. **Look the ISBN up** to get the title, author, dates, publisher and DDC number:
   `uv run hls-lookup 9780394720241`.
2. **Classify.** Derive the HLS class from the DDC number (813.087621 → 810). This is
   a manual judgement — the schedule lists valid classes but records no DDC
   equivalents, and HLS is a fork of Dewey, so the numbers often don't correspond.
3. **Add the row:** `uv run hls-add --isbn … --hls …`, which derives the identifier
   and appends it. `--interactive` walks through every field instead.
4. **Print** the card and sticker. Four books per cardstock sheet.
5. **Mark the book** — stamp the title page, sticker inside the front cover, tuck in
   the card.
6. **Shelve** it in HLS order within its bookcase.

## Metadata lookup

Looking an ISBN up is the *only* thing an outside service is used for. Nothing is
uploaded, nothing is synced, and no account or API key is needed.

| Source | Gives | Notes |
|---|---|---|
| **Open Library** | title, subtitle, author, `printed`, `published`, publisher, pages, **DDC** | Tried first; the only one of the two with a Dewey number or a first-publication year |
| | | DDC comes from the edition where it has one, otherwise voted from the work's editions |
| **Google Books** | title, author, `printed`, publisher, pages | Fallback only. No DDC and no `published`. Rate-limits unauthenticated callers with HTTP 429 |

### Two dates

`printed` is the year of the **copy on the shelf**; `published` is the year the
**work** first appeared. They usually differ — a 1999 Delta paperback of a 1969
novel — and they come from different records, so one field can't serve both.

`printed` belongs with `isbn`, `edition` and `publisher`: those four describe one
physical object and must agree with each other. `published` describes the work and
stays the same across every copy you might own.

Open Library's first-publication year is **the least reliable field either service
returns.** It gives 1956 for Slaughterhouse-Five, published 1969. Treat it as a
suggestion to check, never as something to write unseen.

### Added and acquired

A third pair of dates, for the same reason: one field can't hold two facts.

`added` is when the **row** was written. `hls-add` stamps it and nothing should ever
edit it, because `--recent N` sorts on it. Backdate it and the row stops being
recent — add a book you've owned since 2009, run `--recent 1`, and you print a
different book's card onto label stock.

`acquired` is when the **book** arrived. For something bought and catalogued the
same day these are the same moment, which is why it defaults to `added`; for a book
pulled off your own shelf after fifteen years they have nothing to do with each
other. This is the one to hand-edit, and it is what the card prints.

**Write only the precision you have.** ISO 8601's short forms are the whole point:

| You know | Write |
|---|---|
| The day — a receipt, an order history | `2024-03-15` |
| The month | `2024-03` |
| The year | `2009` |
| Nothing | leave it blank |

No "circa" and no question marks: `2009` already says *I know this to the year*, and
a bare year is honest in a way `2009-01-01` is not. These forms sort correctly
against each other and against a full timestamp, which is why the column can mix
them freely. A blank falls back to `added` on the card, so the card always says
something — but a blank in the file means **unknown**, and that is a better answer
than a year you invented.

`hls-labels` warns when `acquired` holds something it can't read, which matters more
here than elsewhere: the value is sliced, not parsed, so prose doesn't fail — it
just prints. `March 2024` goes on the card as written and `bought circa 2009` comes
out as `bought cir`. The check also catches an impossible date like `2024-02-30` and
anything dated in the future. A blank is never warned about.

### Where the DDC comes from

An edition record carries a Dewey number far less often than not — every Russian
novel in this catalogue came back without one. So the lookup falls back to the
**work's** aggregate, which lists every number any edition carries. That list is
dirty: *Anna Karenina* comes back as `['891.8', '[Fic]', '891.733', '891.734',
'891.73', '823.92']`, mixing the right class with a juvenile-fiction marker, another
Slavic literature, and `823.92` (English fiction) from a misfiled translation.

The pick walks the number digit by digit and stops as soon as the matching
candidates no longer agree by majority. That returns **the broadest number the
editions concur on** — `891.73`, Russian fiction — rather than the most specific,
which is as often as not the outlier. `hls-lookup` says when a number was voted on
and prints the alternatives, because a vote is a suggestion, not an answer.

### Romanise names

Author names come back in Cyrillic (`Достоевский, Фёдор Михайлович`) or in
transliterations carrying diacritics (`Andreĭ Platonovich Platonov`). **Neither can
be printed.** The card's fonts are WinAnsi, so anything outside cp1252 draws as a row
of `n`, and the sticker's barcode encodes the same garbage — silently, with the sheet
coming out of the printer looking fine until you read it.

So romanise before the name reaches a row. `hls-add` refuses an author code that
isn't ASCII letters, since that code goes into the identifier permanently;
`hls-labels` warns about any remaining unprintable text in `id`, `title`, `author`,
`translator`, `hls`, `ddc` or `location`. `full_title` is exempt — it is never printed.

Records are **not** authoritative. Open Library is user-edited and some entries carry
the wrong author or a placeholder title, so confirm what comes back before it reaches
a card. `hls-add --interactive` shows the record and lets you overwrite every field.

A lookup failure and a book that genuinely isn't catalogued are reported differently —
"no record found" means both services were reached and neither had it.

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
field to the schedule nodes would let `hls-add` suggest a class from the DDC number
the lookup already returns.

**Audit report** — list books in `data/books.csv` with no HLS number, no location, or
a location outside its bookcase's range.

**Retired column** — a book that leaves the library still has to keep its row, or its
accession number gets reused. A `retired` date column, blank for active books, would let
`hls-labels` skip it while the number stays claimed.

**Shelf-edge labels** showing each shelf's HLS range.

**Loose card bookplates** — printed cards laid in a book, no adhesive, for the
collectible books that won't be stamped. Acid-free cardstock, pigment or laser ink.
The info card is close to this already; it may just need a variant without the
location and notes lines.

**NFC stickers** (NTAG213) inside the back cover holding the book's identifier.
Mainly useful for books without an ISBN.
