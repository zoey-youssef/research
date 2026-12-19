"""The recorded play that phase 1 learns from (plan.md, "The imitation set"): which recordings, which were left out
and why, and the check that an exported set is this one. The recordings themselves stay out of the repo. Standard
library only."""

from __future__ import annotations

import os

import progress

SESSIONS = {
    "2026-12-16 morning": ("20261216T135022Z-87032", "20261216T140609Z-88401", "20261216T140627Z-88460", "20261216T140742Z-88658", "20261216T141105Z-89507", "20261216T141238Z-90068", "20261216T141711Z-90491"),
    "2026-12-16 evening": ("20261217T011628Z-20366", "20261217T011642Z-20499", "20261217T011906Z-31134", "20261217T011940Z-31371", "20261217T012002Z-31818"),
    "2026-12-17 morning": ("20261217T123844Z-87791", "20261217T123909Z-88184", "20261217T124223Z-89547", "20261217T124559Z-90168", "20261217T125011Z-90595", "20261217T125331Z-91209"),
    "2026-12-17 evening": ("20261218T014410Z-89893", "20261218T014438Z-90321", "20261218T014516Z-90956", "20261218T014804Z-93936", "20261218T015147Z-97374", "20261218T015507Z-1745", "20261218T015824Z-4803", "20261218T015855Z-5263"),
}
"""Every Marion recording made from the agent's reset, by session, in order. The stamps are UTC, the sessions' names local."""
LEFT_OUT = {
    "20261216T135022Z-87032": "played on the keyboard", "20261216T140609Z-88401": "empty", "20261216T140627Z-88460": "empty", "20261217T011628Z-20366": "empty",
    "20261217T011906Z-31134": "inattentive, the user's word", "20261217T011940Z-31371": "inattentive, the user's word",
    "20261217T123844Z-87791": "before the warm-up", "20261218T014410Z-89893": "before the warm-up", "20261218T014438Z-90321": "before the warm-up",
    "20261218T015824Z-4803": "a 24 s restart, left out with the user's approval",
}
BOSS_AT_S = 38.7
"""When the first boss enters, from the reset, in every attempt that reaches it. None of them lost a ship before it."""
LOST_AT_S = {"20261217T011906Z-31134": 25.4, "20261217T011940Z-31371": 12.6, "20261217T123844Z-87791": 8.9, "20261218T014410Z-89893": 12.5, "20261218T014438Z-90321": 25.9, "20261218T015824Z-4803": 23.4}
"""When the attempts that never reached the first boss lost their first ship, and ended soon after."""
HELD_OUT = {"pick": "-1745-0000", "judge": "-5263-0000"}
"""The endings of the two held-out recordings' ids: one picks phase 1's update, the other judges it."""
SHA256 = "0723928c0c1669eb2a1197edf6d690342486d3c0d6b9470d83c3dc520bde8e87"
"""The exported set's manifest.json, which holds every file's numbers (`gthrl.export_demos`)."""


def rec_id(stamp):
    return "gunbird-%s-0000" % stamp


def kept():
    return [r for s in SESSIONS.values() for r in s if r not in LEFT_OUT]


def warm_up():
    """The recordings the warm-up rule itself leaves out: a session's attempts before its first that reaches the first boss
    with no more ships lost, and no more than 10 s later, than the baseline (0 ships, `BOSS_AT_S`)."""
    out = []
    for session in SESSIONS.values():
        for r in session:
            if r not in LEFT_OUT:
                break
            if r in LOST_AT_S:
                out.append(r)
    return out


def problems(manifest):
    """What makes an exported set's ``manifest`` another set than this one, as strings."""
    want, got = [rec_id(r) for r in kept()], [r["id"] for r in manifest["recordings"]]
    out = ["not in the set: %s" % i for i in want if i not in got] + ["shouldn't be in it: %s" % i for i in got if i not in want]
    out += ["not exported: %s (%s)" % (r["id"], r["reason"]) for r in manifest["recordings"] if not r["exported"]]
    if not out and got != want:
        out.append("in another order than recorded")
    return out


def verify(folder, sha256=SHA256):
    """Raises ValueError unless ``folder`` holds this set, by its manifest's hash and its recordings."""
    path = os.path.join(folder, "manifest.json")
    got = progress.sha256(path)
    wrong = problems(progress.read_json(path)) + (["its manifest has SHA-256 %s, not %s" % (got, sha256)] if got != sha256 else [])
    if wrong:
        raise ValueError("%s isn't the plan's imitation set: %s" % (folder, "; ".join(wrong)))


def record(manifest):
    """The set as results.json keeps it."""
    by_id = {r["id"]: r for r in manifest["recordings"]}
    return {
        "manifest_sha256": SHA256, "held_out": {k: next(rec_id(r) for r in kept() if rec_id(r).endswith(end)) for k, end in HELD_OUT.items()}, "boss_at_s": BOSS_AT_S,
        "kept": [{"id": rec_id(r), "session": s, "seconds": by_id[rec_id(r)]["seconds"], "steps": by_id[rec_id(r)]["steps"]} for s, rs in SESSIONS.items() for r in rs if r not in LEFT_OUT],
        "left_out": [{"id": rec_id(r), "session": s, "why": LEFT_OUT[r], "first_ship_lost_s": LOST_AT_S.get(r)} for s, rs in SESSIONS.items() for r in rs if r in LEFT_OUT],
    }
