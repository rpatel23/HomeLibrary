#!/usr/bin/env python3
"""Book metadata lookup — Open Library first, Google Books as fallback.

Only used to fill in what a barcode can't tell you: title, author, publisher,
edition, the two dates and the DDC number that feeds the HLS class.
`data/books.csv` is the catalog of record; nothing here writes to it.

Two dates, deliberately. `printed` is the year of the copy on the shelf and comes
from the edition record; `published` is the year the work first appeared and comes
from the work record. They differ more often than not — a 1999 Delta paperback of
a 1969 novel — so one field can't hold both.

Usage
  uv run hls-lookup 9780394720241          # by ISBN
  uv run hls-lookup "power broker caro"    # by title/author, lists candidates
  uv run hls-lookup 9780394720241 --json   # machine-readable

Sends only the ISBN or the words you type, with a generic User-Agent. Stdlib
only — no new dependencies, and no API key for either service.
"""

import argparse
import collections
import json
import sys
import urllib.error
import urllib.parse
import urllib.request

from hls import utf8_console

UA = "HomeLibraryScript/0.1 (local book cataloguing utility)"
TIMEOUT = 15


class LookupError(Exception):
    """The service could not be reached, or returned something unusable."""


def _get(url):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT) as r:
            return json.loads(r.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        if e.code == 404:
            return None
        raise LookupError(f"{url} returned HTTP {e.code}") from None
    except urllib.error.URLError as e:
        raise LookupError(
            f"could not reach {urllib.parse.urlsplit(url).netloc}: {e.reason}"
        ) from None
    except (TimeoutError, json.JSONDecodeError) as e:
        raise LookupError(f"bad response from {url}: {e}") from None


def surname_first(name):
    """'Robert A. Caro' -> 'Caro, Robert A.'  Already-inverted names pass through."""
    name = (name or "").strip()
    if not name or "," in name:
        return name
    parts = name.split()
    if len(parts) == 1:
        return parts[0]
    return f"{parts[-1]}, {' '.join(parts[:-1])}"


def joined_title(title, subtitle):
    """'The power broker: Robert Moses and the fall of New York'.

    Services split the subtitle out; the catalogue wants both in one field, and
    the card wants the short form, so both are kept.
    """
    title = (title or "").strip().rstrip(":").strip()
    subtitle = (subtitle or "").strip()
    if not subtitle or subtitle.lower() in title.lower():
        return title
    return f"{title}: {subtitle}"


def year_of(v):
    """A 4-digit year from whatever a service calls a date.

    Open Library returns 'publish_date' as free text — '1975', '1999-01',
    'January 1999', 'c1974' all occur — so the date columns get the year alone.
    """
    s = str(v or "")
    run = ""
    for ch in s:
        if ch.isdigit():
            run += ch
            if len(run) == 4:
                return run
        else:
            run = ""
    return ""


def _first(v):
    if isinstance(v, list):
        return v[0] if v else ""
    return v or ""


def _clean_ddc(v):
    """Open Library writes DDC as '974.7/04/0924' or '974.7040924'; keep the class."""
    d = str(_first(v)).strip()
    if d.upper() == "B":  # biography marker, not a number
        return ""
    return d.replace("/", "")


def _ddc_numbers(values):
    """The DDC-shaped entries from a list, slashes stripped, junk dropped.

    A work's aggregate is littered with things that aren't Dewey numbers: '[Fic]'
    and 'Fic' (juvenile fiction markers), and trailing '*'.
    """
    if isinstance(values, str):  # a bare string would iterate character by character
        values = [values]
    out = []
    for v in values or []:
        d = _clean_ddc(v).strip("[]* ")
        if len(d) < 3 or not d[:3].isdigit():
            continue
        rest = d[3:]
        if rest and not (rest.startswith(".") and rest[1:].isdigit()):
            continue
        out.append(d)
    return out


def _pick_ddc(values):
    """One DDC from a work's aggregate, and the full candidate list.

    search.json returns every number any edition carries, so the list mixes the
    work's real class with abridgements and translations filed elsewhere. Anna
    Karenina comes back as ['891.8', '[Fic]', '891.733', '891.734', '891.73',
    '823.92'] — where 823.92 is English fiction and 891.8 is another Slavic
    literature.

    So walk digit by digit and keep going only while a majority of the still
    matching candidates agree. That yields the broadest number the editions
    actually concur on ('891.73') rather than the most specific, which is as
    often as not the outlier. The candidates are returned too: this is a
    suggestion to confirm, not an answer.
    """
    cands = _ddc_numbers(values)
    if not cands:
        return "", []
    best = ""
    while True:
        alive = [c for c in cands if c.startswith(best)]
        longer = [c for c in alive if len(c) > len(best)]
        if not longer:
            break
        ch, n = collections.Counter(c[len(best)] for c in longer).most_common(1)[0]
        if n * 2 <= len(alive):  # no majority: stop here rather than guess
            break
        best += ch
    return best.rstrip("."), sorted(set(cands))


def open_library(isbn):
    """Edition-level record for an ISBN, or None if Open Library doesn't have it."""
    ed = _get(f"https://openlibrary.org/isbn/{urllib.parse.quote(isbn)}.json")
    if not ed:
        return None

    # The edition record carries author *keys* and no first-publication year, so
    # both come from search, which returns them inline for the same ISBN. One
    # request for two facts. Non-fatal if it fails: the form can fill them in.
    author = ""
    published = ""
    work_ddc, ddc_candidates = "", []
    try:
        q = urllib.parse.urlencode(
            {"q": f"isbn:{isbn}", "fields": "author_name,first_publish_year,ddc", "limit": 1}
        )
        hit = _get(f"https://openlibrary.org/search.json?{q}")
        if hit and hit.get("docs"):
            doc = hit["docs"][0]
            author = _first(doc.get("author_name"))
            published = str(doc.get("first_publish_year") or "")
            work_ddc, ddc_candidates = _pick_ddc(doc.get("ddc"))
    except LookupError:
        pass

    # The edition's own number is the most specific, but it is blank far more often
    # than not — all four Russian novels in this catalogue came back without one.
    # The work-level aggregate usually has it, at the cost of needing a vote.
    edition_ddc = _clean_ddc(ed.get("dewey_decimal_class"))

    return {
        "source": "openlibrary",
        "title": (ed.get("title") or "").strip(),
        "subtitle": (ed.get("subtitle") or "").strip(),
        "full_title": joined_title(ed.get("title"), ed.get("subtitle")),
        "author": surname_first(author),
        "printed": year_of(ed.get("publish_date")),
        "published": published,
        "publisher": str(_first(ed.get("publishers"))).strip(),
        "edition": " ".join(
            str(x).strip() for x in (ed.get("edition_name"), ed.get("physical_format")) if x
        ).strip(),
        "pages": ed.get("number_of_pages") or "",
        "ddc": edition_ddc or work_ddc,
        "ddc_from": "edition" if edition_ddc else ("work" if work_ddc else ""),
        "ddc_candidates": ddc_candidates,
        "isbn": isbn,
        "ref": ed.get("key") or "",
    }


def google_books(isbn):
    """Fallback record for an ISBN, or None.

    Carries no DDC, and no first-publication year either — Google exposes neither,
    so `published` comes back blank and has to be filled in by hand.
    """
    q = urllib.parse.urlencode({"q": f"isbn:{isbn}"})
    d = _get(f"https://www.googleapis.com/books/v1/volumes?{q}")
    if not d or not d.get("totalItems"):
        return None
    v = d["items"][0].get("volumeInfo", {})
    return {
        "source": "googlebooks",
        "title": (v.get("title") or "").strip(),
        "subtitle": (v.get("subtitle") or "").strip(),
        "full_title": joined_title(v.get("title"), v.get("subtitle")),
        "author": surname_first(_first(v.get("authors"))),
        "printed": year_of(v.get("publishedDate")),
        "published": "",
        "publisher": (v.get("publisher") or "").strip(),
        "edition": (v.get("printType") or "").strip().title(),
        "pages": v.get("pageCount") or "",
        "ddc": "",
        "ddc_from": "",
        "ddc_candidates": [],
        "isbn": isbn,
        "ref": d["items"][0].get("id") or "",
    }


def by_isbn(isbn):
    """Open Library, falling back to Google Books. None if neither has the book.

    Returns None only when every service was reached and none held a record. If
    any service failed — Google Books rate-limits unauthenticated callers with
    HTTP 429 — that's raised rather than reported as "not found", because the two
    cases call for different fixes and the wrong one wastes a trip to the shelf.
    """
    isbn = "".join(ch for ch in str(isbn) if ch.isalnum())
    errors = []
    for fn in (open_library, google_books):
        try:
            rec = fn(isbn)
        except LookupError as e:
            errors.append(str(e))
            continue
        if rec and rec["title"]:
            return rec
    if errors:
        raise LookupError(
            f"no record found, and {len(errors)} service(s) failed: " + "; ".join(errors)
        )
    return None


def search(query, limit=5):
    """Work-level candidates for a title/author query.

    These describe the work, not a copy: `published` is Open Library's
    first_publish_year and there is no `printed`, because which printing you own
    isn't known until you give an ISBN. Treat the year as a hint — the field is
    user-edited and demonstrably wrong on some works (it returns 1956 for
    Slaughterhouse-Five, published 1969), so confirm it before it reaches a row.
    """
    q = urllib.parse.urlencode(
        {
            "q": query,
            "fields": "title,author_name,first_publish_year,edition_count,ddc,key",
            "limit": limit,
        }
    )
    d = _get(f"https://openlibrary.org/search.json?{q}")
    out = []
    for doc in (d or {}).get("docs", []):
        out.append(
            {
                "source": "openlibrary",
                "title": (doc.get("title") or "").strip(),
                "author": surname_first(_first(doc.get("author_name"))),
                "published": str(doc.get("first_publish_year") or ""),
                "editions": doc.get("edition_count") or 0,
                "ddc": _pick_ddc(doc.get("ddc"))[0],
                "ref": doc.get("key") or "",
            }
        )
    return out


def _show(rec):
    for k in (
        "title",
        "subtitle",
        "full_title",
        "author",
        "printed",
        "published",
        "publisher",
        "edition",
        "pages",
        "ddc",
        "isbn",
        "source",
    ):
        if rec.get(k):
            print(f"  {k:10} {rec[k]}")
    # A work-level DDC was voted on, so say so and show what lost.
    if rec.get("ddc_from") == "work":
        others = [d for d in rec.get("ddc_candidates", []) if d != rec["ddc"]]
        print(f"  {'ddc from':10} the work's editions, not this one")
        if others:
            print(f"  {'ddc also':10} {', '.join(others)}")


def main():
    utf8_console()
    ap = argparse.ArgumentParser(description="Look up book metadata by ISBN or title.")
    ap.add_argument("query", help="an ISBN, or words to search for")
    ap.add_argument("--json", action="store_true", help="machine-readable output")
    ap.add_argument("--limit", type=int, default=5, help="candidates for a title search")
    a = ap.parse_args()

    digits = "".join(ch for ch in a.query if ch.isalnum())
    is_isbn = len(digits) in (10, 13) and digits[:-1].isdigit()

    try:
        if is_isbn:
            rec = by_isbn(digits)
            if rec is None:
                print(
                    f"no record for ISBN {digits} in Open Library or Google Books", file=sys.stderr
                )
                return 1
            print(json.dumps(rec, indent=2) if a.json else "", end="")
            if not a.json:
                _show(rec)
        else:
            hits = search(a.query, a.limit)
            if not hits:
                print(f"nothing found for {a.query!r}", file=sys.stderr)
                return 1
            if a.json:
                print(json.dumps(hits, indent=2))
            else:
                for i, h in enumerate(hits, 1):
                    print(
                        f"  {i}. {h['title'][:50]:52} {h['author'][:24]:26} "
                        f"{h['published']:6} {h['editions']} eds"
                    )
                print("\nLook the chosen copy up by its ISBN for edition details.")
    except LookupError as e:
        print(f"lookup failed: {e}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
