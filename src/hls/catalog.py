"""A printable catalogue of the library — the viewer's listing, as paper.

    uv run hls-catalog data/books.csv

Three sequences, because paper has no search box:

  1. **The classified shelf list**, grouped by HLS class in call-number order. This
     is the one that matches the shelf, so you can walk along with it in hand.
  2. **The author index**, A–Z, one line per book with its call number. This is the
     paper substitute for the search box: an author in two classes appears once
     here, and twice in the shelf list.
  3. **The publisher list**, A–Z, titles run together beside each name. The densest
     thing in the document and the least complete on purpose — it answers what else
     came from one house, and sends you to the shelf list for anything more.

It reads `data/books.csv` and nothing else, runs the same advisory checks
`hls-labels` runs, and imports the call number and accession number from
`labels.py` rather than reimplementing them — a catalogue that disagrees with the
sticker in the book would be worse than no catalogue.

The document carries the date it was printed, on every page. A shelf list with no
date on it is a trap: there is no way to tell a current one from one from before
the last nine books went in. Reprint after adding books; the old copy is then
visibly older, not just wrong.

Unlike the viewer, this runs in Python, so it reads the schedule directly from
HLS_SCHEDULE_PATH and can title a section with its whole trail. Without the
schedule it prints bare codes and says so.
"""

import argparse
import csv
import datetime as dt
import sys

from reportlab.lib.pagesizes import letter
from reportlab.lib.units import inch
from reportlab.pdfgen import canvas

from hls import schedule, utf8_console
from hls.labels import (
    acquired_date,
    call_number,
    check_acquired,
    check_classes,
    check_ids,
    check_text,
    check_translator,
    cutter_for,
)
from hls.viewer import ancestry

PAGE_W, PAGE_H = letter
MARGIN = 0.62 * inch
CALL_W = 1.18 * inch  # the left column the call numbers line up in
BOOK_INDENT = 0.22 * inch  # books sit inside the class heading, never level with it
INK = (0.1, 0.1, 0.1)
MUTED = (0.42, 0.42, 0.42)
RULE = (0.72, 0.72, 0.72)

# A class code and a book's call number are both short bold monospace strings that
# begin with the same digits, so telling them apart needs more than one signal.
# Three, none of which depends on the others surviving:
#
#   shape     the class code is reversed out of a solid navy chip, the only white
#             text on the page; a call number is never in a box
#   position  the heading starts at the margin and the books are indented inside
#             it, so the two never share a column — this one survives photocopying
#   colour    navy for the classification, black for the book, matching the
#             viewer's #000080 accent so page and screen agree
#
# Navy rather than a brighter hue because this is printed: it stays near-black in
# greyscale, where a lighter colour would come out weaker than the body text and
# invert the hierarchy. The band is light enough to print as a faint grey.
NAVY = (0, 0, 0.5)
NAVY_MUTED = (0.28, 0.28, 0.45)
BAND = (0.886, 0.902, 0.957)
WHITE = (1, 1, 1)

BODY = "Helvetica"
BOLD = "Helvetica-Bold"
MONO = "Courier-Bold"
MONO_LIGHT = "Courier"

INDEX_SECTION = "Authors, A–Z"
PUBLISHER_SECTION = "Publishers, listed"
PUB_W = 1.78 * inch  # the left column of the publisher list

# A class heading is set smaller than the books beneath it. The chip, the band and
# the outdent separate it; size would only make it shout over the titles.
# Kept off 9.5, which is the book title's size: a class name set identically to the
# titles beneath it is the very confusion the chip and the outdent exist to prevent.
CLASS_CODE_PT = 9
CLASS_NAME_PT = 9


def year_text(v):
    """A readable year from `published`, which is a zero-padded era year.

    '-0441' -> '441 BCE', '0400' -> '400 CE', '1864' -> '1864'. The call number
    keeps the raw form, because that is what is printed on the label; prose spells
    it out instead of leaving the reader to decode it.

    This mirrors `yearText` in index.html. Two renderings of one convention, in two
    languages, because neither runtime can call the other.
    """
    v = (v or "").strip()
    if not v:
        return ""
    try:
        n = int(v)
    except ValueError:
        return v
    if n < 0:
        return f"{-n} BCE"
    return f"{n} CE" if n < 1000 else str(n)


def shelf_key(b):
    """Call-number order: class, then author code, then work mark.

    The class sorts numerically — 835.2 belongs between 835 and 836, not between
    8352 and 836 — so a text sort would file it wrongly.
    """
    try:
        cls = float((b.get("hls") or "0").strip())
    except ValueError:
        cls = 9999.0
    try:
        work = int((b.get("published") or "99999").strip())
    except ValueError:
        work = 99999
    return (cls, cutter_for(b), work)


