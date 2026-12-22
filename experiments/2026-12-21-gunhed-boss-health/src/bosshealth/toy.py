"""A made-up game with the emulator's methods, for the checks and the smoke: a ship that taps its shot at a boss whose health
is in RAM where the settings say, among decoys (a display copy of the health, a score, timers, one of which ends the fight, a shot counter, noise). A
boss without a health number gives in after a while."""

import pickle
import random
from dataclasses import dataclass

import numpy as np

from .memory import Var, View
from .recordings import Recording, ram_hash
from .settings import Game, Protocol

SIZE = 512
ESCAPE = 0x24
"""A timer that ends the fight at 0. Setting it to 1 does too, so only the windows without shots tell it from a health."""
LEFT, RIGHT, SHOT, BOMB = 1 << 6, 1 << 7, 1, 1 << 8
GAME = Game(
    name="toy", fps=20.0, memory_id=2,
    views=(View(1, "", 1), View(2, "le", 2), View(2, "be", 2), View(4, "be", 2), View(4, "be-swap16", 2)),
    boss=Var(3), stage=Var(0), lives=Var(1), full_lives=3, ship=Var(2), ship_plays=17, score=Var(4, 4, "be"), shot=SHOT, bomb=BOMB, dpad=0xF0, tap=(3, 3),
)  # fmt: skip
PROTO = Protocol(sooner=40, cap=1500)


@dataclass(frozen=True)
class Boss:
    view: View
    offsets: tuple
    """A part each; () for a boss with no health number, beaten by waiting."""
    health: int = 25
    counts: bool = False
    """Whether the number counts damage up to the health instead of falling to 0."""
    filled: int = 0
    """How many frames after the boss's flag its numbers are filled in."""
    turrets: tuple = ()
    """Parts of its own kind beside it: every other hit also hits one, and the boss can be beaten without them."""
    soak: bool = False
    """Whether a hit on a turret misses the boss."""
    turret_health: int = 12
    leave_at: int = 0
    """The frame at which the turrets that are left roll away; 0: they stay."""
    flies_at: int = 0
    """The frame at which the boss itself flies off, which clears the stage 2 s later; 0: never."""
    phase_at: int = 0
    """The frame at which a byte beside the boss's first number changes, which has nothing to do with leaving; 0: never."""
    hard_at: int = 0
    """The frame from which no hit counts any more; 0: never."""
    sizes: tuple = (1,)
    """What the hits take, over and over."""
    clears: bool = True
    """Whether the game empties a part's number when it leaves, or leaves it standing."""

    def marker(self, offset):
        """The byte that is 7 while a turret is there, or the boss itself: it has `phase_at`'s byte before it."""
        return offset + self.view.width + (offset in self.offsets)


