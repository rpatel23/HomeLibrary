"""HLS — Home Library System.

Cataloguing and printing support for a physical home library. `data/books.csv` is
the catalog of record. See README.md to run it, LIBRARY.md for the conventions.
"""

__version__ = "0.1.0"

import sys


def utf8_console():
    """Let non-Latin-1 names reach the console instead of crashing it.

    A Windows console is cp1252, so printing 'Lev Nikolaevič Tolstoy' raises
    UnicodeEncodeError and loses the whole record — or, in a warning, the whole
    PDF run. Book metadata is full of characters cp1252 lacks, so this isn't an
    edge case. Every entry point calls it first.
    """
    for s in (sys.stdout, sys.stderr):
        try:
            s.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError):
            pass  # already redirected somewhere that can't be reconfigured