def author_key(b):
    """Sort key for the author index. `author` is already 'Surname, Forename'."""
    return ((b.get("author") or "").strip().casefold(), shelf_key(b))


def wrap(c, s, font, size, width):
    """Greedy word wrap. A word wider than the column gets its own line."""
    lines, cur = [], ""
    for w in (s or "").split():
        trial = f"{cur} {w}".strip()
        if not cur or c.stringWidth(trial, font, size) <= width:
            cur = trial
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


class Page:
    """A cursor down the page, with the running head and foot.

    Everything is measured before it is drawn, so a book's block is never split
    across a page break and a class heading never ends up alone at the foot of one.
    """

    def __init__(self, c, printed, total, sched_note, section=""):
        self.c = c
        self.printed = printed
        self.total = total
        self.sched_note = sched_note
        # Set before the first page is drawn, or page one's running head would name
        # no section while the section heading sits an inch below it.
        self.section = section
        self.n = 0
        self.y = 0
        self._start()

    @property
    def left(self):
        return MARGIN

    @property
    def width(self):
        return PAGE_W - 2 * MARGIN

    def _start(self):
        self.n += 1
        c = self.c
        if self.n > 1:
            c.showPage()
        top = PAGE_H - MARGIN

        c.setFillColorRGB(*MUTED)
        c.setFont(BODY, 7.5)
        c.drawString(self.left, top, "HOME LIBRARY")
        if self.section:
            c.drawRightString(PAGE_W - MARGIN, top, self.section)
        c.setStrokeColorRGB(*RULE)
        c.setLineWidth(0.4)
        c.line(self.left, top - 3.5, PAGE_W - MARGIN, top - 3.5)

        foot = MARGIN - 13
        c.setFont(BODY, 7)
        c.drawString(self.left, foot, f"{self.total} volumes · {self.sched_note}")
        c.drawCentredString(PAGE_W / 2, foot, f"Printed {self.printed}")
        c.drawRightString(PAGE_W - MARGIN, foot, f"Page {self.n}")
        c.line(self.left, foot + 9, PAGE_W - MARGIN, foot + 9)

        self.y = top - 20

    def need(self, h):
        """Start a new page unless `h` points still fit."""
        if self.y - h < MARGIN + 4:
            self._start()

    def gap(self, h):
        self.y -= h


def title_block(p, printed, total, sched_note):
    c = p.c
    c.setFillColorRGB(*INK)
    c.setFont(BOLD, 22)
    c.drawString(p.left, p.y - 18, "Home Library")
    c.setFillColorRGB(*MUTED)
    c.setFont(BODY, 9)
    c.drawString(p.left, p.y - 33, "Classified catalog")
    c.setFont(BODY, 8)
    c.drawString(p.left, p.y - 46, f"{total} volumes · printed {printed} · {sched_note}")
    c.setStrokeColorRGB(*INK)
    c.setLineWidth(1.1)
    c.line(p.left, p.y - 56, PAGE_W - MARGIN, p.y - 56)
    p.gap(70)


def section_head(p, label, break_page):
    """A section heading. `break_page` starts a fresh page first, so the running
    head always names the section the page actually holds."""
    p.section = label
    if break_page:
        p._start()
    else:
        p.need(40)
    c = p.c
    c.setFillColorRGB(*INK)
    c.setFont(BOLD, 12)
    c.drawString(p.left, p.y - 11, label)
    c.setStrokeColorRGB(*INK)
    c.setLineWidth(0.7)
    c.line(p.left, p.y - 17, PAGE_W - MARGIN, p.y - 17)
    p.gap(28)


def class_head(p, code, titles, trail):
    """A class heading, kept with whatever follows it.

    A tinted band the width of the text, with the class code reversed out of a
    solid navy chip at the left. The chip is the only white text in the document,
    and the band is the only tinted area, so a heading cannot be read as a book.
    """
    # Smaller type than the books it heads. The chip, the band and the outdent do
    # the separating now, so size no longer has to, and a heading that shouted was
    # competing with the titles underneath it for no purpose.
    p.need(66)
    c = p.c
    band_h = 13
    top = p.y + 2

    c.setFillColorRGB(*BAND)
    c.rect(p.left, top - band_h, p.width, band_h, stroke=0, fill=1)
    chip_w = c.stringWidth(code, MONO, CLASS_CODE_PT) + 10
    c.setFillColorRGB(*NAVY)
    c.rect(p.left, top - band_h, chip_w, band_h, stroke=0, fill=1)

    base = top - band_h + 3.9
    c.setFillColorRGB(*WHITE)
    c.setFont(MONO, CLASS_CODE_PT)
    c.drawString(p.left + 5, base, code)
    c.setFillColorRGB(*NAVY)
    c.setFont(BOLD, CLASS_NAME_PT)
    c.drawString(p.left + chip_w + 6, base, titles or "Unlisted class")
    h = 20
    if trail:
        c.setFillColorRGB(*NAVY_MUTED)
        c.setFont(BODY, 7)
        c.drawString(p.left + chip_w + 6, p.y - 19, trail)
        h = 29
    p.gap(h)