class ToyMachine:
    def __init__(self, bosses):
        self.bosses = tuple(bosses)
        m = self.mem = np.zeros(SIZE, np.uint8)
        m[1], m[2] = 3, 17
        self.v = {"t": 0, "x": 60, "bx": 60, "shots": [], "down": 0, "flash": 0, "wait": 30, "bullet": None, "beaten": 0, "seed": 1, "up": 0, "shot": 0, "slot": 0, "hits": 0, "dealt": 0, "big": {}, "flown": False}
        """`big`: what single hits take, by their number, instead of `sizes`. `slot` moves the boss's numbers along in memory, as in a game that keeps enemies in a table."""
        self.runs = 0

    def _w(self, o, v, view=View(2, "be", 1)):
        self.mem[o : o + view.width] = np.frombuffer(view.encode(v & (1 << 8 * view.width) - 1), np.uint8)

    def _boss(self):
        return self.bosses[int(self.mem[0])] if self.mem[0] < len(self.bosses) else None

    def _offsets(self, b):
        return [o + 16 * self.v["slot"] for o in b.offsets]

    def turrets(self):
        """The offsets of the turrets that are there."""
        b = self._boss()
        return [o for o in b.turrets if self.mem[b.marker(o)] == 7]

    def _hit(self, o):
        """One hit on the number at ``o``; a part destroyed pays 100 points."""
        b = self._boss()
        left = b.view.read(self.mem, o)
        n = self.v["hits"]
        size = min(self.v["big"].get(n, b.sizes[n % len(b.sizes)]), b.health - left if b.counts and o not in b.turrets else left)
        self.v["dealt"] += size
        up = b.counts and o not in b.turrets
        self._w(o, left + size if up else left - size, b.view)
        if left + size == b.health if up else left == size:
            self._w(4, View(4, "be", 1).read(self.mem, 4) + 100, View(4, "be", 1))
            if o in b.turrets:
                self.mem[b.marker(o)] = 0

    def left(self):
        b = self._boss()
        return [b.health - x if b.counts else x for x in (b.view.read(self.mem, o) for o in self._offsets(b))] if b else []

    def run(self, mask):
        m, v = self.mem, self.v
        self.runs += 1
        v["t"] += 1
        self._w(8, v["t"])
        m[10] = 50 - v["t"] % 50
        v["seed"] = v["seed"] * 1103515245 + 12345 & 0x7FFFFFFF
        m[0x180:0x1A0] = np.frombuffer((v["seed"] * 0x9E3779B97F4A7C15F39CC0605CEDC835).to_bytes(32, "little")[:32], np.uint8)
        b = self._boss()
        if b is None or m[1] == 0:
            return
        if not m[3]:
            v["wait"] -= 1
            if v["wait"] == 0:
                m[3], v["up"], v["flown"] = 255, 0, False
                for o in self._offsets(b):
                    self._w(o, b.health if b.counts else 0, b.view)
                m[2], m[ESCAPE] = 1, 250
            return
        v["up"] += 1
        if v["up"] == b.filled + 1:
            for o in self._offsets(b):
                self._w(o, 0 if b.counts else b.health, b.view)
            for o in b.turrets:
                self._w(o, b.turret_health, b.view)
                m[b.marker(o)] = 7
        if b.phase_at and v["up"] in (1, b.phase_at):
            m[b.offsets[0] + b.view.width] = 5 if v["up"] == 1 else 6
        if b.flies_at:
            o = b.offsets[0]
            if v["up"] == b.filled + 1:
                m[b.marker(o)] = 7
            if v["up"] == b.flies_at and not v["beaten"]:
                m[b.marker(o)], v["beaten"], v["flown"] = 0, 40, True
                if b.clears:
                    self._w(o, 0, b.view)
            elif not v["flown"] and not any(self.left()):
                m[b.marker(o)] = 0
        if v["up"] == b.leave_at:
            for o in self.turrets():
                m[b.marker(o)] = 0
                if b.clears:
                    self._w(o, 0, b.view)
        if v["up"] == 20:
            m[2] = 17
        if m[2] == 17 and v["up"] > 20:
            v["x"] = min(max(v["x"] + 3 * (bool(mask & RIGHT) - bool(mask & LEFT)), 0), 120)
            if mask & SHOT and not v["shot"]:
                v["shots"].append([v["t"] + 8, v["x"]])
                self._w(12, int(View(2, "be", 1).read(m, 12)) + 1)
            v["shot"] = mask & SHOT
        m[14] = v["x"]
        v["bx"] = 60 + int(30 * np.sin(v["up"] / 40))
        for s in [s for s in v["shots"] if s[0] <= v["t"]]:
            v["shots"].remove(s)
            if abs(s[1] - v["bx"]) < 30 and not v["beaten"] and not 0 < b.hard_at <= v["up"]:
                self._w(4, View(4, "be", 1).read(m, 4) + 10, View(4, "be", 1))
                v["flash"] = 2
                v["hits"] += 1
                there = [o for o, left in zip(self._offsets(b), self.left()) if left]
                turret = self.turrets() if v["hits"] % 2 else []  # they are hit in turn
                if turret:
                    self._hit(turret[v["hits"] // 2 % len(turret)])
                if there and not (turret and b.soak):
                    self._hit(there[0])
        m[15] = len(v["shots"])
        if v["up"] % 60 == 0:
            v["bullet"] = [v["t"] + 12, v["x"]]
        if v["bullet"] and v["t"] >= v["bullet"][0]:
            if m[2] == 17 and abs(v["x"] - v["bullet"][1]) < 5:
                m[2], v["down"] = 1, 25
            v["bullet"] = None
        if v["down"]:
            v["down"] -= 1
            if v["down"] == 10:
                m[1] -= 1
            if v["down"] == 0 and m[1]:
                m[2] = 17
        if b.offsets:
            self._w(0x20, sum(self.left()))
        if v["up"] % 10 == 0 and m[ESCAPE]:
            m[ESCAPE] -= 1
        done = m[ESCAPE] == 0 or (v["up"] > b.filled + 1 and not any(self.left()) if b.offsets else v["up"] > 700)
        if done and not v["beaten"]:
            v["beaten"] = 15
        elif v["beaten"]:
            v["beaten"] -= 1
            if v["beaten"] == 0:
                m[0], m[3], v["wait"], v["shots"] = m[0] + 1, 0, 40, []

    def ram(self):
        return self.mem

    def picture(self):
        p = np.zeros((48, 128, 3), np.uint8)
        v = self.v
        if v["flash"]:
            v["flash"] -= 1
        if self.mem[3]:
            alive = sum(x > 0 for x in self.left())
            p[8:24, 48:80] = 220 if v["flash"] else 40 + 25 * alive
        if v["bullet"]:
            p[30, min(v["bullet"][1], 126)] = 255
        return p

    def save(self):
        return self.mem.tobytes() + pickle.dumps(self.v)

    def load(self, state):
        self.mem = np.frombuffer(state[:SIZE], np.uint8).copy()
        self.v = pickle.loads(state[SIZE:])

    def poke(self, state, writes):
        out = bytearray(state)
        for o, d in writes:
            out[o : o + len(d)] = d
        self.load(bytes(out))
        return bytes(out)

    def close(self):
        pass


def player(kind, seed, machine):
    """A mask a frame. "win" follows the boss and keeps moving; "idle" stands still and seldom shoots, and is lost."""
    rng = random.Random(seed)
    drift, t = 0, 0
    while True:
        t += 1
        if kind == "idle":
            yield SHOT if t % 60 < 3 else 0
            continue
        if t % 15 == 0:
            drift = rng.randint(-28, 28)
        d = machine.v["bx"] + drift - machine.v["x"]
        yield (RIGHT if d > 2 else LEFT if d < -2 else 0) | (SHOT if t % 6 < 3 else 0)


def record(machine, kind, seed, stages, name, most=9000):
    """A recording of a game: until ``stages`` are cleared, the ships are gone, or, for "stops", 200 frames into a fight."""
    start = machine.save()
    masks, checks, p = [], {}, player("win" if kind == "stops" else kind, seed, machine)
    after = 60
    while len(masks) < most and after:
        mask = next(p)
        machine.run(mask)
        masks.append(mask)
        if len(masks) % 60 == 0:
            checks[len(masks)] = ram_hash(machine.ram())
        if machine.mem[0] >= stages or machine.mem[1] == 0:
            after -= 1
        if kind == "stops" and machine.v["up"] > 200:
            break
    cleared, dead = int(machine.mem[0]), machine.mem[1] == 0
    return Recording(name, start, np.array(masks, np.uint16), checks), cleared, dead


def recordings(bosses, wins, stages, moves=False, big=None):
    """``wins`` recordings that clear ``stages`` bosses, then two lost games and one that stops early."""
    out, seed = [], 0
    while len(out) < wins:
        seed += 1
        m = ToyMachine(bosses)
        m.v["slot"], m.v["big"] = len(out) if moves else 0, (big or {}).get(len(out), {})
        r, cleared, _ = record(m, "win", seed, stages, "win%d" % len(out))
        if cleared >= stages:
            out.append(r)
    for i, kind in enumerate(("idle", "idle", "stops")):
        m = ToyMachine(bosses)
        for _ in range(i):
            m.v["x"] += 7
        out.append(record(m, kind, i, 1, "loss%d" % i)[0])
    return out
