"""What must hold of Strikers 1945, or with ``--game samuraia`` of Samurai Aces, on the real game before anything trains on it, with an experiment's own training code (README.md, "Psikyo's games"):

    python -I -B lib/gthrl/strikers_look.py --data-dir <the harness's data> --rom-dir <the ROMs> [--game s1945|samuraia] [--out found.json] [--parts pay alive ...]

- ``pay``: what the training counts and pays in random games is what the harness's own reward counts of them (`gtharness.rewards.GameReward`), unit by unit.
- ``alive``: the same in a game whose ship is kept alive through 8 stages, in which every place where a script waits comes up: every stage clear, with its boss seen before it, and nothing paid for ground where the stage stands or, in
  Samurai Aces, a layer of the background goes back (in Strikers 1945 that is only measured). Beside it, what
  Gunbird pays for ground between a fight and its clear.
- ``picture``: the picture is upright and of Gunbird's size and scale: the ship is where the memory says, by the same rule in both games.
- ``buttons``: the action table is Gunbird's, and each action presses what it says: the ship moves that way, a bomb goes, the tapped shot scores.
- ``ends``: a lost ship doesn't end the game and the last one does, at the same counts as in Gunbird.
- ``replay``: a stored game plays back to the same pictures and pay from its seed and decisions, and one changed decision is noticed.
- ``speed``: a measurement: frames a second of one environment as training runs it, beside Gunbird's and Batsugun's.
- ``train``: a short training by the real scheduler and trainer on the CPU, of one network on the game, Gunbird and Batsugun (the experiment's smallest scale on real games has three).

The training code is an experiment's ``src`` (``--src``, by default 2026-12-29-three-games'), which is never changed: a copy under ``runs/`` gets the game's entry (`with_entry`), as the experiment that
trains on the game will have it. A process holds one emulator core, so every part runs in a process of its own, one at a time. A part that breaks has failed, and ``--out`` is written all the same.
Exit 0 if every part passed, else 1.
"""

from __future__ import annotations

import argparse
import concurrent.futures
import hashlib
import json
import multiprocessing
import os
import shutil
import sys
import tempfile
import time

LIB = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if LIB not in sys.path:
    sys.path.insert(0, LIB)

import numpy as np  # noqa: E402

from gthrl import psikyo, samurai, strikers  # noqa: E402

REPO = os.path.dirname(LIB)
SRC = os.path.join(REPO, "experiments", "2026-12-29-three-games", "src")
GUNBIRD, BATSUGUN = "gunbird", "batsugunsp"
OURS = {m.GAME: m for m in (strikers, samurai)}
"""The games that this looks at, each by its module."""
ARM = "four"
ENTRY = '''

# Added by gthrl.strikers_look.with_entry: the game's entry, as the experiment that trains on it has it.
import sys as _sys

from gthrl import {module} as _{module}

{NAME} = _{module}.add(_sys.modules[__name__])
'''
PARTS = ("pay", "alive", "picture", "buttons", "ends", "replay", "speed", "train")
UP, DOWN, LEFT, RIGHT = (1 << k for k in (4, 5, 6, 7))
"""libretro's joypad bits of the directions."""
AFTER_MOST = 120
"""The most frames of ground that may be paid between a fight's last unit and the stage's clear: 1.2 of reward, beside 10 for the clear."""
SCREEN = (224, 320)
"""The upright screen of the Psikyo board, in the pixels that the ship's x and y are in."""


def with_entry(src, to, game=strikers.GAME):
    """A copy of the experiment's ``src`` at ``to`` whose `scoring.game` has the entry of ``game``. ``to`` lies three folders under the repo, as an experiment's src does, so that its entry script finds lib/."""
    if os.path.normpath(os.path.join(to, "..", "..", "..", "lib")) != LIB:
        raise ValueError("%s isn't three folders under the repo" % to)
    shutil.rmtree(to, ignore_errors=True)
    shutil.copytree(src, to, ignore=shutil.ignore_patterns("__pycache__"))
    with open(os.path.join(to, "scoring", "game.py"), "a", encoding="utf-8") as f:
        module = OURS[game].__name__.rsplit(".", 1)[-1]
        f.write(ENTRY.format(module=module, NAME=module.upper()))
    return to


def use(src):
    """The experiment's modules, from ``src``."""
    if sys.path[0] != src:
        sys.path.insert(0, src)
    sys.dont_write_bytecode = True
    from boss import env, pay, reward, settings

    from scoring import game as G

    return env, pay, reward, settings, G


def spec_of(env, settings, game, where, **protocol):
    return env.Spec.of(game, {**settings.PROTOCOL, **protocol}, where["data_dir"], where["rom_dir"])


