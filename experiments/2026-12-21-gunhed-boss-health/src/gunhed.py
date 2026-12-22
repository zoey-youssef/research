"""Gunhed: its settings, its files on this machine, the emulator with what the shared code needs to know about a fight
(`Watch`), and the scripted games of plan.md."""

import ast
import os
import random
import statistics
import struct
import subprocess
from dataclasses import dataclass

import numpy as np

from bosshealth import harness, recordings
from bosshealth.machine import EmulatorMachine, sha
from bosshealth.memory import Var, View
from bosshealth.pipeline import Data
from bosshealth.readout import thaw
from bosshealth.recordings import Recording, ram_hash
from bosshealth.settings import Bars, Game, Protocol

SIZE = 8192
"""The work RAM. `Watch` appends its own numbers after it."""
SHOT, BOMB, START = 1 << 0, 1 << 8, 1 << 3
UP, DOWN, LEFT, RIGHT = 1 << 4, 1 << 5, 1 << 6, 1 << 7
MORTAL, HOLD = 1 << 14, 1 << 15
"""Two bits of a mask that aren't buttons. HOLD: the ship is invincible. MORTAL, for one frame: it no longer is, and it is the last."""
BUTTONS = 0x3FFF

# In the harness's games/gunhed/README.md:
AREA, LIVES, BOMBS, MODE, SCORE, SHIELD = 0x90, 0x37D, 0x381, 0x375, 0x36A, 0x1310
GAME_OVER = 0x40
# Found here, on seeds 300 to 309:
PHASE = 0xB6
"""Of a fight that halts the scroll: 0 none, 2 and 3 its approach, 5 the fight, 6 no part is left, 7 its points are paid, 8 its end."""
FLAGS = 0xB9
LEAVES = 0x40
"""The bit of `FLAGS` that is set as a boss leaves, for as little as one frame."""
PARTS = 0xBB
FOE = 0xBE
SHIP = 0x1400
FLIES = 3
"""`SHIP`'s value while the ship is in play: 0 from the hit until the next ship."""
BOSSES = {(1, 134): 0, (2, 164): 1, (3, 82): 2, (4, 33): 3}
MINIS = {(1, 45): 0, (2, 223): 1, (4, 37): 2}
"""(area, `FOE`): the number of the area's boss, and of the mini-bosses that halt the scroll, up to Area 4."""

V_BOSS, V_BEATEN, V_SHIP, V_MINI, V_MINIS, V_SCORE = SIZE, SIZE + 1, SIZE + 2, SIZE + 3, SIZE + 4, SIZE + 5
EXTRA = struct.Struct(">BBBBBI")
KEPT = struct.Struct(">BBBBBI")


def points(ram):
    """The score. It is stored as decimal digits, whose differences mean nothing until they are read as a number."""
    return int(bytes(ram[SCORE : SCORE + 4]).hex())


class Watch:
    """Follows the fights a frame at a time, and says what the shared code asks for: is a boss up, how many are beaten, is the
    ship in play, the score. It must remember, because the game marks a boss's leaving for a frame or two only and then ends
    the area as after a kill. While a boss leaves the score stands still: the bonus for leaving isn't paid for damage."""

    def __init__(self, kept=None):
        self.phase, self.left, self.bosses, self.minis, self.frozen, self.score = KEPT.unpack(kept) if kept else (0, 0, 0, 0, 0, 0)

    def kept(self):
        return KEPT.pack(self.phase, self.left, self.bosses, self.minis, self.frozen, self.score)

    def step(self, ram):
        phase, foe = int(ram[PHASE]), (int(ram[AREA]), int(ram[FOE]))
        boss, mini = BOSSES.get(foe), MINIS.get(foe)
        if phase == 5 and self.phase != 5:
            self.left = 0
            self.bosses = self.bosses if boss is None else boss
            self.minis = self.minis if mini is None else mini
        if phase in (5, 6) and ram[FLAGS] & LEAVES:
            self.left = 1
        if phase == 7 and self.phase != 7 and not self.left:
            self.bosses += boss is not None
            self.minis += mini is not None
        self.frozen = int(self.left and phase != 0)
        if not self.frozen:
            self.score = points(ram)
        self.phase = phase

    def extra(self, ram):
        up, foe = 5 <= int(ram[PHASE]) <= 8, (int(ram[AREA]), int(ram[FOE]))
        plays = ram[SHIP] == FLIES and ram[MODE] != GAME_OVER
        return EXTRA.pack(up and foe in BOSSES, self.bosses, bool(plays), up and foe in MINIS, self.minis, self.score)


