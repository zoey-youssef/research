"""What the plan didn't ask, from the run's stored games and the snapshots' stored outputs. Plays nothing.
Usage: python analysis/after_run.py GAMES_DIR SNAPSHOTS_DIR OUT.json   (the run's runs/<id>/games, with the fair test's games beside it in runs/<id>/let-go, so let_go.py play comes first; the folder with the snapshots and starting agents; the run's venv)"""
import glob
import hashlib
import json
import os
import sys

HERE = os.path.dirname(os.path.realpath(__file__))
sys.path[:0] = [os.path.join(HERE, "..", "src"), os.path.join(HERE, "..", "..", "..", "lib")]
import numpy as np  # noqa: E402
import torch  # noqa: E402
from gthrl import envs  # noqa: E402
from gthrun import resume  # noqa: E402
from survival import count as C  # noqa: E402
from survival import game as Gm  # noqa: E402
from survival import place as P  # noqa: E402

STEP_S = 4 / Gm.FPS
KILL = 10000  # what a kill of the first boss pays; its time limit pays nothing (2026-12-21-boss-survival)


def number(point, draws):
    return [float(point), *(float(v) for v in np.percentile(draws, [2.5, 97.5]))]


def games(root, kind, agent, mark):
    files = sorted(glob.glob(os.path.join(root, kind, "%s-%s" % (agent, mark), "*.npz")))
    if len(files) != 100:
        raise SystemExit("%d games, not 100, of %s %s in %s" % (len(files), agent, mark, os.path.join(root, kind)))
    for f in files:
        rows = np.load(f)["rows"]
        yield rows, C.columns(rows), C.full_game(rows)


def of_kind(root, agent, mark, let_go):
    """The full games with bombs, or those of the fair test, which lie beside them (let_go.py play)."""
    return games(os.path.join(root, "..", "let-go", "games") if let_go else root, "full-nobomb" if let_go else "full", agent, mark)


def fight(c):
    return (c["boss"] > 0) & (c["playing"] == 1) & (c["stage"] == 0)


def lost(c):
    return np.r_[0, np.maximum(0, -np.diff(c["lives"]))]


def of_agent(root, agent, mark):
    out, rng = {}, np.random.default_rng(0)
    # The boss fight with no bomb in hand and none gone in the last 5 seconds; how the fight ends; when ships are lost.
    ships, minutes, whole, kills, length, when, per_game = [], [], 0.0, 0, [], [], []
    held = {0: [], 1: []}
    for rows, c, g in games(root, "full", agent, mark):
        at, i = fight(c), np.arange(len(rows))
        fell = np.r_[0, np.diff(c["bombs"])] < 0
        last = np.maximum.accumulate(np.where(fell, i, -(10**6)))
        q = at & (np.r_[c["bombs"][0], c["bombs"][:-1]] == 0) & ((i - last) * STEP_S > 5)
        ships.append(lost(c)[q].sum())
        minutes.append(c["frames"][q].sum() / Gm.FPS / 60)
        whole += c["frames"][at].sum() / Gm.FPS / 60
        t = np.cumsum(c["frames"]) / Gm.FPS
        b = np.flatnonzero(at)
        if len(b):
            w = [float(t[k] - t[b[0]]) for k in b if lost(c)[k]]
            when += w
            per_game.append(any(60 <= x < 90 for x in w))
        if g["past"]:
            end = b[-1]
            length.append(float(t[end] - t[b[0]]))
            kills += bool((np.diff(c["score"][b[0] : end + 150]) >= KILL).any())  # anywhere in the fight, or in the 10 s after
        ok = np.flatnonzero((c["stage"][1:] == 0) & (c["playing"][1:] == 1) & (c["boss"][1:] == 0) & (c["state"][1:] == Gm.PLAYS) & (c["state"][:-1] == Gm.PLAYS)) + 1
        for h in held:
            k = ok[c["bomb"][ok] == h]
            held[h].append(np.c_[c["x"][k] - c["x"][k - 1], c["y"][k] - c["y"][k - 1]])
    ships, minutes = np.array(ships), np.array(minutes)
    w = rng.integers(0, len(ships), (2000, len(ships)))
    out["boss_no_bomb_in_play"] = {"ships": int(ships.sum()), "minutes": float(minutes.sum()), "share_of_fight": float(minutes.sum() / whole), "lost_per_min": number(ships.sum() / minutes.sum(), ships[w].sum(1) / minutes[w].sum(1))}
    out["past"], out["past_with_a_kill"] = len(length), kills
    out["largest_step_of_points_in_stage_1"] = int(max(np.diff(c["score"][c["stage"] == 0]).max() for _, c, _ in games(root, "full", agent, mark)))
    out["fight_s_when_past"] = [float(v) for v in np.percentile(length, [0, 50, 100])] if length else None
    out["ships_lost_per_10_s_of_fight"] = [int(v) for v in np.histogram(when, np.arange(0, 151, 10))[0]]
    out["games_that_lose_a_ship_between_60_and_90_s"] = int(sum(per_game))
    out["move_per_step_before_boss"] = {"bomb held": np.concatenate(held[1]).mean(0).tolist(), "not held": np.concatenate(held[0]).mean(0).tolist()}
    for kind, name in (("two", "with bombs"), ("two-nobomb", "without")):
        n, t = [], []
        for f in sorted(glob.glob(os.path.join(root, kind, "%s-%s" % (agent, mark), "*.npz"))):
            c = C.columns(np.load(f)["rows"])
            at = (c["stage"] == 1) & (c["playing"] == 1) & (c["boss"] > 0)
            n.append(lost(c)[at].sum())
            t.append(c["frames"][at].sum() / Gm.FPS / 60)
        n, t = np.array(n), np.array(t)
        with np.errstate(invalid="ignore", divide="ignore"):
            r = n[w].sum(1) / t[w].sum(1)
        out["stage_2_boss_from_equal_starts, " + name] = {"ships": int(n.sum()), "minutes": float(t.sum()), "lost_per_min": number(n.sum() / t.sum(), r[np.isfinite(r)]) if t.sum() > 1 else None}
    came = [int(c["lives"][np.flatnonzero(fight(c))[0]]) for _, c, _ in games(root, "full-nobomb", agent, mark) if fight(c).any()]
    out["no_bomb_games"] = {"reach_boss": len(came), "ships_then": {str(k): came.count(k) for k in (1, 2, 3)}}
    return out


