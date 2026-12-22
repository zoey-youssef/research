"""A trial of stage B on the real game, on the Mac's CPU: what the smoke's made-up game can't show. It cuts the real start points,
loads and plays every one, trains one tiny pair from untrained networks with its evaluation games, and checks the
recordings those leave. Writes only under runs/<id>/trial-b/, which holds the game's memory: never share it.

    BOSS_SURVIVAL_TRAINS=1 runs/<id>/.venv/bin/python -I -B -u src/trial_b.py [--fresh]

The start points are cut once and kept; --fresh cuts them again."""

import os
import shutil
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import main as M  # noqa: E402

import numpy as np  # noqa: E402

from boss import context, env, progress, reward, scheduler, settings, smoke, stage, starts  # noqa: E402
from hold import reward as H
from hold import stops, versions  # noqa: E402
from scoring import cores, sets, steps  # noqa: E402
from scoring import game as G  # noqa: E402

need = smoke.need


def rewards(spec, folder, work):
    """Late games in the training environment, against the scorer's sums over the memory seen at every step."""
    level, points = os.path.join(work, "level.json"), starts.Set(folder)
    mask, _ = env.actions(spec)
    allowed, checked, pulled = np.flatnonzero(mask), 0, 0
    for depth in (0, 8, 100):
        progress.write_json(level, {"levels": {w: min(depth, n) for w, n in points.last.items()}})
        e = env.make_training(spec, settings.CANDIDATE, (folder, level))
        rng = np.random.default_rng(depth)
        for seed in range(3):
            e.reset(seed=100 * depth + seed)
            held, moving, used = e.counter.hold.held, e.counter.hold.moving, e.counter.scored.used
            rows, frames, got, paid = [e.row()], [0], [], 0.0
            for _ in range(250):
                before = e.frame
                _, r, over, cut, info = e.step(int(rng.choice(allowed)))
                rows.append(e.row())
                frames.append(e.frame - before)
                got.append(info["reward_terms"])
                paid += r
                pulled += info["pull"]
                now = dict(zip(G.GUNBIRD.columns, rows[-1]))
                need(not info["pull"] or now["stage"] == 0 and not now["boss"], "a step at the boss or in stage 2 is pulled")
                if over or cut:
                    break
            t = steps.Table(G.GUNBIRD.columns, rows, frames, [0] * len(rows), rows[0])
            credit, hold = steps.Credit(0, len(t) - 1, False, False), versions.make("hold", G.GUNBIRD.fps)
            hold.held = held
            want = versions.counts(t, credit, steps.clock(t), G.GUNBIRD.fps)
            hold.moving, clock = moving, steps.clock(t)
            pay, scored = [], H.Scored()
            scored.used = used
            both = []
            for k in range(1, len(t)):
                both.append(hold.step(int(t.frames[k]), moved=bool(clock[k] > clock[k - 1]), playing=bool(t["playing"][k]), lives=int(t["lives"][k]), cleared=bool(t["stage"][k] > t["stage"][k - 1])))
                pay.append(scored.step(bool(t["score"][k] > t["score"][k - 1]), playing=bool(t["playing"][k]), lives=int(t["lives"][k]), hold=hold))
            still, rest = np.array(both).T
            for name, x in (("scroll", want["scroll"]), ("stage", want["stage"]), ("lost", want["lost"]), ("over", want["over"]), ("points", want["points"]), ("hold:still", still), ("hold:rest", rest), (versions.SCORED, np.array(pay))):
                need([g[name] for g in got] == x.tolist(), "%s differs from the scorer's (depth %d, seed %d)" % (name, depth, seed))
            total = {k: sum(g[k] for g in got) for k in got[0]}
            need(np.isclose(paid, reward.pay(reward.weights(settings.CANDIDATE), total), atol=1e-3) and total["late"] == 1 and (held is None or used <= 100), "a late game's reward %s" % total)
            checked += len(got)
        e.close()
    return checked, pulled


