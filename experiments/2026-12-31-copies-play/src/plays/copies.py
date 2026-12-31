"""The stored copies: found by their hash, loaded, made to play, and their copy number measured again (plan.md, "The copy number, measured again")."""

from __future__ import annotations

import os

import torch
from gthrun import resume
from torch import nn

from boss import progress
from copying import nets, prepare
from copying import plan as recipe

from . import plan


class Refused(RuntimeError):
    """A copy that isn't the plan's."""


def find(copy, runs):
    """The copy's file, held to its hash. ``runs``: {`Copy.run`: that run's folder}."""
    path = os.path.join(runs[copy.run], *copy.path.split("/"))
    if not os.path.exists(path):
        raise Refused("%s: %s isn't there" % (copy.name, path))
    if progress.sha256(path) != copy.sha256:
        raise Refused("%s: %s is another file than the plan's" % (copy.name, path))
    return path


def load(copy, path, hwc, mask, scale):
    """The copy as it was trained (`copying.nets`), on the CPU. ``scale``: `copying.plan.Scale`, the transformer's shape."""
    net = nets.Today(hwc, mask) if copy.kind == plan.TODAY else nets.Told(hwc, mask, scale, False)
    net.load_state_dict(resume.load_ckpt(path)["net"])
    return net.eval()


class Player(nn.Module):
    """A copy with the face `gthrl.evaluate.play_game` asks of a policy. It has no memory and one set of outputs; a transformer is told the game's number, as in its training."""

    def __init__(self, net, number):
        super().__init__()
        self.net, self.number = net, number

    def initial_state(self, n, device):
        return self.net.policy.initial_state(n, device)

    def forward(self, x, state, done, head):
        n = len(x)
        told = torch.full((n,), self.number, dtype=torch.long)
        seen = self.net.squares(x, told) if isinstance(self.net, nets.Told) else x
        return self.net.policy(seen, None, torch.zeros(n), torch.zeros(n, dtype=torch.long))


def closed(net, data, which, game, yardstick):
    """The copy number on the pictures ``which`` of `copying.prepare.Data`: 1 is the teacher, 0 an untrained network."""
    x, p = data.aside(which, [game])[game]
    return recipe.closed(prepare.distance(net, data.columns, x, p, data.device, recipe.number(game), 256), yardstick)


def numbers(copies, runs, data, game, yardstick, scale, log):
    """{name: {"path", "again": its number on the marks' pictures, "judged": on the pictures its stored number was judged on, "stored", "loaded": whether that one came out again}}. A file that is another raises."""
    out = {}
    for c in copies:
        path = find(c, runs)
        net = load(c, path, data.hwc, data.mask, scale)
        judged = closed(net, data, c.judged, game, yardstick)
        out[c.name] = {"path": path, "again": closed(net, data, prepare.MARKS, game, yardstick), "judged": judged, "stored": c.stored, "loaded": abs(judged - c.stored) <= plan.LOAD_TOL}
        log("%s: %.4f on its own pictures, stored %.4f%s; %.4f on the marks' pictures" % (c.name, judged, c.stored, "" if out[c.name]["loaded"] else ": the load check FAILED, it won't play", out[c.name]["again"]))
    return out