def kept(src, spec, arm=ARM):
    """The training's environment over the harness's own reward: it keeps, of every unit of 4 frames, what the training counted and paid, what the harness counted, and the row read."""
    import gymnasium as gym
    from gtharness.rewards import GameReward

    from gthrl import envs

    env, pay, reward, settings, G = use(src)
    assert spec.about.fires == settings.SHOT_SLOT, "another button fires: `env.base` would wrap it"

    class Heard(gym.Wrapper):
        def reset(self, **k):
            self.terms = {}
            return self.env.reset(**k)

        def step(self, action):
            out = self.env.step(action)
            for name, v in out[4]["reward_terms"].items():
                self.terms[name] = self.terms.get(name, 0) + v
            return out

    class Kept(env.Training):
        def begin(self, row, word):
            super().begin(row, word)
            self.rows, self.counts, self.heard, self.pays, self.memories = [row], [], [], [], [bytes(self.unwrapped.memory(G.SYSTEM_RAM))]

        def counted(self, row, word, frames):
            before, paid = dict(self.terms), self.paid
            super().counted(row, word, frames)
            self.rows.append(row)
            self.counts.append({k: v - before.get(k, 0) for k, v in self.terms.items()})
            self.pays.append(self.paid - paid)
            self.heard.append(dict(self.env.terms))
            self.env.terms.clear()
            self.memories.append(bytes(self.unwrapped.memory(G.SYSTEM_RAM)))

    inner = envs.retro_env(spec.game, spec.data_dir, spec.rom_dir, reward=GameReward(envs.game_config(spec.game)), fire_on_reset=False, **spec.settings)
    return Kept(Heard(inner), spec.about, settings.ARMS[arm], reward.weights(), env.holds(spec, settings.SHOT_SLOT), env.holds(spec, settings.BOMB_SLOT), getattr(pay, settings.RULES))


PAIRS = (("lost", "life_loss"), ("stage", "stage_clear"), ("points", "score"))
"""(what the training counts, the harness's term of the same thing)."""


def beside(e, weights, returned, skip=()):
    """One game that ``e`` kept: {"units", "different": units in which the training and the harness count otherwise, "ours" and "harness": the sums, "paid", "by_harness": the pay worked out from the harness's
    lost ships and stage clears and the training's other counts, "scoring": units in which the harness says the score rose in play, "scored": those the training paid or marked unpaid}. ``skip``: units left out."""
    names = e.about.columns
    ours, theirs, different, scoring, scored = dict.fromkeys([a for a, _ in PAIRS], 0), dict.fromkeys([b for _, b in PAIRS], 0), [], 0, 0
    total = {}
    for k, (count, heard) in enumerate(zip(e.counts, e.heard)):
        for name, v in count.items():
            total[name] = total.get(name, 0) + v
        if k in skip:
            continue
        now = dict(zip(names, e.rows[k + 1]))
        for a, b in PAIRS:
            ours[a] += count[a]
            theirs[b] += heard.get(b, 0)
            if count[a] != heard.get(b, 0):
                different.append((k, a, count[a], heard.get(b, 0)))
        scoring += int(heard.get("score", 0) > 0 and now["playing"] > 0 and now["lives"] > 0)
        scored += count["scored-steps"] + count["unpaid"]
    by_harness = sum(w * (sum(h.get(dict(PAIRS)[name], 0) for h in e.heard) if name in ("lost", "stage") else total.get(name, 0)) for name, w in weights.items())
    return {
        "units": len(e.counts), "different": len(different), "first": [str(d) for d in different[:3]], "ours": ours, "harness": theirs, "paid": round(float(sum(e.pays)), 6), "returned": round(float(returned), 6),
        "by_harness": round(float(by_harness), 6), "scoring": scoring, "scored": scored, "counted": {k: total.get(k, 0) for k in (*weights, "clears", "bosses_reached", "frames_boss", "got_b", "bombs_used")},
    }


