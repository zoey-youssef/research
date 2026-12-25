"""Worked out after the first review, decides nothing. Writes after_review.json here:

    python analysis/after_review.py <wins.pkl of the run> [<a recorded game of C-60M, .gthrec>]     with run.sh's Python and environment

- last_form: new presses a second as chosen, from the last form's arrival to the kill, or to `LEAVES_S` where it survived; the seconds from its arrival to the kill; the most health left.
- sequences: for each agent's arm, how many different shot sequences its 39 pairs of win and seed fire from 90 to 129 s, and how long the agent's longest fight was.
- sticky_moves: all of `flip48`'s fights again with sticky moves: "together" holds the move back on the frames on which the shot is, "apart" on frames of its own. "off", seed 0 at full power, must end as the run did.
- wins: when each of Zoey's wins killed the boss, the presses of the bomb button and the ships lost before that.
- recorded: new presses chosen in that agent's first game at the boss, and as the game saw them in its recording."""

import json
import os
import pickle
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, "..", "src")]

import numpy as np  # noqa: E402

import firing  # noqa: E402
import player  # noqa: E402
import wins  # noqa: E402
from scoring import cores  # noqa: E402

FPS, STEP, LEAVES_S, WINDOW_S = player.GAME.fps, player.STEP, 132, (90, 129)


class StickyMoves:
    """A core whose directions are held back on the frames on which the shot is."""

    def __init__(self, core, again, wait):
        self.core, self.again, self.i, self.held, self.waits = core, again, 0, 0, wait > 0

    def __getattr__(self, name):
        return getattr(self.core, name)

    def run_inputs(self, inputs):
        if self.waits:  # the first call is the wait at the start
            self.waits = False
            return self.core.run_inputs(inputs)
        out = []
        for mask, _ in inputs:
            self.held = self.held if self.again[self.i] else mask & ~player.SHOT
            self.i += 1
            out.append((self.held | mask & player.SHOT, 1))
        return self.core.run_inputs(out)


def last_form(rows, played):
    out = {}
    for arm, (_, _, every, _) in firing.ARMS.items():
        mine, rates = [r for r in rows if r["arm"] == arm], []
        for r in mine:
            wait = firing.wait(r["win"], r["seed"])
            a, b = r["last_form_at"], r["killed_at"] or round(LEAVES_S * FPS)
            chosen = firing.make(arm, r["win"], r["seed"], played)["chosen"][(a - wait) // every : (b - wait) // every]
            rates.append(firing.rises(chosen) / ((b - a) / FPS))
        needs = [(r["killed_at"] - r["last_form_at"]) / FPS for r in mine if r["killed_at"]]
        out[arm] = {"presses_per_s": round(float(np.mean(rates)), 2), "to_kill_s": round(float(np.mean(needs)), 1) if needs else None, "least_left": round(min(r["last_form_left"] for r in mine), 4), "most_left": round(max(r["last_form_left"] for r in mine), 4)}
    return out


def sequences(played, n):
    a, b = (round(s * FPS) // STEP for s in WINDOW_S)
    return {arm: {"different": len({firing.make(arm, i, s, played)["chosen"][a:b].tobytes() for i in range(n) for s in range(3)}), "of": 3 * n, "longest_fight_s": round(max(len(g["shots"]) for g in played[arm]) * STEP / FPS, 1)} for arm in played}


def sticky_moves(core, found, played, rows):
    keys, ran, out = player.learn_keys(core, found[0]["state"]), {(r["start"], r["win"], r["seed"]): r for r in rows if r["arm"] == "flip48"}, {}

    def play(i, seed, start, draws):
        f, wait = firing.make("flip48", i, seed, played), firing.wait(i, seed)
        again = np.zeros(len(f["shots"]), dtype=bool) if draws is None else np.random.default_rng([100 * i + seed, draws]).random(len(f["shots"])) < firing.STICKY
        return player.fight(StickyMoves(core, again, wait), found[i]["state"], f["shots"], keys=keys, start=start, wait=wait)

    for i in range(len(found)):
        got = play(i, 0, player.FULL, None)
        if any(got[k] != ran[player.FULL, i, 0][k] for k in got):
            raise ValueError("fight %d without sticky moves isn't the run's" % i)
    for name, draws in (("together", 2), ("apart", 9)):  # 2: the shot's own draws in firing.make
        ends = [play(i, s, start, draws) for start in player.STARTS for i in range(len(found)) for s in range(3)]
        out[name] = {"fights": len(ends), "killed": sum(e["how"] == "killed" for e in ends), "most_left": round(max(e["last_form_left"] for e in ends), 4)}
    return out


def zoeys(found):
    return [{"kill_s": round(w["kill"] / FPS, 1), "bomb_presses": firing.rises((np.asarray(w["masks"][: w["kill"]]) & player.GAME.bomb_button) > 0), "ships_lost": int(sum(max(0, a - b) for a, b in zip(w["lives"], w["lives"][1:])))} for w in found]


def recorded(path, played):
    """The game's own fight in its recording: the place at which the buttons agree best with the shots chosen."""
    bits = (cores.Recording(path, STEP).masks & player.SHOT).astype(np.int8)
    want, skip = np.repeat([int(c) for c in played["C-60M"][0]["shots"]], STEP), len(bits) % STEP
    seen = max((bits[k : k + len(want)] for k in range(skip, len(bits) - len(want) + 1, STEP)), key=lambda s: (s == want).mean())
    return {"agent": "C-60M", "seed": played["C-60M"][0]["seed"], "frames_agree": round(float((seen == want).mean()), 3), "chosen": firing.rises(want), "seen": firing.rises(seen)}


def main():
    with open(sys.argv[1], "rb") as f:
        found = list(pickle.load(f).values())
    with open(os.path.join(HERE, "fights.jsonl"), encoding="utf-8") as f:
        rows = [json.loads(line) for line in f]
    played, core = firing.agents(), wins.harness().core()
    out = {"last_form": last_form(rows, played), "sequences": sequences(played, len(found)), "sticky_moves": sticky_moves(core, found, played, rows), "wins": zoeys(found)}
    if len(sys.argv) > 2:
        out["recorded"] = recorded(sys.argv[2], played)
    with open(os.path.join(HERE, "after_review.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, indent=1)
    for k, v in out.items():
        print(k, json.dumps(v))


if __name__ == "__main__":
    main()
