"""What a file in analysis/ was made from: the last commit that changed src/, the script's own fingerprint and a fingerprint of each input, by its name only (no folders)."""

import hashlib
import os
import subprocess


def sha256(path):
    """Of a file, or of a folder's files with their names, in order."""
    h = hashlib.sha256()
    files = [path] if os.path.isfile(path) else sorted(os.path.join(d, f) for d, _, fs in os.walk(path) for f in fs)
    for f in files:
        if f != path:
            h.update(os.path.relpath(f, path).encode() + b"\0")
        with open(f, "rb") as g:
            for part in iter(lambda: g.read(1 << 20), b""):
                h.update(part)
    return h.hexdigest()


def of(script, inputs):
    """``inputs``: {name to print: path}. ``changed`` is true if src/ differs from it."""
    here = os.path.dirname(os.path.abspath(script))
    git = lambda *a: subprocess.run(["git", "-C", here, *a], check=True, capture_output=True, text=True).stdout.strip()  # noqa: E731
    return {"commit": git("log", "-1", "--format=%H", "--", "../src"), "changed": bool(git("status", "--porcelain", "--", "../src")), "script_sha256": sha256(os.path.abspath(script)), "inputs_sha256": {n: sha256(p) for n, p in sorted(inputs.items())}}
