"""The teachers play their games again, and every decision's odds are kept (`boss.play`). Then their totals must be those of the stored games."""

from __future__ import annotations

import concurrent.futures
import dataclasses
import multiprocessing
import os

import numpy as np

from boss import env, play, progress, settings, teaching

from . import plan

SEED = 1000
"""The first start, as in the stored test games."""
SAME = ("decisions", "frames", "score", "stage", "snapshot_id")
WORKERS = 4


def find(states, teachers=plan.TEACHERS):
    """{game: `boss.teaching.whole`'s}, of the plan's own files and no others. ``states``: {game: the state folder of the training that made it}."""
    out = {}
    for game, (run, mark, sha) in teachers.items():
        got = teaching.whole(states[game], run, mark)
        if got is None or got["sha256"] != sha:
            raise SystemExit("%s's teacher, %s at %s, isn't in %s, or is another file" % (game, run, mark, states[game]))
        out[game] = got
    return out


def spec_of(spec):
    """The test games' environment, which ends sooner than the training's."""
    longest = min(spec.settings["max_episode_frames"], settings.TEST_FRAMES)
    return dataclasses.replace(spec, protocol=tuple(sorted({**spec.settings, "max_episode_frames": longest}.items())))


def play_all(spec, teacher, folder, games, log):
    """Plays the starts that aren't in ``folder`` yet. Each leaves <seed>.npz (`boss.trace`) and then <seed>.json."""
    os.makedirs(folder, exist_ok=True)
    at = lambda s, end: os.path.join(folder, "%d.%s" % (s, end))  # noqa: E731
    have = lambda s: os.path.exists(at(s, "json")) and os.path.exists(at(s, "npz")) and progress.read_json(at(s, "json"))["snapshot_id"] == teacher["snapshot_id"]  # noqa: E731
    seeds = range(SEED, SEED + games)
    todo = [s for s in seeds if not have(s)]
    log("%s: %d games to play, %d there" % (spec.game, len(todo), len(seeds) - len(todo)))
    channels = 1 if spec.settings["grayscale"] else 3
    job = dict(spec=spec_of(spec), picture_hwc=(*spec.settings["obs_size"], channels), mask=env.allowed(spec), snapshot=teacher["path"], snapshot_id=teacher["snapshot_id"], probe=teacher["probe"], arm="four", blind=None, own=None, die=None)
    if todo:  # one emulator core a process, so each game has its own processes
        with concurrent.futures.ProcessPoolExecutor(WORKERS, mp_context=multiprocessing.get_context("spawn")) as pool:
            futures = {pool.submit(play.play, {**job, "seed": s, "trace": at(s, "npz")}): s for s in todo}
            for f in concurrent.futures.as_completed(futures):
                progress.write_json(at(futures[f], "json"), f.result())
    return {s: progress.read_json(at(s, "json")) for s in seeds}


def differences(played, stored):
    """How many starts of ``played`` ({seed: its totals}) differ from the stored games in the folder ``stored``. A start that isn't stored counts."""
    n = 0
    for s, now in played.items():
        path = os.path.join(stored, "%d.json" % s)
        was = progress.read_json(path) if os.path.exists(path) else {}
        n += any(now[k] != was.get(k) for k in SAME)
    return n


def odds(folder, seeds):
    """({seed: [decisions, choices], how likely the teacher was to pick each}, the choices' numbers), refusing files whose columns differ."""
    out, columns = {}, None
    for s in seeds:
        with np.load(os.path.join(folder, "%d.npz" % s)) as z:
            of = z["odds_of"]
            if columns is not None and not np.array_equal(columns, of):
                raise ValueError("%s: start %d has other choices" % (folder, s))
            out[s], columns = z["odds"], of
            if len(out[s]) != len(z["decisions"]):
                raise ValueError("%s: start %d has %d rows of odds for %d decisions" % (folder, s, len(out[s]), len(z["decisions"])))
    return out, columns
