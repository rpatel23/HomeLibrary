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
  uv run hls-labels data/books.csv --id "HLS 961-CAR-01"  # named books; repeatable
  uv run hls-labels data/books.csv --skip-stickers 12   # start on a partly-used label sheet
  uv run hls-labels data/books.csv --sticker-barcode    # add a tiny barcode to stickers
  uv run hls-labels data/books.csv --guides             # outline stickers for a plain-paper test

CSV columns: id,title,full_title,author,hls,cutter,ddc,isbn,printed,edition,
             publisher,published,location,added
  id         Key identifier, e.g. HLS 961-CAR-01 — class, author code, sequence number
  title      Short form; the one that prints. full_title is catalogue-only.
  cutter     Author code; defaults to the first 3 letters of the surname
  printed    Year of this copy; goes with isbn, edition and publisher
  published  Year the work first appeared — 1969 for a 1999 Slaughterhouse-Five
  added      ISO 8601 timestamp; drives --recent. Only the date is printed.
  location   Optional; left as a write-in line on the card when blank
Only id, title, author and hls are used for printing; the rest is catalogue detail.
"""

import argparse
import csv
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


def split_id(i):
    """Prefix and body of an identifier.

    'HLS 961-CAR-01' -> ('HLS', '961-CAR-01')
    'HLS-000001'     -> ('HLS', '000001')      legacy sequential form

    Space wins over '-' because the composite body contains hyphens of its own.
    """
    i = i.strip()
    for sep in (" ", "-"):
        if sep in i:
            p, n = i.split(sep, 1)
            return p.upper(), n.strip()
    return "HLS", i


def parse_id(i):
    """('961', 'CAR', '01') from 'HLS 961-CAR-01'; None if not the composite form."""
    parts = split_id(i)[1].split("-")
    if len(parts) != 3:
        return None
    cls, cut, seq = (p.strip() for p in parts)
    if not cls or not cut.isalpha() or not seq.isdigit():
        return None
    return cls.upper(), cut.upper(), seq


def added_date(b):
    """Just the date from `added`, which may be a date or a full timestamp.

    ISO 8601 puts the date first, so the card shows '2026-12-07' whether the row
    holds that or '2026-12-07T21:35:00'.
    """
    return (b.get("added") or "").strip()[:10]


def select_recent(books, n):
    """The n most recently added, newest first.

    `added` is ISO 8601, which sorts correctly as text, so a date-only value from
    an older row still orders against a timestamp. Rows with no date sort last.
    Ties keep the file's own order.
    """
    return sorted(books, key=lambda b: (b.get("added") or "").strip(), reverse=True)[:n]


def fit(c, text, font, size, max_w, min_size=5):
    while size > min_size and c.stringWidth(text, font, size) > max_w:
        size -= 0.25
    return size


def fitted_code128(value, bar_height, max_w, bar_width=0.0085 * inch):
    """A Code128 narrowed to fit `max_w`, or None if it can't without being unscannable.

    Composite identifiers are long enough that the default bar width overflows an
    Avery 5167 label, which would print into the neighbouring sticker.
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
    c.setFont("Helvetica-Bold", 20)
    c.drawString(L + 10, y - 38, f"{b['hls']}  {cutter_for(b)}")
    ddc = b.get("ddc") or "—"
    s = fit(c, ddc, "Helvetica", 12, R - mid - 18)
    c.setFont("Helvetica", s)
    c.drawString(mid + 10, y - 36, ddc)
    y -= box_h + 30

    # Location / added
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
    field("ADDED", added_date(b), L + lw + gap, W - lw - gap)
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
    w, h = t["w"] * inch, t["h"] * inch
    pad = 0.06 * inch
    prefix, num = split_id(b["id"])
    c.setFillColorRGB(*INK)
    if with_barcode:
        bc = fitted_code128(b["id"], 0.2 * inch, w - 2 * pad)
        if bc is None:
            print(
                f"warning: {b['id']} is too long for a barcode on a {t['name']} label; "
                "printing text only",
                file=sys.stderr,
            )
            c.setFont(
                "Helvetica-Bold", fit(c, f"{prefix} {num}", "Helvetica-Bold", 11, w - 2 * pad)
            )
            c.drawCentredString(x + w / 2, y + h / 2 - 4, f"{prefix} {num}")
            return
        bc.drawOn(c, x + (w - bc.width) / 2, y + h - 0.07 * inch - 0.2 * inch)
        c.setFont("Helvetica-Bold", fit(c, f"{prefix} {num}", "Helvetica-Bold", 8, w - 2 * pad))
        c.drawCentredString(x + w / 2, y + 0.07 * inch, f"{prefix} {num}")
    else:
        ns = fit(
            c, num, "Helvetica-Bold", 14, w - 2 * pad - c.stringWidth(prefix + " ", "Helvetica", 9)
        )
        pw = c.stringWidth(prefix + " ", "Helvetica", 9)
        nw = c.stringWidth(num, "Helvetica-Bold", ns)
        sx = x + (w - pw - nw) / 2
        c.setFont("Helvetica", 9)
        c.drawString(sx, y + h / 2 - 4, prefix + " ")
        c.setFont("Helvetica-Bold", ns)
        c.drawString(sx + pw, y + h / 2 - ns / 2 - 0.5, num)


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
    """Warn about duplicate identifiers, and about ones that no longer match their row.

    A composite identifier embeds the class and author code, so editing the `hls`
    or `cutter` column leaves the identifier — already stamped on a card and stuck
    to a book — describing something else. Advisory only: never blocks the PDFs.
    """
    seen = {}
    for b in books:
        i = b["id"].strip()
        seen.setdefault(i, []).append(b)
    for i, rows in seen.items():
        if len(rows) > 1:
            print(f"warning: {i} used by {len(rows)} rows:", file=sys.stderr)
            for b in rows:
                print(f"  {b['title'][:60]}", file=sys.stderr)

    for b in books:
        parsed = parse_id(b["id"])
        if parsed is None:
            continue
        cls, cut, _ = parsed
        want_cls = (b.get("hls") or "").strip().upper()
        want_cut = cutter_for(b)
        if want_cls and cls != want_cls:
            print(
                f"warning: {b['id']} says class {cls} but the hls column says "
                f"{want_cls} ({b['title'][:40]})",
                file=sys.stderr,
            )
        if cut != want_cut:
            print(
                f"warning: {b['id']} says author code {cut} but the row derives "
                f"{want_cut} ({b['title'][:40]})",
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
        for field in ("id", "title", "author", "hls", "ddc", "location"):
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
                elif field == "author":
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
        help="print only the N most recently added, newest first",
    )
    ap.add_argument("--id", action="append", metavar="ID", help="print only these ids; repeatable")
    a = ap.parse_args()
    with open(a.csv, newline="", encoding="utf-8") as f:
        books = [r for r in csv.DictReader(f) if (r.get("id") or "").strip()]

    # Checks run over the whole file: a duplicate id two batches back still matters.
    check_classes(books)
    check_ids(books)
    check_text(books)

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
