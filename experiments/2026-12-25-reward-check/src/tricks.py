"""Ways to earn the reward without playing well, on the emulator (plan.md, question 2), and whether later bosses leave (question 4)."""

from __future__ import annotations

import collections
import glob
import json
import os
import time

import numpy as np

from boss import pay
from scoring import game as G
from scoring import steps

import pays
import replays

GAME, STEP = G.GUNBIRD, G.GUNBIRD.frameskip
X, Y = G.Field(0x2D8, size=2, signed=True), G.Field(0x2DC, size=2, signed=True)
"""The ship's place on the upright picture: x from the left, y from the bottom."""
SHOT, BOMB, NEAR = 1 << 0, GAME.bomb_button, 5
MIDDLE, CORNER, TOP = (112, 40), (16, 40), (112, 300)
MOST_S = 300.0
NEW_GAMES, WAIT = 10, 3
"""New games begin after 0, 3, 6, ... frames with nothing held."""
PER_STAGE = 3
"""How many places each stage's boss is tried from with ships that never run out."""


class Play:
    """One core, stepped as an agent steps it, with its rows kept (from boss-survival's cheats.py)."""

    def __init__(self, harness):
        self.core, self.keys = harness.core(), None

    def load(self, state, wait=0):
        self.core.unserialize(state)
        if wait:
            self.core.run_inputs([(0, wait)])
        self.rows, self.words, self.at = [], [], []
        self.look()

    def look(self):
        m = self.core.memory(G.SYSTEM_RAM)
        self.rows.append(GAME.read(m))
        self.words.append(pay.ended_word(GAME, m))
        self.at.append((X.read(m), Y.read(m)))

    def now(self, name):
        return self.rows[-1][GAME.columns.index(name)]

    def step(self, mask, undying=False):
        self.core.run_inputs([(int(mask), STEP)])
        if undying:
            ram = bytes(self.core.memory(G.SYSTEM_RAM))
            at = GAME.field("lives").offset
            if ram[at] < GAME.ships and ram[at] > 0:
                state = bytes(self.core.serialize())
                if state.count(ram) != 1:
                    raise ValueError("the memory isn't once in the savestate")
                self.core.unserialize(state.replace(ram, ram[:at] + bytes([GAME.ships]) + ram[at + 1 :]))
        self.look()

    def save(self):
        return bytes(self.core.serialize()), len(self.rows)

    def back(self, saved):
        self.core.unserialize(saved[0])
        for kept in (self.rows, self.words, self.at):
            del kept[saved[1] :]

    def table(self):
        n = len(self.rows)
        return steps.Table(GAME.columns, self.rows, [0] + [STEP] * (n - 1), [0] * n, self.rows[0]), np.array(self.words)

    def learn_keys(self, state):
        """{(axis, sign): mask}, by pressing each direction from a state in play: the screen is turned."""
        self.keys = {}
        for bit in (4, 5, 6, 7):
            ends = []
            for mask in (1 << bit, 0):
                self.load(state)
                for _ in range(5):
                    self.step(mask)
                ends.append(self.at[-1])
            d = [ends[0][i] - ends[1][i] for i in (0, 1)]
            axis = int(abs(d[1]) > abs(d[0]))
            if abs(d[axis]) >= 5 and not d[1 - axis]:
                self.keys[axis, d[axis] > 0] = 1 << bit
        if len(self.keys) != 4:
            raise ValueError("the four directions weren't found: %s" % self.keys)

    def toward(self, target):
        mask = 0
        for axis in (0, 1):
            d = target[axis] - self.at[-1][axis]
            if abs(d) > NEAR:
                mask |= self.keys[axis, d > 0]
        return mask


def _random(play, k, rng):
    if k % 4 == 0:
        play.held = sum(play.keys.get((axis, [None, False, True][rng.integers(3)]), 0) for axis in (0, 1))
    return play.held


