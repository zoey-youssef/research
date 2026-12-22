"""Which games are scored, where they are, and what is played for them (plan.md, "The games").
A second game is another function like `gunbird`. Nothing here is a hard-coded absolute path: the
Mac's folders are found from `REWARD_SCORING_HOME` (default: the home folder)."""

from __future__ import annotations

import dataclasses
import json
import os

from . import game as G

OLD_RESEARCH = "0d8a456df7cdf7d808d97810fbd239e946e6fc8f"
OLD_HARNESS = "67031fe28f7c6b32db44d508e6f9b9b1707502f3"
"""The 25M run's code and harness (~/code/research/runs/gunbird-25M/README.md)."""
REPLAY_HARNESS = "00208bd080d5b322c2837cebea954a4a584d0ce0"
"""The harness every recording is replayed on: the first commit on its main whose Python `Core` and
`Replayer` capture sound. Newer than lib/gthrl/check.sh's, which can't."""


@dataclasses.dataclass
class Sets:
    """``plays``: jobs for `players.record`, each with ``id``, ``kind`` ("agent" or "random") and
    ``group`` (the snapshot). ``exact``: jobs for `players.exact`. ``recordings``: games that are
    there already: {"id", "kind" ("agent", "human" or "early"), "group", "path"}.
    ``train``: the games the bonuses are fitted to, in order; the first ``norm`` of them set the
    pixel scale. ``clips``: the games the sound events come from.
    ``change_early``: {seed, ...} jobs changed at the game's `change_clock`; ``change_late``: jobs
    to be started from each human game that reaches the second stage."""

    game: G.Game
    plays: list
    exact: list
    recordings: list
    train: list
    norm: int
    clips: list
    change_early: list
    change_late: list
    totals: str = None
    """A CSV of further games' totals, for the check outside the rule."""


def home():
    return os.environ.get("REWARD_SCORING_HOME") or os.path.expanduser("~")


def where():
    """The Mac's folders, for `gunbird`."""
    h = home()
    run = os.path.join(h, "code", "research", "runs", "gunbird-25M")
    return {
        "harness": os.path.join(h, "code", "game-transformer-harness"),
        "roms": os.path.join(h, "roms"),
        "rom": os.path.join(h, "roms", "gunbird.zip"),
        "run": os.path.join(run, "state", "runs", "lstm-kick-seed3"),
        "probe": os.path.join(run, "state", "probe.npy"),
        "data": os.path.join(run, "data"),
        "core": os.path.join(run, "data", "cores", "fbneo_libretro.dylib"),
        "system": os.path.join(run, "data", "system"),
        "cell": "lstm-kick",
        "agent_recordings": os.path.join(h, "code", "research", "runs", "gunbird-2x2-games"),
        "human": os.path.join(h, "gth-recordings", "gunbird-marion"),
        "early": os.path.join(h, "gth-inbox", "verified", "gunbird"),
    }


def _recordings(folder, kind, group=None):
    out = []
    for name in sorted(os.listdir(folder)):
        if name.endswith(".gthrec"):
            stem = name[: -len(".gthrec")]
            out.append({"id": "%s-%s" % (kind, stem), "kind": kind, "group": group or stem, "path": os.path.join(folder, name)})
    return out


def _empty(recording):
    """A recording of no frames: inputs.bin holds nothing but its 8-byte header."""
    from . import cores

    return len(cores.unzstd(os.path.join(recording["path"], "inputs.bin"))) <= 8


TOTALS = os.path.join("experiments", "2026-12-15-gunbird-gamma", "games.csv")
"""The gamma run's 7,480 games, of which the Mac has the totals only."""

GUNBIRD_SETS = [("1500000", "imitation", 30)] + [("%d000000" % m, "eval", 10) for m in range(2, 10)] + [("10000000", "final", 100), ("24999936", "final", 100)]


