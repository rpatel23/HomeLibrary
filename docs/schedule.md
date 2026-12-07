# The HLS class schedule

The schedule is the list of valid HLS class codes and their titles — the thing that
makes `810` mean *American literature*.

It is **maintained outside this repo**, in the MediaAnnex project, and this repo
reads it. There is deliberately no copy here: one source of truth.

## Setup

The path is machine-specific, so it comes from an environment variable rather than
being committed:

```bash
cp .env.example .env
```

Then edit `.env`:

```
HLS_SCHEDULE_PATH="C:/Users/rajpa/Codespace/projects/MediaAnnex/HLS 0.7.json"
```

- Use **forward slashes**, and **quote** the value — the filename contains a space.
- `.env` is gitignored. `.env.example` is the committed template.
- A real environment variable overrides the file, so you can point at a different
  schedule for one run:
  `HLS_SCHEDULE_PATH=/tmp/HLS-0.8.json uv run hls-labels data/books.csv`

## What it's used for

`hls-labels` checks every `hls` value in your CSV against the schedule **before**
writing any PDF, and warns about ones it doesn't recognise:

```
warning: 2 HLS class(es) not in schedule 0.7: 8100, 999
  HLS-000011  8100  Typo'd Class
  HLS-000012  999  Another Typo
```

The check is **advisory**. It never stops the PDFs being written — you may be
classifying a book ahead of the schedule, and a card you need today shouldn't be
blocked by a lint. But a warning is nearly always a typo, so read it before you
print.

If `HLS_SCHEDULE_PATH` isn't set, the check is silently skipped and everything else
works as before. If it *is* set but the file is missing or malformed, you get a
warning naming the problem, and printing continues.

## File format

```json
{
  "HLS": {
    "version": "0.7",
    "categories": [
      {
        "code": "800",
        "title": "Literature",
        "subcategories": [
          { "code": "810", "title": "American literature" }
        ]
      }
    ]
  }
}
```

- `subcategories` nests arbitrarily deep. Version 0.7 goes six levels, down to codes
  like `770.111`.
- A node conventionally repeats itself as its own first subcategory, so the same
  code can appear more than once. Codes are de-duplicated on load, keeping the
  shallowest title.
- Version 0.7 has **762 nodes, 653 distinct codes**, across the ten top-level
  classes `000`–`900`.

## It records no DDC numbers

The schedule has exactly three fields: `code`, `title`, `subcategories`. There is no
DDC equivalent recorded anywhere in it.

So it can tell you a class is **wrong**, but not which class is **right**. Going from
LibraryThing's DDC number to an HLS class is still a manual judgement — see
[roadmap.md](roadmap.md#ddc-to-hls-mapping).

## Using it from code

```python
from hls import schedule

sched = schedule.load()  # None if HLS_SCHEDULE_PATH isn't set
if sched:
    sched.version  # "0.7"
    len(sched)  # 653
    "810" in sched  # True
    sched.title("810")  # "American literature"
    sched.unknown(["810", "999"])  # ["999"]
```

`schedule.load()` raises `schedule.ScheduleError` when a path is configured but
unusable, and returns `None` when none is configured. Callers should treat the
schedule as optional.
