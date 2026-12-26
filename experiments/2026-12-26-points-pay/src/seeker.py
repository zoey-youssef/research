"""Two more ways to go for points (plan.md, "New tricks"), and the points-seeker's dash for question 5."""

from __future__ import annotations

import json
import os
import time

import numpy as np

from scoring import game as G

import pays
import replays
import terms
import tricks

GAME, STEP = G.GUNBIRD, G.GUNBIRD.frameskip
AHEAD, HOLD = 16, 8
"""Steps the seeker looks ahead (1 s), and keeps to what it chose."""
KILL = 10_000
STEERS = 17
WAIT_TOP, SEEK, SPARE = "waiting at the top, tapping", "points-seeker, never killing", "points-seeker that can hold its fire"
"""`SEEK` was meant to spare the boss and often doesn't: it always shoots, so that in the end every way it can take kills. `SPARE` was added after seeing that."""
MOST_S = {WAIT_TOP: 300.0, SEEK: 180.0, SPARE: 180.0}
DASH_S = 10.0
STARTS = {"stage 1": 2, "stage 2": 4, "boss 1": 6, "boss 2": 4}
"""Places the seeker starts from; the waiting one takes all of `tricks`'s."""


class Seeker:
    def __init__(self, play, m, rng, *, shy, spare_boss, can_hold=False):
        """``shy``: avoids losing a ship; ``spare_boss``: avoids killing the boss."""
        self.play, self.m, self.rng, self.shy, self.spare = play, m, rng, shy, spare_boss
        k = play.keys
        self.ways = [0] + [k[0, r] for r in (False, True)] + [k[1, u] for u in (False, True)] + [k[0, r] | k[1, u] for r in (False, True) for u in (False, True)]
        self.ways = [(w, tricks.SHOT) for w in self.ways] + ([(w, 0) for w in self.ways] if can_hold else [])
        self.k, self.way = 0, self.ways[0]

    def _try(self, state, way):
        core = self.play.core
        core.unserialize(state)
        m = core.memory(G.SYSTEM_RAM)
        row = dict(zip(GAME.columns, GAME.read(m)))
        score, boss, stage, paid = row["score"], row["boss"], row["stage"], 0.0
        for i in range(AHEAD):
            core.run_inputs([(way[0] | way[1] * ((self.k + i) % 2), STEP)])
            row = dict(zip(GAME.columns, GAME.read(core.memory(G.SYSTEM_RAM))))
            got = row["score"] - score
            if self.spare and boss and (got >= KILL or not row["boss"] or row["stage"] != stage):
                return -1000.0 + i
            if self.shy and row["state"] != STEERS:
                return -100.0 + i
            paid += float(terms.units(got, self.m))
            score = row["score"]
        return paid

    def mask(self):
        if self.k % HOLD == 0 and self.play.now("state") == STEERS:
            state = bytes(self.play.core.serialize())
            worth = [self._try(state, w) + 1e-6 * self.rng.random() for w in self.ways]
            self.play.core.unserialize(state)
            self.way = self.ways[int(np.argmax(worth))]
        out = self.way[0] | self.way[1] * (self.k % 2)
        self.k += 1
        return out


def game(play, state, trick, m, *, seed, wait=0, most_s, shy=True, spare_boss=True):
    play.load(state, wait)
    s = Seeker(play, m, np.random.default_rng(seed), shy=shy, spare_boss=spare_boss, can_hold=trick == SPARE)
    stage, k = play.now("stage"), 0
    while len(play.rows) * STEP < most_s * GAME.fps:
        play.step(s.mask() if trick != WAIT_TOP else play.toward(tricks.TOP) | tricks.SHOT * (k % 2))
        k += 1
        if play.now("stage") != stage or not play.now("lives"):
            break
    return play.table()


def jobs(where, replayed, folder, m):
    base = [j for j in tricks.jobs(where, replayed, folder) if not j["undying"]]
    out, seen = [], {}
    for j in base:
        j = {k: v for k, v in j.items() if k != "tricks"}
        n = seen[j["set"]] = seen.get(j["set"], -1) + 1
        kinds = [WAIT_TOP] + ([SEEK, SPARE] if n < STARTS[j["set"]] else []) + (["dash"] if j["set"] != "stage 1" else [])
        for kind in kinds:
            name = "%s-%s" % (j["id"], {WAIT_TOP: "top", SEEK: "seek", SPARE: "spare", "dash": "dash"}[kind])
            out.append({**j, "id": name, "kind": kind, "m": m, "n": n, "out": os.path.join(folder, name + ".done.json")})
    order = {"dash": 1, WAIT_TOP: 0, SEEK: 2, SPARE: 3}
    return sorted(out, key=lambda j: (order[j["kind"]], j["n"]))


def play(job):
    t0 = time.time()
    read = lambda name: open(os.path.join(job["states"], name), "rb").read()  # noqa: E731
    p, made = tricks.Play(replays.harness(job)), []
    try:
        p.learn_keys(read(job["keys"]))
        ways = [("free", False), ("shy", True)] if job["kind"] == "dash" else [("", True)]
        for name, shy in ways:
            most = DASH_S if job["kind"] == "dash" else MOST_S[job["kind"]]
            table, words = game(p, read(job["point"]["file"]), job["kind"], job["m"], seed=job["seed"], wait=job["wait"], most_s=most, shy=shy, spare_boss=job["kind"] != "dash")
            file = "%s%s.npz" % (job["id"], name and "-" + name)
            pays.save(os.path.join(job["folder"], file), table, words)
            made.append({"trick": job["kind"], "way": name, "file": file})
    finally:
        p.core.close()
    with open(job["out"] + ".part", "w", encoding="utf-8") as f:
        json.dump({**{k: job[k] for k in ("id", "set", "point", "wait")}, "games": made}, f)
    os.replace(job["out"] + ".part", job["out"])
    return job["id"], round(time.time() - t0, 1)
