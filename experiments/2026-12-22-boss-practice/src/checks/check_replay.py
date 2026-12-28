"""Which step's sound, frame and buttons a replay stores, and which of them each network is given."""

import os
import tempfile

import numpy as np
import torch

from checks.tables import GAME
from scoring import bonus, cores, toy

KIND = "hand-worked"
WHAT = "a bomb on one step is in that step's row of the spectra, frames and buttons, each network gets the frame and event of the right step, and a set value is read back a whole step later"
AT, STEPS = 6, 20


def run(smoke):
    replayed()
    read_back()
    given()
    return "a bomb on step %d of %d; 9 steps through both networks" % (AT, STEPS)


def replayed():
    """The toy's bomb flashes for 20 frames from the first frame of its step: the picture is bright
    at the end of 5 steps, and a 5 kHz tone sounds in 6 (from the second frame to the 21st)."""
    core = toy.ToyCore(seed=3)
    start, skip = core.serialize(), GAME.frameskip
    masks, ends = [0] * (2 + skip), [2, 2 + skip]
    for step in range(1, STEPS + 1):
        masks += [toy.BOMB if step == AT else 0] * skip
        ends.append(len(masks))
    core.run_inputs([(m, 1) for m in masks])
    with tempfile.TemporaryDirectory() as d:
        path = os.path.join(d, "game")
        toy.save(path, core, start, masks, ends)
        got = cores.replay(cores.Harness(GAME, {}), path, frames=True, audio=True)
    table = got["table"]
    assert len(table) == len(got["frames"]) == len(got["spectra"]) == STEPS + 1
    assert np.flatnonzero(table.buttons).tolist() == [AT] and np.flatnonzero(np.diff(table["bombs"]) < 0).tolist() == [AT - 1]
    assert np.flatnonzero(got["frames"].reshape(STEPS + 1, -1).min(1) >= 200).tolist() == list(range(AT, AT + 5))
    high = bonus.mel_filters(toy.RATE)[:, int(round(5000 * bonus.FFT / toy.RATE))].argmax()
    loud = got["spectra"][:, high]
    hot = np.flatnonzero(loud > (loud.min() + loud.max()) / 2).tolist()
    assert hot == list(range(AT, AT + 6)), (hot, loud.round(2).tolist())


def read_back():
    """A value set is read again after a whole step: the toy's power rises on that step's second
    frame when the stage has 2 more to go to a pick-up."""
    for at, stays in ((43, False), (0, True)):
        core = toy.ToyCore(audio=False)
        core["flash"], core["at"] = 200, at  # nothing hits the ship during a flash
        assert cores.poke(core, GAME, {"power": 0, "lives": 1}) == stays, at
        assert (core["power"], core["lives"], core["at"]) == (0, 1, at), "the step wasn't undone"


def given():
    """Networks that say what they were given: the bonus of row t is about step t, so novelty gets
    the frame the step ends on, and sound the frame before it with the step's buttons and event."""
    n = 10
    game = {
        "frames": np.repeat(np.arange(n, dtype=np.uint8) * 10, 84 * 84).reshape(n, 84, 84),
        "buttons": 1 << np.arange(n), "events": np.arange(n) * 3 + 1,
    }
    scale = np.zeros((84, 84), np.float32), np.full((84, 84), 100, np.float32)
    seen = []

    novelty = bonus.Novelty(0, *scale)
    novelty.net, novelty.target = (lambda x: x.flatten(1)), (lambda x: torch.zeros(len(x), 84 * 84))
    got = bonus.play_through(novelty, game, learn=False)
    assert got[0] == 0 and np.allclose(got[1:], (np.arange(1, n) / 10) ** 2, atol=1e-6), got

    sound = bonus.SoundSurprise(0, *scale)
    logits = torch.arange(bonus.EVENTS, dtype=torch.float32)

    def head(x):
        seen.append(x.clone())
        return logits.expand(len(x), -1)

    sound.trunk, sound.head = (lambda x: x.flatten(1)[:, :1]), head
    got = bonus.play_through(sound, game, learn=False)
    events = float(torch.logsumexp(logits, 0)) - got[1:]
    assert got[0] == 0 and np.allclose(events, game["events"][1:], atol=1e-4), events
    (x,) = seen
    assert np.allclose(x[:, 0].numpy(), np.arange(n - 1) / 10), x[:, 0]
    assert x[:, 1:].argmax(1).tolist() == list(range(1, n)) and (x[:, 1:].sum(1) == 1).all()
