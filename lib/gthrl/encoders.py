"""Pixel encoders: stacked uint8 frames ``[B, C, H, W]`` in, features ``[B, out_dim]`` out.

- ``nature``: the Nature DQN CNN (Mnih et al. 2015) as CleanRL's ppo_atari.py builds it: three
  convolutions and a 512-unit layer, orthogonal init.
- ``impala``: the IMPALA deep residual CNN (Espeholt et al. 2018) as CleanRL's ppo_procgen.py
  builds it: per stage a 3x3 convolution, a 3x3 max-pool with stride 2 and two residual
  blocks, channels (16, 32, 32), then a 256-unit layer.

- `Staged`: an encoder from a list of stages, IMPALA's (`Conv`) and attention blocks over the grid's cells
  (`Attention`, with `Project` and `Norm`), in any order. ``impala`` is `Staged` with three `Conv` stages.

All divide by 255 themselves, so rollouts keep uint8 frames (a quarter of float32's memory).
Each has a `centre`, None as it is made, or a `gthrl.centre.Centre` that also takes a mean picture away.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import torch
import torch.nn.functional as F
from torch import nn

from .centre import scaled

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
        self.centre = None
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
        return self.head(self.trunk(scaled(x, self.centre)))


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


@dataclass(frozen=True)
class Conv:
    """An IMPALA stage: a 3x3 convolution to ``channels``, a 3x3 max-pool with stride 2 and two residual blocks."""

    channels: int


@dataclass(frozen=True)
class Project:
    """A linear layer on each cell, to ``width`` channels."""

    width: int


@dataclass(frozen=True)
class Attention:
    """A pre-norm attention block over the grid's cells (`Block`).

    width: the cells' channels, which the stage before must give (`Project` changes them).
    heads: attention heads; they share ``width`` evenly.
    mlp: the hidden width of the feed-forward part.
    activation: of the feed-forward part, one of ACTIVATIONS.
    norm: of both parts' inputs, one of NORMS.
    position: what is added to the block's input, one of POSITIONS: a learned vector per cell, fixed sines and
        cosines of the cell's row and column, or nothing (attention alone can't tell cells apart by place).
    """

    width: int
    heads: int
    mlp: int
    activation: str
    norm: str
    position: str


@dataclass(frozen=True)
class Norm:
    """Each cell's channels normalized: ``kind`` is one of NORMS."""

    kind: str


ACTIVATIONS = ("gelu", "relu")
NORMS = ("layer", "rms")
POSITIONS = ("learned", "sine", "none")
NORM_EPS = 1e-5
"""Added to the variance (layer) or to the mean square (rms) before the root."""


class Rms(nn.Module):
    """x / sqrt(mean(x^2) + NORM_EPS) times a learned gain per channel, over the last dimension. Written out, so it
    is the same on every device."""

    def __init__(self, width):
        super().__init__()
        self.weight = nn.Parameter(torch.ones(width))

    def forward(self, x):
        return x * torch.rsqrt(x.square().mean(-1, keepdim=True) + NORM_EPS) * self.weight


def make_norm(kind, width):
    if kind not in NORMS:
        raise ValueError("norm must be one of %s, not %r" % (NORMS, kind))
    return nn.LayerNorm(width, eps=NORM_EPS) if kind == "layer" else Rms(width)


