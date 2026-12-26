"""The same buttons played through both arms (plan.md, "Before any training"): after every 4 frames the game's whole work RAM, the network's four pictures, the pay and everything that is
counted must be equal, over whole games and into the next one. Numpy only."""

from __future__ import annotations

import hashlib

import numpy as np

from scoring import game as G

from . import env, settings


class Seen:
    """An arm's environment, with the four pictures that the network would see and the sums since the start."""

    def __init__(self, spec, arm):
        self.arm, self.env = settings.ARMS[arm], env.make_training(spec, arm)

    def pictures(self, obs):
        return np.split(np.array(obs), self.arm.held, axis=-1)

    def reset(self, seed):
        obs, _ = self.env.reset(seed=seed)
        first = self.pictures(obs)
        self.four, self.paid, self.terms, self.over = (first * settings.PICTURES)[-settings.PICTURES:], 0.0, {}, False

    def play(self, actions):
        """The decisions of 4 frames; those after the game's end aren't played."""
        for a in actions:
            if not self.over:
                obs, r, terminated, truncated, info = self.env.step(a)
                self.four, self.paid, self.over = (self.four + self.pictures(obs))[-settings.PICTURES:], self.paid + r, bool(terminated or truncated)
                for k, v in info["reward_terms"].items():
                    self.terms[k] = self.terms.get(k, 0) + v

    def state(self):
        """A game's last pictures aren't compared: nothing is decided on them, and where it ends between two pieces the arms have another number of new ones."""
        return {"memory": hashlib.sha256(bytes(self.env.unwrapped.memory(G.SYSTEM_RAM))).hexdigest(), "frame": self.env.frame, "pay": round(self.paid, 9), "counts": dict(self.terms), "over": self.over, "pictures": None if self.over else hashlib.sha256(np.concatenate(self.four, -1).tobytes()).hexdigest()}


def record(spec, arm, seeds, most, wrong_at=None):
    """[[the states after every 4 frames] per game] of random games in one arm: each seed's first game and the one after it."""
    can, seen, games = np.flatnonzero(env.allowed(spec)), Seen(spec, arm), []
    decisions = settings.UNIT // seen.arm.every
    try:
        for seed in seeds:
            for again in (False, True):
                rng = np.random.default_rng([seed, again])  # the buttons are drawn alike in both arms
                seen.reset(None if again else seed)
                games.append([seen.state()])
                while len(games[-1]) < most and not seen.over:
                    a = int(rng.choice(can))
                    buttons = [a] * decisions
                    if len(games[-1]) == wrong_at:
                        buttons[-1] = int(next(x for x in can if x != a))
                    seen.play(buttons)
                    games[-1].append(seen.state())
    finally:
        seen.env.close()
    return games


def compare(ours, theirs):
    """{"compared": how often, "games", "ended", "differences": [(game, block, what differs), ...] with each game's first, "paid": the largest pay seen}."""
    out = {"compared": 0, "games": len(ours), "ended": 0, "differences": [], "paid": 0.0}
    for g, (one, two) in enumerate(zip(ours, theirs, strict=True)):
        differ = next(((g, k, [n for n in x if x[n] != y[n]]) for k, (x, y) in enumerate(zip(one, two)) if x != y), None)
        if differ or len(one) != len(two):
            out["differences"].append(differ or (g, min(len(one), len(two)), ["length"]))
        out["compared"] += min(len(one), len(two))
        out["ended"] += one[-1]["over"]
        out["paid"] = max([out["paid"]] + [x["pay"] for x in one])
    return out


def play(spec, seeds, most, wrong_at=None):
    """`compare` of random games in both arms, one arm after the other: a process can load only one emulator. ``wrong_at``: for the check of this check, the block in which the 2-frame
    arm's second button is another one."""
    return compare(record(spec, "four", seeds, most), record(spec, "two", seeds, most, wrong_at))
