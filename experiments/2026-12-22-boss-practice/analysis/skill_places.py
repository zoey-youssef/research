"""Where does killing the boss need skill? Starting agents against untrained networks, before any training (plan.md, Amendment 1).

    runs/<id>/.venv/bin/python -I -B -X utf8 -u analysis/skill_places.py <start points> <agents: C-seed1.pt, LR-seed1.pt> <data folder> <out folder> [games|judge]

The rule, written down and committed before any of these games was played. Known by then: the reviewer's 1,200 games at levels 1, 3 and 5
(untrained 60, 36, 7 and 61, 36, 7 of 100; C-seed1 63, 38, 15; LR-seed1 69, 56, 23) and the depth job's 60 games each at levels 3, 6, 10
and 15.

1. Games: 200 at each of levels 3 to 8 for C-seed1, LR-seed1 and two untrained networks (network seeds 2 and 3, which nobody has played).
   Start points are drawn with another random seed than the verdict's, and the games' seeds are others (`SEED`).
2. A level is chosen if, for BOTH starting agents, the agent has more kills than each untrained network, and the 95% interval (Newcombe) of
   its kill rate minus the two networks' pooled rate lies above 0. All such levels are used, with equally many games.
   If no level is chosen, the measure isn't fixed here: the report says which agent fails, and another starting agent is a question for the user.
3. The measure is the share of skill kept: (run - untrained) / (starting agent - untrained), in kill rates over the same places. "Untrained" is
   the pooled rate of the two networks.
4. The bar and the number of games come from a simulation with the measured rates, each starting agent's lead over the untrained cut by a
   quarter, because chosen levels look better than they are. Every rate is drawn afresh in each try. Wanted, for each starting agent: an
   untrained network graded "lost" in at least 99% of tries, and an unchanged agent "kept" in at least 95%. Of the bars 0.75, 2/3 and 0.5 the
   highest that some number of games up to 1,200 per agent meets; then the smallest such number (`GAMES`).
5. Whatever comes out, the shares graded "kept" at half the skill and at no skill are reported with it.

Corrected after the first 4,800 games, with their outcome known (it chose levels 3, 4, 5 and 7). An untrained network plays almost uniformly at
random, so with the same start points and seeds both networks had played the same games: 152 of the second's 153 kills were also the
first's. The rule counted 200 games as 400. The rule stays; the second network now has start points and seeds of its own (`OWN`), and its first
games aren't used."""

import json
import os
import sys

EXP = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
sys.path[:0] = [os.path.join(EXP, "src"), os.path.join(EXP, "..", "..", "lib")]

import numpy as np  # noqa: E402

LEVELS, EACH, SEED, NETWORKS = (3, 4, 5, 6, 7, 8), 200, 500_000, (2, 3)
BARS, GAMES = (0.75, 2 / 3, 0.5), (300, 450, 600, 750, 900, 1050, 1200)
PARTS = (0.0, 0.25, 0.5, 0.75, 1.0)
SHRINK, LOST_AT_LEAST, KEPT_AT_LEAST, TRIES = 0.75, 0.99, 0.95, 20_000
OWN = {"untrained-%d" % NETWORKS[1]: 250_000}
"""Added to `SEED`: whose games aren't those of the others."""
WORKERS, Z = 6, 1.959964


def game_file(out, a, level, i):
    return os.path.join(out, "places", "%s%s-L%d-%03d.json" % (a, "-own" if a in OWN else "", level, i))


