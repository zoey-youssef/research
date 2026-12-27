"""Files: a run's state, whole and renamed into place, and its status, which is best effort (Windows refuses a
rename onto a file another process has open). From 2026-12-15-gunbird-gamma's progress.py. Standard library only."""

from __future__ import annotations

import hashlib
import json
import os
import time

REPLACE_TRIES = (0.05, 0.2, 0.5, 1.0)
"""Backoff (s) between tries of a rename onto a file that another process holds open."""
_replace = os.replace


def replace(tmp, path, log=print):
    """Renames ``tmp`` onto ``path``, retrying; on persistent failure logs, drops ``tmp`` and
    returns False. Progress files are best-effort: a failed write must never stop the run."""
    for wait in REPLACE_TRIES + (None,):
        try:
            _replace(tmp, path)
            return True
        except OSError as e:
            if wait is None:
                log("progress: skipped writing %s (%s)" % (path, e))
                try:
                    os.remove(tmp)
                except OSError:
                    pass
                return False
            time.sleep(wait)
    return False


def write_text(path, text):
    """The run's own state (results, sidecars): written whole and renamed into place. Another
    process may be reading the old file, which makes Windows refuse the rename for a moment, so
    it is tried again; one that keeps failing raises."""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)
    for wait in REPLACE_TRIES:
        try:
            return _replace(tmp, path)
        except PermissionError:
            time.sleep(wait)
    _replace(tmp, path)


def write_json(path, obj):
    write_text(path, json.dumps(obj, indent=1, sort_keys=True) + "\n")


def read_json(path):
    """A file `write_json` wrote, perhaps being replaced at this moment by another process."""
    for wait in REPLACE_TRIES:
        try:
            with open(path, encoding="utf-8") as f:
                return json.load(f)
        except PermissionError:
            time.sleep(wait)
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def publish_text(path, text, log=print):
    """A progress-page file under progress/: as `write_text`, but best-effort (`replace`);
    returns whether it was written."""
    try:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        tmp = path + ".tmp"
        with open(tmp, "w", encoding="utf-8", newline="\n") as f:
            f.write(text)
    except OSError as e:
        log("progress: skipped writing %s (%s)" % (path, e))
        return False
    return replace(tmp, path, log)


def publish_json(path, obj, log=print):
    return publish_text(path, json.dumps(obj, indent=1, sort_keys=True) + "\n", log)


def read_jsonl(path):
    if not os.path.exists(path):
        return []
    out = []
    with open(path, encoding="utf-8") as f:
        for line in f:
            if line.strip():
                try:
                    out.append(json.loads(line))
                except json.JSONDecodeError:
                    break  # a torn last line
    return out


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def append(path, *rows):
    with open(path, "a", encoding="utf-8", newline="\n") as f:
        f.writelines(json.dumps(r) + "\n" for r in rows)


def of_game(feed, name):
    """The rows of a run's feed.jsonl as a run of the game ``name`` alone would have written them, ``frames`` counting that game's own. A feed of one game is that already."""
    return [r["by_game"][name] if "by_game" in r else r for r in feed]