class GunhedMachine(EmulatorMachine):
    """The shared emulator, with `Watch`'s numbers after the RAM and in the savestates, and with the masks' two extra bits."""

    def __init__(self, *args):
        super().__init__(*args)
        self._size = len(super().save())
        self.watch = Watch()

    def work(self):
        return np.frombuffer(self._core.memory(self._id), np.uint8)

    def load(self, state):
        super().load(state[: self._size])
        self.watch = Watch(state[self._size :] or None)
        if len(state) == self._size:
            self.watch.step(self.work())

    def save(self):
        return super().save() + self.watch.kept()

    def ram(self):
        ram = self.work()
        return np.concatenate([ram, np.frombuffer(self.watch.extra(ram), np.uint8)])

    def run(self, mask):
        mask = int(mask)
        if mask & MORTAL:
            self.poke(self.save(), [(SHIELD, b"\0"), (LIVES, b"\0")])
        elif mask & HOLD and self.work()[SHIELD] < 30:
            self.poke(self.save(), [(SHIELD, b"\xff")])  # a timer that counts down
        super().run(mask & BUTTONS)
        self.watch.step(self.work())

    def poke(self, state, writes):
        if any(o + len(d) > SIZE for o, d in writes):
            raise ValueError("only the work RAM can be changed")
        return super().poke(state, writes)


@dataclass(frozen=True)
class Work(View):
    """A view of the work RAM alone, so that `Watch`'s numbers aren't searched."""

    def all(self, mem):
        return super().all(mem[:SIZE])


@dataclass(frozen=True)
class Ships(Var):
    """The ships left with the one in play, as the shared code counts them. The game's byte counts those in reserve."""

    def read(self, mem):
        return 0 if mem[MODE] == GAME_OVER else super().read(mem) + 1


GUNHED = Game(
    name="gunhed",
    fps=59.82,
    memory_id=2,
    views=(Work(1, "", 1), Work(2, "le", 1), Work(2, "be", 1), Work(4, "le", 1), Work(4, "be", 1)),
    boss=Var(V_BOSS),
    stage=Var(V_BEATEN),
    lives=Ships(LIVES),
    full_lives=5,
    ship=Var(V_SHIP),
    ship_plays=1,
    score=Var(V_SCORE, 4, "be"),
    shot=SHOT,
    bomb=BOMB,
    dpad=UP | DOWN | LEFT | RIGHT | HOLD,  # the ship stays invincible once a recording's inputs run out
    tap=(1, 0),  # held: the game fires on its own
    hidden=((14, 50, 14, 82), (184, 216, 214, 250)),
)

BARS = Bars(
    kills_sooner=13, falls_without_shots=0.02, falls_with_shots=0.5, empty=0.05, wins_emptied=7, losses_not_emptied=8, leaving_counted=0,
    pixel_rate_without_shots=0.2, pixel_losses_below=8, pixel_longest_flat_s=15.0,
)  # fmt: skip
"""plan.md, "Success criteria": for 8 held-out wins and 8 lost fights."""

CAP = 6000
SHORT_S = 45
"""plan.md, "Short fights"."""


