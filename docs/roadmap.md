# Ideas not built yet

Nothing here is implemented. In rough order of usefulness:

## HLS schedule file

Write down the HLS classes and their DDC equivalents, so the script can suggest an
HLS number from LibraryThing's DDC number. This is the biggest gap: the HLS
numbering rules aren't written down anywhere yet, which makes step 2 of the
[new-book workflow](conventions.md#workflow-for-a-new-book) a manual judgement
call every time.

## Audit report

Read the LibraryThing **JSON** export and list books with:

- no HLS number
- no location
- a location that doesn't match the bookcase's HLS range

## Shelf-edge labels

Printed labels showing each shelf's HLS range.

## Loose card bookplates

Printed cards laid inside a book as a bookplate or bookmark. No adhesive, so
completely safe for old, valuable, signed or collectible books that won't be
stamped. Print on acid-free cardstock with pigment or laser ink.

The info card the script already produces is close to this — it may just need a
variant layout without the location and notes lines.

## NFC stickers

NTAG213 stickers inside the back cover holding the LibraryThing record URL.
Optional; mainly useful for books without an ISBN.
