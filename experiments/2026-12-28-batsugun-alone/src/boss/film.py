"""The video of a test game (plan.md, "What is measured"), for Zoey's chat only: never on the page and never in git, since it shows the game's pictures. The game is played again from its stored decisions
and seed while the harness records it, and must end as it did. Torch-free."""

from __future__ import annotations

import os
import tempfile

import numpy as np

FPS, CRF = 30, 23


class Differs(Exception):
    """The game didn't go as it was stored."""


def median(games):
    """The game in the middle by new ground, the lower one of two; of equal ones the lower seed."""
    return sorted(games, key=lambda g: (g["distance"], g["seed"]))[(len(games) - 1) // 2]


def make(job):
    """``job``: {"spec", "arm", "seed", "trace": the game's file, "ended": {"score", "frames", "distance"}, "out": the video's file}. Returns `gthrl.clips.write_clip`'s dict."""
    from gtharness.record import Record
    from gthrl import clips

    from . import env, pay, reward, settings

    spec, folder = job["spec"], os.path.dirname(job["out"])
    os.makedirs(folder, exist_ok=True)
    with np.load(job["trace"]) as z:
        decisions = z["decisions"].tolist()
    with tempfile.TemporaryDirectory(dir=folder) as tmp:
        inner = env.base(spec, record=Record(directory=tmp, recorder="policy", player="batsugun-alone", license="CC-BY-NC-4.0", checks_every=600))
        e = env.Training(inner, spec.about, settings.ARMS[job["arm"]], reward.weights(), env.holds(spec, settings.SHOT_SLOT), env.holds(spec, settings.BOMB_SLOT), getattr(pay, settings.RULES))
        try:
            e.reset(seed=job["seed"])
            far = 0
            for a in decisions:
                _, _, _, _, info = e.step(a)
                far += info["reward_terms"].get("scroll", 0)
            ended = {"score": int(e.counter.row["score"]), "frames": e.frame - e.began, "distance": far}
        finally:
            e.close()
        if ended != job["ended"]:
            raise Differs("seed %d ends at %s, not at %s" % (job["seed"], ended, job["ended"]))
        (recording,) = [os.path.join(tmp, f) for f in os.listdir(tmp) if f.endswith(".gthrec")]
        return clips.write_game_clip(recording, job["out"], data_dir=spec.data_dir, rom_dir=spec.rom_dir, fps=FPS, last_seconds=86_400, crf=CRF)