def closeness(root, agent, mark):
    """How often a ball came close, over how often it would have if the ship had moved as without one (`place.out_of_the_way`): within 12 px, the plan's, and 16; with every hit counted as close, whatever
    the distance, as in results.json, and without that rule. A borrowed path can't be hit, so the rule makes the number larger; without it real hits that end the path early are missed."""
    fights = []
    for i in range(100):
        with np.load(os.path.join(root, "full", "%s-%s" % (agent, mark), "%03d.npz" % i)) as z:
            f = P.of_game(z["rows"], z["balls"], z["boss"], i % 4)
        if f is not None:
            fights.append(f)
    w, usual, out = C.draws(len(fights)), P.CLOSE, {}
    hits, by = 0, {12: 0, 16: 0, 24: 0}
    for f in fights:
        for t in np.flatnonzero(f["hit"]):
            d = min([float(np.hypot(*(b - f["xy"][k]).T).min()) for k in range(max(0, t - 2), t + 1) for b in [f["balls"][k]] if len(b)], default=np.inf)
            hits += 1
            for k in by:
                by[k] += d <= k
    try:
        for name, some in (("hits count as close", fights), ("distance only", [{**f, "hit": np.zeros_like(f["hit"])} for f in fights])):
            for P.CLOSE in (12.0, 16.0):
                got = P.out_of_the_way(some)
                r = C.ratio(w @ got[:, 1], w @ got[:, 2])
                out["%s, %d px" % (name, P.CLOSE)] = [float(r[0]), *C.bounds(r)]
    finally:
        P.CLOSE = usual
    return {"ratio": out, "hits": hits, "hits with a ball within that many px in the last 3 steps": by}


def by_ships(root, agent, mark, let_go):
    """Of the full games that come to the boss with 1, 2 or 3 ships: [how many, how many get past it, ships lost there, minutes there, mean power on arrival]."""
    out = {k: [0, 0, 0, 0.0, 0.0] for k in ("1", "2", "3")}
    for _, c, g in of_kind(root, agent, mark, let_go):
        if g["at_boss"]:
            b = C.fight(c)[0]
            for i, v in enumerate((1, g["past"], g["boss"]["lost"], g["boss"]["minutes"], int(c["power"][b]))):
                out[str(int(c["lives"][b]))][i] += v
    for v in out.values():
        v[1] = int(v[1])
        v[4] = v[4] / v[0] if v[0] else None
    return out


