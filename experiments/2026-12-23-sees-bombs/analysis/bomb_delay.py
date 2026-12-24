"""How long the bomb button does nothing after a bomb, measured in the game, and what that makes of the waits in results.md. Added after the
review: results.md takes the smallest gap between two bombs as the delay, which is too short. Writes bomb-delay.md and .json beside this file.

  <venv>/bin/python -I -B analysis/bomb_delay.py --harness .. --data-dir .. --rom-dir .. --starts .. --wins .. --games ..

The folders are the same as run.sh's; <venv> is the one that run.sh builds. One process, a few minutes."""

import argparse
import glob
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "..", "src"), os.path.join(HERE, "..", "..", "..", "lib")]

import draw as D  # noqa: E402
import numpy as np  # noqa: E402
import provenance  # noqa: E402
import usage as U  # noqa: E402

LONGEST = 240
"""Frames."""


class Watched:
    """The game, noting at each of `usage.rows`' steps whether the boss is there."""

    def __init__(self, game):
        self.game, self.core, self.boss = game, game.core, []

    def ram(self):
        r = self.game.ram()
        self.boss.append(r[D.BOSS] != 0)
        return r


def tapped(game, path, last):
    """{step of a drop: (the frame it falls in, the frames until the next one could)} for every bomb that leaves another one, within ``last``
    steps: from there the button is tapped every other frame and nothing else is pressed. None instead if the ship is lost first."""
    start, masks = D.read_recording(path)
    game.core.unserialize(start)
    out, was = {}, game.ram()
    for i, m in enumerate(masks[: last * D.SKIP]):
        game.core.run_inputs([(int(m), 1)])
        now = game.ram()
        if now[D.LIVES] == was[D.LIVES] and 0 < now[D.BOMBS] < was[D.BOMBS]:
            here, got = bytes(game.core.serialize()), None
            for f in range(1, LONGEST):
                game.core.run_inputs([(D.BUTTON if f % 2 == 0 else 0, 1)])
                r = game.ram()
                if r[D.LIVES] != now[D.LIVES] or r[D.BOMBS] < now[D.BOMBS]:
                    got = f if r[D.LIVES] == now[D.LIVES] else None
                    break
            out[i // D.SKIP] = (i, got)
            game.core.unserialize(here)
        was = now
    return out


def waits(t, delays):
    """`usage.waits`, but with each bomb's own delay: ``delays`` {step of the drop: the first step in which the button works again}. A bomb
    dropped before that (the tapping can be a frame late) counts as a wait of 0. Also returns how many of those there are."""
    d = set(U.drops(t).tolist())
    ready, early = (t[:, 2] == 1) & (t[:, 0] > 0), 0
    for k in sorted(d):
        nxt = min((j for j in d if j > k and (t[k : j + 1, 1] == t[k, 1]).all()), default=len(t))
        works = delays.get(k, k + 1)
        early += nxt < works
        after = slice(k + 1, min(works, nxt))
        ready[after] &= t[after, 1] != t[k, 1]
    out, k = [], 0
    while k < len(t):
        if not ready[k]:
            k += 1
            continue
        end = k
        while end < len(t) and ready[end] and t[end, 1] == t[k, 1] and end not in d:
            end += 1
        used = end in d and t[end, 1] == t[k, 1]
        out.append((k, end - k if used else None))
        k = end + 1 if used else end
    return ready, out, int(early)


def chance(t, n, rng):
    """Steps until the next fresh press from ``n`` random moments of the game."""
    new, at = np.flatnonzero(t[:, 4]), rng.integers(0, len(t), n)
    i = np.searchsorted(new, at)
    return (new[i[i < len(new)]] - at[i < len(new)]).tolist()


def numbers(games, boss, delays):
    rng, own, first, by_chance, ready, control, at_boss, early, lost = np.random.default_rng(0), [], [], [], 0, 0, [], 0, 0
    for t, b, de in zip(games, boss, delays):
        r, w, e = waits(t, de)
        early, ready, control = early + e, ready + int(r.sum()), control + int((t[:, 2] == 1).sum())
        at_boss.append(r[(t[:, 2] == 1) & b])
        d = U.drops(t)
        for k, x in w:
            lost += x is None
            if x is not None:
                (own if any(j < k and t[j, 1] == t[k, 1] for j in d) else first).append(x)
        by_chance += chance(t, U.SHUFFLES, rng)
    all_, q = own + first, lambda x: [float(v) for v in np.quantile(x, (0.5, 0.9))] if x else None  # noqa: E731
    return {
        "usable": ready / control, "wait": q(all_), "own": [q(own), len(own)], "first": [q(first), len(first)], "chance": q(by_chance), "over_1s": float(np.mean([x >= D.steps(1.0) for x in all_])),
        "dropped": len(all_), "not_dropped": lost, "early": early, "ready_at_boss": float(np.concatenate(at_boss).mean()), "boss_steps": int(sum(len(x) for x in at_boss)),
        "bombs_at_boss_start": float(np.mean([t[np.flatnonzero(b)[0], 0] for t, b in zip(games, boss) if b.any()])),
    }


def planted():
    """A made-up player who presses at random in a game whose delay varies: every wait must come back as it was."""
    rng, n = np.random.default_rng(0), 0
    for _ in range(60):
        out, true, delays, bombs, works, since = [], [], {}, 3, 0, None
        for k in range(600):
            if k % 150 == 0:
                bombs, works, since = 3, k, None
            press = bool(rng.random() < 0.3)
            out.append((bombs, 9 - k // 150, 1, int(press), int(press)))
            if bombs and k >= works:
                since = k if since is None else since
                if press:
                    true.append(k - since)
                    bombs, works, since = bombs - 1, k + int(rng.integers(26, 35)), None
                    delays[k] = works
        got = [x for _, x in waits(np.array(out, dtype=np.int64), delays)[1] if x is not None]
        if got != true:
            raise SystemExit("the made-up player's waits don't come back")
        n += len(true)
    return n


def main():
    a = argparse.ArgumentParser()
    for n in ("harness", "data-dir", "rom-dir", "starts", "wins", "games"):
        a.add_argument("--" + n, required=True)
    a = a.parse_args()
    r = {"planted": planted()}
    paths = {n.removeprefix("unchanged-"): sorted(glob.glob(os.path.join(glob.escape(os.path.join(a.games, n)), "recordings", "fixed", "*.gthrec"))) for n in D.AGENT_RUNS}
    with open(os.path.join(a.starts, "starts.json"), encoding="utf-8") as f:
        wins = sorted({p["recording"] for p in json.load(f)["points"]})
    paths["Zoey"] = [os.path.join(a.wins, w.removeprefix("human-") + ".gthrec") for w in wins]
    game = D.Game(a)
    r["players"], r["tapped"] = {}, {}
    for who, ps in paths.items():
        games, boss, delays, frames, lost = [], [], [], [], 0
        for p in ps:
            w = Watched(game)
            t = U.rows(w, p)
            got = tapped(game, p, len(t))
            frames += [f for _, f in got.values() if f]
            lost += sum(f is None for _, f in got.values())
            usual = int(np.median(frames)) if frames else 123
            games.append(t)
            boss.append(np.array(w.boss[: len(t)]))
            delays.append({k: (i + (f or usual)) // D.SKIP for k, (i, f) in got.items()})
        r["tapped"][who] = {"frames": frames, "ship_lost": lost}
        r["players"][who] = numbers(games, boss, delays)
        print(who, r["players"][who], flush=True)
    game.close()
    every = [f / D.SKIP for x in r["tapped"].values() for f in x["frames"]]
    r["delay_steps"] = {"least": min(every), "p5": float(np.quantile(every, 0.05)), "median": float(np.median(every)), "p95": float(np.quantile(every, 0.95)), "most": max(every), "n": len(every)}
    with open(os.path.join(HERE, "..", "results.json"), encoding="utf-8") as f:
        res = json.load(f)["sees_bombs"]["agents"]
    r["direction"] = {n: {"direction": x["direction"], "ratio": x["bombs"]["0"]["ratio"], "shown_3": x["p_full"][0], "shown_0": x["p_full"][0] * x["bombs"]["0"]["ratio"][0]} for n, x in res.items()}
    r["made_from"] = provenance.of(__file__, {"%s/%s" % (w, os.path.basename(p)): p for w, ps in paths.items() for p in ps})
    with open(os.path.join(HERE, "bomb-delay.json"), "w", encoding="utf-8") as f:
        json.dump(r, f, indent=1)
    write(r)


def write(r):
    from report import table

    d, two = r["delay_steps"], lambda x: "none" if x is None else "%.0f, %.0f" % tuple(x)  # noqa: E731
    pct = lambda v: "%.0f%%" % (100 * v)  # noqa: E731
    L = ["# The delay after a bomb, and the waits with it", "", "Added after the review, from stored games. Written by `bomb_delay.py`. A step is 4 frames, 1/15 s. **These waits and shares replace the `usable` and `wait` columns in results.md,** which take the shortest gap ever seen, 26 steps, as the delay of every bomb.", ""]
    L += ["## The delay", "", "After every bomb in the stored games that left another one, I tapped the button every other frame and pressed nothing else until the next bomb came. That took **%.1f to %.1f steps**, median %.1f, 5%% to 95%%: %.1f to %.1f (%d bombs; %d more where the ship was lost first count with the player's usual delay)." % (d["least"], d["most"], d["median"], d["p5"], d["p95"], d["n"], sum(x["ship_lost"] for x in r["tapped"].values())), ""]
    L += ["## The waits", "", "In steps, with each bomb's own delay: median, 90%. `a ship's first bomb` has no delay before it. `by chance`: from random moments to the player's next fresh press. The agents' presses follow each other, so this is a rough comparison.", ""]
    L += table(["Player", "Ready, of all steps", "All waits", "by chance", "after its own bomb", "a ship's first bomb", "Kept a second or more", "Ready and not dropped"], [[who, pct(x["usable"]), two(x["wait"]), two(x["chance"]), "%s (%d)" % (two(x["own"][0]), x["own"][1]), "%s (%d)" % (two(x["first"][0]), x["first"][1]), pct(x["over_1s"]), x["not_dropped"]] for who, x in r["players"].items()])
    L += ["", "%d bombs came before the tapping says they could; they count as a wait of 0." % sum(x["early"] for x in r["players"].values())]
    L += ["", "## The same stretch for everyone", "", "Zoey's games are the whole of stage 1, the agents' start near the boss. Here only the steps with the boss there count. The agents have fewer bombs when it comes, so it still isn't quite the same.", ""]
    L += table(["Player", "Steps", "Bombs when the boss comes, mean", "A bomb ready"], [[who, x["boss_steps"], "%.1f" % x["bombs_at_boss_start"], pct(x["ready_at_boss"])] for who, x in r["players"].items()])
    L += ["", "## The direction of the icons' effect", "", "From results.json, by the plan's rule. results.md prints a direction only for a link, and no agent has one. A ratio of 1.25 or 0.8 would matter; these are far from it.", ""]
    L += table(["Agent", "3 shown", "0 shown", "Ratio", "Direction"], [[n, "%.1f%%" % (100 * x["shown_3"]), "%.1f%%" % (100 * x["shown_0"]), "%.2f (%.2f to %.2f)" % tuple(x["ratio"]), x["direction"]] for n, x in r["direction"].items() if not n.startswith("untrained")])
    L += ["", "## Check", "", "A made-up player in a game whose delay varies from 26 to 34 steps: all %d waits come back exactly." % r["planted"], "", "The commit and the inputs' SHA-256 are in bomb-delay.json.", ""]
    with open(os.path.join(HERE, "bomb-delay.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(L))


if __name__ == "__main__":
    main()
