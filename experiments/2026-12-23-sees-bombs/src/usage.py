"""How the bomb button is used in stored games and logs. Not in plan.md: added after the first full run, on the supervisor's
question whether a bomb lasts long enough for saving it to be learned. No new play: recordings are only played back."""

from __future__ import annotations

import glob
import json
import os

import numpy as np

import draw as D

COLUMNS = ("bombs", "lives", "control", "press", "new")
SHUFFLES = 200


def rows(game, path):
    """One row per agent step of a recording, until stage 1 ends: bombs and ships before it, whether a ship is under control, whether the
    bomb button is down in any of its frames, and whether it goes down in one of them."""
    start, masks = D.read_recording(path)
    down = (np.asarray(masks) & D.BUTTON) > 0
    fresh = down & ~np.concatenate([[False], down[:-1]])
    game.core.unserialize(start)
    out, seen = [], False
    for k in range(len(masks) // D.SKIP):
        ram, part = game.ram(), slice(D.SKIP * k, D.SKIP * (k + 1))
        if ram[D.STAGE] and seen:
            break
        ok = ram[D.STAGE] == 0 and ram[D.PLAYING] == 1 and ram[D.SHIP] == D.PLAYS and ram[D.LIVES] > 0 and D.word(ram, D.Y) > 0
        seen = seen or ok
        out.append((ram[D.BOMBS], ram[D.LIVES], int(ok), int(down[part].any()), int(fresh[part].any())))
        game.core.run_inputs([(int(m), 1) for m in masks[part]])
    return np.array(out, dtype=np.int64).reshape(-1, len(COLUMNS))


def collect(a):
    """{who: [`rows` per game]}: the five agents' recorded boss games and Zoey's 13 wins."""
    game, out = D.Game(a), {}
    for name in D.AGENT_RUNS:
        out[name.removeprefix("unchanged-")] = [rows(game, p) for p in sorted(glob.glob(os.path.join(glob.escape(os.path.join(a.games, name)), "recordings", "fixed", "*.gthrec")))]
    with open(os.path.join(a.starts, "starts.json"), encoding="utf-8") as f:
        wins = sorted({p["recording"] for p in json.load(f)["points"]})
    out["Zoey"] = [rows(game, os.path.join(a.wins, w.removeprefix("human-") + ".gthrec")) for w in wins]
    game.close()
    return out


EARLY = (("after imitation alone", "stack-kick-seed1-imitation-alone"), *(("%dM steps" % m, "stack-kick-seed1-%dM" % m) for m in (1, 2, 3, 8, 10)))
"""2026-12-12-gunbird-2x2's recorded games of one run that began with imitation, one game each. The same network as these agents, another run."""
TRAINED = ("later+pull-pair1", "later+pull-pair2", "later-pair1")


def everything(played, logs, early):
    """``played``: `collect`'s; ``logs``: {run: its folder}; ``early``: {when: the share pressed}."""
    lock = lockout([t for games in played.values() for t in games])
    return {"lockout": lock, "players": {who: of_games(games, lock) for who, games in played.items()}, "training": {n: in_training(f) for n, f in logs.items()}, "early": early}


def from_game(a):
    return everything(collect(a), {n: os.path.join(a.trained, n) for n in TRAINED}, {when: press_share(os.path.join(a.early, f + ".gthrec")) for when, f in EARLY})


def made_up(folder, seed=0):
    """Two players of a made-up game (`coin`) and a made-up log, through the same code."""
    os.makedirs(folder, exist_ok=True)
    with open(os.path.join(folder, "details.jsonl"), "w", encoding="utf-8") as f:
        f.write(json.dumps({"kind": "header"}) + "\n")
        for i in range(20):
            f.write(json.dumps({"kind": "iteration", "step": i + 1, "actions": {"0": {"0": 20 - i, "2": i}}}) + "\n")
    rng = np.random.default_rng(seed)
    return everything({"coin": [coin(rng, 0.5) for _ in range(6)], "sparing": [coin(rng, 0.02) for _ in range(6)]}, {"made up": folder}, {"made up": 0.5})


def coin(rng, p, steps=600, lock=30):
    """[`rows`] of a player who presses with chance ``p`` a step. A press drops a bomb if there is one and none is going off; a ship lasts 150 steps."""
    out, bombs, busy = [], 3, 0
    for k in range(steps):
        if k % 150 == 0:
            bombs, busy = 3, 0
        press = bool(rng.random() < p)
        out.append((bombs, 9 - k // 150, 1, int(press), int(press)))
        busy = max(0, busy - 1)
        if press and bombs and not busy:
            bombs, busy = bombs - 1, lock
    return np.array(out, dtype=np.int64)


def drops(t):
    """The steps in which a bomb is dropped: the count falls while the ship lives."""
    b, l = t[:, 0], t[:, 1]
    return np.flatnonzero((b[1:] < b[:-1]) & (l[1:] == l[:-1]))


def lockout(games):
    """The fewest steps between two bombs of one ship, over all games: as long as the button does nothing after a bomb."""
    gaps = [int(b - a) for t in games for a, b in zip(drops(t)[:-1], drops(t)[1:]) if (t[a : b + 1, 1] == t[a, 1]).all()]
    return min(gaps) if gaps else None


def waits(t, lock):
    """(usable per step, [(first usable step, steps until it is dropped, or None if the ship or the game ended first)])."""
    d = drops(t)
    ready = (t[:, 2] == 1) & (t[:, 0] > 0)
    for k in d:
        after = slice(k + 1, k + lock)
        ready[after] &= t[after, 1] != t[k, 1]  # a new ship can bomb at once
    out, k = [], 0
    while k < len(t):
        if not ready[k]:
            k += 1
            continue
        end = k
        mine = lambda e: e < len(t) and ready[e] and t[e, 1] == t[k, 1]  # noqa: E731, B023
        while mine(end) and end not in d:
            end += 1
        used = mine(end)
        out.append((k, end - k if used else None))
        k = end + 1 if used else end
    return ready, out


def of_games(games, lock, seed=0):
    """The numbers of one player."""
    rng, wait, by_chance, ready, control, press, lost = np.random.default_rng(seed), [], [], 0, 0, [], 0
    for t in games:
        r, w = waits(t, lock)
        ready, control = ready + int(r.sum()), control + int((t[:, 2] == 1).sum())
        press.append(t[t[:, 2] == 1, 3])
        lost += sum(x is None for _, x in w)
        new = np.flatnonzero(t[:, 4])
        for k, x in w:
            if x is None:
                continue
            wait.append(x)
            if len(new):  # the same presses from another moment of the same game
                at = rng.integers(0, len(t), SHUFFLES)
                nxt = np.searchsorted(new, at)
                by_chance.extend((np.where(nxt < len(new), new[np.minimum(nxt, len(new) - 1)], new[0] + len(t)) - at).tolist())
    q = lambda x: [float(v) for v in np.quantile(x, (0.5, 0.9))] if len(x) else None  # noqa: E731
    return {
        "games": len(games), "steps": control, "usable": ready / max(1, control), "press": float(np.concatenate(press).mean()), "dropped": len(wait), "kept": lost,
        "wait": q(wait), "wait_mean": float(np.mean(wait)) if wait else None, "chance": q(by_chance), "chance_mean": float(np.mean(by_chance)) if by_chance else None,
        "over_1s": float(np.mean([x >= D.steps(1.0) for x in wait])) if wait else None,
    }


def in_training(folder, parts=5):
    """The share of actions that hold the bomb, by fifths of a training run, from its log."""
    steps, share = [], []
    with open(os.path.join(folder, "details.jsonl"), encoding="utf-8") as f:
        for line in f:
            r = json.loads(line)
            if r["kind"] == "iteration":
                n = {int(a): c for a, c in r["actions"]["0"].items()}
                steps.append(r["step"])
                share.append(sum(c for a, c in n.items() if a % 16 & 2) / sum(n.values()))
    return {"first": float(np.mean(share[:10])), "parts": [float(x.mean()) for x in np.array_split(np.array(share), parts)], "steps": int(steps[-1])}


def press_share(path):
    """The share of a recorded game's agent steps with the bomb button down in the first frame."""
    _, masks = D.read_recording(path)
    return float(((np.asarray(masks[:: D.SKIP]) & D.BUTTON) > 0).mean())