def pay_part(src, where, game=strikers.GAME, seeds=6, most=20_000):
    """Random games to their end."""
    env, _, reward, settings, _ = use(src)
    spec = spec_of(env, settings, game, where)
    e, can, games = kept(src, spec), np.flatnonzero(env.allowed(spec)), []
    try:
        for seed in range(seeds):
            rng, returned, over, n = np.random.default_rng(seed), 0.0, False, 0
            e.reset(seed=seed)
            while not over and n < most:
                _, r, terminated, truncated, _ = e.step(int(rng.choice(can)))
                returned, n, over = returned + r, n + 1, terminated or truncated
            games.append({**beside(e, reward.weights(), returned), "decisions": n, "over": bool(terminated)})
    finally:
        e.close()
    why = []
    for k, g in enumerate(games):
        if g["different"] or g["ours"] != dict(zip(g["ours"], g["harness"].values())):
            why.append("game %d: the training counts otherwise than the harness: %s, %s against %s" % (k, g["first"], g["ours"], g["harness"]))
        if abs(g["paid"] - g["returned"]) > 1e-6 or abs(g["paid"] - g["by_harness"]) > 1e-6:
            why.append("game %d: paid %s, returned %s, and by the harness's events %s" % (k, g["paid"], g["returned"], g["by_harness"]))
        if g["scoring"] != g["scored"]:
            why.append("game %d: the score rose in %d units by the harness, in %d by the training" % (k, g["scoring"], g["scored"]))
        if not g["over"] or g["ours"]["lost"] != spec.about.ships or g["counted"]["over"] != 1:
            why.append("game %d didn't end with %d ships lost and one game over: %s" % (k, spec.about.ships, g["counted"]))
    if not sum(g["counted"]["scored-steps"] for g in games) or not sum(g["counted"]["scroll"] for g in games):
        why.append("no game was paid for a score or for ground")
    # A planted fault: one ship that the training doesn't count must show.
    e.counts[next(k for k, c in enumerate(e.counts) if c["lost"])]["lost"] = 0
    if not beside(e, reward.weights(), returned)["different"]:
        why.append("a planted fault, a ship not counted, isn't noticed")
    return {"why": why, "game": game, "games": games}


JUMP = 300
"""Pixels: a layer that goes back by more in one unit has been set anew."""


def backwards(layers, stage, boss, ground, scroll):
    """The units in which a layer of the background goes back or is set anew, none of which is progress: {"jumps": set anew in a fight, "before": going back before the stage's fight, "stages": set anew
    between two fights, and the units in which the stage goes up, where the layers may still be the last one's: each {"units", "ground": the frames of ground paid in them, "begun": those of them paid in units
    that began with a ``scroll`` of 0}}. The last are no fault: a new stage's script started within the unit, and its first ground is paid, not a layer's way back. One row per unit's end."""
    back = np.concatenate([[0], np.diff(np.asarray(layers, dtype=np.uint16).view(np.int16).astype(np.int64), axis=0).min(axis=1)])
    stage, boss, ground = np.asarray(stage), np.asarray(boss, dtype=bool), np.asarray(ground)
    near = boss | np.concatenate([[False], boss[:-1]])
    rose = np.concatenate([[False], np.diff(stage) > 0])
    fought = np.array([boss[: k + 1][stage[: k + 1] == s].any() for k, s in enumerate(stage)])
    found = {"jumps": (back < -JUMP) & near & ~rose, "before": (back < 0) & (back >= -JUMP) & ~fought & ~rose, "stages": rose | (back < -JUMP) & ~near}
    begun = np.concatenate([[False], np.asarray(scroll)[:-1] == 0])
    return {k: {"units": int(at.sum()), "ground": int(ground[at].sum()), "begun": int(ground[at & begun].sum())} for k, at in found.items()}


def backwards_judged(found, least):
    """What is wrong with `backwards`' ``found``: ground paid on from a place, or fewer units than ``least`` says the game has, so that nothing was tried."""
    why = ["%d frames of ground paid in units where the background goes back (%s)" % (v["ground"] - v["begun"], k) for k, v in found.items() if v["ground"] > v["begun"]]
    return why + ["the background went back in %d units (%s), fewer than %d" % (found[k]["units"], k, n) for k, n in least.items() if found[k]["units"] < n]