def book_block(p, b):
    """One book: title, author, then a line of publication and provenance.

    Indented by BOOK_INDENT, so a call number never starts in the same column as
    the class code above it. That is the cue that survives a photocopier.
    """
    c = p.c
    left = p.left + BOOK_INDENT
    text = left + CALL_W
    avail = PAGE_W - MARGIN - text
    tw = avail - 0.75 * inch  # room for the id, right-aligned
    title_lines = wrap(c, b.get("title"), BOLD, 9.5, tw)

    people = (b.get("author") or "").strip()
    if b.get("translator"):
        people += f"  ·  translated by {b['translator'].strip()}"
    people_lines = wrap(c, people, BODY, 8.5, avail)

    bits = []
    if year_text(b.get("published")):
        bits.append(f"First published {year_text(b['published'])}")
    imprint = ", ".join(
        x for x in [(b.get("publisher") or "").strip(), (b.get("printed") or "").strip()] if x
    )
    if imprint:
        bits.append(imprint)
    for f, label in (("edition", ""), ("isbn", "ISBN ")):
        if (b.get(f) or "").strip():
            bits.append(label + b[f].strip())
    if acquired_date(b):
        bits.append(f"Acquired {acquired_date(b)}")
    if (b.get("location") or "").strip():
        bits.append(b["location"].strip())
    meta_lines = wrap(c, "  ·  ".join(bits), BODY, 8, avail)

    h = 11.5 * len(title_lines) + 10.5 * len(people_lines) + 10 * len(meta_lines) + 7
    p.need(h)
    y = p.y

    c.setFillColorRGB(*INK)
    c.setFont(MONO, 8.5)
    c.drawString(left, y - 9, call_number(b))
    c.setFont(MONO_LIGHT, 7.5)
    c.setFillColorRGB(*MUTED)
    c.drawRightString(PAGE_W - MARGIN, y - 9, (b.get("id") or "").strip())

    c.setFillColorRGB(*INK)
    c.setFont(BOLD, 9.5)
    for line in title_lines:
        c.drawString(text, y - 9, line)
        y -= 11.5

    c.setFont(BODY, 8.5)
    for line in people_lines:
        c.drawString(text, y - 8, line)
        y -= 10.5

    c.setFillColorRGB(*MUTED)
    c.setFont(BODY, 8)
    for line in meta_lines:
        c.drawString(text, y - 8, line)
        y -= 10

    p.gap(h)


def index_entry(p, b):
    """One line in the author index: title, dot leader, call number."""
    c = p.c
    call = call_number(b)
    p.need(12)
    y = p.y - 8
    indent = p.left + 0.22 * inch
    call_w = c.stringWidth(call, MONO_LIGHT, 8)
    right = PAGE_W - MARGIN - call_w

    title = b.get("title") or ""
    while c.stringWidth(title, BODY, 8.5) > right - indent - 24 and len(title) > 8:
        title = title[:-2]
    if title != (b.get("title") or ""):
        title += "…"

    c.setFillColorRGB(*INK)
    c.setFont(BODY, 8.5)
    c.drawString(indent, y, title)

    start = indent + c.stringWidth(title, BODY, 8.5) + 4
    if right - start > 6:
        c.setFillColorRGB(*RULE)
        c.setFont(BODY, 8.5)
        dots = ". " * int((right - start) / c.stringWidth(". ", BODY, 8.5))
        c.drawString(start, y, dots)

    c.setFillColorRGB(*INK)
    c.setFont(MONO_LIGHT, 8)
    c.drawRightString(PAGE_W - MARGIN, y, call)
    p.gap(11)