def around_the_first_loss(root, agent, mark, let_go):
    """The boss fight up to and with the first ship lost there, and after it: ships lost per minute, with ranges over whole games. Then the ships that come back there: seconds from the first step on which
    one can be steered until it is lost, and until its first bomb goes off (with bombs) or the agent first holds the button (both)."""
    first, later, games_that_lose, back, lives, bombs, holds = [], [], 0, 0, [], [], []
    root_of = os.path.join(root, "..", "let-go", "games", "full-nobomb") if let_go else os.path.join(root, "full")
    for i, (rows, c, _) in enumerate(of_kind(root, agent, mark, let_go)):
        f, t = C.fight(c), np.arange(len(rows))
        if f is None:
            continue
        inside = (t > f[0]) & (t <= f[1])
        gone = np.flatnonzero(lost(c) * inside)
        k = gone[0] if len(gone) else f[1]
        first.append(C.part(c, inside & (t <= k)))
        later.append(C.part(c, inside & (t > k)))
        games_that_lose += bool(len(gone))
        held = c["bomb"] > 0
        if let_go:
            with np.load(os.path.join(root_of, "%s-%s" % (agent, mark), "%03d.npz" % i)) as z:
                held = np.concatenate([[False], Gm.buttons()[2][z["chosen"]]])
        s, dropped = np.cumsum(c["frames"]) / Gm.FPS, C.drops(c)[0]
        for a in gone:
            can = np.flatnonzero((t > a) & (t <= f[1]) & (c["state"] == Gm.PLAYS) & (c["lives"] > 0) & (c["playing"] > 0))
            if not len(can):
                continue
            a, back = can[0], back + 1
            nxt = gone[gone > a]
            z = nxt[0] if len(nxt) else f[1]
            if len(nxt):
                lives.append(s[z] - s[a])
            for out, when in ((bombs, dropped), (holds, np.flatnonzero(held))):
                when = when[(when >= a) & (when <= z)]
                out.append(s[when[0]] - s[a] if len(when) else np.inf)
    w = C.draws(len(first))
    mid = lambda x: float(np.median(x)) if len(x) and np.isfinite(np.median(x)) else None  # noqa: E731
    out = {"games that lose a ship there": games_that_lose, "games at the boss": len(first)}
    for name, parts in (("until the first ship lost there", first), ("after it", later)):
        r, minutes = C.rate(parts, w), sum(p["minutes"] for p in parts)
        out[name] = {"ships": sum(p["lost"] for p in parts), "minutes": minutes, "lost_per_min": [float(r[0]), *C.bounds(r)] if minutes else None}
    out["ships that come back there"] = {"n": back, "lost there": len(lives), "median s until lost, of those lost": mid(lives), "median s until the first bomb goes off": mid(bombs), "bomb within 1 s": int(sum(b <= 1 for b in bombs)), "bomb within 5 s": int(sum(b <= 5 for b in bombs)), "never bomb": int(sum(np.isinf(bombs))), "median s until the agent holds the button": mid(holds)}
    return out


def of_snapshots(folder):
    """On the frames each snapshot's outputs were stored for: the chance of an action with the bomb, and how much the choice of the move changes when those are left out."""
    config = envs.game_config("gunbird")
    allowed, _, bomb = Gm.buttons()
    moves = [str(config.decode(a)[0]) for a in range(config.n_actions)]
    of_move = np.array([[m == u for m in moves] for u in sorted(set(moves))], float)
    out = {}
    for f in sorted(glob.glob(os.path.join(folder, "**", "*.pt"), recursive=True)):
        x = resume.load_ckpt(f)["ref_logits"].double().masked_fill(~torch.as_tensor(allowed), -np.inf)
        p = torch.softmax(x, -1).numpy()
        q = p * ~bomb
        q /= q.sum(1, keepdims=True)
        out[os.path.relpath(f, folder)] = {"frames": len(p), "bomb_chance": float(p[:, bomb].sum(1).mean()), "move_changed": float(0.5 * np.abs((p - q) @ of_move.T).sum(1).mean())}
    return out


if __name__ == "__main__":
    root, folder, to = sys.argv[1:]
    out = {"agents": {"%s %s" % (a, m): of_agent(root, a, m) for a in ("C-seed1", "GLR-seed3") for m in ("start", "40M", "60M", "80M")}, "snapshots": of_snapshots(folder)}
    for k, v in out["agents"].items():
        v["close_balls"] = closeness(root, *k.split())
        v["by_ships_at_the_boss"] = {"with bombs": by_ships(root, *k.split(), False), "button let go": by_ships(root, *k.split(), True)}
        v["around_the_first_loss_at_the_boss"] = {"with bombs": around_the_first_loss(root, *k.split(), False), "button let go": around_the_first_loss(root, *k.split(), True)}
    with open(__file__, "rb") as f:
        out["after_run.py sha256"] = hashlib.sha256(f.read()).hexdigest()
    with open(to, "w", encoding="utf-8") as f:
        json.dump(out, f, indent=1)
        f.write("\n")
    for k, v in out["agents"].items():
        print(k, json.dumps(v))
