# Ideas not built yet

Nothing here is implemented. In rough order of usefulness:

## DDC to HLS mapping

The HLS schedule now exists and is wired in — see [schedule.md](schedule.md) — but
it records **only HLS codes and titles, no DDC equivalents**. So the script can tell
you a class is wrong; it can't tell you which class is right.

Mapping DDC to HLS is still manual, and that's the slow part of step 2 of the
[new-book workflow](conventions.md#workflow-for-a-new-book). HLS is a *fork* of DDC,
not a renaming of it, so the mapping can't be inferred: HLS 200 is "Spirituality and
Cosmology" where DDC 200 is Religion, and HLS 0.7 has no 351–359 at all, so DDC 355
(Military science) has no HLS equivalent at that level.

Adding a `ddc` field to the schedule nodes would let `hls-labels` suggest a class
from the DDC number LibraryThing already supplies.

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
