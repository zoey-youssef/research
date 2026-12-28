"""A trial of the training and of A6 on the real game, on the Mac's CPU: what the smoke's made-up game can't show. It loads and
plays every start point, plays a few practice games by the stopped run's agents against the recorded kills, trains two tiny runs from
the real starting agents with their evaluation games, and checks the recordings those leave. Writes only under runs/<id>/trial-b/,
which holds the game's memory: never share it.

    runs/<id>/.venv/bin/python -I -B -u src/trial_b.py <start points> <agents: C-seed1.pt, LR-seed1.pt, starts-5M.pt and .json, ...> <data folder: cores, system>"""

import argparse
import os
import shutil
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import main as M  # noqa: E402

import numpy as np  # noqa: E402

from boss import context, env, practice, progress, report, reward, rules, scheduler, settings, skill, smoke, stage, starts  # noqa: E402
from hold import kill, pins, versions  # noqa: E402
from hold import reward as H  # noqa: E402
from scoring import cores, sets, stages, steps  # noqa: E402
from scoring import game as G  # noqa: E402

need = smoke.need
PRACTICE_EACH = 8


def rewards(spec, folder, work):
    """Late games in each arm's training environment, against the scorer's sums over the memory seen at every step."""
    level, points = os.path.join(work, "level.json"), starts.Set(folder)
    mask, _ = env.actions(spec)
    allowed, checked, pulled = np.flatnonzero(mask), 0, dict.fromkeys(settings.ARMS, 0)
    for arm in settings.ARMS:
        for depth in (0, 8):
            progress.write_json(level, {"released": depth > 0, "levels": {w: min(depth, n) for w, n in points.last.items()}})
            e = env.make_training(spec, arm, (folder, level))
            rng = np.random.default_rng(depth)
            for seed in range(2):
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
                    pulled[arm] += info["pull"]
                    now = dict(zip(G.GUNBIRD.columns, rows[-1]))
                    need(not info["pull"] or now["stage"] == 0 and (arm == settings.PULLED or not now["boss"]), "`%s` pulls a step it shouldn't" % arm)
                    if over or cut:
                        break
                t = steps.Table(G.GUNBIRD.columns, rows, frames, [0] * len(rows), rows[0])
                clock, hold, scored = steps.clock(t), versions.make("hold", G.GUNBIRD.fps), H.Scored()
                want = versions.counts(t, steps.Credit(0, len(t) - 1, False, False), clock, G.GUNBIRD.fps)
                hold.held, hold.moving, scored.used, pay = held, moving, used, []
                for k in range(1, len(t)):
                    hold.step(int(t.frames[k]), moved=bool(clock[k] > clock[k - 1]), playing=bool(t["playing"][k]), lives=int(t["lives"][k]), cleared=bool(t["stage"][k] > t["stage"][k - 1]))
                    pay.append(scored.step(bool(t["score"][k] > t["score"][k - 1]), playing=bool(t["playing"][k]), lives=int(t["lives"][k]), hold=hold))
                for name, x in (("scroll", want["scroll"]), ("stage", want["stage"]), ("lost", want["lost"]), ("over", want["over"]), ("points", want["points"]), (versions.SCORED, np.array(pay)), (versions.UNKILLED, want[versions.UNKILLED])):
                    need([g[name] for g in got] == x.tolist(), "%s differs from the scorer's (%s, depth %d, seed %d)" % (name, arm, depth, seed))
                total = {k: sum(g[k] for g in got) for k in got[0]}
                need(np.isclose(paid, reward.pay(reward.weights(arm), total), atol=1e-3) and total["late"] == 1 and total["late_open"] == int(depth > 0), "a late game's reward %s" % total)
                checked += len(got)
            e.close()
    need(pulled[settings.CONTROL] == pulled[settings.KILL] == 0 < pulled[settings.PULLED], "at the boss only `later+pull` pulls: %s" % pulled)
    return checked, pulled


def recordings(ctx, fixed, harness):
    """Every recorded game replays without a desync into the numbers its evaluation wrote down: (how many, their mean size)."""
    n = size = 0
    played = [(name, kind, context.played(ctx, name, kind)) for name in (settings.run_name(*r) for r in ctx.runs) for kind in context.kinds(name)] + [(name, skill.KIND, games) for name, games in fixed.items()]
    for name, kind, games in played:
        for (place, seed), g in games.items():
            want = kind == "final" or kind == skill.KIND and int(place.split("-")[1]) < ctx.scale.recorded_each
            need(bool(g.get("recording")) == want, "%s, %s, %s: recorded: %s" % (name, kind, place, g.get("recording")))
            if want:
                t = cores.replay(harness, g["recording"])["table"]
                need(int(t["score"].max()) == g["score"] and int(t["stage"].max()) == g["stage"], "%s: the replay's score %d, not %d" % (g["recording"], t["score"].max(), g["score"]))
                n, size = n + 1, size + sum(os.path.getsize(os.path.join(g["recording"], f)) for f in os.listdir(g["recording"]))
    return n, size / max(1, n)


