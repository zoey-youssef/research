"""No window moves before the policy trains, and a resumed run comes to the same levels."""

import os
import tempfile
import types

import numpy as np

from checks.check_starts import manifest

KIND = "hand-worked, simulation"
WHAT = "no window moves before the release, and a game that began before it never counts, however it ends; the release is written at the first iteration past the critic's steps and no earlier; a resume at any iteration, before, at and after the release, gives the levels the run had there; an environment says in its game's terms what the file said when the game began"

CRITIC, BATCH, LAST = 500, 100, 40


def mover(folder, points):
    """The trainer's own `move`, without its learner."""
    from boss import progress, starts, trainer

    path = os.path.join(folder, "level.json")
    run = types.SimpleNamespace(windows=starts.Windows(points, 5), levels=None, scale=types.SimpleNamespace(critic_steps=CRITIC), file=lambda *p: path)
    return run, lambda episodes, step: trainer.Run.move(run, episodes, step), lambda: progress.read_json(path)


def simulated(points, folder, seed):
    """A run of `LAST` iterations: (the logged games, {iteration: what the file held after it})."""
    rng = np.random.default_rng(seed)
    run, move, file = mover(folder, points)
    move([], 0)
    games, held, playing = [], {0: file()}, []
    for it in range(1, LAST + 1):
        while len(playing) < 6:  # a game reads the file when it starts, and ends some iterations later
            now = file()
            win = int(rng.integers(len(points.wins)))
            playing.append((it + int(rng.integers(0, 4)), {"late": 1, "late_win": win + 1, "late_level": now["levels"][points.wins[win]] + 1, "late_open": int(now["released"]), "first_kill": int(rng.random() < 0.6), "first_wait": 0}))
        ended = [{"global_step": it * BATCH, "terms": t} for end, t in playing if end <= it]
        playing = [p for p in playing if p[0] > it]
        games += ended
        move(ended, it * BATCH)
        held[it] = file()
    return games, held


def by_the_run():
    first = CRITIC // BATCH
    resumed = moved = 0
    with tempfile.TemporaryDirectory() as d:
        points = manifest(d, (60, 100, 80))
        for seed in range(20):
            games, held = simulated(points, d, seed)
            assert all(not held[i]["released"] and held[i]["moves"] == 0 for i in range(first)) and all(held[i]["released"] for i in range(first, LAST + 1))
            before = [g for g in games if not g["terms"]["late_open"]]
            assert sum(g["terms"]["first_kill"] for g in before) > 3 and any(g["global_step"] > CRITIC for g in before)
            # Without the games that began before the release the levels are the same.
            run, move, file = mover(d, points)
            move([g for g in games if g["terms"]["late_open"]], LAST * BATCH)
            assert file()["levels"] == held[LAST]["levels"]
            for at in range(LAST + 1):
                run, move, file = mover(d, points)
                move([g for g in games if g["global_step"] <= at * BATCH], at * BATCH)
                assert (file()["levels"], file()["released"]) == (held[at]["levels"], held[at]["released"]), (seed, at)
                resumed += 1
            moved += held[LAST]["moves"]
    assert moved > 100
    return resumed, moved


def in_the_environment():
    """`env.Training` takes the flag of the game's start, whatever the file says by its end."""
    from boss import env, progress, settings, smoke

    with tempfile.TemporaryDirectory() as d:
        points, path = smoke.make_starts(d), os.path.join(d, "level.json")
        write = lambda on: progress.write_json(path, {"released": on, "levels": dict.fromkeys(points.wins, 0)})  # noqa: E731
        write(False)
        e = env.make_training(env.Spec.of("toy", settings.TOY_PROTOCOL), settings.CONTROL, (points.folder, path))
        try:
            for seed, on in enumerate((False, True, False)):
                write(on)
                e.reset(seed=seed)
                write(not on)
                over, opened, late = False, 0, 0
                while not over:
                    _, _, over, cut, info = e.step(0)
                    over = over or cut
                    opened, late = opened + info["reward_terms"]["late_open"], late + info["reward_terms"]["late"]
                assert (opened, late) == (int(on), 1), (opened, late, on)
        finally:
            e.close()


def run(smoke):
    resumed, moved = by_the_run()
    in_the_environment()
    return "20 simulated runs with %d moves, resumed at %d places; 3 games in the environment" % (moved, resumed)
