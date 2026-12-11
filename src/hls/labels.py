#!/usr/bin/env python3
"""HLS label maker — info cards + small ID stickers from books.csv.

Outputs
  hls-cards.pdf      Info card / bookmark, 4.25" x 5.5" (quarter of US Letter),
                     4 per sheet of cardstock. Cut once across, once down.
  hls-stickers.pdf   Small key-identifier stickers, Avery 5167 / 8167
                     (0.5" x 1.75", 80 per sheet), for inside the book.

Usage
  uv run hls-labels data/books.csv
  uv run hls-labels data/books.csv --recent 3           # the 3 most recently added
  uv run hls-labels data/books.csv --id HLS-000007        # named books; repeatable
  uv run hls-labels data/books.csv --skip-stickers 12   # start on a partly-used label sheet
  uv run hls-labels data/books.csv --sticker-barcode    # add a tiny barcode to stickers
  uv run hls-labels data/books.csv --guides             # outline stickers for a plain-paper test

CSV columns: id,title,full_title,author,translator,hls,cutter,ddc,isbn,printed,
             edition,publisher,published,location,added,acquired
  id         Accession number, e.g. HLS-000007. Immutable; the barcode encodes it.
  hls        HLS class. With `cutter` and `published` it forms the call number,
             e.g. '835.2 TOL 1878' — where the book shelves, which may change.
  title      Short form; the one that prints. full_title is catalogue-only.
  author     'Surname, Forename'; the author code comes from the surname
  translator Optional, natural order ('David Ferry'). Printed under the author,
             never part of the call number — a translation shelves under its
             original author.
  cutter     Author code; defaults to the first 3 letters of the surname
  printed    Year of this copy; goes with isbn, edition and publisher
  published  Year the work first appeared — 1969 for a 1999 Slaughterhouse-Five
  added      ISO 8601 timestamp, written by hls-add. Drives --recent, so never
             backdate it — do that and --recent stops finding the new row.
  acquired   When the book arrived, as much of it as you know: 2009, 2009-06 or
             2009-06-14. Defaults to `added`; this is the one to hand-edit, and
             it is what the card prints. Blank falls back to `added`.
  location   Optional; left as a write-in line on the card when blank
Only id, title, author, translator and hls are printed; the rest is catalogue detail.
"""

import argparse
import csv
import datetime as dt
import sys

from reportlab.graphics.barcode import code128
from reportlab.lib.pagesizes import letter
from reportlab.lib.units import inch
from reportlab.lib.utils import simpleSplit
from reportlab.pdfgen import canvas

from hls import schedule, utf8_console

PAGE_W, PAGE_H = letter
INK = (0.12, 0.12, 0.12)
MUTED = (0.45, 0.45, 0.45)
RULE = (0.78, 0.78, 0.78)

STICKER = dict(
    name="Avery 5167", cols=4, rows=20, w=1.75, h=0.5, left=0.30, top=0.50, hpitch=2.05, vpitch=0.5
)


def cutter_for(b):
    if (b.get("cutter") or "").strip():
        return b["cutter"].strip().upper()
    surname = b["author"].split(",")[0].strip()
    return "".join(ch for ch in surname if ch.isalpha())[:3].upper()


def call_number(b):
    """Where the book sits: `<class> <author code> <work mark>`.

    '835.2 TOL 1878' for Anna Karenina, '835.2 TOL 1899' for Resurrection. The
    work mark is `published`, the year the work first appeared — it separates two
    works by one author in one class, and shelves an author chronologically.

    Two physical copies of one work share a call number. That is correct: the id
    tells copies apart, the call number says where they both belong.
    """
    parts = [(b.get("hls") or "").strip(), cutter_for(b), (b.get("published") or "").strip()]
    return " ".join(p for p in parts if p)


def split_id(i):
    """Prefix and body of an identifier.

    'HLS-000007'     -> ('HLS', '000007')
    'HLS 961-CAR-01' -> ('HLS', '961-CAR-01')   superseded composite form

    Space wins over '-' because the old composite body contained hyphens of its own.
    """
    i = i.strip()
    for sep in (" ", "-"):
        if sep in i:
            p, n = i.split(sep, 1)
            return p.upper(), n.strip()
    return "HLS", i