def main(folder, snaps, data):
    t0, root = time.time(), os.path.normpath(os.path.join(M._LIB, ".."))
    work = os.path.join(root, "runs", os.path.basename(os.path.dirname(M._SRC)), "trial-b")
    shutil.rmtree(work, ignore_errors=True)
    os.makedirs(os.path.join(work, "state"))
    since = lambda: time.time() - t0  # noqa: E731
    points, w = starts.Set(folder), sets.where()
    need(progress.sha256(os.path.join(folder, starts.MANIFEST)) == settings.STARTS_SHA256 and len(points.by) == 10, "these aren't the start points")
    spec = dict(game="gunbird", protocol=settings.PROTOCOL, data_dir=os.path.abspath(data), rom_dir=w["roms"])
    print("rewards: %d late steps equal the scorer's; pulled at the boss: %s (%.0f s)" % (*rewards(env.Spec.of(**spec), folder, work), since()), flush=True)
    for a in settings.AGENTS:
        os.makedirs(os.path.join(work, "agents", a))
        shutil.copyfile(os.path.join(snaps, a + ".pt"), os.path.join(work, "agents", a, "checkpoint.pt"))
    d = {
        "scale": "trial", "device": "cpu", "state": os.path.join(work, "state"), "agents": os.path.join(work, "agents"), "agent_sha256": settings.AGENTS, "lost": stage.lost_files(snaps), "lost_sha256": settings.LOST, "untrained_digest": settings.UNTRAINED_DIGEST, "held_back": [], "decision": None,
        "starts": os.path.abspath(folder), "starts_sha256": settings.STARTS_SHA256, "spec": spec, "ram_cap_gb": 10.0, "budget_min": 120, "silence_s": 900.0, "hooks": {},
    }

    # A6, on the recordings of the wins that the games start from.
    # They replay on the core they were made with, as in the scoring; the games that the agents play, on the one that trains.
    here = {"rom": w["rom"], "games": os.path.join(M.harness_dir(), "games")}
    harness = cores.Harness(G.GUNBIRD, {**here, "core": os.path.join(os.path.abspath(data), "cores", os.path.basename(w["core"])), "system": os.path.join(os.path.abspath(data), "system")})
    older = cores.Harness(G.GUNBIRD, {**here, "core": w["core"], "system": w["system"]})
    wanted = {k: v for k, v in progress.read_json(pins.RECORDINGS).items() if k.startswith("human-")}
    tables = {r["id"]: cores.replay(older, r["path"])["table"] for r in pins.pinned(sets._recordings(w["human"], "human"), wanted) if r["id"] in points.by}
    need(set(tables) == set(points.by), "the wins' recordings aren't all here")
    returns = [practice.recorded(tables[p["recording"]], p, G.GUNBIRD) for p in points.points]
    print("A6: the recorded kill from each of %d start points returns %.2f to %.2f (%.0f s)" % (len(returns), min(r[versions.KILL] for r in returns), max(r[versions.KILL] for r in returns), since()), flush=True)
    games = M.practice_games({**d, "state": os.path.join(work, "a6")}, work, {a: os.path.join(snaps, a + ".json") for a in settings.LOST}, tables, watchdog=stages.Watchdog(work, spent=since, limit_s=7200), beat=lambda: None, each=PRACTICE_EACH)
    a6 = kill.compare(games)
    print("A6: %s of %d games; %.1f s a game; %s (%.0f s)" % ({h: sum(g["how"] == h for g in games) for h in sorted({g["how"] for g in games})}, len(games), np.mean([g["seconds"] for g in games]), a6, since()), flush=True)

    progress.write_json(os.path.join(work, "state", "parallel.json"), {"parallel": 1, "why": "the Mac is shared"})
    s, outcome, code, why, memory = stage.schedule(d, since, lambda: None)
    need(outcome == scheduler.DONE, "it ended %s: %s" % (outcome, why))
    print("trained: %s, peak memory %.1f GB (%.0f s)" % (outcome, memory["peak_private_bytes"] / 1e9, since()), flush=True)

    # The Mac's two stages as `main.py` runs them, at the trial's scale; the copy from TheaterPC is the folder itself.
    exp_dir = os.path.dirname(M._SRC)
    args = argparse.Namespace(data_dir=data, rom_dir=w["roms"], agents=d["agents"], lost=snaps, starts=folder, trained=work, resume=False, device=None, ram_cap_gb=None, user_allows_kill=None)
    code = stage.measure(args, exp_dir, work, M.harness_commit(), scale="trial")
    found = progress.read_json(os.path.join(work, "skill", stage.MEASURE))
    need(code in (0, settings.BLIND_EXIT) and all(n == 8 for _, n in found["kills"].values()), found)  # 8 games can't tell skill from none
    print("fixed games before: %s, blind: %s; %.1f min (%.0f s)" % (found["kills"], found["blind"], found["wall_min"], since()), flush=True)
    stage.pack(s.ctx, prov=stage.RES._prov_record(exp_dir)[0], env={}, invocations=[], checks=[], harness=M.harness_commit(), out=work)
    trained = stage.read_training(work, scale="trial")
    need(stage.other_code(trained, exp_dir, stage.TRAINED) is None and stage.other_code(found, exp_dir, stage.MEASURED) is None and stage.other_machine(found["machine"], stage.machine(stage.context_dict(args, "", "full", 0), M.harness_commit())) is None, "the grading would be refused")
    of, fixed = stage.grade(args, work, trained, spent=since, beat=lambda: None, scale="trial")
    print("fixed games after: %s (%.0f s)" % ({n: skill.tally(g) for n, g in fixed.items()}, since()), flush=True)
    n, size = recordings(s.ctx, fixed, harness)
    print("recordings: %d replayed, %.0f KB each (%.0f s)" % (n, size / 1e3, since()), flush=True)
    print("the shake-down's report on it:", stage.verdict(s, outcome, why))
    if all(found["kills"][a][0] / 8 > rules.pooled([found["kills"][n] for n in settings.UNTRAINED])[0] / 16 for a in settings.AGENTS):
        runs, unchanged = report.gather(of, fixed)
        print("graded: %s" % {name: (r["fixed"], r["grade"], r["moves"]) for name, r in runs.items()})
    print("done (%.0f s)" % since())


if __name__ == "__main__":
    main(*sys.argv[1:4])