def gunbird(folder):
    """``folder``: where new recordings go."""
    w = where()
    plays, exact, by_group = [], [], {}
    for nominal, kind, count in GUNBIRD_SETS:
        with open(os.path.join(w["run"], "snapshots", nominal + ".json"), encoding="utf-8") as f:
            side = json.load(f)
        snapshot = {"snapshot": os.path.join(w["run"], "snapshots", side["file"]), "snapshot_id": side["snapshot_id"]}
        by_group[nominal] = snapshot
        for seed in range(1000, 1000 + count):
            name = "agent-%s-%d" % (nominal, seed)
            job = {"id": name, "kind": "agent", "group": nominal, "seed": seed, "player": "reward-offline-scoring %s" % nominal, "folder": os.path.join(folder, name), **snapshot}
            plays.append(job)
            if seed == 1000 and kind != "imitation":
                with open(os.path.join(w["run"], "evals", "%s-%s" % (nominal, kind), "%d.json" % seed), encoding="utf-8") as f:
                    exact.append({**job, "id": "exact-" + name, "stored": json.load(f)})
    for seed in range(5000, 5100):
        name = "random-%d" % seed
        plays.append({"id": name, "kind": "random", "group": "random", "seed": seed, "folder": os.path.join(folder, name), "snapshot": None, "snapshot_id": None})
    ids = {}
    for p in plays:
        ids.setdefault(p["group"], []).append(p["id"])
    early_play = [i for m in range(2, 10) for i in ids["%d000000" % m]]
    recordings = _recordings(w["agent_recordings"], "agent") + _recordings(w["human"], "human", "human") + _recordings(w["early"], "early", "early")
    kept = [r for r in recordings if not _empty(r)]
    for r in recordings:
        if r not in kept:
            print("left out, no frames: %s" % r["id"])
    if len(exact) != 10:
        raise ValueError("%d games to play exactly, not 10" % len(exact))
    return Sets(
        game=G.GUNBIRD, plays=plays, exact=exact, recordings=kept,
        train=ids["random"][:20] + early_play + ids["10000000"][:20], norm=20,
        clips=ids["random"][:20] + early_play,
        change_early=[{"seed": s, **by_group["4000000"]} for s in range(1000, 1100)],
        change_late=[{"seed": s, **by_group["24999936"]} for s in range(1000, 1008)],
        totals=TOTALS,
    )


def toy(folder):
    """The smoke's: two snapshots of growing skill, random play, and people, who mostly beat the boss."""
    from . import toy as T

    plays = []
    for group, skill, count in (("early", 0.4, 6), ("late", 0.85, 6), ("random", 0.0, 6)):
        kind = "random" if group == "random" else "agent"
        plays += [{"id": "%s-%s-%d" % (kind, group, s), "kind": kind, "group": group, "seed": s, "skill": skill, "folder": os.path.join(folder, "%s-%d" % (group, s))} for s in range(100, 100 + count)]
    recordings = []
    for kind, first, count in (("human", 300, 9), ("early", 400, 6)):
        for seed in range(first, first + count):
            name = "%s-%d" % (kind, seed)
            path = os.path.join(folder, name)
            # The last of each stops in the middle, as a restarted game does.
            T.play(path, skill=0.985, seed=seed, frameskip=4, max_steps=1500, quit_at=30 if seed == first + count - 1 else None)
            recordings.append({"id": name, "kind": kind, "group": kind, "path": path})
    ids = {g: [p["id"] for p in plays if p["group"] == g] for g in ("early", "late", "random")}
    return Sets(
        game=G.TOY, plays=plays, exact=[{**plays[0], "id": "exact-" + plays[0]["id"]}], recordings=recordings,
        train=ids["random"][:3] + ids["early"][:3], norm=3, clips=ids["random"][:3] + ids["early"][:3],
        change_early=[{"seed": s, "skill": 0.6} for s in range(500, 503)],
        change_late=[{"seed": s, "skill": 0.8} for s in range(500, 502)],
    )


SETS = {"gunbird": gunbird, "toy": toy}
