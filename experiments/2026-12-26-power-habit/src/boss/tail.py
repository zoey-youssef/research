"""The end of a long log, without reading all of it: a run's logs reach hundreds of megabytes. Standard library only."""

from __future__ import annotations

import json
import os

BLOCK = 1 << 16


def last_rows(path, n, block=BLOCK):
    """The last ``n`` whole rows of a .jsonl file, in order; a torn last line is left out. [] for a missing file."""
    if n < 1 or not os.path.exists(path):
        return []
    with open(path, "rb") as f:
        at, kept = f.seek(0, os.SEEK_END), b""
        while at > 0 and kept.count(b"\n") <= n:
            step = min(block, at)
            at -= step
            f.seek(at)
            kept = f.read(step) + kept
    lines = kept.split(b"\n")
    whole = lines[:-1] if at == 0 else lines[1:-1]  # what follows the last line break is torn or empty
    return [json.loads(x) for x in whole[-n:] if x.strip()]


def cut(path, key, last):
    """Drops the rows at the end of a .jsonl file whose ``key`` is past ``last``, and a torn last line, in place: rows are written in the order of ``key``, so only the end
    is read. Returns how many went. What a resumed run writes again (gthrl's `truncate_jsonl` reads and rewrites the whole file)."""
    if not os.path.exists(path):
        return 0
    gone = 0
    with open(path, "r+b") as f:
        end = f.seek(0, os.SEEK_END)
        while end > 0:
            begin = _line_before(f, end)
            f.seek(begin)
            line = f.read(end - begin)
            if line.endswith(b"\n"):
                row = json.loads(line) if line.strip() else {}
                if key in row and row[key] <= last:
                    break  # a row without the key at the end is a header of what went
            end, gone = begin, gone + 1
        f.truncate(end)
    return gone


def _line_before(f, end):
    """Where the line that ends at ``end`` begins."""
    at, tail = end - 1, b""  # its own line break isn't the one before it
    while at > 0:
        step = min(4096, at)
        f.seek(at - step)
        tail = f.read(step)
        k = tail.rfind(b"\n")
        if k >= 0:
            return at - step + k + 1
        at -= step
    return 0
