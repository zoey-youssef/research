"""What this experiment takes from elsewhere, each pinned in this one place."""

from __future__ import annotations

import hashlib
import json
import os

from scoring import sets

SCORER_COMMIT = "8985d9b5783e42383d8298f9489bf8d5b044adb5"
"""The commit of 2026-12-21-reward-offline-scoring that `scoring/` and these checks are copied from,
byte for byte. To follow a later change there: copy again, and change this commit and the ids."""
SCORER_TREE = "bc9e2d7f2cd766d395daf789783bdf5aea7167f1"
CHECKS = {
    "check_agreement.py": "4a1e05cd35d263630f64fd73c2b3338f44277772",
    "check_analysis.py": "cd7a4c6fead61c98cb8eaf65b06ac16ede11168d",
    "check_discount.py": "4fd1353aecebd48fecf8f8fd04247a2e5c11ab03",
    "check_replay.py": "58cf996b12b6b855ecdf0ad8783d8d50d2486538",
    "check_rewards.py": "d8241931e12732ff2f35be37abc599f233d81181",
    "check_rule.py": "1250ab03ed79a3539f54a9348904ec00a7a94805",
    "check_stages.py": "a180128f6a9b05c8d9bf6e46edeed18166b2e3db",
    "tables.py": "8b9fe8a0137ecbdc343bb4f6e6b04064817bf114",
}

HARNESS = sets.OLD_HARNESS
"""The harness stage A plays and replays on: the stored agents' own, so that their games repeat
exactly. It can't capture sound, which stage A doesn't need."""

RECORDINGS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "recordings.json")
"""{recording: the SHA-256 of its inputs.bin and start.state}. The folders get new recordings, and a
rerun must score the same ones."""


def blob_id(data):
    return hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()


def tree_id(folder):
    """Git's id of a folder of plain files, as it is on disk."""
    body = b""
    for name in sorted(os.listdir(folder)):
        path = os.path.join(folder, name)
        if name == "__pycache__":
            continue
        if not os.path.isfile(path) or os.path.islink(path):
            raise ValueError("%s isn't a plain file" % path)
        with open(path, "rb") as f:
            body += b"100644 " + name.encode() + b"\0" + bytes.fromhex(blob_id(f.read()))
    return hashlib.sha1(b"tree %d\0" % len(body) + body).hexdigest()


def recording_id(path):
    h = hashlib.sha256()
    for name in ("inputs.bin", "start.state"):
        with open(os.path.join(path, name), "rb") as f:
            data = f.read()
        h.update(b"%d\0" % len(data) + data)
    return h.hexdigest()


def pinned(recordings, wanted=None, of=recording_id):
    """The recordings of `RECORDINGS`, in their order in ``recordings``. A newer one is left out and
    named; one that is missing or has changed raises."""
    if wanted is None:
        with open(RECORDINGS, encoding="utf-8") as f:
            wanted = json.load(f)
    kept = [r for r in recordings if r["id"] in wanted]
    missing = sorted(set(wanted) - {r["id"] for r in kept})
    changed = [r["id"] for r in kept if of(r["path"]) != wanted[r["id"]]]
    if missing or changed:
        raise ValueError("recordings missing: %s; changed: %s" % (missing or "none", changed or "none"))
    for r in recordings:
        if r["id"] not in wanted:
            print("left out, newer than this experiment: %s" % r["id"], flush=True)
    return kept