def protocol(fights):
    """The shared steps, with the savestates of the held-out changes earlier when the search fights are short."""
    short = statistics.median(f["end"] - f["fight"] for f in fights) < SHORT_S * GUNHED.fps
    return Protocol(cap=CAP, at=(1 / 6, 1 / 3) if short else (1 / 3, 2 / 3))


CORE_SHA256 = "6be4b0cd6a6d6fd2b122b93746b317a4211074f77d1d50bee5688dd51d65f1f6"
ROM_SHA1 = "0107d93ff5d10325092d45e6bfd21e8130efeed7"
HARNESS_COMMIT = "0f82e32a5b96369f79d44849e08e1d61e56713b6"
PATHS = {
    "GTH_HARNESS_DIR": "~/code/game-transformer-harness",
    "GUNHED_ROM": "~/roms/Gunhed (Japan) (En).pce",
    "GUNHED_CORE": "~/code/game-transformer-harness/data/cores/mednafen_pce_fast_libretro.dylib",
    "GUNHED_SYSTEM": "~/code/game-transformer-harness/data/system",
    "GUNHED_RECORDINGS": "~/gth-inbox/verified/gunhed",
}
"""Where the inputs are, all read only; the environment variable of the same name overrides each."""


def path(name):
    return os.path.expanduser(os.environ.get(name) or PATHS[name])


def missing():
    """The inputs that aren't on this machine."""
    return [n for n in PATHS if not os.path.exists(path(n))]


FOLDER = None
"""Where the harness is built; main.py sets it to runs/<id>/, which a smoke and the full run share."""
_machine = None


def game_toml():
    return subprocess.run(["git", "-C", path("GTH_HARNESS_DIR"), "show", HARNESS_COMMIT + ":games/gunhed/game.toml"], check=True, stdout=subprocess.PIPE, text=True).stdout


def machine(folder):
    """The emulator, one for the whole process. Stops if the ROM or the core isn't the one plan.md names."""
    global _machine
    if _machine is None:
        if sha(path("GUNHED_ROM"), "sha1") != ROM_SHA1 or sha(path("GUNHED_CORE"), "sha256") != CORE_SHA256:
            raise RuntimeError("the ROM or the PC Engine core isn't the one plan.md names")
        native = harness.native(path("GTH_HARNESS_DIR"), HARNESS_COMMIT, folder)
        _machine = GunhedMachine(native, path("GUNHED_CORE"), path("GUNHED_ROM"), path("GUNHED_SYSTEM"), game_toml(), GUNHED.memory_id)
        _machine.power_on = _machine.save()
    return _machine


RESET = ((START, 20), (0, 110), (START, 4), (0, 350))
"""The harness's reset script for the game: from power-on to Area 1."""


def sweeper(seed):
    """Holds the shot and crosses the bottom edge, turning at random times."""
    rng, side = random.Random(seed), LEFT
    while True:
        side = LEFT + RIGHT - side
        for i in range(rng.randint(40, 110)):
            yield SHOT | side | (DOWN if i % 8 == 0 else 0)


def wanderer(seed):
    """Holds the shot and takes a random direction every 80 frames."""
    rng = random.Random(seed)
    while True:
        way = rng.choice((0, UP, DOWN, LEFT, RIGHT, UP | LEFT, UP | RIGHT, DOWN | LEFT, DOWN | RIGHT))
        for _ in range(80):
            yield SHOT | way


PLAYERS = {"sweeper": sweeper, "random": wanderer}
MOST = 30_000
"""Frames within which Area 1's boss must be beaten (plan.md, "Where the fights come from")."""
SHORTEST_LOSS = 600
BEFORE_END = 300
"""A lost fight is read this many frames before GAME OVER: its recording stops there."""


