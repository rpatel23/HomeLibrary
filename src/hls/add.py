#!/usr/bin/env python3
"""Add a book to data/books.csv — derives the identifier, validates, appends.

The identifier is an accession number, `HLS-000007`: one past the highest in the
file, so it can only be computed by reading the whole thing. That's the part worth
scripting; the judgement calls aren't.

It holds no class or author code. Where a book shelves is the call number's job
(`835.2 TOL 1878`, from `hls`, `cutter` and `published`), which is free to change
when you reclassify without invalidating a sticker already inside the book.

Usage
  uv run hls-add --interactive                      # prompts you through it
  uv run hls-add --isbn 9780394720241 --hls 961     # lookup fills the rest
  uv run hls-add --title "..." --author "Caro, Robert A." --hls 961
  uv run hls-add --hls 961 --title ... --dry-run    # show the row, write nothing

--interactive needs a real terminal; it can't be driven by another program.
Everything else is flag-driven and prints the row it wrote.
"""

import argparse
import csv
import datetime as dt
import io
import sys
from pathlib import Path

from hls import lookup, schedule, utf8_console
from hls.labels import call_number, cutter_for, split_id

CSV_PATH = Path("data/books.csv")
COLUMNS = [
    "id",
    "title",
    "full_title",
    "author",
    "translator",
    "hls",
    "cutter",
    "ddc",
    "isbn",
    "printed",
    "edition",
    "publisher",
    "published",
    "location",
    "added",
    "acquired",
]


class AddError(Exception):
    """The row can't be built or written."""


def read_rows(path):
    """Existing rows and the file's own column order."""
    if not path.exists():
        return [], list(COLUMNS)
    with open(path, newline="", encoding="utf-8") as f:
        r = csv.DictReader(f)
        return list(r), list(r.fieldnames or COLUMNS)


def next_accession(rows):
    """One past the highest accession number in the file.

    Counts every row present, retired ones included — numbers are never reused,
    which is why rows must never be deleted. Rows whose id isn't a plain number
    (the superseded composite form) are ignored rather than guessed at.
    """
    highest = 0
    for b in rows:
        body = split_id(b.get("id") or "")[1]
        if body.isdigit():
            highest = max(highest, int(body))
    return highest + 1


def build_id(rows):
    return f"HLS-{next_accession(rows):06d}"


def class_title(cls):
    """The schedule's title for a class, '' if unknown, None if unconfigured."""
    try:
        sched = schedule.load()
    except schedule.ScheduleError:
        return None
    if sched is None:
        return None
    return sched.codes.get(cls, "")


def build_row(rows, values):
    """Validate the given field values and return a complete row."""
    row = {c: "" for c in COLUMNS}
    for k, v in values.items():
        if k in row and v is not None:
            row[k] = str(v).strip()

    for required in ("title", "author", "hls"):
        if not row[required]:
            raise AddError(f"{required} is required")
    # 'Surname, Forename' so the author code comes from the surname. A mononym —
    # Virgil, Kalidasa, Homer — has nothing to invert, so one word is allowed
    # through; two words without a comma is the mistake worth catching.
    if "," not in row["author"] and len(row["author"].split()) > 1:
        raise AddError(f"author should be 'Surname, Forename', got {row['author']!r}")
    if not row["added"]:
        # Timestamped so `hls-labels --recent N` can pick out a batch without a
        # separate scratch file. ISO 8601 sorts as text.
        row["added"] = dt.datetime.now().isoformat(timespec="seconds")
    if not row["acquired"]:
        # Two dates, two jobs. `added` is when the row was written and is what
        # --recent sorts on, so it is never edited by hand. `acquired` is when the
        # book arrived, which for a book bought today is the same moment — hence
        # the default — but for one owned for years is a different fact entirely.
        # Write only the precision you have: 2009, 2009-06, 2009-06-14.
        row["acquired"] = row["added"]
    if not row["full_title"]:
        row["full_title"] = row["title"]

    cutter = row["cutter"].upper() or cutter_for(row)
    # The cutter is printed, on the card and on the sticker, as part of the call
    # number. A non-ASCII one draws as garbage without raising anything, so it is
    # refused here rather than warned about once it is on paper.
    if not (cutter.isascii() and cutter.isalpha()):
        raise AddError(
            f"author code {cutter!r} must be ASCII letters; it is printed as part "
            f"of the call number. Romanise {row['author']!r}, or pass --cutter "
            f"with an A-Z code."
        )
    row["cutter"] = row["cutter"].upper()  # stays blank unless it overrides the default
    row["id"] = build_id(rows)
    return row


def as_csv_line(row, fieldnames):
    """The row exactly as it lands in the file — quoting included, so the preview
    you confirm is the text that gets written."""
    buf = io.StringIO()
    csv.DictWriter(buf, fieldnames=fieldnames, extrasaction="ignore").writerow(row)
    return buf.getvalue().rstrip("\r\n")


def append_row(path, row, fieldnames):
    extra = [c for c in COLUMNS if c not in fieldnames]
    if extra:
        raise AddError(
            f"{path} is missing column(s) {', '.join(extra)}; add them to the header first"
        )
    with open(path, "a", newline="", encoding="utf-8") as f:
        csv.DictWriter(f, fieldnames=fieldnames, extrasaction="ignore").writerow(row)


# ------------------------------------------------------------------ interactive
def _ask(prompt, default=""):
    shown = f"{prompt} [{default}]: " if default else f"{prompt}: "
    try:
        v = input(shown).strip()
    except EOFError:
        raise AddError(
            "--interactive needs a real terminal (stdin gave EOF). "
            "Use the flags instead: hls-add --title ... --author ... --hls ..."
        ) from None
    return v or default