def shelf_list(p, books, titles, trails):
    # No section heading and no running head: the shelf list is the document, and
    # labelling it only competed with the class headings, which are what you
    # actually navigate by. The author index still names itself, because it is the
    # exception you need to know you have reached.
    current = None
    for b in sorted(books, key=shelf_key):
        code = (b.get("hls") or "").strip()
        if code != current:
            current = code
            trail = trails.get(code, [])
            above = " › ".join(f"{c_} {titles.get(c_, '')}".strip() for c_ in trail[:-1])
            class_head(p, code, titles.get(code, ""), above)
        book_block(p, b)


def author_index(p, books):
    section_head(p, INDEX_SECTION, break_page=True)
    current = None
    for b in sorted(books, key=author_key):
        name = (b.get("author") or "").strip() or "[no author recorded]"
        if name != current:
            current = name
            p.need(26)
            p.c.setFillColorRGB(*INK)
            p.c.setFont(BOLD, 9)
            p.c.drawString(p.left, p.y - 9, name)
            p.gap(13)
        index_entry(p, b)
    p.gap(4)


def publisher_list(p, books):
    """Publishers A–Z, their titles run together beside them.

    Deliberately the densest thing in the document: 7.5pt, titles semicolon-run
    rather than one per line, no call numbers. It answers "what else do I have from
    these people" and nothing else — the shelf list is where you go for a record.

    Imprints are not merged. `Vintage` and `Vintage Books` stay apart because
    `data/books.csv` holds them apart, and deciding they are one publisher is a
    change to the catalogue, not to its printing.
    """
    section_head(p, PUBLISHER_SECTION, break_page=True)
    groups = {}
    for b in books:
        name = (b.get("publisher") or "").strip() or "[no publisher recorded]"
        groups.setdefault(name, []).append(b)

    c = p.c
    for name in sorted(groups, key=str.casefold):
        titles = "; ".join(
            sorted(((b.get("title") or "").strip() for b in groups[name]), key=str.casefold)
        )
        name_lines = wrap(c, name, BOLD, 7.5, PUB_W - 8)
        title_lines = wrap(c, titles, BODY, 7.5, p.width - PUB_W)
        h = 9 * max(len(name_lines), len(title_lines)) + 2.5
        p.need(h)

        y = p.y
        c.setFillColorRGB(*INK)
        c.setFont(BOLD, 7.5)
        for line in name_lines:
            c.drawString(p.left, y - 7, line)
            y -= 9
        y = p.y
        c.setFont(BODY, 7.5)
        for line in title_lines:
            c.drawString(p.left + PUB_W, y - 7, line)
            y -= 9
        p.gap(h)


def build(books, out, with_index=True):
    sched = None
    try:
        sched = schedule.load()
    except schedule.ScheduleError as e:
        print(f"warning: {e}", file=sys.stderr)
    titles = dict(sched.codes) if sched else {}
    trails = {}
    if sched:
        # The trail above a heading, from the schedule's own nesting — the same
        # walk the viewer's classes.json is built from, so the two agree.
        try:
            trails = ancestry(sched.path)
        except (OSError, ValueError, KeyError, TypeError) as e:
            print(f"warning: could not read the schedule's nesting: {e}", file=sys.stderr)

    note = f"HLS schedule v{sched.version}" if sched else "no schedule loaded"
    today = dt.date.today()
    # Built rather than strftime'd: '%-d' and '%#d' are platform-specific and one
    # of them raises on the other platform.
    printed = f"{today.day} {today:%B %Y}"

    c = canvas.Canvas(out, pagesize=letter)
    c.setTitle("Home Library — classified catalogue")
    c.setAuthor("Home Library System")
    p = Page(c, printed, len(books), note)
    title_block(p, printed, len(books), note)
    shelf_list(p, books, titles, trails)
    if with_index:
        author_index(p, books)
        publisher_list(p, books)
    c.save()
    return p.n


def main():
    utf8_console()  # warnings print book titles; cp1252 can't hold all of them
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("csv")
    ap.add_argument("--out", default="hls-catalog.pdf")
    ap.add_argument(
        "--no-index",
        action="store_true",
        help="shelf list only, without the author index or the publisher list",
    )
    a = ap.parse_args()

    with open(a.csv, newline="", encoding="utf-8") as f:
        books = [r for r in csv.DictReader(f) if (r.get("id") or "").strip()]
    if not books:
        print(f"error: {a.csv} holds no rows with an id", file=sys.stderr)
        return 1

    # The same advisory checks hls-labels runs, for the same reason: the catalogue
    # is about to be printed, and a warning is cheaper than a reprint.
    check_classes(books)
    check_ids(books)
    check_text(books)
    check_translator(books)
    check_acquired(books)

    pages = build(books, a.out, with_index=not a.no_index)
    print(f"{len(books)} book(s), {pages} page(s) -> {a.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