def alive_part(src, where, game=strikers.GAME, stages=None, most=40_000, seed=3):
    """One game whose last ship is given two more whenever it flies, the shot tapped and a random direction every 20 decisions, until ``stages`` are cleared, by default the module's ``LOOK``. The unit after ships were given is left out of
    the comparison: the harness's reward still remembers the count before. With those it comes to every place where a script waits (the module's ``WAITS``). "after_fights": per clear, the
    frames of ground paid from the fight's last unit to the clear. Of Gunbird only that and the counts are looked at."""
    env, _, reward, settings, G = use(src)
    from boss import look as L

    ours = OURS.get(game)
    stages = stages or ours.LOOK
    spec = spec_of(env, settings, game, where, max_episode_frames=None)
    e, rng = kept(src, spec), np.random.default_rng(seed)
    shot, bomb, way = env.holds(spec, settings.SHOT_SLOT), env.holds(spec, settings.BOMB_SLOT), env.directions(spec)
    can = [a for a in np.flatnonzero(env.allowed(spec)).tolist() if not bomb[a]]
    names, skip, returned, over, n, to = spec.about.columns, set(), 0.0, False, 0, 0
    try:
        e.reset(seed=seed)
        while not over and n < most and e.rows[-1][names.index("stage")] < stages:
            if e.rows[-1][names.index("lives")] == 1 and e.rows[-1][names.index("playing")]:
                L.write(e, spec.about.field("lives").offset, 3)
                skip.add(len(e.counts))
            if n % 20 == 0:
                to = int(rng.integers(9))
            _, r, terminated, truncated, _ = e.step(next(a for a in can if way[a] == to and bool(shot[a]) == (n % 2 == 0)))
            returned, n, over = returned + r, n + 1, terminated or truncated
        found = beside(e, reward.weights(), returned, skip)
        table = {c: np.array([r[i] for r in e.rows]) for i, c in enumerate(names)}
        at_wait = np.array([bool(ours and ours.waits(m)) for m in e.memories])
        layers = np.array([[psikyo.word(m, ours.FRONT), psikyo.word(m, ours.BACK)] if ours else [0, 0] for m in e.memories])
        moved = np.concatenate([[False], (np.diff(layers, axis=0) != 0).any(axis=1)])
        ground = np.array([0] + [c["scroll"] for c in e.counts])
        fight = table["boss"] > 0
        arrived = int((at_wait[1:] & ~at_wait[:-1]).sum())
        clears = (np.flatnonzero(np.diff(table["stage"]) > 0) + 1).tolist()
        after = [int(ground[np.flatnonzero(fight[:c])[-1] + 1 : c + 1].sum()) if fight[:c].any() else None for c in clears]
        by_stage = [{"units": int((table["stage"] == s).sum()), "ground": int(ground[table["stage"] == s].sum()), "boss_units": int(((table["stage"] == s) & (table["boss"] > 0)).sum()), "wait_units": int(((table["stage"] == s) & at_wait).sum())} for s in range(stages)]
    finally:
        e.close()
    found.update(game=game, after_fights=after, decisions=n, given=len(skip), stage=int(table["stage"][-1]), by_stage=by_stage, wait_units=int(at_wait.sum()), layers_moved_at_waits=int((moved & at_wait).sum()), backwards=backwards(layers, table["stage"], fight, ground, table["scroll"]) if ours else None, layers_moved_in_fights=int((moved & fight).sum()), ground_in_fights=int(ground[fight].sum()), ground_at_waits=int(ground[at_wait & ~fight].sum()), waits=arrived)
    why = []
    if found["different"] or found["ours"] != dict(zip(found["ours"], found["harness"].values())):
        why.append("the training counts otherwise than the harness: %s, %s against %s" % (found["first"], found["ours"], found["harness"]))
    if found["stage"] < stages or found["ours"]["stage"] != stages:
        why.append("%d stages cleared by the memory, %d counted, of %d" % (found["stage"], found["ours"]["stage"], stages))
    if found["counted"]["clears"] != found["ours"]["stage"] or found["counted"]["bosses_reached"] < found["ours"]["stage"]:
        why.append("a stage was cleared with no boss seen before: %s" % found["counted"])
    if not ours:
        return {"why": why, **found}
    if any(not s["ground"] or not s["boss_units"] for s in by_stage):
        why.append("a stage without ground or without a fight: %s" % by_stage)
    # The boss's fall holds the scroll, but not all of the time to the clear: 32 to 92 frames were paid in the stages of Strikers 1945's loop 1, 4 in Gunbird's.
    if any(a is None or a > AFTER_MOST for a in after):
        why.append("over %d frames of ground paid between a fight and its clear: %s" % (AFTER_MOST, after))
    # The unit in which the script comes to a wait still counts: the position goes to 0 on it, with no boss up.
    if found["ground_in_fights"] or found["ground_at_waits"] > settings.UNIT * found["waits"]:
        why.append("ground paid in a fight, or at a wait past the unit that came to it: %d and %d frames, %d waits" % (found["ground_in_fights"], found["ground_at_waits"], found["waits"]))
    if ours.BACKWARDS is not None:
        why += backwards_judged(found["backwards"], ours.BACKWARDS if stages == ours.LOOK else {})
    if not found["layers_moved_in_fights"] or (stages == ours.LOOK and not found["layers_moved_at_waits"]):
        why.append("the background never moved in a fight or at a wait, so nothing was tried")
    if abs(found["paid"] - found["returned"]) > 1e-6:
        why.append("paid %s, returned %s" % (found["paid"], found["returned"]))
    return {"why": why, **found}


