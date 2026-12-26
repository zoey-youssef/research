"""Other shooters (plan.md, question 7): Zoey's recordings replayed and random play, read every 4 frames through the harness's own map of each game's memory."""

from __future__ import annotations

import json
import os
import time

import numpy as np

GAMES = ("s1945", "zanac", "gunhed", "truxton-md")
RANDOM_GAMES, MOST_S = 20, 300.0
STEP = 4
PROTOCOL = dict(frameskip=STEP, maxpool=False, sticky_prob=0.25, noop_max=30, obs_size=(84, 84), grayscale=True, interpolation="area", max_episode_frames=int(MOST_S * 60), later_episodes="reload", credits=1)
"""Random play's. As in the runs, but for the picture, which nobody looks at, and the longest game."""


def jobs(where, folder):
    out = []
    for g in GAMES:
        base = {"game": g, "games_dir": where["games_dir"], "roms": where["roms"], "data": where["harness_data"], "cores": where["harness_datas"]}
        at = os.path.join(where["others"], g)
        for n in sorted(n for n in os.listdir(at) if n.endswith(".gthrec") and "-rewind-" not in n):
            out.append({**base, "id": n[:-7], "path": os.path.join(at, n), "out": os.path.join(folder, n[:-7] + ".npz")})
        out += [{**base, "id": "%s-random-%d" % (g, s), "seed": s, "path": None, "out": os.path.join(folder, "%s-random-%d.npz" % (g, s))} for s in range(RANDOM_GAMES)]
    return out


def _row(values):
    return [int(values["score"]), int(values["playing"] > 0 and not values.get("game_over", 0)), int(values["lives"])]


def _read(core, config):
    from gtharness.errors import HarnessError

    try:
        return _row(core.read_ram(config)[0])
    except HarnessError:  # Zanac's score isn't digits before a game: not in play
        return [0, 0, 0]


def _save(job, rows, **more):
    os.makedirs(os.path.dirname(job["out"]), exist_ok=True)
    with open(job["out"] + ".part", "wb") as f:
        np.savez_compressed(f, rows=np.array(rows, np.int64).reshape(-1, 3), game=job["game"], **more)
    os.replace(job["out"] + ".part", job["out"])


def _replay(job):
    from pathlib import Path

    from gtharness import _native
    from gtharness.env import find_content
    from scoring import cores

    config = _native.GameConfig.load(Path(job["games_dir"]) / job["game"] / "game.toml")
    data = np.frombuffer(cores.unzstd(os.path.join(job["path"], "inputs.bin")), np.uint8)
    f = data[8:].reshape(-1, 3)
    masks = f[:, 0].astype(int) | f[:, 1].astype(int) << 8
    if len(masks) < 600:
        return _save(job, [], fps=0.0, why="under 10 s")
    rom = str(find_content(config, job["game"], job["roms"]))
    for folder in job["cores"]:
        lib = os.path.join(folder, "cores", "%s_libretro.dylib" % config.core)
        if not os.path.exists(lib):
            continue
        try:
            r = _native.Replayer(job["path"], lib, rom, os.path.join(folder, "system"), 1, 1, None, 0, "area")
            try:
                r.run_to_end()  # against the recording's own checks
            finally:
                r.close()
        except Exception as e:  # noqa: BLE001 - a recording fits one emulator version at most; one that fits none is named and left out
            print("%s: %s" % (job["id"], str(e)[-160:]), flush=True)
            continue
        core = _native.Core(lib, rom, os.path.join(folder, "system"), config.core_options, config.settle_frames, 1, 1, None, 0, "area", False, False)
        try:
            core.unserialize(cores.unzstd(os.path.join(job["path"], "start.state")))
            rows = [_read(core, config)]
            for k in range(0, len(masks) - STEP + 1, STEP):
                core.run_inputs([(int(m), 1) for m in masks[k : k + STEP]])
                rows.append(_read(core, config))
            return _save(job, rows, fps=float(core.av_info()["fps"]), why="")
        finally:
            core.close()
    _save(job, [], fps=0.0, why="its emulator version isn't here")


def _random(job):
    from gtharness.rewards import no_reward
    from gthrl import envs

    env = envs.retro_env(job["game"], job["data"], job["roms"], reward=no_reward, fire_on_reset=False, **PROTOCOL)
    rng = np.random.default_rng(job["seed"])
    try:
        _, info = env.reset(seed=job["seed"])
        rows, over = [_row(info["ram"])], False
        while not over:
            _, _, end, cut, info = env.step(int(rng.integers(env.action_space.n)))
            rows.append(_row(info["ram"]))
            over = end or cut
    finally:
        env.close()
    _save(job, rows, fps=60.0, why="")


def play(job):
    t0 = time.time()
    (_replay if job["path"] else _random)(job)
    return job["id"], round(time.time() - t0, 1)


def load(path):
    with np.load(path, allow_pickle=False) as z:
        return z["rows"], str(z["game"]), float(z["fps"]), str(z["why"])


def points(rows):
    """The points of each step in play with the game going on."""
    return np.where((rows[1:, 1] > 0) & (rows[:-1, 1] > 0), np.maximum(np.diff(rows[:, 0]), 0), 0)


if __name__ == "__main__":  # one job by hand
    import sys

    play(json.loads(sys.argv[1]))