def acquired_date(b):
    """What the card prints for the date: `acquired`, falling back to `added`.

    `acquired` carries only the precision there is — '2009', '2009-06' or
    '2009-06-14' — so this truncates a timestamp but leaves a short value alone.
    A card for a book owned since 2009 should say 2009, not the day the row was
    typed in, which is all `added` can tell you.
    """
    return ((b.get("acquired") or "").strip() or (b.get("added") or "").strip())[:10]


def select_recent(books, n):
    """The n most recently added, newest batch first.

    `added` is ISO 8601, which sorts correctly as text, so a date-only value from
    an older row still orders against a timestamp. Rows with no date sort last,
    so a row whose `added` is empty is never picked as recent.

    Not strictly newest-first: `added` is stamped to the second, and the sort is
    stable, so rows sharing a second keep the file's order — ascending accession.
    One batch added in the same second therefore prints oldest-first within
    itself, which is the order you want on a sheet, while separate batches still
    come back newest first. The selection is unaffected either way.
    """
    return sorted(books, key=lambda b: (b.get("added") or "").strip(), reverse=True)[:n]


def fit(c, text, font, size, max_w, min_size=5):
    while size > min_size and c.stringWidth(text, font, size) > max_w:
        size -= 0.25
    return size


def fitted_code128(value, bar_height, max_w, bar_width=0.0085 * inch):
    """A Code128 narrowed to fit `max_w`, or None if it can't without being unscannable.

    Accession ids are fixed width, so this no longer fires in normal use — it was
    written for the old composite identifiers, where `HLS 770.161-WOO-01` measured
    1.98" on a 1.75" label and printed into the neighbouring sticker. Kept as a
    guard: a hand-written id could still be long.
    """
    bc = code128.Code128(value, barHeight=bar_height, barWidth=bar_width, quiet=False)
    if bc.width <= max_w:
        return bc
    # 0.99 keeps float rounding in the module arithmetic from landing a hair over.
    shrunk = bar_width * max_w / bc.width * 0.99
    if shrunk < 0.0065 * inch:  # below this a phone camera stops reading it reliably
        return None
    return code128.Code128(value, barHeight=bar_height, barWidth=shrunk, quiet=False)


# ---------------------------------------------------------------- info card
CARD_W, CARD_H = 4.25 * inch, 5.5 * inch