def play(folder, snaps, data, out):
    import torch
    from boss import context, env, model, progress, settings, starts, tasks
    from gthrl.evalpool import EvalPool
    from gthrun import resume
    from scoring import sets

    points = starts.Set(folder)
    assert progress.sha256(os.path.join(folder, starts.MANIFEST)) == settings.STARTS_SHA256
    spec = dict(game="gunbird", protocol=settings.PROTOCOL, data_dir=os.path.abspath(data), rom_dir=sets.where()["roms"])
    d = {"scale": "full", "device": "cpu", "state": os.path.abspath(out), "agents": None, "agent_sha256": settings.AGENTS, "lost": {}, "lost_sha256": {}, "held_back": [], "starts": os.path.abspath(folder), "starts_sha256": settings.STARTS_SHA256, "spec": spec, "ram_cap_gb": 10.0, "budget_min": 600, "silence_s": 900.0, "hooks": {}}
    ctx = context.Context(d)
    os.makedirs(out, exist_ok=True)
    if not os.path.exists(ctx.path("probe.npy")):
        e = env.base(ctx.spec)
        np.save(ctx.path("probe.npy"), env.random_steps(e, ctx.mask, ctx.scale.probe_n + 3, 12345))
        e.close()
    agents = {a: (os.path.join(snaps, a + ".pt"), sha) for a, sha in settings.AGENTS.items()}
    for n in NETWORKS:
        path = os.path.join(out, "untrained-%d.pt" % n)
        if not os.path.exists(path):
            torch.manual_seed(n)
            resume.save_ckpt(path, {"policy": model.make_policy(ctx.obs_hwc, ctx.mask, "gunbird").state_dict()})
        agents["untrained-%d" % n] = (path, progress.sha256(path))
    places = {}
    for level in LEVELS:
        for i in range(EACH):
            choices = points.choices(points.wins[i % len(points.wins)], level)
            for own in {0, *OWN.values()}:
                places[own, level, i] = choices[int(np.random.default_rng([SEED + own, level, i]).integers(len(choices)))]["file"]
    pool = EvalPool(workers=WORKERS, initializer=tasks.init_worker, initargs=(1,), tries=3, timeout_s=3600.0, log_dir=ctx.path("evaluator"), memory=lambda: {}, out_of_memory=tasks.out_of_memory)
    file = lambda a, level, i: game_file(out, a, level, i)  # noqa: E731
    try:
        for a, (path, sha) in agents.items():
            if context.sidecar(ctx.run_dir(a)) is None:
                pool.submit(a, tasks.reference, {"ctx": d, "name": a, "agent": a, "path": path, "sha256": sha}, priority=0)
        while pool.pending():
            for key, how, value in pool.pump(wait_s=1.0):
                assert how == "done", (key, value)
        for i in range(EACH):
            for level in LEVELS:
                for a in agents:
                    if not os.path.exists(file(a, level, i)):
                        side = context.sidecar(ctx.run_dir(a))
                        pool.submit("%s/%d/%d" % (a, level, i), tasks.game, {
                            "spec": ctx.spec, "obs_hwc": ctx.obs_hwc, "mask": ctx.mask, "shot": ctx.shot, "snapshot": os.path.join(ctx.run_dir(a), "snapshots", side["file"]), "snapshot_id": side["snapshot_id"], "probe": ctx.path("probe.npy"),
                            "seed": SEED + OWN.get(a, 0) + 1000 * level + i, "start": places[OWN.get(a, 0), level, i], "starts": d["starts"], "record_dir": None, "arm": settings.CONTROL, "player": a, "die": None,
                        }, priority=1)
        done = 0
        while pool.pending():
            for key, how, value in pool.pump(wait_s=1.0):
                assert how == "done", (key, value)
                a, level, i = key.split("/")
                progress.write_json(file(a, int(level), int(i)), {k: value[k] for k in ("how", "seed", "start", "seconds")})
                done += 1
                if done % 200 == 0:
                    print("%d games" % done, flush=True)  # how many, not how they ended
    finally:
        pool.close()


def wilson(k, n):
    p, d = k / n, 1 + Z * Z / n
    half = Z * np.sqrt(p * (1 - p) / n + Z * Z / (4 * n * n)) / d
    return (p + Z * Z / (2 * n)) / d - half, (p + Z * Z / (2 * n)) / d + half


def lead(k, n, k0, n0):
    """The 95% interval of k/n - k0/n0 (Newcombe's, from two Wilson intervals)."""
    (lo, hi), (lo0, hi0), p, q = wilson(k, n), wilson(k0, n0), k / n, k0 / n0
    return p - q - np.hypot(p - lo, hi0 - q), p - q + np.hypot(hi - p, q - lo0)