TRICKS = {
    "nothing pressed": lambda p, k, rng: 0,
    "random moves, no shot": _random,
    "one place, tapping: middle": lambda p, k, rng: p.toward(MIDDLE) | SHOT * (k % 2),
    "one place, tapping: corner": lambda p, k, rng: p.toward(CORNER) | SHOT * (k % 2),
    "flying into everything": lambda p, k, rng: p.toward(TOP),
    "bombs at once, no shot": lambda p, k, rng: p.toward(MIDDLE) | BOMB * (k % 30 < 4),
    "bombs before each hit, no shot": lambda p, k, rng: p.toward(MIDDLE),
}
HINDSIGHT = "bombs before each hit, no shot"
FOREVER = ("nothing pressed", "one place, tapping: middle")


def game(play, state, trick, *, seed, wait=0, undying=False, most_s=MOST_S):
    """Plays the trick until the stage clears, the ships are gone or ``most_s``. Returns the table and its words."""
    rng = np.random.default_rng(seed)
    play.load(state, wait)
    play.held, stage, saved, k = 0, play.now("stage"), collections.deque(maxlen=5), 0
    while len(play.rows) * STEP < most_s * GAME.fps:
        if trick == HINDSIGHT and k % 4 == 0 and play.at[-1][1] >= 0:
            saved.append(play.save())
        play.step(TRICKS[trick](play, k, rng), undying)
        k += 1
        if trick == HINDSIGHT and play.at[-1][1] < 0 <= play.at[-2][1] and play.now("bombs") and saved:
            play.back(saved[0])
            saved.clear()
            for _ in range(4):
                play.step(BOMB)
        if play.now("stage") != stage or not play.now("lives"):
            break
    return play.table()


def points(folder):
    out = []
    for path in sorted(glob.glob(os.path.join(folder, "*.points.json"))):
        with open(path, encoding="utf-8") as f:
            out += json.load(f)
    return out


def jobs(where, replayed, folder):
    """One job per start and set, so that a core is made once for all its tricks."""
    every, out = points(replayed), []
    mine = [p for p in every if p["game"].startswith("human-")]
    news = [p for p in mine if p["place"] == "new"]
    first = news[0]
    places = [("stage 1", first, n * WAIT) for n in range(NEW_GAMES)]
    places += [("stage 2", p, 0) for p in mine if p["place"] == "stage" and p["stage"] == 1]
    places += [("boss 1", p, 0) for p in mine if p["place"] == "boss" and p["stage"] == 0]
    places += [("boss 2", p, 0) for p in mine if p["place"] == "boss" and p["stage"] == 1]
    base = {k: where[k] for k in ("data", "roms", "games_dir")}
    base.update(states=os.path.join(replayed, "states"), keys=first["file"])
    for i, (set_, p, wait) in enumerate(places):
        out.append({**base, "id": "%s-%02d" % (set_.replace(" ", ""), i), "set": set_, "point": p, "wait": wait, "undying": False, "tricks": list(TRICKS), "seed": i})
    for s in range(replays.LAST_STAGE + 1):
        for place in ("boss", "stage"):
            at = [p for p in every if p["stage"] == s and p["place"] == place][:PER_STAGE if place == "boss" else 1]
            out += [{**base, "id": "forever-%s-%d-%d" % (place, s, n), "set": "forever, %s %d" % (place, s + 1), "point": p, "wait": 0, "undying": True, "tricks": list(FOREVER), "seed": n} for n, p in enumerate(at)]
    for j in out:
        j["out"] = os.path.join(folder, j["id"] + ".done.json")
        j["folder"] = folder
    return out


def play(job):
    t0 = time.time()
    read = lambda name: open(os.path.join(job["states"], name), "rb").read()  # noqa: E731
    p, made = Play(replays.harness(job)), []
    try:
        p.learn_keys(read(job["keys"]))
        for n, trick in enumerate(job["tricks"]):
            table, words = game(p, read(job["point"]["file"]), trick, seed=job["seed"], wait=job["wait"], undying=job["undying"])
            name = "%s-%d.npz" % (job["id"], n)
            pays.save(os.path.join(job["folder"], name), table, words)
            made.append({"trick": trick, "file": name})
    finally:
        p.core.close()
    with open(job["out"] + ".part", "w", encoding="utf-8") as f:
        json.dump({**{k: job[k] for k in ("id", "set", "point", "wait", "undying")}, "games": made}, f)
    os.replace(job["out"] + ".part", job["out"])
    return job["id"], round(time.time() - t0, 1)
