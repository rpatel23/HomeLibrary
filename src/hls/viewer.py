"""Class titles for the static viewer — the one thing `index.html` can't fetch.

The viewer reads `data/books.csv` straight off the published site, so the catalogue
is never copied and the page cannot drift from the record. The HLS schedule is the
exception: it lives outside this repo on purpose, so the titles for the classes
actually in use are written out here as `classes.json` — a derived artifact, like
the PDFs, not a second source of truth.

Re-run it after classifying a book into a class the file doesn't cover yet, or
after the schedule changes:

    uv run hls-viewer

Forgetting is harmless. The sidebar falls back to the bare code and the page still
works; it just stops saying what 835.2 means.

There is deliberately no timestamp in the output, and the keys are sorted, so a
re-run that found nothing new leaves the file byte-identical and the git diff empty.
"""

import argparse
import csv
import json
import sys
from pathlib import Path

from hls import schedule, utf8_console

_ROOT = Path(__file__).resolve().parents[2]


def used_codes(csv_path):
    """The classes the catalogue actually uses, in shelf order."""
    with open(csv_path, newline="", encoding="utf-8") as f:
        rows = [r for r in csv.DictReader(f) if (r.get("id") or "").strip()]
    return sorted({(r.get("hls") or "").strip() for r in rows} - {""})


def ancestry(path):
    """code -> the trail of codes from the top of the schedule down to it.

    Built from the schedule's own nesting, never from the digits of the code. The
    tree is not strictly numeric — 835.2 sits under 835, 983 sits under 980, and
    700 has no parent at all — so prefix arithmetic would invent wrong parents.
    """
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    out = {}

    def walk(nodes, trail):
        for n in nodes:
            code = str(n["code"]).strip()
            # Some nodes repeat themselves as their own first subcategory, which
            # would otherwise file a class under a parent bearing the same code.
            here = trail if trail[-1:] == [code] else trail + [code]
            out.setdefault(code, here)
            walk(n.get("subcategories", []), here)

    walk(data["HLS"]["categories"], [])
    return out


def build(books_csv, sched):
    paths, titles, unknown = {}, {}, []
    trails = ancestry(sched.path)
    for code in used_codes(books_csv):
        trail = trails.get(code)
        if trail is None:
            unknown.append(code)
            continue
        paths[code] = trail
        for c in trail:
            titles[c] = sched.codes.get(c, "")
    return {"schedule_version": sched.version, "titles": titles, "paths": paths}, unknown


def main():
    utf8_console()  # class titles are prose and the console is cp1252
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("csv", nargs="?", default=str(_ROOT / "data" / "books.csv"))
    ap.add_argument("--out", default=str(_ROOT / "classes.json"))
    a = ap.parse_args()

    try:
        sched = schedule.load()
    except schedule.ScheduleError as e:
        print(f"error: {e}", file=sys.stderr)
        return 1
    if sched is None:
        print(
            f"error: {schedule.ENV_VAR} isn't set, so there are no class titles to write.\n"
            "Set it in .env (see the README). Without it the viewer shows bare codes.",
            file=sys.stderr,
        )
        return 1

    data, unknown = build(a.csv, sched)
    for code in unknown:
        print(
            f"warning: class {code} is used in {a.csv} but is not in schedule "
            f"v{sched.version}; the viewer will show the bare code",
            file=sys.stderr,
        )

    Path(a.out).write_text(
        json.dumps(data, indent=2, sort_keys=True, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    print(f"{len(data['paths'])} class(es), schedule v{sched.version} -> {a.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