def draw_card(c, ox, oy, b):
    m = 0.35 * inch
    L, R = ox + m, ox + CARD_W - m
    W = R - L
    y = oy + CARD_H - m

    def col(rgb):
        c.setFillColorRGB(*rgb)

    # Header: system name + key identifier
    prefix, num = split_id(b["id"])
    col(MUTED)
    c.setFont("Helvetica", 7)
    c.drawString(L, y - 7, "HOME LIBRARY SYSTEM")
    col(INK)
    c.setFont("Helvetica-Bold", 22)
    c.drawRightString(R, y - 20, num)
    c.setFont("Helvetica", 11)
    c.drawRightString(R - c.stringWidth(num, "Helvetica-Bold", 22) - 4, y - 20, prefix)
    y -= 30
    c.setStrokeColorRGB(*INK)
    c.setLineWidth(1.2)
    c.line(L, y, R, y)

    # Title + author
    y -= 24
    col(INK)
    tsize = 17
    lines = simpleSplit(b["title"], "Times-Bold", tsize, W)
    if len(lines) > 3:
        tsize = 14
        lines = simpleSplit(b["title"], "Times-Bold", tsize, W)[:3]
    c.setFont("Times-Bold", tsize)
    for ln in lines:
        c.drawString(L, y, ln)
        y -= tsize * 1.15
    y -= 1
    c.setFont("Times-Italic", 12)
    c.drawString(L, y, b["author"][:60])
    # A translator is credited under the author, not in the call number: the
    # Georgics shelves under Virgil whoever rendered it.
    trans = (b.get("translator") or "").strip()
    if trans:
        y -= 13
        col(MUTED)
        c.setFont("Times-Italic", 9)
        c.drawString(L, y, f"translated by {trans[:60]}")
        col(INK)
    y -= 22

    # Classification block
    box_h = 0.72 * inch
    c.setStrokeColorRGB(*RULE)
    c.setLineWidth(0.6)
    c.roundRect(L, y - box_h, W, box_h, 5, stroke=1, fill=0)
    mid = L + W * 0.55
    c.line(mid, y - box_h + 8, mid, y - 8)
    col(MUTED)
    c.setFont("Helvetica", 6.5)
    c.drawString(L + 10, y - 13, "HLS CALL NUMBER")
    c.drawString(mid + 10, y - 13, "DDC")
    col(INK)
    call = call_number(b)
    # The work mark makes this longer than the old '835.2  TOL', so it has to fit.
    c.setFont("Helvetica-Bold", fit(c, call, "Helvetica-Bold", 20, mid - L - 20))
    c.drawString(L + 10, y - 38, call)
    ddc = b.get("ddc") or "—"
    s = fit(c, ddc, "Helvetica", 12, R - mid - 18)
    c.setFont("Helvetica", s)
    c.drawString(mid + 10, y - 36, ddc)
    y -= box_h + 30

    # Location / acquired
    def field(label, value, x, w):
        col(MUTED)
        c.setFont("Helvetica", 6.5)
        c.drawString(x, y + 12, label)
        c.setStrokeColorRGB(*RULE)
        c.setLineWidth(0.6)
        c.line(x, y - 3, x + w, y - 3)
        if value:
            col(INK)
            c.setFont("Helvetica", 10)
            c.drawString(x, y, fit_str(value, w))

    def fit_str(v, w):
        while c.stringWidth(v, "Helvetica", 10) > w and len(v) > 1:
            v = v[:-1]
        return v

    gap = 12
    lw = W * 0.62
    field("LOCATION", (b.get("location") or "").strip(), L, lw)
    field("ACQUIRED", acquired_date(b), L + lw + gap, W - lw - gap)
    y -= 28

    # Notes lines
    col(MUTED)
    c.setFont("Helvetica", 6.5)
    c.drawString(L, y, "NOTES")
    barcode_top = oy + m + 0.55 * inch
    c.setStrokeColorRGB(*RULE)
    c.setLineWidth(0.5)
    ly = y - 18
    while ly > barcode_top + 6:
        c.line(L, ly, R, ly)
        ly -= 18

    # Barcode footer
    col(INK)
    bc = code128.Code128(b["id"], barHeight=0.38 * inch, barWidth=0.012 * inch)
    bc.drawOn(c, L - bc.lquiet, oy + m + 0.1 * inch)
    col(MUTED)
    c.setFont("Courier", 7.5)
    c.drawString(L, oy + m - 1, b["id"])
    c.setFont("Helvetica", 6.5)
    c.drawRightString(R, oy + m - 1, "Please return to its shelf")


def make_cards(books, out):
    c = canvas.Canvas(out, pagesize=letter)
    c.setTitle("HLS info cards")
    slots = [(0, CARD_H), (CARD_W, CARD_H), (0, 0), (CARD_W, 0)]
    for i in range(0, len(books), 4):
        for b, (x, y) in zip(books[i : i + 4], slots, strict=False):
            draw_card(c, x, y, b)
        # cut guides: centre cross + edge ticks
        c.setStrokeColorRGB(*RULE)
        c.setLineWidth(0.4)
        c.setDash(3, 4)
        c.line(CARD_W, 0, CARD_W, PAGE_H)
        c.line(0, CARD_H, PAGE_W, CARD_H)
        c.setDash()
        c.showPage()
    c.save()


# ---------------------------------------------------------------- stickers
def sticker_cells(t):
    for r in range(t["rows"]):
        for col_ in range(t["cols"]):
            yield (
                (t["left"] + col_ * t["hpitch"]) * inch,
                PAGE_H - (t["top"] + r * t["vpitch"] + t["h"]) * inch,
            )


