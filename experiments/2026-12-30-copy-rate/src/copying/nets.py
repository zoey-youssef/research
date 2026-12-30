"""The networks (plan.md, "Networks"): today's, and the transformer that is told its game, both with today's layers for the buttons and the critic on top."""

from __future__ import annotations

import torch
from gthrl.policy import ActorCritic, Head
from gthrl.squares import Squares
from torch import nn

from boss import model, settings

from . import plan


class Given(nn.Identity):
    """An encoder's place in `ActorCritic`, for features that are there already."""

    def __init__(self, width):
        super().__init__()
        self.out_dim = width


def on_top(policy, x):
    """The policy's logits. It has no memory and one set of outputs, so the state, the episodes' beginnings and its own game number say nothing."""
    n = len(x)
    return policy(x, None, torch.zeros(n, device=x.device), torch.zeros(n, dtype=torch.long, device=x.device))[0]


class Today(nn.Module):
    """The stored runs' network. It isn't told the game."""

    def __init__(self, hwc, mask):
        super().__init__()
        self.policy = model.make_policy(hwc, mask, "copy")

    def forward(self, x, game, scale_game=None):
        return on_top(self.policy, x)


class Told(nn.Module):
    """`gthrl.squares.Squares`, told by ``game``; ``scale_game`` gives its scales and shifts another game."""

    def __init__(self, hwc, mask, scale, own):
        super().__init__()
        h, w, c = hwc
        self.squares = Squares(settings.PICTURES * c, (h, w), square=scale.square, width=scale.width, blocks=scale.blocks, head_width=scale.head_width, games=len(plan.GAMES), own_vectors=own)
        self.policy = ActorCritic(Given(scale.width), recurrent_hidden=None, heads=[Head.of("copy", mask)], core_norm=False)

    def forward(self, x, game, scale_game=None):
        return on_top(self.policy, self.squares(x, game, scale_game=scale_game))


def make(name, hwc, mask, scale, seed):
    """The untrained network ``name`` of `plan.NETWORKS`, on the CPU; the same for the same ``seed``."""
    about = plan.NETWORKS[name]
    torch.manual_seed(seed)
    return Today(hwc, mask) if about.kind == "today" else Told(hwc, mask, scale, about.own)