HOW = {"upright": (False, False), "mirrored": (True, False), "upside down": (False, True), "turned half": (True, True)}
"""(whether left and right are exchanged, whether top and bottom are)."""


def picture_part(src, where, game=strikers.GAME, pictures=1500, seed=5, half=24):
    """Pictures of random flying, each cut out around the place where the ship should be if the picture is upright and half the screen's size, and under three other readings. Where the reading is right the
    ship lies in the same pixels of every cut, so the mean of the cuts shows it, sharp, in its middle; elsewhere the ground blurs to nothing. {"sharp": {reading: how much the mean cut's pixels differ from
    their four neighbours, in its middle}}."""
    env, _, _, settings, G = use(src)
    spec = spec_of(env, settings, game, where, sticky_prob=0.0, noop_max=0)
    e, rng = env.base(spec), np.random.default_rng(seed)
    shot, bomb, way = env.holds(spec, settings.SHOT_SLOT), env.holds(spec, settings.BOMB_SLOT), env.directions(spec)
    can = [a for a in np.flatnonzero(env.allowed(spec)).tolist() if not bomb[a]]
    cuts, places, n, to = {h: [] for h in HOW}, [], 0, 0
    try:
        obs, _ = e.reset(seed=seed)
        height, width = obs.shape[:2]
        while len(places) < pictures and n < 40 * pictures:
            if n % 12 == 0:
                to = int(rng.integers(9))
            obs, _, terminated, truncated, info = e.step(next(a for a in can if way[a] == to and bool(shot[a]) == (n // 2 % 2 == 0)))
            n += 1
            if terminated or truncated:
                obs, _ = e.reset()
                continue
            x, y = spec.about.items.ship(e.unwrapped.memory(G.SYSTEM_RAM))
            if not (24 <= y <= 272 and info["ram"]["lives"] and info["ram"]["playing"]):
                continue
            col, row = x * width / SCREEN[0], (SCREEN[1] - y) * height / SCREEN[1]
            at = {h: (int(round(height - row if ud else row)), int(round(width - col if lr else col))) for h, (lr, ud) in HOW.items()}
            if any(not (half <= r <= height - half and half <= c <= width - half) for r, c in at.values()):
                continue
            gray = np.asarray(obs, dtype=np.float32).mean(axis=-1)
            for h, (r, c) in at.items():
                cuts[h].append(gray[r - half : r + half, c - half : c + half])
            places.append((x, y))
    finally:
        e.close()
    sharp = {}
    for h, cut in cuts.items():
        mean = np.stack(cut).mean(axis=0)
        edges = mean - (np.roll(mean, 1, 0) + np.roll(mean, -1, 0) + np.roll(mean, 1, 1) + np.roll(mean, -1, 1)) / 4
        sharp[h] = round(float(np.abs(edges[half // 2 : -half // 2, half // 2 : -half // 2]).mean()), 3)
    xs, ys = np.array(places).T
    return {"game": game, "shape": [int(v) for v in obs.shape], "wanted": [*settings.PROTOCOL["obs_size"], 3], "pictures": len(places), "sharp": sharp, "ship_x": [int(xs.min()), int(xs.max())], "ship_y": [int(ys.min()), int(ys.max())]}


def picture_judged(ours, gunbird):
    why = []
    for found in (ours, gunbird):
        others = max(v for h, v in found["sharp"].items() if h != "upright")
        if found["pictures"] < 500 or found["ship_x"][1] - found["ship_x"][0] < 100 or found["ship_y"][1] - found["ship_y"][0] < 100:
            why.append("%s: the ship didn't fly far enough to tell: %s" % (found["game"], found))
        if not found["sharp"]["upright"] > 2 * others:
            why.append("%s: the ship isn't where an upright picture of half the screen's size has it: %s" % (found["game"], found["sharp"]))
    if not ours["shape"] == gunbird["shape"] == ours["wanted"]:
        why.append("pictures of %s and %s, not the training's %s" % (ours["shape"], gunbird["shape"], ours["wanted"]))
    return why


DRIFT = 4
"""Pixels."""


def ways_judged(moved, bomb):
    """What is wrong with the ways the ship went. ``moved``: [(action, the buttons it presses, x, y)], the last two by how much; ``bomb``: the bomb's button. Where a bomb carries the ship, it does so by a
    pixel more or less with a direction held, so up to `DRIFT` beside the bomb alone is no way."""
    carried = next((x, y) for _, pressed, x, y in moved if pressed == bomb)
    why = []
    for a, pressed, x, y in moved:
        x0, y0 = carried if pressed & bomb else (0, 0)
        want = (bool(pressed & RIGHT) - bool(pressed & LEFT), bool(pressed & UP) - bool(pressed & DOWN))
        drift = DRIFT if (x0, y0) != (0, 0) else 0
        if tuple(int(np.sign(d)) if abs(d) > drift else 0 for d in (x - x0, y - y0)) != want:
            why.append("action %d (%#x) moved the ship by %d, %d, where no direction moves it by %d, %d" % (a, pressed, x, y, x0, y0))
    return why


def buttons_part(src, where, game=strikers.GAME, frames=24, after_bomb=160):
    """Every action that the policy may take, held from the game's first frame: what it presses by the harness's table, and what the game does. A ship that drops a bomb stands still at first, so its
    way is read ``after_bomb`` frames on, and against the same bomb with no direction held: in Samurai Aces the bomb itself carries the ship about. Then the shot alone, tapped, held and not at all."""
    from gthrl import envs

    env, _, _, settings, G = use(src)
    spec, other = (spec_of(env, settings, g, where, sticky_prob=0.0, noop_max=0) for g in (game, GUNBIRD))
    why = []
    try:
        env.alike([spec, other])
    except ValueError as x:
        why.append(str(x))
    config, theirs = envs.game_config(spec.game), envs.game_config(other.game)
    table, can = list(config.joypad_table()), np.flatnonzero(env.allowed(spec)).tolist()
    shot, bomb = 1 << 0, spec.about.bomb_button  # libretro's B and A, the game's buttons 1 and 2
    if table != list(theirs.joypad_table()) or env.directions(spec) != env.directions(other) or len(can) != 36:
        why.append("the actions aren't Gunbird's 36, or press other buttons")
    holds_shot, holds_bomb = env.holds(spec, settings.SHOT_SLOT), env.holds(spec, settings.BOMB_SLOT)
    seen = set()
    for a in can:
        pressed = table[a]
        if bool(pressed & shot) != bool(holds_shot[a]) or bool(pressed & bomb) != bool(holds_bomb[a]) or pressed & ~(shot | bomb | UP | DOWN | LEFT | RIGHT):
            why.append("action %d presses %#x: not what the training takes it for" % (a, pressed))
        seen.add(pressed)
    if len(seen) != len(can):
        why.append("two actions press the same buttons")
    e, moved, bombed = env.base(spec), [], []
    try:
        for a in can:
            _, info = e.reset(seed=0)
            x0, y0, b0 = info["ram"]["x"], info["ram"]["y"], info["ram"]["bombs"]
            for _ in range(frames // settings.PIECE):
                _, _, _, _, info = e.step(a)
            pressed, bombs = table[a], info["ram"]["bombs"]
            for _ in range(after_bomb // settings.PIECE if pressed & bomb else 0):
                _, _, _, _, info = e.step(a)
            dx, dy = info["ram"]["x"] - x0, info["ram"]["y"] - y0
            moved.append((a, pressed, dx, dy))
            bombed.append(b0 - bombs)
            if bombed[-1] != int(bool(pressed & bomb)):
                why.append("action %d (%#x) took %d bombs" % (a, pressed, bombed[-1]))
        why += ways_judged(moved, bomb)
        scores = {}
        fire = env.shot_alone(spec)
        for name, buttons in (("tapped", (fire, 0)), ("held", (fire, fire)), ("none", (0, 0))):
            e.reset(seed=0)
            for k in range(150):  # 600 frames: a button for 4, the other for 4
                for _ in range(settings.UNIT // settings.PIECE):
                    _, _, _, _, info = e.step(buttons[k % 2])
            scores[name] = int(info["ram"]["score"])
    finally:
        e.close()
    if not scores["tapped"] > scores["held"] >= scores["none"] == 0:
        why.append("the shot button doesn't fire as a tapped shot does: %s" % scores)
    return {"why": why, "actions": len(can), "moved": len([m for m in moved if m[2] or m[3]]), "carried": next(m[2:] for m in moved if m[1] == bomb), "bombs": sum(bombed), "scores": scores}


def ends_part(src, where, game=strikers.GAME, most=3000):
    """A game in which nothing is pressed: [(ships left, lost, game over, whether the game ended)] of every decision in which a ship is lost, and what the next game starts with."""
    env, _, _, settings, _ = use(src)
    spec = spec_of(env, settings, game, where)
    e = kept(src, spec)
    try:
        e.reset(seed=1)
        events, n, over = [], 0, False
        while not over and n < most:
            before = len(e.counts)
            _, _, terminated, truncated, info = e.step(0)
            n, over = n + 1, terminated or truncated
            lost, gone = (sum(c[k] for c in e.counts[before:]) for k in ("lost", "over"))
            if lost or gone or over:
                events.append([int(info["ram"]["lives"]), int(lost), int(gone), bool(terminated), bool(truncated)])
        whole = (e.frame - e.began) % settings.UNIT == 0
        _, info = e.reset()
        return {"game": game, "events": events, "last_unit_whole": bool(whole), "next": [int(info["ram"]["lives"]), int(info["ram"]["playing"]), int(info["ram"]["score"])]}
    finally:
        e.close()


def ends_judged(ours, gunbird):
    want = [[2, 1, 0, False, False], [1, 1, 0, False, False], [0, 1, 1, True, False]]
    why = ["%s: ships lost and the end: %s, not %s" % (f["game"], f["events"], want) for f in (ours, gunbird) if f["events"] != want]
    why += ["%s: the last unit was cut, or the next game starts with %s" % (f["game"], f["next"]) for f in (ours, gunbird) if not f["last_unit_whole"] or f["next"] != [3, 1, 0]]
    return why


def replay_part(src, where, game=strikers.GAME, seed=1000):
    """A whole random game, kept as the test games keep theirs, played again from its seed and decisions: the same pictures and pay; with one decision changed, others. Then the experiment's own check
    of the video of a test game, which plays the game again while the harness records it."""
    env, _, _, settings, _ = use(src)
    from boss import look, play, trace

    spec = spec_of(env, settings, game, where)
    can = np.flatnonzero(env.allowed(spec))

    def played(decisions=None):
        kept_, rng = trace.Trace(spec.about), np.random.default_rng(seed)
        e, h, n, over = play.watched(spec, ARM, trace=kept_, values=[0.0]), hashlib.sha256(), 0, False
        try:
            obs, _ = e.reset(seed=seed)
            while not over and (decisions is None or n < len(decisions)):
                h.update(np.asarray(obs).tobytes())
                obs, r, terminated, truncated, _ = e.step(int(rng.choice(can)) if decisions is None else decisions[n])
                h.update(np.float64(r).tobytes())
                n, over = n + 1, terminated or truncated
            return {"hash": h.hexdigest(), "decisions": list(kept_.decisions), "over": bool(over), "score": int(e.counter.row["score"]), "frames": e.frame - e.began, "rows": len(kept_.rows)}
        finally:
            e.close()

    first = played()
    again = played(first["decisions"])
    changed = list(first["decisions"])
    half = len(changed) // 2
    changed[half : half + 40] = [int(can[-1])] * 40
    other = played(changed)
    same = {k: first[k] == again[k] for k in ("hash", "over", "score", "frames", "rows")}
    video = look.filmed(spec, seed)
    why = []
    if not all(same.values()) or not first["over"]:
        why.append("the game doesn't play back as it was: %s" % same)
    if other["hash"] == first["hash"]:
        why.append("a changed decision isn't noticed")
    if not video["noticed"] or not video["bytes"] or video["frames"] < video["of"] // 2:
        why.append("the video of a test game: %s" % video)
    return {"why": why, "decisions": len(first["decisions"]), "frames": first["frames"], "score": first["score"], "same": same, "video": {k: video[k] for k in ("frames", "of", "noticed")}}


def peak_mb():
    """The most memory this process has held, in MB."""
    try:
        import resource
    except ImportError:  # Windows
        import psutil

        return round(psutil.Process().memory_info().peak_wset / (1 << 20))
    return round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / (1 << 20 if sys.platform == "darwin" else 1 << 10))


def speed_part(src, where, game=strikers.GAME, decisions=6000, rounds=3, seed=7):
    """A measurement, with nothing to hold but that the game runs. One environment as training makes it, random buttons, resets included: {"fps": the median of ``rounds``, frames of the game a second,
    "all", "rss_mb": the most memory of the process}."""
    env, _, _, settings, _ = use(src)
    spec = spec_of(env, settings, game, where)
    e, can, rng, found = env.make_training(spec, ARM), np.flatnonzero(env.allowed(spec)), np.random.default_rng(seed), []
    try:
        e.reset(seed=seed)
        for _ in range(500):
            if any(e.step(int(rng.choice(can)))[2:4]):
                e.reset()
        for _ in range(rounds):
            t0 = time.perf_counter()
            for _ in range(decisions):
                if any(e.step(int(rng.choice(can)))[2:4]):
                    e.reset()
            found.append(decisions * settings.ARMS[ARM].every / (time.perf_counter() - t0))
    finally:
        e.close()
    return {"game": game, "fps": round(float(np.median(found))), "all": [round(f) for f in found], "rss_mb": peak_mb()}


def train_part(src, where, game=strikers.GAME, scale="look-games"):
    """The experiment's own short training of one network on the real games, on the CPU (`boss.look.together`): the real scheduler, trainer and environments, a few iterations."""
    env, _, _, settings, _ = use(src)
    from boss import look

    games, groups = (game, GUNBIRD, BATSUGUN), settings.SCALES[scale].env_groups
    specs = [spec_of(env, settings, g, where) for g in games]
    if groups % len(specs):
        raise ValueError("%d games don't fit %d groups of environments" % (len(specs), groups))
    t0 = time.time()
    with tempfile.TemporaryDirectory() as tmp:
        found = look.together(specs, os.path.join(tmp, "state"))
        if found["why"]:  # the trainers' own last words, before the folder goes
            for folder, _, files in os.walk(tmp):
                if "trainer.log" in files:
                    with open(os.path.join(folder, "trainer.log"), encoding="utf-8", errors="replace") as f:
                        found["why"] = [*found["why"], "%s: ...%s" % (os.path.basename(folder), f.read()[-1500:])]
    return {**found, "games": list(games), "seconds": round(time.time() - t0, 1)}


def _run(part, src, where, how):
    return globals()[part + "_part"](src, where, **how)


def call(part, src, where, **how):
    """A part, in a process of its own."""
    with concurrent.futures.ProcessPoolExecutor(1, mp_context=multiprocessing.get_context("spawn")) as pool:
        return pool.submit(_run, part, src, where, how).result()


def look(src, where, parts=PARTS, log=print, game=strikers.GAME):
    """{"passed", "why", part: what it found} of ``game``, one of `OURS`. ``src``: an experiment's src with the game's entry (`with_entry`); ``where``: {"data_dir", "rom_dir"}."""
    found, why = {}, []

    def tell(part, got, more=()):
        found[part] = got
        bad = [*(got.get("why", []) if isinstance(got, dict) else []), *more]
        why.extend("%s: %s" % (part, w) for w in bad)
        log("%s: %s %s" % (part, "FAILED" if bad else "passed", json.dumps(got)[:1500]))

    def run(part):
        if part in ("pay", "buttons", "replay", "train"):
            return call(part, src, where, game=game), ()
        if part == "alive":  # Gunbird's two stages beside it, for what the fall of a boss pays there
            got = call(part, src, where, game=game)
            beside_it = call(part, src, where, game=GUNBIRD, stages=2)
            return {**got, GUNBIRD: beside_it}, beside_it["why"]
        got = {g: call(part, src, where, game=g) for g in ((game, GUNBIRD, BATSUGUN) if part == "speed" else (game, GUNBIRD))}
        if part == "picture":
            return got, picture_judged(got[game], got[GUNBIRD])
        if part == "ends":
            return got, ends_judged(got[game], got[GUNBIRD])
        return got, ["%s: no frames" % g for g, x in got.items() if not x["fps"] > 0]

    for part in parts:
        if part not in PARTS:
            raise ValueError("no part %r" % part)
        try:
            tell(part, *run(part))
        except Exception as x:  # a part that breaks is a finding, and the others' aren't lost
            tell(part, {"why": ["it broke: %s: %s" % (type(x).__name__, str(x)[:500])]})
    return {"passed": not why, "why": why, **found}


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("--data-dir", required=True, help="the harness's data folder (its cores/)")
    p.add_argument("--rom-dir", required=True, help="the folder with the game's file, gunbird.zip and, for the speed, batsugun.zip")
    p.add_argument("--game", default=strikers.GAME, choices=tuple(OURS))
    p.add_argument("--src", default=SRC, help="the experiment's src whose training code is used; it isn't changed")
    p.add_argument("--has-entry", action="store_true", help="--src has the game's entry itself: no copy is made")
    p.add_argument("--parts", nargs="+", default=list(PARTS), choices=PARTS)
    p.add_argument("--out", help="a JSON file for what was found")
    a = p.parse_args(argv)
    src = os.path.abspath(a.src)
    if not a.has_entry:
        name = "%s-look-%s" % (OURS[a.game].__name__.rsplit(".", 1)[-1], os.path.basename(os.path.dirname(src)))
        src = with_entry(src, os.path.join(REPO, "runs", name, "src"), a.game)
    found = look(src, {"data_dir": os.path.abspath(a.data_dir), "rom_dir": os.path.abspath(a.rom_dir)}, a.parts, game=a.game)
    if a.out:
        with open(a.out, "w", encoding="utf-8") as f:
            json.dump(found, f, indent=1)
    print("passed" if found["passed"] else "FAILED:\n  " + "\n  ".join(found["why"]))
    return 0 if found["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