def play(machine, player, seed, areas=1, mortal_after=None, most=MOST):
    """Plays from the reset and returns {(area, foe): (Recording, facts)} for each fight that halts the scroll, up to the end of ``areas``
    areas. A recording starts at the boss's approach. ``mortal_after``: that many frames into Area 1's boss the ship is the
    last and no longer invincible."""
    machine.load(machine.power_on)
    for mask, n in RESET:
        for _ in range(n):
            machine.run(mask)
    moves, out, now, frame, tail = PLAYERS[player](seed), {}, None, 0, None
    while frame < most:
        ram = machine.work()
        foe, phase = (int(ram[AREA]), int(ram[FOE])), int(ram[PHASE])
        if now is None and phase and (foe in BOSSES or foe in MINIS):
            now = {"start": machine.save(), "masks": [], "checks": {}, "facts": {"approach": frame, "fight": None, "end": None, "result": "unfinished"}}
            tail = None
        mask = next(moves) | HOLD
        if mortal_after is not None and now and foe in BOSSES and now["facts"]["fight"] is not None:
            into = frame - now["facts"]["fight"]
            if into >= mortal_after:
                mask = mask & ~HOLD | (MORTAL if into == mortal_after else 0)
        machine.run(mask)
        frame += 1
        if now is None:
            continue
        ram, facts = machine.work(), now["facts"]
        now["masks"].append(mask)
        if len(now["masks"]) % 600 == 0:
            now["checks"][len(now["masks"])] = ram_hash(machine.ram())
        phase = int(ram[PHASE])
        if facts["fight"] is None and phase == 5:
            facts["fight"], facts["foe"] = frame, (int(ram[AREA]), int(ram[FOE]))
        if facts["end"] is None and phase == 7:
            facts["end"], facts["result"] = frame, "left" if machine.watch.left else "killed"
        over = ram[MODE] == GAME_OVER
        if over and facts["end"] is None:  # a game over after the boss was paid for doesn't undo the kill
            facts["end"], facts["result"] = frame, "lost"
        if tail is None and (over or facts["fight"] is not None and phase == 0):
            tail = 120 if not over else 0
        if tail == 0:
            masks = now["masks"][:-BEFORE_END] if facts["result"] == "lost" else now["masks"]
            checks = {f: c for f, c in now["checks"].items() if f <= len(masks)}
            key = facts.get("foe")
            out[key] = Recording("%s-%d-area%d" % (player, seed, key[0] if key else 0), now["start"], np.array(masks, np.uint16), checks), facts
            now, tail = None, None
            if over or key in BOSSES and key[0] >= areas:
                break
        elif tail:
            tail -= 1
    return out


SETS = {
    # First seed, first seed of the replacements, and the player of each game.
    "search": (0, 5, ("sweeper",) * 5),
    "win": (100, 108, ("sweeper",) * 4 + ("random",) * 4),
    "loss": (200, 208, ("random",) * 8),
}
HELD = range(100, 300)
"""These seeds are held out until the readout is frozen."""
TRIES = 60
BOSS = (1, 134)
MINI = (1, 45)