def draw_sticker(c, x, y, b, t, with_barcode):
    """Two readers on one label: the scanner reads the id, you read the call number.

    The id is what never changes, so it is what the barcode encodes. The call
    number is what you need when the book is in your hand and you want to know
    where it goes back.
    """
    w, h = t["w"] * inch, t["h"] * inch
    pad = 0.06 * inch
    prefix, num = split_id(b["id"])
    ident = f"{prefix} {num}"
    call = call_number(b)
    c.setFillColorRGB(*INK)

    if with_barcode:
        bc = fitted_code128(b["id"], 0.2 * inch, w - 2 * pad)
        if bc is None:
            print(
                f"warning: {b['id']} is too long for a barcode on a {t['name']} label; "
                "printing text only",
                file=sys.stderr,
            )
        else:
            bc.drawOn(c, x + (w - bc.width) / 2, y + h - 0.06 * inch - 0.2 * inch)
            c.setFont("Helvetica-Bold", fit(c, call, "Helvetica-Bold", 8, w - 2 * pad))
            c.drawCentredString(x + w / 2, y + 0.065 * inch, call)
            return
        # Barcode refused: fall back to both lines as text.
        c.setFont("Helvetica", fit(c, ident, "Helvetica", 8, w - 2 * pad))
        c.drawCentredString(x + w / 2, y + h / 2 + 2, ident)
        c.setFont("Helvetica-Bold", fit(c, call, "Helvetica-Bold", 10, w - 2 * pad))
        c.drawCentredString(x + w / 2, y + h / 2 - 11, call)
        return

    # No barcode: the id small above, the call number large below, since the call
    # number is the one you read off a shelf.
    c.setFont("Helvetica", fit(c, ident, "Helvetica", 8, w - 2 * pad))
    c.drawCentredString(x + w / 2, y + h - 0.16 * inch, ident)
    cs = fit(c, call, "Helvetica-Bold", 14, w - 2 * pad)
    c.setFont("Helvetica-Bold", cs)
    c.drawCentredString(x + w / 2, y + 0.09 * inch, call)


def make_stickers(books, out, skip, with_barcode, guides):
    t = STICKER
    c = canvas.Canvas(out, pagesize=letter)
    c.setTitle("HLS ID stickers")
    slots = list(sticker_cells(t))
    i, start = 0, skip
    while i < len(books):
        if guides:
            c.setStrokeColorRGB(*RULE)
            c.setLineWidth(0.3)
            for x, y in slots:
                c.roundRect(x, y, t["w"] * inch, t["h"] * inch, 4, stroke=1, fill=0)
        for s in range(start, len(slots)):
            if i >= len(books):
                break
            draw_sticker(c, *slots[s], books[i], t, with_barcode)
            i += 1
        start = 0
        c.showPage()
    c.save()


def check_classes(books):
    """Warn about `hls` values that aren't real HLS classes.

    Advisory only: never blocks the PDFs or changes the exit code. Silent when
    HLS_SCHEDULE_PATH isn't set.
    """
    try:
        sched = schedule.load()
    except schedule.ScheduleError as e:
        print(f"warning: could not check HLS classes: {e}", file=sys.stderr)
        return
    if sched is None:
        return

    bad = []
    for b in books:
        code = (b.get("hls") or "").strip()
        if code and code not in sched.codes:
            bad.append((b, code))
    if bad:
        codes = sorted({c for _, c in bad})
        print(
            f"warning: {len(codes)} HLS class(es) not in schedule "
            f"{sched.version}: {', '.join(codes)}",
            file=sys.stderr,
        )
        for b, code in bad:
            print(f"  {b['id']}  {code}  {b['title'][:48]}", file=sys.stderr)