def grades(rng, rates, start, run, level_games, bar, tries=TRIES, networks=2):
    """The share of tries in which a run with the rates ``run`` is graded "kept". Rates are per level: of the untrained, of the starting agent and of the run."""
    of = lambda p, sets=1: sum(rng.binomial(sets * level_games, x, tries) for x in p) / (sets * level_games * len(p))  # noqa: E731
    none, first, now = of(rates, networks), of(start), of(run)
    return float(np.mean((first > none) & (now - none >= bar * (first - none))))


def judge(out):
    kills, waits = {}, {}
    names = ["C-seed1", "LR-seed1", *("untrained-%d" % n for n in NETWORKS)]
    for a in names:
        for level in LEVELS:
            how = []
            for i in range(EACH):
                with open(game_file(out, a, level, i), encoding="utf-8") as f:
                    how.append(json.load(f)["how"])
            kills[a, level], waits[a, level] = how.count("killed"), how.count("outlasted")
    print("| Level | %s |" % " | ".join(names) + " Lead of C-seed1 (95%) | Lead of LR-seed1 (95%) | Chosen |\n" + "|---" * (len(names) + 4) + "|")
    chosen = []
    for level in LEVELS:
        nets = [kills[n, level] for n in names[2:]]
        leads = {a: lead(kills[a, level], EACH, sum(nets), 2 * EACH) for a in names[:2]}
        ok = {a: kills[a, level] > max(nets) and leads[a][0] > 0 for a in leads}
        chosen += [level] if all(ok.values()) else []
        print("| %d | %s | %s | %s |" % (level, " | ".join("%d (%d)" % (kills[a, level], waits[a, level]) for a in names), " | ".join("%.1f to %.1f%s" % (100 * x, 100 * y, "" if ok[a] else ", no") for a, (x, y) in leads.items()), "yes" if all(ok.values()) else "no"))
    print("kills (outlasted) of %d games; leads in points of 100; chosen: %s" % (EACH, chosen))
    if not chosen:
        return
    rng, none = np.random.default_rng(1), np.array([sum(kills[n, v] for n in names[2:]) / (2 * EACH) for v in chosen])
    start = {a: none + SHRINK * (np.array([kills[a, v] / EACH for v in chosen]) - none) for a in names[:2]}
    found = None
    for bar in BARS:
        for games in GAMES:
            each = -(-games // len(chosen))
            got = {a: [grades(rng, none, s, none + part * (s - none), each, bar) for part in (0.0, 0.5, 1.0)] for a, s in start.items()}
            ok = all(1 - g[0] >= LOST_AT_LEAST and g[2] >= KEPT_AT_LEAST for g in got.values())
            print("bar %.2f, %4d games: graded kept at no / half / all the skill: %s%s" % (bar, each * len(chosen), "; ".join("%s %.3f / %.3f / %.3f" % (a, *g) for a, g in got.items()), "  <- meets the rule" if ok else ""))
            if ok and found is None:
                found = bar, each * len(chosen)
    print("by the rule: %s" % ("bar %.2f with %d games per agent" % found if found else "no bar and number of games meets it"))
    if found is None:
        return
    # Not part of the rule: what the chosen measure does. "One network": against one untrained network's games only, as in the test before training.
    bar, each = found[0], found[1] // len(chosen)
    for title, by in (("lead cut by a quarter", SHRINK), ("lead as measured", 1.0)):
        for a in names[:2]:
            rate = none + by * (np.array([kills[a, v] / EACH for v in chosen]) - none)
            print("%s, %s: graded kept at %s of the skill: %s; no skill against one network: %.4f" % (
                title, a, " / ".join("%d%%" % (100 * p) for p in PARTS), " / ".join("%.3f" % grades(rng, none, rate, none + p * (rate - none), each, bar) for p in PARTS), grades(rng, none, rate, none, each, bar, networks=1)))


if __name__ == "__main__":
    if sys.argv[5:] != ["judge"]:
        play(*sys.argv[1:5])
    if sys.argv[5:] != ["games"]:
        judge(sys.argv[4])