def sines(rows, cols, width):
    """[rows * cols, width]: the first half of the channels are sines and cosines of the cell's row, the second half
    of its column, at wavelengths from 2 pi to 10000 * 2 pi cells (Vaswani et al. 2017, for each axis)."""
    if width % 4:
        raise ValueError("sine positions need a width in fours, not %d" % width)
    waves = torch.exp(torch.arange(0, width // 2, 2, dtype=torch.float64) * (-math.log(10000.0) / (width // 2)))
    r, c = torch.meshgrid(torch.arange(rows, dtype=torch.float64), torch.arange(cols, dtype=torch.float64), indexing="ij")
    angles = torch.cat([r.reshape(-1, 1) * waves, c.reshape(-1, 1) * waves], 1)  # [cells, width / 2]
    return torch.stack([angles.sin(), angles.cos()], 2).flatten(1).float()


class Block(nn.Module):
    """``spec`` (an `Attention`) for a grid of ``rows`` x ``cols`` cells: cells [B, rows * cols, width] in and out.

        x = x + position
        x = x + out(attention(qkv(norm(x))))
        x = x + fc1(activation(fc0(norm(x))))

    ``qkv``'s output channels are [queries, keys, values] x heads x the head's width. PyTorch's default
    initialization; learned positions start as normal draws of 0.02."""

    def __init__(self, spec, rows, cols):
        super().__init__()
        w = spec.width
        if spec.heads < 1 or w % spec.heads:
            raise ValueError("width %d doesn't divide into %d heads" % (w, spec.heads))
        if spec.activation not in ACTIVATIONS:
            raise ValueError("activation must be one of %s, not %r" % (ACTIVATIONS, spec.activation))
        if spec.position not in POSITIONS:
            raise ValueError("position must be one of %s, not %r" % (POSITIONS, spec.position))
        self.spec, self.cells = spec, rows * cols
        self.n0, self.qkv, self.out = make_norm(spec.norm, w), nn.Linear(w, 3 * w), nn.Linear(w, w)
        self.n1, self.fc0, self.fc1 = make_norm(spec.norm, w), nn.Linear(w, spec.mlp), nn.Linear(spec.mlp, w)
        if spec.position == "learned":
            self.where = nn.Parameter(0.02 * torch.randn(self.cells, w))
        elif spec.position == "sine":
            self.register_buffer("where", sines(rows, cols, w), persistent=False)
        else:
            self.where = None

    def placed(self, x):
        return x if self.where is None else x + self.where

    def activation(self, x):
        return F.gelu(x) if self.spec.activation == "gelu" else torch.relu(x)

    def attended(self, x):
        """The block after `placed`: `gthrl.attention.Kernels` does the same with attention in our kernels."""
        b, n, w = x.shape
        heads = self.spec.heads
        q, k, v = self.qkv(self.n0(x)).view(b, n, 3, heads, w // heads).permute(2, 0, 3, 1, 4)
        x = x + self.out(F.scaled_dot_product_attention(q, k, v).transpose(1, 2).reshape(b, n, w))
        return x + self.fc1(self.activation(self.fc0(self.n1(x))))

    def forward(self, x):
        return self.attended(self.placed(x))


class _Cells(nn.Module):
    """[B, C, H, W] -> [B, H * W, C]: a grid as the cells that `Block`, `Project` and `Norm` work on."""

    def forward(self, x):
        return x.flatten(2).transpose(1, 2)


class _Grid(nn.Module):
    """[B, rows * cols, C] -> [B, C, rows, cols]."""

    def __init__(self, rows, cols):
        super().__init__()
        self.rows, self.cols = rows, cols

    def forward(self, x):
        return x.transpose(1, 2).reshape(x.shape[0], x.shape[2], self.rows, self.cols)


class Staged(nn.Module):
    """An encoder from a list of stages: `Conv`, `Project`, `Attention` and `Norm`, in any order. Then, as IMPALA's,
    everything flattened, a ReLU, a linear layer to ``out_dim`` and a ReLU.

    A `Conv` stage works on a grid [B, C, H, W] and halves it (rounding up); the others work on its cells
    [B, H * W, C] and keep their number. Where the kind changes, `trunk` has a `_Cells` or a `_Grid` in between,
    which have no parameters. With `Conv` stages only, the modules, their names and the order of the random draws
    are `ImpalaCNN`'s of before the stages existed, so its checkpoints load and a seed gives the same weights."""

    def __init__(self, in_channels, obs_hw, *, stages, out_dim):
        super().__init__()
        if not stages:
            raise ValueError("stages is empty: an encoder needs at least one")
        modules, c, (h, w), cells = [], in_channels, obs_hw, False
        for spec in stages:
            if isinstance(spec, Conv) == cells:
                modules.append(_Grid(h, w) if cells else _Cells())
                cells = not cells
            if isinstance(spec, Conv):
                modules.append(_Stage(c, spec.channels))
                c, h, w = spec.channels, -(-h // 2), -(-w // 2)
            elif isinstance(spec, Project):
                modules.append(nn.Linear(c, spec.width))
                c = spec.width
            elif isinstance(spec, Attention):
                if spec.width != c:
                    raise ValueError("an attention block of width %d after a stage with %d channels: put Project(%d) before it" % (spec.width, c, spec.width))
                modules.append(Block(spec, h, w))
            elif isinstance(spec, Norm):
                modules.append(make_norm(spec.kind, c))
            else:
                raise ValueError("a stage must be a Conv, Project, Attention or Norm, not %r" % (spec,))
        self.stages = tuple(stages)
        self.trunk = nn.Sequential(*modules, nn.Flatten(), nn.ReLU())
        self.head = nn.Sequential(layer_init(nn.Linear(_flat_dim(self.trunk, in_channels, obs_hw), out_dim)), nn.ReLU())
        self.out_dim = out_dim
        self.centre = None
        self.in_update = None  # set by `gthrl.fused.Fused` around the update

    def forward(self, x):
        if self.in_update is not None and torch.is_grad_enabled():
            return self.in_update(x)
        return self.head(self.trunk(scaled(x, self.centre)))


class ImpalaCNN(Staged):
    def __init__(self, in_channels, obs_hw, channels=(16, 32, 32), out_dim=256):
        super().__init__(in_channels, obs_hw, stages=[Conv(c) for c in channels], out_dim=out_dim)


def make_encoder(kind, *, in_channels, obs_hw):
    """The encoder ``kind`` (one of ENCODERS) for ``in_channels`` stacked channels of
    ``obs_hw`` = (height, width) frames."""
    if kind == "nature":
        return NatureCNN(in_channels, tuple(obs_hw))
    if kind == "impala":
        return ImpalaCNN(in_channels, tuple(obs_hw))
    raise ValueError("encoder must be one of %s, not %r" % (ENCODERS, kind))
