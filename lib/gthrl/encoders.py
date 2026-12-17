"""Pixel encoders: stacked uint8 frames ``[B, C, H, W]`` in, features ``[B, out_dim]`` out.

- ``nature``: the Nature DQN CNN (Mnih et al. 2015) as CleanRL's ppo_atari.py builds it: three
  convolutions and a 512-unit layer, orthogonal init.
- ``impala``: the IMPALA deep residual CNN (Espeholt et al. 2018) as CleanRL's ppo_procgen.py
  builds it: per stage a 3x3 convolution, a 3x3 max-pool with stride 2 and two residual
  blocks, channels (16, 32, 32), then a 256-unit layer.

Both divide by 255 themselves, so rollouts keep uint8 frames (a quarter of float32's memory).
"""

from __future__ import annotations

import math

import torch
from torch import nn

ENCODERS = ("nature", "impala")


def layer_init(layer, std=math.sqrt(2), bias=0.0):
    """CleanRL's init: orthogonal weights with gain ``std``, constant bias."""
    nn.init.orthogonal_(layer.weight, std)
    nn.init.constant_(layer.bias, bias)
    return layer


def _flat_dim(trunk, in_channels, obs_hw):
    with torch.no_grad():
        return int(trunk(torch.zeros(1, in_channels, *obs_hw)).shape[1])


class NatureCNN(nn.Module):
    def __init__(self, in_channels, obs_hw, out_dim=512):
        super().__init__()
        self.trunk = nn.Sequential(
            layer_init(nn.Conv2d(in_channels, 32, 8, stride=4)),
            nn.ReLU(),
            layer_init(nn.Conv2d(32, 64, 4, stride=2)),
            nn.ReLU(),
            layer_init(nn.Conv2d(64, 64, 3, stride=1)),
            nn.ReLU(),
            nn.Flatten(),
        )
        self.head = nn.Sequential(layer_init(nn.Linear(_flat_dim(self.trunk, in_channels, obs_hw), out_dim)), nn.ReLU())
        self.out_dim = out_dim

    def forward(self, x):
        return self.head(self.trunk(x.float() / 255.0))


class _Residual(nn.Module):
    def __init__(self, channels):
        super().__init__()
        self.conv0 = nn.Conv2d(channels, channels, 3, padding=1)
        self.conv1 = nn.Conv2d(channels, channels, 3, padding=1)

    def forward(self, x):
        return x + self.conv1(torch.relu(self.conv0(torch.relu(x))))


class _Stage(nn.Module):
    def __init__(self, in_channels, channels):
        super().__init__()
        self.conv = nn.Conv2d(in_channels, channels, 3, padding=1)
        self.pool = nn.MaxPool2d(3, stride=2, padding=1)
        self.res0 = _Residual(channels)
        self.res1 = _Residual(channels)

    def forward(self, x):
        return self.res1(self.res0(self.pool(self.conv(x))))


class ImpalaCNN(nn.Module):
    def __init__(self, in_channels, obs_hw, channels=(16, 32, 32), out_dim=256):
        super().__init__()
        stages, c = [], in_channels
        for out in channels:
            stages.append(_Stage(c, out))
            c = out
        self.trunk = nn.Sequential(*stages, nn.Flatten(), nn.ReLU())
        self.head = nn.Sequential(layer_init(nn.Linear(_flat_dim(self.trunk, in_channels, obs_hw), out_dim)), nn.ReLU())
        self.out_dim = out_dim
        self.in_update = None  # set by `gthrl.fused.Fused` around the update

    def forward(self, x):
        if self.in_update is not None and torch.is_grad_enabled():
            return self.in_update(x)
        return self.head(self.trunk(x.float() / 255.0))


def make_encoder(kind, *, in_channels, obs_hw):
    """The encoder ``kind`` (one of ENCODERS) for ``in_channels`` stacked channels of
    ``obs_hw`` = (height, width) frames."""
    if kind == "nature":
        return NatureCNN(in_channels, tuple(obs_hw))
    if kind == "impala":
        return ImpalaCNN(in_channels, tuple(obs_hw))
    raise ValueError("encoder must be one of %s, not %r" % (ENCODERS, kind))
