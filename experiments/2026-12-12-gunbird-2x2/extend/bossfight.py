"""How long the first boss is fought, which the evaluations don't store: plays a run's 100-game evaluations again and
counts (plan.md, "Plan changes", 2026-12-15). On the CPU. A seed plays the same game again, and one that doesn't
end with the stored score, frames and ships stops the script.

    python -I -B -u -X utf8 bossfight.py <clone> <a state folder> <run> <out.json> <harness data> <ROMs> <workers> [<games a snapshot>]

Per game: ``ships_at_boss``, the agent steps each ship lost at the boss was there (from the boss's entrance, or
the ship before's loss, to its own loss, the wait for the new ship included; a ship that clears the stage isn't
listed), and ``score_at_boss``, the points made there, the only trace of the damage done: no RAM address of the
boss's health is known. ``steps_a_ship`` in the table is the mean over games of a game's mean, with its standard
error."""

import math
import multiprocessing
import os
import sys
from concurrent.futures import ProcessPoolExecutor

os.environ["OPENBLAS_NUM_THREADS"] = "1"
os.environ["CUDA_VISIBLE_DEVICES"] = "-1"
EXPERIMENT = "experiments/2026-12-12-gunbird-2x2"


def replay(job):
    import games
    import jobs

    seen, make = [], games.evaluation_env

    def watched(spec, record=None):
        env = make(spec, record=record)
        step = env.step

        def look(action):
            out = step(action)
            r = env._read(out[4])
            seen.append((r["boss"], r["lives"], r["stage"], int(out[4]["ram"]["score"])))
            return out

        env.step = look
        return env

    games.evaluation_env = watched
    try:
        got = jobs.play(job)
    finally:
        games.evaluation_env = make
    stored = job["stored"]
    for k in ("score", "frames", "ships", "bosses", "stage"):
        if got[k] != stored[k]:
            raise ValueError("seed %d's game differs from the stored one: %s %r, not %r" % (job["seed"], k, got[k], stored[k]))
    return {"seed": job["seed"], **fight(seen)}


def fight(seen):
    """``seen``: (boss up, lives, stage, score) after every step."""
    start = next((i for i, s in enumerate(seen) if s[0] and s[2] == 0), None)
    if start is None:
        return {"ships_at_boss": [], "score_at_boss": None, "cleared": False}
    ships, since, end = [], start, len(seen) - 1
    for i in range(start + 1, len(seen)):
        if seen[i][2] > 0:
            end = i
            break
        lost = seen[i - 1][1] - seen[i][1]
        if lost > 0:
            ships.append(i - since)
            since = i
    return {"ships_at_boss": ships, "score_at_boss": seen[end][3] - seen[start][3], "cleared": seen[end][2] > 0}


def steps_a_ship(games):
    v = [sum(g["ships_at_boss"]) / len(g["ships_at_boss"]) for g in games if g["ships_at_boss"]]
    if len(v) < 2:
        return (v[0] if v else 0.0), 0.0
    mean = sum(v) / len(v)
    return mean, math.sqrt(sum((x - mean) ** 2 for x in v) / (len(v) - 1) / len(v))


def main(repo, state, run, out, data, roms, workers, most=None):
    sys.path[:0] = [os.path.join(repo, *EXPERIMENT.split("/"), "src"), os.path.join(repo, "lib")]
    import context
    import games
    import progress
    import settings

    spec = games.EnvSpec.of(games.GUNBIRD, games.PROTOCOL, data_dir=data, rom_dir=roms)
    mask = tuple(bool(x) for x in games.action_mask(games.game_config(spec)))
    rd, jobs = os.path.join(state, "runs", run), []
    for folder in sorted(os.listdir(os.path.join(rd, "evals"))):
        nominal, kind = folder.split("-")
        if kind != "final":
            continue
        side = context.sidecar(rd, int(nominal))
        for seed, stored in list(context.played(rd, int(nominal), kind, settings.FULL.final_seeds).items())[:most]:
            jobs.append((int(nominal), {
                "spec": spec, "network": settings.network(run.rsplit("-seed", 1)[0], "yes"), "obs_hwc": (*games.PROTOCOL["obs_size"], 1), "mask": mask, "snapshot": os.path.join(rd, "snapshots", side["file"]),
                "snapshot_id": side["snapshot_id"], "probe": os.path.join(state, "probe.npy"), "seed": seed, "record_dir": None, "player": None, "clip_out": None, "die": None, "stored": stored,
            }))
    import tasks

    with ProcessPoolExecutor(workers, mp_context=multiprocessing.get_context("spawn"), initializer=tasks.init_policy_worker, initargs=(settings.FULL.eval_threads,)) as pool:
        rows = list(pool.map(replay, [j for _, j in jobs]))
    table = {}
    for (nominal, _), row in zip(jobs, rows):
        table.setdefault(nominal, []).append(row)
    stats = {n: steps_a_ship(g) for n, g in table.items()}
    progress.write_json(out, {"run": run, "steps_a_ship": {str(n): {"mean": m, "se": se} for n, (m, se) in stats.items()}, "games": {str(n): g for n, g in table.items()}})
    for n, g in sorted(table.items()):
        ships, points = [s for r in g for s in r["ships_at_boss"]], [r["score_at_boss"] for r in g if r["score_at_boss"] is not None]
        print("%d: %d games, all as stored; %d ships lost at the boss, after %.1f steps a ship (SE %.1f, longest %d); %.0f points a game made there; %d cleared" % (n, len(g), len(ships), *stats[n], max(ships, default=0), sum(points) / max(1, len(points)), sum(r["cleared"] for r in g)))


if __name__ == "__main__":
    if len(sys.argv) not in (8, 9):
        sys.exit(__doc__)
    a = sys.argv[1:]
    main(*[os.path.abspath(a[0]), os.path.abspath(a[1]), a[2], os.path.abspath(a[3]), os.path.abspath(a[4]), os.path.abspath(a[5]), int(a[6])], *[int(x) for x in a[7:]])
