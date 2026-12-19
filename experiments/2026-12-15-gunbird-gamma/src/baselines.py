"""The check of the game and the evaluation before anything trains: random play's 100 games of the reward smoke,
played again, must come out the same, and the bosses met in them enter as they should. Torch-free."""

from __future__ import annotations

import csv
import hashlib
import io
import os

FIELDS = {"frames": "frames", "length": "agent_steps", "score": "score", "stage": "stages_cleared", "lives_lost": "lives_lost"}
"""A readout's numbers by their column in the recorded tables."""

_EXPERIMENTS = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
FULL = {
    "random": {
        "label": "Random play", "seeds": list(range(5000, 5100)), "evaluation": ["random", "random"],
        "table": "2026-12-12-reward-sign-smoke/games.csv",
    },
}
TABLES = {
    "2026-12-12-reward-sign-smoke/games.csv": "84e75732b6a22528cd25cf1c3f813c0f3fd15084fdd5fc225f343ac78beba02b",
}
"""The recorded table, by path under experiments/, with its SHA-256."""


class BaselineFailed(RuntimeError):
    pass


def full():
    """`FULL` with the tables' paths in this checkout."""
    return {name: dict(b, table=os.path.join(_EXPERIMENTS, *b["table"].split("/")), table_sha256=TABLES[b["table"]]) for name, b in FULL.items()}


def recorded(b):
    """The recorded games of the baseline ``b``, from its table (whose hash is of LF line ends,
    whatever the checkout gave it)."""
    with open(b["table"], "rb") as f:
        data = f.read().replace(b"\r\n", b"\n")
    got = hashlib.sha256(data).hexdigest()
    if got != b["table_sha256"]:
        raise BaselineFailed("%s has SHA-256 %s, not the recorded %s" % (b["table"], got, b["table_sha256"]))
    step, kind = b["evaluation"]
    return [{"seed": int(r["seed"]), **{k: int(r[c]) for k, c in FIELDS.items()}} for r in csv.DictReader(io.StringIO(data.decode("utf-8"))) if (r["policy_step"], r["evaluation"]) == (step, kind)]


def differences(name, played, want, seeds):
    """What differs between the ``played`` games and the recorded ones, as strings."""
    a, b = {g["seed"]: g for g in played}, {g["seed"]: g for g in want}
    out = []
    if sorted(b) != sorted(seeds) or len(want) != len(seeds):
        out.append("%s: the record has %d games, not the %d expected" % (name, len(want), len(seeds)))
    for s in sorted(b):
        if s not in a:
            out.append("%s: the game of seed %d wasn't played" % (name, s))
            continue
        bad = [k for k in FIELDS if a[s][k] != b[s][k]]
        if bad:
            out.append("%s: the game of seed %d has %s" % (name, s, ", ".join("%s %r, recorded %r" % (k, a[s][k], b[s][k]) for k in bad)))
    return out


def boss_problems(games, spread):
    """What contradicts what the clock rests on in ``games``, as strings: a boss entering twice in a stage, or
    the first stage's entering more than ``spread`` frames apart in two games (every game starts
    from the same script, so on the same map). With no boss at all there is nothing to judge, which
    is a problem too."""
    out, first = [], {}
    for i, g in enumerate(games):
        stages = [b["stage"] for b in g["bosses"]]
        twice = sorted({s for s in stages if stages.count(s) > 1})
        if twice:
            out.append("game %d (seed %s): more than one boss in stage %s" % (i, g["seed"], twice))
        for b in g["bosses"]:
            if b["stage"] == 0:
                first.setdefault(i, b["clock"])
    if not first:
        out.append("no game met the first stage's boss")
    elif max(first.values()) - min(first.values()) > spread:
        lo, hi = min(first, key=first.get), max(first, key=first.get)
        out.append("the first boss enters at clock %d in game %d and %d in game %d, over %d apart" % (first[lo], lo, first[hi], hi, spread))
    return out
