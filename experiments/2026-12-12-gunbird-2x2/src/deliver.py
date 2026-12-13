"""plan.md, "The recorded game of each run": copies a finished run's recorded game to the games
folder, checks the copy by SHA-256 and adds its line to index.jsonl. Standard library only."""

from __future__ import annotations

import json
import os
import shutil

import progress


def hashes(folder):
    """{relative path: SHA-256} of a recording's files (a ``.gthrec`` is a folder)."""
    out = {}
    for root, _, files in os.walk(folder):
        for f in files:
            p = os.path.join(root, f)
            out[os.path.relpath(p, folder).replace(os.sep, "/")] = progress.sha256(p)
    if not out:
        raise RuntimeError("%s has no files" % folder)
    return out


def copy(src, dst):
    """Copies the recording ``src`` to ``dst`` file by file, over an unfinished earlier copy if
    there is one, deleting nothing. Returns its hashes once both sides have the same."""
    want = hashes(src)
    for rel in want:
        to = os.path.join(dst, *rel.split("/"))
        os.makedirs(os.path.dirname(to), exist_ok=True)
        shutil.copyfile(os.path.join(src, *rel.split("/")), to + ".tmp")
        os.replace(to + ".tmp", to)
    if hashes(dst) != want:
        raise RuntimeError("the copy %s doesn't have its source's files and hashes" % dst)
    return want


def index(games_dir):
    return progress.read_jsonl(os.path.join(games_dir, "index.jsonl"))


def deliver(games_dir, *, cell, seed, steps, game):
    """Delivers the recorded game once; returns its line, or None when it was there already."""
    name = "%s-seed%d-%s" % (cell, seed, "%dM" % (steps // 1_000_000) if steps >= 1_000_000 else steps)
    if any(e["run"] == "%s-seed%d" % (cell, seed) and e["snapshot_id"] == game["snapshot_id"] for e in index(games_dir)):
        return None
    if any(e["run"] == "%s-seed%d" % (cell, seed) for e in index(games_dir)):
        name += "-" + game["snapshot_id"][:8]  # another policy's game of this run is there: it stays
    dst = os.path.join(games_dir, name + ".gthrec")
    files = copy(game["recording"], dst)
    line = {
        "run": "%s-seed%d" % (cell, seed), "cell": cell, "seed": seed, "path": dst, "snapshot_id": game["snapshot_id"], "game_seed": game["seed"],
        "score": game["score"], "distance": game["distance"], "ships": game["ships"], "stages": game["stage"], "frames": game["frames"], "sha256": files,
    }
    path = os.path.join(games_dir, "index.jsonl")

    if os.path.exists(path):
        with open(path, "rb") as f:
            keep = f.read().rfind(b"\n") + 1
        os.truncate(path, keep)
    with open(path, "a", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(line) + "\n")
        f.flush()
        os.fsync(f.fileno())
    return line