def recordings(sched, w):
    """Every recorded game replays without a desync into the numbers its evaluation wrote down."""
    ctx, n, size = sched.ctx, 0, 0
    harness = cores.Harness(G.GUNBIRD, {**{k: w[k] for k in ("core", "rom", "system")}, "games": os.path.join(M.harness_dir(), "games")})
    for arm, pair in ctx.runs:
        name = settings.run_name(arm, pair)
        for nominal, kinds in settings.snapshots(ctx.scale).items():
            for kind in kinds:
                for g in context.played(ctx, name, nominal, kind).values():
                    if kind == "held":
                        need(g.get("recording") is None, "a held-out game was recorded")
                        continue
                    t = cores.replay(harness, g["recording"])["table"]
                    need(int(t["score"].max()) == g["score"] and int(t["stage"].max()) == g["stage"], "%s: the replay's score %d, not %d" % (g["recording"], t["score"].max(), g["score"]))
                    n, size = n + 1, size + sum(os.path.getsize(os.path.join(g["recording"], f)) for f in os.listdir(g["recording"]))
    return n, size / max(1, n)


def main():
    t0, root = time.time(), os.path.normpath(os.path.join(M._LIB, ".."))
    work = os.path.join(root, "runs", os.path.basename(os.path.dirname(M._SRC)), "trial-b")
    folder, state = os.path.join(work, "starts"), os.path.join(work, "state")
    if "--fresh" in sys.argv:
        shutil.rmtree(folder, ignore_errors=True)
    if not os.path.exists(os.path.join(folder, starts.MANIFEST)):
        shutil.rmtree(folder, ignore_errors=True)
        stage.make_starts(folder, M.harness_dir())
    points = starts.Set(folder)
    need(len(points.by) == 10 and len(points.held_out) == 12, "%d wins, %d held-out starts" % (len(points.by), len(points.held_out)))
    score = G.GUNBIRD.columns.index("score")
    for win, ps in points.by.items():
        got = [p["row"][score] for p in sorted(ps, key=lambda p: -p["before_clear"])]
        need(max(b - a for a, b in zip(got, got[1:])) < stops.KILL_POINTS, "%s: a start point after the kill" % win)
    size = sum(os.path.getsize(os.path.join(folder, f)) for f in os.listdir(folder))
    print("starts: %d from %d wins and %d held out, %.0f MB; levels to go %s (%.0f s)" % (len(points.points), len(points.by), len(points.held_out), size / 1e6, list(points.last.values()), time.time() - t0), flush=True)
    w = sets.where()
    spec = dict(game="gunbird", protocol=settings.PROTOCOL, data_dir=w["data"], rom_dir=w["roms"])
    print("rewards: %d late steps equal the scorer's, %d of them pulled (%.0f s)" % (*rewards(env.Spec.of(**spec), folder, work), time.time() - t0), flush=True)
    for d in ("agents", "state"):
        shutil.rmtree(os.path.join(work, d), ignore_errors=True)
    agents = smoke.make_agents(os.path.join(work, "agents"), env.Spec.of(**spec), pairs=1)
    d = {
        "scale": "trial", "device": "cpu", "state": state, "agents": os.path.join(work, "agents"), "agent_sha256": agents, "starts": folder, "starts_sha256": progress.sha256(os.path.join(folder, starts.MANIFEST)),
        "spec": spec, "ram_cap_gb": 10.0, "budget_min": 120, "silence_s": 900.0, "hooks": {},
    }
    os.makedirs(state)
    progress.write_json(os.path.join(state, "parallel.json"), {"parallel": 1, "why": "the Mac is shared"})
    s, outcome, code, why, memory = stage.schedule(d, lambda: time.time() - t0, lambda: None)
    need(outcome == scheduler.DONE, "it ended %s: %s" % (outcome, why))
    print("trained: %s, peak memory %.1f GB (%.0f s)" % (outcome, memory["peak_private_bytes"] / 1e9, time.time() - t0), flush=True)
    print("recordings: %d replayed, %.0f KB each (%.0f s)" % (*(lambda n, b: (n, b / 1e3))(*recordings(s, w)), time.time() - t0), flush=True)
    found = stage.verdict(s, outcome, why)
    print("the shake-down's report on it:", found)
    from boss import report

    runs = report.gather(s.ctx)
    text = report.sections(s.ctx, runs, report.judge(runs), progress.read_json(s.ctx.path("starts-ok.json")))
    print("report: %d sections, %d lines (%.0f s)" % (len(text), sum(len(x) for _, x in text), time.time() - t0))


if __name__ == "__main__":
    main()
