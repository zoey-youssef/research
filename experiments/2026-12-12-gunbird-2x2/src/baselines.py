"""plan.md, "Baselines": random play and two earlier checkpoints play games that were recorded
before and must come out the same, and what they show of the boss byte must fit P9 and P10. Torch-free."""

from __future__ import annotations

import csv
import hashlib
import io
import os

import progress

FIELDS = {"frames": "frames", "length": "agent_steps", "score": "score", "stage": "stages_cleared", "lives_lost": "lives_lost"}
"""A readout's numbers by their column in the recorded tables."""

_EXPERIMENTS = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
FULL = {
    "random": {
        "label": "Random play", "seeds": list(range(5000, 5100)), "evaluation": ["random", "random"],
        "table": "2026-12-12-reward-sign-smoke/games.csv",
    },
    "reward-smoke-3M": {
        "label": "The reward smoke's 3M checkpoint", "seeds": list(range(1000, 1100)), "evaluation": ["3000000", "final"],
        "table": "2026-12-12-reward-sign-smoke/games.csv",
        "checkpoint": "reward-sign-smoke/state/runs/impala-stack4-seed1/checkpoint.pt", "sha256": "40d23eb585b45e9bdf219b27c27327a219e5daa8df39937d5fea5a43a6b44709",
    },
    "pilot-10M": {
        "label": "The first pilot's 10M checkpoint (old reward)", "seeds": list(range(1000, 1030)), "evaluation": ["10000000", "gate"],
        "table": "2026-12-12-first-loop-continue/games.csv",
        "checkpoint": "first-loop/impala-stack4-seed1/snapshots/10000000.pt", "sha256": "888c08829b559e94c8ae84a935cb2a54b92a0aebdb793d9ae25ed1f97655e02f",
    },
}
TABLES = {
    "2026-12-12-reward-sign-smoke/games.csv": "84e75732b6a22528cd25cf1c3f813c0f3fd15084fdd5fc225f343ac78beba02b",
    "2026-12-12-first-loop-continue/games.csv": "fd78ce47eb35ac61d203e0db73db4cb0b8960c0255d453cba75b4cda301cce7a",
}
"""The recorded tables, by path under experiments/, with their SHA-256."""


class BaselineFailed(RuntimeError):
    pass


def full(checkpoints_dir):
    """`FULL` with absolute paths: the tables in this checkout, the checkpoints under
    ``checkpoints_dir`` (D:\\research\\checkpoints on TheaterPC)."""
    out = {}
    for name, b in FULL.items():
        out[name] = dict(b, table=os.path.join(_EXPERIMENTS, *b["table"].split("/")), table_sha256=TABLES[b["table"]])
        if "checkpoint" in b:
            out[name]["checkpoint"] = os.path.join(checkpoints_dir, *b["checkpoint"].split("/"))
    return out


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


def check_files(baselines):
    for name, b in baselines.items():
        if "checkpoint" in b:
            if not os.path.isfile(b["checkpoint"]):
                raise BaselineFailed("%s: there is no %s" % (name, b["checkpoint"]))
            got = progress.sha256(b["checkpoint"])
            if got != b["sha256"]:
                raise BaselineFailed("%s has SHA-256 %s, not %s" % (b["checkpoint"], got, b["sha256"]))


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
    """What contradicts P9 and P10 in ``games``, as strings: a boss entering twice in a stage, or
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
