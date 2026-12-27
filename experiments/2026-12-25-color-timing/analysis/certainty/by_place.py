"""How sure the agents are by place, from record.py's games: OUT/certainty.json (README.md)."""

import glob
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "dodge"))
import numpy as np  # noqa: E402
import tracing as T  # noqa: E402
from games import Game  # noqa: E402
from places import OUT, P  # noqa: E402
from survival import count  # noqa: E402

from boss import env, settings  # noqa: E402
from gthrl import envs  # noqa: E402

FPS, SECTION = 59.29, 300
SECONDS = (0, 10, 20, 40, 1000)
"""The parts of a visit to stage 2, from its first decision with a ship to steer."""
RUNS, MARKS = ("four-seed1", "four-seed2", "two-seed1", "two-seed2"), ("20M", "40M", "80M")
PARTS = ("stage 1 before the boss", "stage 1 boss", "stage 2 before the boss", "stage 2 boss")
KINDS = ("move_shot", "move", "shot")
BOMBS, VALUE, TRUTH, SQUARED = 3, 4, 5, 6  # the columns after KINDS


def buttons():
    """(shot, bomb, move) of every action."""
    spec, config = T.make_context().spec, envs.game_config("gunbird")
    return (*(np.array(env.holds(spec, s)) for s in (settings.SHOT_SLOT, settings.BOMB_SLOT)), np.array([config.decode(a)[0] for a in range(config.n_actions)]))


def entropy(p):
    return -(p * np.log(np.maximum(p, 1e-12))).sum(1)


def entropies(logp, shot, bomb, move):
    """[n, 4]: the entropy of move and shot together, of the move, of the shot, each given whether it bombs (as the training's `entropy_move_shot`), and the chance of a bomb."""
    p = np.exp(logp.astype(float))
    p /= p.sum(1, keepdims=True)
    out = np.zeros((len(p), 4))
    for b in (False, True):
        q = p[:, bomb == b]
        w = q.sum(1)
        q = q / np.maximum(w, 1e-12)[:, None]
        for i, of in enumerate((np.arange(len(bomb)), move, shot)):
            of = of[bomb == b]
            out[:, i] += w * entropy(np.stack([q[:, of == k].sum(1) for k in np.unique(of)], 1))
    out[:, BOMBS] = p[:, bomb].sum(1)
    return out


def returns(reward, gamma):
    out, run = np.zeros(len(reward)), 0.0
    for i in range(len(reward) - 1, -1, -1):
        out[i] = run = reward[i] + gamma * run
    return out


