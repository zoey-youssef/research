"""The environments' stepping rate alone: train_atari.py's vector env under CleanRL's protocol,
stepped with uniform random actions from the game's minimal set and no policy, so the rate
leaves out the inference that the trainer's rollout time includes (README.md, "The Pong check").

    python -I lib/gthrl/results/envrate.py --game atari-pong --data-dir D --rom-dir R --num-envs 8 --spin-wait 0.002 --steps 200000
"""

import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(os.path.dirname(HERE)))  # lib/, for -I runs

import argparse  # noqa: E402
import functools  # noqa: E402
import json  # noqa: E402
import time  # noqa: E402


def main():
    # Imports here, not at module level: spawn imports this file in each environment process.
    import numpy as np
    from gtharness.rewards import score_delta
    from gtharness.vecenv import ProcessVecEnv

    from gthrl import envs as genvs

    p = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    for flag in ("--game", "--data-dir", "--rom-dir"):
        p.add_argument(flag, required=True)
    p.add_argument("--num-envs", type=int, required=True)
    p.add_argument("--spin-wait", type=float, required=True)
    p.add_argument("--steps", type=int, required=True, help="agent steps over all environments")
    a = p.parse_args()
    config = genvs.game_config(a.game)
    allowed = np.flatnonzero(genvs.atari_minimal_mask(config))
    protocol = {**genvs.CLEANRL_ATARI, "fire_on_reset": genvs.cleanrl_fire_on_reset(config)}
    factory = functools.partial(genvs.retro_env, a.game, os.path.abspath(a.data_dir), os.path.abspath(a.rom_dir), reward=score_delta, **protocol)
    envs = ProcessVecEnv([factory] * a.num_envs, autoreset_mode="SameStep", copy=False, spin_wait=a.spin_wait)
    rng = np.random.default_rng(1)
    try:
        envs.reset(seed=1)
        for _ in range(64):  # warm-up
            envs.step(rng.choice(allowed, a.num_envs))
        n = a.steps // a.num_envs
        actions = rng.choice(allowed, (n, a.num_envs))
        start = time.perf_counter()
        for i in range(n):
            envs.step(actions[i])
        seconds = time.perf_counter() - start
    finally:
        envs.close()
    print(json.dumps({"game": a.game, "num_envs": a.num_envs, "spin_wait": a.spin_wait, "steps": n * a.num_envs, "seconds": seconds, "sps": n * a.num_envs / seconds}))


if __name__ == "__main__":
    main()