def check_ids(books):
    """Warn about duplicate identifiers and about call numbers covering two works.

    The identifier holds no mutable data, so it cannot drift out of step with its
    row — that is the point of separating it from the call number. What can go
    wrong is a call number that no longer picks out one work, which happens when
    `published` is missing or two works share class, author and year.

    Advisory only: never blocks the PDFs.
    """
    seen = {}
    for b in books:
        seen.setdefault(b["id"].strip(), []).append(b)
    for i, rows in seen.items():
        if len(rows) > 1:
            print(f"warning: {i} used by {len(rows)} rows:", file=sys.stderr)
            for b in rows:
                print(f"  {b['title'][:60]}", file=sys.stderr)

    # Same call number on two different titles. Two copies of one work sharing it
    # is correct, so compare titles rather than counting rows.
    calls = {}
    for b in books:
        calls.setdefault(call_number(b), set()).add(b["title"].strip())
    for call, titles in sorted(calls.items()):
        if len(titles) > 1:
            print(
                f"warning: call number {call!r} covers {len(titles)} different works:",
                file=sys.stderr,
            )
            for t in sorted(titles):
                print(f"  {t[:60]}", file=sys.stderr)
            print("  set `published`, or give one a `cutter` override", file=sys.stderr)

    for b in books:
        if not (b.get("published") or "").strip():
            print(
                f"warning: {b['id']} has no `published`, so its call number is "
                f"{call_number(b)!r} with no work mark ({b['title'][:40]})",
                file=sys.stderr,
            )


def check_translator(books):
    """Warn when a translator looks to be hiding in `edition`.

    Before `translator` existed, the only place to put one was `edition` — the
    Karamazov row read `edition = "Michael R. Katz translation"`. That spelling
    keeps the name off the card and out of any search of the column that is
    supposed to hold it, so it is worth catching on the way past.

    An `edition` naming a translation is fine once `translator` is filled in:
    "which translation" is a genuine fact about an edition. It is also fine when
    the edition says there is no name to record — the Wordsworth Monte Cristo
    reprints an 1846 translation whose translator was never identified, so a
    blank `translator` there is the answer, not an omission.

    Advisory only, like the other checks.
    """
    for b in books:
        edition = (b.get("edition") or "").strip()
        low = edition.lower()
        if any(p in low for p in ("never named", "unattributed", "anonymous", "unknown")):
            continue  # the edition already explains the blank
        if "translat" in low and not (b.get("translator") or "").strip():
            print(
                f"warning: {b['id']} mentions a translation in `edition` "
                f"({edition!r}) but `translator` is empty",
                file=sys.stderr,
            )
            print(
                "  move the name to `translator` — it prints on the card and is "
                "not part of the call number",
                file=sys.stderr,
            )


def check_acquired(books):
    """Warn when `acquired` is not a date the card can print.

    `acquired` is the one column filled in by hand rather than by `hls-add`, so it
    is the one that collects prose. It is read with a plain slice, not a parser:
    the first ten characters are drawn on the card and the rest is dropped. That
    is deliberate — it lets one column hold '2009', '2009-06' and a full timestamp
    at once — but it means a value this tool cannot read fails quietly. 'March
    2024' prints as 'March 2024', and 'bought circa 2009' prints as 'bought cir'.

    So the shapes are checked rather than assumed:

        2009            the year, and nothing more is claimed
        2009-06         the month
        2009-06-14      the day
        2009-06-14T...  a full timestamp, as hls-add writes it

    Blank is not a problem. It means the date is unknown, which is a better answer
    than an invented year, and the card falls back to `added`.

    A date that is well-formed but impossible — 2024-02-30, or a year still in the
    future — is also worth a word, since the likeliest cause is a typo in a column
    where every value was typed out by hand.

    Advisory only, like the other checks: warns and gets out of the way.
    """
    shapes = (
        ("%Y", 4),
        ("%Y-%m", 7),
        ("%Y-%m-%d", 10),
        ("%Y-%m-%dT%H:%M:%S", 19),
    )
    this_year = dt.date.today().year
    for b in books:
        raw = b.get("acquired") or ""
        v = raw.strip()
        if not v:
            continue  # unknown, deliberately
        if raw != v:
            print(
                f"warning: {b['id']} has whitespace around `acquired` ({raw!r})",
                file=sys.stderr,
            )
        # The shape is picked by length, so screen out prose first: 'March 2024'
        # is ten characters and would otherwise be reported as an impossible day
        # rather than as not a date at all.
        digits_only = set(v) <= set("0123456789-T:")
        fmt = next((f for f, n in shapes if len(v) == n), None) if digits_only else None
        if fmt is None:
            print(
                f"warning: {b['id']} has `acquired` = {v!r}, which is not a date "
                f"({b['title'][:40]})",
                file=sys.stderr,
            )
            print(
                "  write only the precision you have: 2009, 2009-06 or 2009-06-14. "
                "Leave it blank if you don't know",
                file=sys.stderr,
            )
            continue
        try:
            dt.datetime.strptime(v, fmt)
        except ValueError:
            print(
                f"warning: {b['id']} has `acquired` = {v!r}, which is not a real "
                f"date ({b['title'][:40]})",
                file=sys.stderr,
            )
            continue
        if int(v[:4]) > this_year:
            print(
                f"warning: {b['id']} has `acquired` = {v!r}, which is in the future "
                f"({b['title'][:40]})",
                file=sys.stderr,
            )


