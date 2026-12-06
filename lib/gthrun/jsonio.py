"""Atomic JSON writes and reads, without torch or numpy, so `gthrun.results` and `gthrun.entry`
work in an experiment's venv that has neither (`gthrun.resume` re-exports both)."""

import json
import os


def save_json(path, obj):
    """Writes obj as JSON atomically (a temporary file, then os.replace)."""
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8", newline="\n") as f:
        json.dump(obj, f, indent=1, default=float)
        f.write("\n")
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, path)
    return path


def load_json(path, default=None):
    if not os.path.exists(path):
        return default
    with open(path, encoding="utf-8") as f:
        return json.load(f)
