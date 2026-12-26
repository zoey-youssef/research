"""What the plan didn't ask, from the run's stored games and the snapshots' stored outputs. Plays nothing.
Usage: python analysis/after_run.py GAMES_DIR SNAPSHOTS_DIR OUT.json   (the run's runs/<id>/games; the folder with the snapshots and starting agents; the run's venv)"""
import glob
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

STEP_S = 4 / Gm.FPS
KILL = 10000  # what a kill of the first boss pays; its time limit pays nothing (2026-12-21-boss-survival)


def number(point, draws):
    return [float(point), *(float(v) for v in np.percentile(draws, [2.5, 97.5]))]


def games(root, kind, agent, mark):
    for f in sorted(glob.glob(os.path.join(root, kind, "%s-%s" % (agent, mark), "*.npz"))):
        rows = np.load(f)["rows"]
        yield rows, C.columns(rows), C.full_game(rows)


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
    with open(to, "w", encoding="utf-8") as f:
        json.dump(out, f, indent=1)
        f.write("\n")
    for k, v in out["agents"].items():
        print(k, json.dumps(v))