def unrenderable(s):
    """The characters in `s` that the PDF's fonts cannot draw.

    reportlab's standard fonts use WinAnsiEncoding — cp1252. Anything outside it
    is drawn as a substitute glyph with no error raised: a Cyrillic author comes
    out as a row of 'n', and a Code128 of the same text encodes that garbage.
    The sheet prints, looks wrong, and nothing told you.
    """
    bad = []
    for ch in s:
        try:
            ch.encode("cp1252")
        except UnicodeEncodeError:
            if ch not in bad:
                bad.append(ch)
    return bad


def check_text(books):
    """Warn about text that won't survive the PDF's encoding.

    Only the fields that actually reach paper: a full title kept for the
    catalogue can hold anything. Advisory, like the other checks — romanising a
    name is the user's call, not something to guess at.
    """
    for b in books:
        for field in ("id", "title", "author", "translator", "hls", "ddc", "location"):
            bad = unrenderable(b.get(field) or "")
            if bad:
                print(
                    f"warning: {b['id']} has characters in `{field}` that cannot be "
                    f"printed and will come out as garbage: {' '.join(bad)}",
                    file=sys.stderr,
                )
                if field == "id":
                    print(
                        "  this is encoded in the sticker's barcode too; set `cutter` "
                        "to an A-Z code and reprint",
                        file=sys.stderr,
                    )
                elif field in ("author", "translator"):
                    print("  romanise the name", file=sys.stderr)


def main():
    utf8_console()  # warnings print book titles; cp1252 can't hold all of them
    ap = argparse.ArgumentParser()
    ap.add_argument("csv")
    ap.add_argument("--cards", default="hls-cards.pdf")
    ap.add_argument("--stickers", default="hls-stickers.pdf")
    ap.add_argument(
        "--skip-stickers", type=int, default=0, help="sticker slots already used on first sheet"
    )
    ap.add_argument("--sticker-barcode", action="store_true")
    ap.add_argument("--guides", action="store_true")
    ap.add_argument(
        "--recent",
        type=int,
        metavar="N",
        help="print only the N most recently added (a same-second batch keeps file order)",
    )
    ap.add_argument("--id", action="append", metavar="ID", help="print only these ids; repeatable")
    a = ap.parse_args()
    with open(a.csv, newline="", encoding="utf-8") as f:
        books = [r for r in csv.DictReader(f) if (r.get("id") or "").strip()]

    # Checks run over the whole file: a duplicate id two batches back still matters.
    check_classes(books)
    check_ids(books)
    check_text(books)
    check_translator(books)
    check_acquired(books)

    if a.id:
        wanted = {i.strip().upper() for i in a.id}
        books = [b for b in books if b["id"].strip().upper() in wanted]
        missing = wanted - {b["id"].strip().upper() for b in books}
        if missing:
            print(f"error: no such id: {', '.join(sorted(missing))}", file=sys.stderr)
            return 1
    if a.recent is not None:
        if a.recent < 1:
            print("error: --recent needs a positive count", file=sys.stderr)
            return 1
        books = select_recent(books, a.recent)
    if not books:
        print("error: nothing to print", file=sys.stderr)
        return 1

    make_cards(books, a.cards)
    make_stickers(books, a.stickers, a.skip_stickers, a.sticker_barcode, a.guides)
    print(f"{len(books)} book(s) -> {a.cards}, {a.stickers}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
