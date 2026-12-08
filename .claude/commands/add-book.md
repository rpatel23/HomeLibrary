---
description: Look a book up, resolve anything ambiguous in one pass, add it to data/books.csv, then print its card and sticker
argument-hint: [ISBN, or title, or "title — author"]
---

Add a new book to the HLS library: $ARGUMENTS

`data/books.csv` is the catalog of record. The scripts do the mechanical work; ask me
only about things they can't decide.

## 1. Look it up — don't ask me what a script can fetch

```
uv run hls-lookup $ARGUMENTS
```

- **An ISBN** returns one edition record: title, author, `printed`, `published`,
  publisher, DDC. Two dates: `printed` is this copy, `published` is the work.
- **A title** returns candidates; pick one if it's unambiguous, otherwise include the
  choice in the single question below. Then re-run with that copy's ISBN, because
  title search reports work-level data spanning every edition.
- **Nothing found, or a lookup failure** — these are reported differently. Say which
  happened; don't present a failure as "not in the catalogue".

Open Library is user-edited: some records have the wrong author or a placeholder
title. Sanity-check what comes back against what I asked for.

## 2. Work out the HLS class

Derive it from the DDC number the lookup returned. **Don't transfer the number
across mechanically** — HLS is a fork of Dewey, not a renaming. DDC 974.7 is New York
history, but HLS 974 is post-independence India.

Check the class exists in the schedule, and note what it's called. If the DDC maps to
no sensible HLS class, or two are defensible, that goes in the question below.

## 3. Ask me once, with everything unresolved

Gather every open point into **one** question dialog rather than a series of
messages. Give concrete options with the reasoning, not open prompts. Typical ones:

- which edition or printing, when several match and it affects the record
- the HLS class, when the DDC is ambiguous or maps to more than one defensible class
- shelf location, if I haven't said and you're about to print
- `published`, when Open Library's first-publication year looks wrong or came back
  blank — it's the flakiest field either service returns, and Google Books has none

Don't ask what the lookup already answered, and don't ask about anything the schedule
settles. If nothing is genuinely ambiguous, skip this step and go straight to the
dry run.

## 4. Build the row

```
uv run hls-add --isbn … --hls … --location … --dry-run
```

This derives the identifier — the sequence number counts within that class and author
code — validates the row, prints the schedule's title for the class, and writes
nothing. Show me that line and the identifier's three parts. Re-run without
`--dry-run` once I confirm.

Don't hand-edit `data/books.csv` for an ordinary add; `hls-add` exists so the sequence
number is never guessed. Never delete or renumber a row.

Note `--interactive` exists for me to run in my own terminal — you can't drive it,
stdin gives you `EOFError`.

## 5. Print just this book

Everything lives in `data/books.csv` — don't create a scratch file. Select the book
by its identifier:

```
uv run hls-labels data/books.csv --id "HLS 961-CAR-01"
```

`--recent 1` does the same thing for whatever was just added, and `--recent N` after
a batch.

Read stderr: it warns about unknown classes, duplicate identifiers, and identifiers
that disagree with their row. Report any warning instead of printing over it.

Then remind me to print at **100% / Actual size**, and to check which sticker slots
are already used on the sheet (`--skip-stickers N`).