def one(g, z, gamma, keys):
    """One game: (part [n], section [n], values [n, 7], seconds since the first of them in stage 2 [n], -1 in stage 1) of the decisions with a ship to steer in stages 1 and 2, and (ships lost, frames) in stage 2.
    A section is SECTION frames of scrolling."""
    r = np.minimum(z["row"], g.n - 1)
    truth = returns(z["reward"], gamma)
    at = np.zeros(g.n)
    for i in range(1, g.n):
        at[i] = 0.0 if g.stage[i] != g.stage[i - 1] else at[i - 1] + 2 * g.moves[i]
    ok = g.steer[r] & (g.stage[r] <= 1)
    values = np.c_[entropies(z["logp"], *(k[z["actions"]] for k in keys)), z["value"], truth, (z["value"] - truth) ** 2]
    second = sum(g.stage[i - 1] == 1 for i in g.lost), 2 * int((g.steer & (g.stage == 1)).sum())
    there, since = g.stage[r][ok] == 1, np.full(ok.sum(), -1.0)
    if there.any():
        since[there] = (r[ok][there] - r[ok][there][0]) * 2 / FPS
    return (2 * g.stage[r] + g.boss[r])[ok].astype(int), (at[r] // SECTION)[ok].astype(int), values[ok], since, second


def training(run, mark):
    """Minutes of play in training up to the mark: before the boss of stage 1, at it, in stage 2."""
    s = np.zeros(3)
    with open("%s/runs/%s/feed.jsonl" % (P["trained"], run)) as f:
        for x in map(json.loads, f):
            if x["frames"] <= int(mark[:-1]) * 1e6 + 5e4:
                s += [x["counted"][k] for k in ("frames_before", "frames_at", "frames_stage2")]
    return dict(zip((*PARTS[:2], "stage 2"), (s / FPS / 60).round().tolist()))


def summary(games):
    """games: [(whether it was played again for its stage 2, `one`'s)]. A game played again is there because it reached stage 2, so it counts there only,
    and in the comparison of the two stages, which is within the games that reached stage 2: at the boss these are surer than the others."""
    w = count.draws(len(games))
    first = np.array([not again for again, _ in games], float)
    rounded = lambda x: [round(float(v), 3) for v in (x[0], *count.bounds(x))]  # noqa: E731
    number = lambda sel, k=1.0: k * np.array([sel(p, s).sum() for _, (p, s, *_) in games], float)  # noqa: E731
    reached = np.array([(p >= 2).any() for _, (p, *_) in games], float)

    def mean(sel, col, k):
        """k: how much each game counts."""
        return count.ratio(w @ (k * np.array([v[sel(p, s), col].sum() for _, (p, s, v, *_) in games])), w @ number(sel, k))

    out = {"games": len(games), "again": int(len(games) - first.sum())}
    for k, name in enumerate(PARTS):
        sel, stage = (lambda p, s, k=k: p == k), (first if k < 2 else 1.0)
        n = number(sel, stage)
        if not n.any():
            continue
        x = out[name] = {"games": int((n > 0).sum()), "decisions": int(n.sum())}
        x.update({q: rounded(mean(sel, i, stage)) for i, q in enumerate((*KINDS, "bomb_chance"))})
        x.update(critic_rmse=rounded(np.sqrt(mean(sel, SQUARED, stage))), critic_bias=rounded(mean(sel, VALUE, stage) - mean(sel, TRUTH, stage)), truth=rounded(mean(sel, TRUTH, stage)))
    two_ = lambda p, s: p >= 2  # noqa: E731
    if number(two_).any():
        lost, frames = (sum(x[4][i] for _, x in games) for i in (0, 1))
        out["stage 2"] = {"games": int((number(two_) > 0).sum()), "ships_lost": int(lost), "minutes": round(frames / FPS / 60, 2), "ships_per_min": round(lost / (frames / FPS / 60), 2)}
        out["stage 2 less stage 1, same games"] = {
            than: {q: rounded(mean(two_, i, reached) - mean(one_, i, reached)) for i, q in enumerate(KINDS)} for than, one_ in (("all", lambda p, s: p < 2), ("before the boss", lambda p, s: p == 0), ("boss", lambda p, s: p == 1))
        }
        out["stage 2 by seconds"] = []
        for a, b in zip(SECONDS, SECONDS[1:]):
            here = [v[(t >= a) & (t < b), 0] for _, (_, _, v, t, _) in games]
            n = np.array([len(x) for x in here], float)
            if n.any():
                out["stage 2 by seconds"].append({"from": a, "to": b, "games": int((n > 0).sum()), "decisions": int(n.sum()), "move_shot": rounded(count.ratio(w @ np.array([x.sum() for x in here]), w @ n))})
    out["sections"] = []
    for k in (0, 2):
        for section in range(12):
            sel = lambda p, s, k=k, section=section: (p == k) & (s == section)  # noqa: E731
            counts = first if k == 0 else 1.0
            n = number(sel, counts)
            if n.any():
                out["sections"].append({"stage": k // 2 + 1, "from": section * SECTION, "games": int((n > 0).sum()), "decisions": int(n.sum()), **{q: round(float(mean(sel, i, counts)[0]), 3) for i, q in enumerate(KINDS)}})
    return out


def main():
    os.nice(10)
    keys, out = buttons(), {}
    for mark in MARKS:
        for run in RUNS:
            name, games = "%s-%s" % (run, mark), {}
            for again, folder in enumerate(x for x in (OUT, P.get("again")) if x):
                for f in sorted(glob.glob("%s/sure/%s/*.npz" % (folder, name))):
                    seed = os.path.basename(f)
                    if seed in games:
                        raise SystemExit("%s %s is there twice" % (name, seed))
                    with np.load(f) as z:
                        games[seed] = bool(again), one(Game("%s/traces/%s/%s" % (folder, name, seed)), z, settings.ARMS[run[:-6]].gamma, keys)
            if games:
                out[name] = {"training_minutes": training(run, mark), **summary(list(games.values()))}
                print(name, out[name]["games"], out[name].get("stage 2"), flush=True)
    with open(OUT + "/certainty.json", "w") as f:
        json.dump(out, f, indent=1)


if __name__ == "__main__":
    main()
