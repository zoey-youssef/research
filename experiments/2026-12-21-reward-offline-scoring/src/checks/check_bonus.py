"""The two networks, the sound events and the kinds of step."""

import os
import tempfile

import numpy as np
import torch

from checks.tables import GAME, table
from scoring import bonus, steps

KIND = "behaviour, hand-worked"
WHAT = "both networks give a frame seen often less than a new one, a resumed fit equals an unbroken one, and steps get the kind the plan says"


def scene(kind, n, rng):
    """Noisy frames of one of two patterns; kind 0 always comes with sound event 3."""
    y, x = np.mgrid[:84, :84]
    base = (x if kind == 0 else y) * 2 % 160
    return {
        "frames": np.clip(base + rng.normal(0, 8, (n, 84, 84)), 0, 255).astype(np.uint8), "buttons": rng.integers(0, 2, n),
        "events": np.full(n, 3) if kind == 0 else rng.integers(4, 32, n),
    }


def run(smoke):
    rng = np.random.default_rng(0)
    games = {"g%d" % i: scene(0, 200, rng) for i in range(6 if smoke else 12)}
    new = scene(1, 100, rng)
    scale = bonus.pixel_scale(g["frames"] for g in games.values())
    names = list(games)
    said = []
    for kind in bonus.MODELS:
        with tempfile.TemporaryDirectory() as d:
            whole, model = bonus.fit(kind, 1, scale, names, games.get, os.path.join(d, "a"))

            class Kill(Exception):
                pass

            def kill(name):
                if name == names[2]:
                    raise Kill

            try:
                bonus.fit(kind, 1, scale, names, games.get, os.path.join(d, "b"), after_game=kill)
                raise AssertionError("not stopped")
            except Kill:
                pass
            torch.manual_seed(99)
            again, resumed = bonus.fit(kind, 1, scale, names, games.get, os.path.join(d, "b"))
        assert all(np.array_equal(whole[n], again[n]) for n in names) and list(whole) == list(again)
        old, fresh = bonus.play_through(model, games["g0"], learn=False)[1:], bonus.play_through(model, new, learn=False)[1:]
        assert np.array_equal(bonus.play_through(resumed, new, learn=False)[1:], fresh)
        assert whole["g0"][0] == 0 and np.median(old) < 0.5 * np.median(fresh), (kind, np.median(old), np.median(fresh))
        assert whole[names[-1]][1:].mean() < whole["g0"][1:].mean()
        said.append("%s %.2g seen, %.2g new" % (kind, np.median(old), np.median(fresh)))
    events()
    kinds()
    return "; ".join(said)


def events():
    """Tones an octave apart become events of their own; silence is an event too."""
    rate = 48024.9
    f = bonus.mel_filters(rate)
    assert f.shape == (bonus.BANDS, bonus.FFT // 2 + 1) and (f >= 0).all() and (f.sum(1) > 0).all()
    rng = np.random.default_rng(0)
    t = np.arange(3240) / rate
    clips, truth = [], []
    for k, hz in enumerate((0, 200, 400, 800, 1600, 3200)):
        for _ in range(30):
            s = 8000 * np.sin(2 * np.pi * (hz * t + rng.random())) * (hz > 0) + rng.normal(0, 5, len(t))
            clips.append(bonus.spectrum(np.repeat(s.astype(np.int16)[:, None], 2, 1), f))
            truth.append(k)
    e = bonus.Events.fit(clips, rng, k=6)
    got = e.of(clips)
    assert len(set(zip(truth, got))) == 6 and len(set(got)) == 6
    assert (bonus.spectrum(np.zeros((0, 2), np.int16), f) == 0).all()


def kinds():
    """At 5 steps a second: 25 steps of music change, 10 after a bomb."""
    n = 700
    rows = [{} for _ in range(n)]
    held = [0] * n
    rows[100] = {"bombs": 1, "score": 500}
    held[100] = GAME.bomb_button
    rows[150] = {"bombs": 0}  # touched an enemy: no button, no bomb
    rows[180] = {"score": 5500}
    rows[181] = {"score": 5600}
    rows[200] = {"boss": 1}
    rows[300] = {"playing": 0}
    rows[320] = {"playing": 1, "stage": 1, "boss": 0, "bombs": 2}
    rows[500] = {"bombs": 1}
    held[499] = GAME.bomb_button  # pressed at the end of the step before
    rows[600] = {"score": 9999}
    rows[699] = {"lives": 0}
    t = table(rows, buttons=held)
    (credit,) = steps.credits(t, 3)
    got = bonus.step_kinds(t, credit, GAME, 4000)
    want = np.full(n, "", dtype="<U9")
    want[1:300] = "plain"
    want[320:] = "new"
    want[1:26] = want[200:225] = want[320:345] = "music"
    want[100:110] = "bomb"
    want[180] = "explosion"
    want[500:510] = want[600] = ""
    assert (got == want).all(), [(i, g, w) for i, (g, w) in enumerate(zip(got, want)) if g != w][:5]
    assert bonus.big_scores([(t, credit, 1)]) == 5000