class Games:
    """The scripted games of plan.md, each played once and kept in the store. ``log`` holds every seed played, with its result."""

    def __init__(self, store, machine, play=play):
        self.store, self.machine, self._play = store, machine, play
        self.frozen = os.path.join(store.folder, "readout.json")

    def game(self, player, seed, **how):
        """{(area, foe): (Recording, facts)}"""
        if seed in HELD:
            if not os.path.exists(self.frozen):
                raise RuntimeError("seed %d is held out until the readout is frozen" % seed)
            thaw(self.frozen)
        key = "games/%s-%d%s" % (player, seed, "".join("-%s%s" % kv for kv in sorted(how.items())))

        def make():
            got = self._play(self.machine, player, seed, **how)
            out = {"n": np.array(len(got))}
            for i, (rec, facts) in enumerate(got.values()):
                facts = {**facts, "id": rec.id, "checks": {str(f): c.hex() for f, c in rec.checks.items()}}
                out["masks_%d" % i], out["start_%d" % i] = rec.masks, np.frombuffer(rec.start, np.uint8)
                out["facts_%d" % i] = np.frombuffer(repr(facts).encode(), np.uint8)
            return out

        z, got = self.store.arrays(key, make), {}
        for i in range(int(z["n"])):
            facts = ast.literal_eval(z["facts_%d" % i].tobytes().decode())
            checks = {int(f): bytes.fromhex(c) for f, c in facts.pop("checks").items()}
            got[facts.get("foe")] = Recording(facts.pop("id"), z["start_%d" % i].tobytes(), z["masks_%d" % i], checks), facts
        return got

    def _fits(self, kind, got):
        """The recording of Area 1's boss if the game is one its set wants, and why not if it isn't."""
        rec, facts = got.get(BOSS, (None, None))
        if rec is None:
            return None, "the boss wasn't reached or not finished"
        if facts["result"] != ("lost" if kind == "loss" else "killed"):
            return None, "the boss was %s" % facts["result"]
        if kind == "loss" and facts["end"] - facts["fight"] < SHORTEST_LOSS:
            return None, "lost within %d frames" % (facts["end"] - facts["fight"])
        return rec, None

    def set(self, kind):
        """(the set's recordings, [(seed, player, result)] of every game played for it)."""
        first, spare, players = SETS[kind]
        late = round(statistics.median(f["end"] - f["fight"] for f in self.facts("search")) * 2 / 3) if kind == "loss" else 0
        out, log = [], []
        for i, player in enumerate(players):
            how = {"mortal_after": 0 if i < len(players) // 2 else late} if kind == "loss" else {}
            seed = first + i
            while True:
                rec, why = self._fits(kind, self.game(player, seed, **how))
                log.append((seed, player, why or "used"))
                if rec:
                    out.append(rec)
                    break
                if spare - first > TRIES:
                    raise RuntimeError("no %s game fits after %d seeds" % (kind, TRIES))
                seed, spare = spare, spare + 1
        return out, log

    def facts(self, kind, foe=BOSS):
        """The facts of each used game's fight with ``foe``."""
        _, log = self.set(kind)
        return [self.game(player, seed)[foe][1] for seed, player, why in log if why == "used"]

    def load(self, name):
        kind, i = name.split("-")
        return self.set(kind)[0][int(i)]


def person(machine, folder, name):
    """One of the user's recordings: replayed against its own checks, then as the shared code reads it, with `Watch`'s numbers."""
    rec = recordings.read(folder, name)
    if rec.rom_sha1 != ROM_SHA1 or CORE_SHA256 not in rec.cores:
        raise ValueError("%s was played on another ROM or core" % name)
    machine.load(rec.start)
    for f, mask in enumerate(rec.masks, 1):
        if int(mask) & ~BUTTONS:
            raise ValueError("%s uses a button this experiment keeps for itself" % name)
        machine.run(mask)
        if f in rec.checks and ram_hash(machine.work()) != rec.checks[f]:
            raise ValueError("%s: RAM differs from the recording's at frame %d" % (name, f))
    return Recording(name, rec.start, rec.masks, {})


def data(games, areas=()):
    """The shared pipeline's data. ``areas``: the later areas' recordings by name."""
    hers = {} if missing() else {"user/" + os.path.basename(p)[len("gunhed-") : -len(".gthrec")]: p for p in recordings.find(path("GUNHED_RECORDINGS"))}
    areas = dict(areas)

    def load(name):
        if name in hers:
            return person(games.machine, hers[name], name)
        return areas[name] if name in areas else games.load(name)

    names = {kind: tuple("%s-%d" % (kind, i) for i in range(len(players))) for kind, (_, _, players) in SETS.items()}
    second = tuple(n for n in areas if n.startswith("area2/"))
    return Data(load, names["search"], names["win"], names["loss"], second_search=second, older=(*(n for n in areas if n not in second), *hers))
