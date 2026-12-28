"""A trial on the real game, on the Mac's CPU: what the smoke's made-up game can't show. Two tiny runs from the real starting agents with
their full games, the bomb's 18 actions, the share of presses that the constant gives, and a few of the games on the Mac before and
after. Writes only under runs/<id>/trial/, which holds the game's memory: never share it.

    runs/<id>/.venv/bin/python -I -B -u src/trial.py --starts .. --agents .. --stored .. --form .. --data-dir .. --rom-dir .."""

import argparse
import os
import shutil
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import main as M  # noqa: E402

import numpy as np  # noqa: E402

from boss import context, games, progress, scheduler, settings, smoke, stage  # noqa: E402
from scoring import stages  # noqa: E402

need = smoke.need


def main():
    p = argparse.ArgumentParser()
    for a in ("starts", "agents", "stored", "form", "data-dir", "rom-dir"):
        p.add_argument("--" + a, required=True)
    args = p.parse_args()
    args.device, args.ram_cap_gb = "cpu", 12.0
    work, t0 = os.path.join(M.RUNS, "trial"), time.time()
    shutil.rmtree(work, ignore_errors=True)
    d = stage.context_dict(args, os.path.join(work, "state"), "trial", 30)
    ctx = context.Context(d)
    mask, bomb = np.array(ctx.mask), ctx.bomb
    need((mask.sum(), (mask & bomb).sum(), (mask & ~bomb).sum()) == (36, 18, 18), "the bomb's actions: %s" % [mask.sum(), (mask & bomb).sum()])
    print("trial: 36 actions, 18 with the bomb", flush=True)

    # A few of the reach games, in each part. The full `before` compares 58 of the first 300.
    how = dict(watchdog=stages.Watchdog(work, spent=lambda: time.time() - t0, limit_s=1800), beat=lambda: None, log=print, workers=4)
    mac = context.Context({**d, "state": os.path.join(work, "games"), "old_reach": None})
    os.makedirs(work, exist_ok=True)
    found = games.before(mac, **how)
    for name, got in found.items():
        print("trial: %s: %s" % (name, {k[0]: (g["how"], g["last_form"], round(g["boss_seconds"]), "%d/%d" % (g["boss_presses"], g["boss_play"]), g["bombs_kept"][:3]) for k, g in got.items()}), flush=True)
    share = lambda gs: sum(g["boss_presses"] for g in gs) / sum(g["boss_play"] for g in gs)  # noqa: E731
    need(all(0.3 < share(g.values()) < 0.7 for g in found.values()), "the agents press the bomb on about half of their steps")

    s, outcome, code, why, _ = stage.schedule(d, lambda: time.time() - t0, lambda: None)
    need(outcome == scheduler.DONE, "the training ended %s: %s" % (outcome, why))
    for r in s.ctx.runs:
        rd = s.ctx.run_dir(settings.run_name(*r))
        rows, episodes = (progress.read_jsonl(os.path.join(rd, f)) for f in ("curve.jsonl", "episodes.jsonl"))
        first = np.mean([x["bomb_share"] for x in rows if x["critic_only"]])
        need(0.01 < first < 0.12, "%s presses the bomb on %.1f%% of steps before it trains" % (r, 100 * first))
        need(all(e["game_name"] == "gunbird" for e in episodes), "a game without its label")
        print("trial: %s: %.1f%% presses before it trains; %s" % (r, 100 * first, {k: round(rows[-1][k], 4) for k in ("entropy", "bomb_entropy", "rest_entropy", "bomb_share")}), flush=True)
        for seed, g in context.played(s.ctx, settings.run_name(*r), "final").items():
            need(os.path.isdir(g["recording"]) and g["boss_play"] >= 0, "a full game without its recording")
    of = context.Context({**d})
    after = games.after(mac, of, **how)
    print("trial: %s in %.0f s" % ({k: {n: len(g) for n, g in v.items()} for k, v in after.items()}, time.time() - t0), flush=True)
    need({len(g) for g in after[games.FIXED].values()} == {len(settings.TRIAL.fixed_levels) * settings.TRIAL.fixed_each}, "fixed games are missing")
    print("trial: passed", flush=True)


if __name__ == "__main__":
    main()