def interactive(rows):
    values = {}
    isbn = _ask("ISBN (blank to type details by hand)")
    if isbn:
        print("  looking up...")
        try:
            rec = lookup.by_isbn(isbn)
        except lookup.LookupError as e:
            print(f"  lookup failed: {e}")
            rec = None
        if rec is None:
            print("  no record found; falling back to manual entry")
        else:
            print(f"  found via {rec['source']}:")
            if rec.get("ddc_from") == "work":
                print("    (ddc voted from the work's editions — check it)")
            for k in (
                "title",
                "subtitle",
                "author",
                "printed",
                "published",
                "publisher",
                "edition",
                "ddc",
            ):
                if rec.get(k):
                    print(f"    {k:10} {rec[k]}")
            values.update(
                {
                    "isbn": rec["isbn"],
                    "title": rec["title"],
                    "full_title": rec["full_title"],
                    "author": rec["author"],
                    "printed": rec["printed"],
                    "published": rec["published"],
                    "publisher": rec["publisher"],
                    "edition": rec["edition"],
                    "ddc": rec["ddc"],
                }
            )

    values["title"] = _ask("Title (short form, goes on the card)", values.get("title", ""))
    values["full_title"] = _ask(
        "Full title with subtitle", values.get("full_title", "") or values.get("title", "")
    )
    values["author"] = _ask("Author (Surname, Forename)", values.get("author", ""))
    values["printed"] = _ask("Year this copy was printed", values.get("printed", ""))
    values["published"] = _ask("Year the work first appeared", values.get("published", ""))
    values["publisher"] = _ask("Publisher", values.get("publisher", ""))
    values["edition"] = _ask("Edition / printing", values.get("edition", ""))
    values["isbn"] = _ask("ISBN", values.get("isbn", ""))
    values["ddc"] = _ask("DDC number", values.get("ddc", ""))

    while True:
        cls = _ask("HLS class", values.get("hls", ""))
        if not cls:
            print("  the HLS class is required — it's stamped on the card")
            continue
        title = class_title(cls)
        if title is None:
            print("  (schedule not configured, not checked)")
        elif title:
            print(f"  {cls} = {title}")
        else:
            print(f"  warning: {cls} is not in the schedule")
            if _ask("  use it anyway? (y/n)", "n").lower() != "y":
                continue
        values["hls"] = cls
        break

    values["cutter"] = _ask("Author code override (blank = derive)")
    values["location"] = _ask("Location (blank leaves a write-in line)")
    values["acquired"] = _ask("Acquired (blank = now; 2009 or 2009-06 if that's all you know)")
    return values


def main():
    utf8_console()  # the row preview can hold characters cp1252 lacks
    ap = argparse.ArgumentParser(description="Add a book to data/books.csv.")
    ap.add_argument("--interactive", "-i", action="store_true", help="prompt for each field")
    ap.add_argument("--csv", default=str(CSV_PATH), help=f"default {CSV_PATH}")
    ap.add_argument("--isbn", help="look the rest up from this ISBN")
    # Every column is a flag except id, which is derived. full_title -> --full-title.
    for f in COLUMNS:
        if f not in ("id", "isbn"):
            ap.add_argument(f"--{f.replace('_', '-')}")
    ap.add_argument("--dry-run", action="store_true", help="print the row, write nothing")
    a = ap.parse_args()

    path = Path(a.csv)
    rows, fieldnames = read_rows(path)

    try:
        if a.interactive:
            values = interactive(rows)
        else:
            values = {k: v for k, v in vars(a).items() if k in COLUMNS and v is not None}
            if a.isbn and not (a.title and a.author):
                rec = lookup.by_isbn(a.isbn)
                if rec is None:
                    raise AddError(
                        f"no record for ISBN {a.isbn}; pass --title and --author yourself"
                    )
                for k in (
                    "title",
                    "full_title",
                    "author",
                    "printed",
                    "published",
                    "publisher",
                    "edition",
                    "ddc",
                ):
                    if not values.get(k):
                        values[k] = rec[k]
                print(
                    f"filled from {rec['source']}: {rec['title']} / {rec['author']}",
                    file=sys.stderr,
                )
                if rec.get("ddc_from") == "work":
                    others = [d for d in rec.get("ddc_candidates", []) if d != rec["ddc"]]
                    print(
                        f"note: ddc {rec['ddc']} comes from the work's editions, not this "
                        f"one{'; also seen: ' + ', '.join(others) if others else ''}",
                        file=sys.stderr,
                    )
                values["isbn"] = rec["isbn"]

        row = build_row(rows, values)
    except (AddError, lookup.LookupError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 1

    title = class_title(row["hls"])
    if title is None:
        pass
    elif title:
        print(f"{row['hls']} = {title}", file=sys.stderr)
    else:
        print(f"warning: {row['hls']} is not in the HLS schedule", file=sys.stderr)

    # The id says nothing on purpose, so report the call number beside it — that
    # is the part you check against the shelf.
    print(f"{row['id']}   call number: {call_number(row)}", file=sys.stderr)
    if not (row.get("published") or "").strip():
        print(
            "warning: no `published`, so the call number has no work mark; a second "
            "work by this author in this class would collide",
            file=sys.stderr,
        )

    print(as_csv_line(row, fieldnames))
    if a.dry_run:
        print("(dry run — nothing written)", file=sys.stderr)
        return 0

    try:
        append_row(path, row, fieldnames)
    except AddError as e:
        print(f"error: {e}", file=sys.stderr)
        return 1
    print(f"appended {row['id']} to {path}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
