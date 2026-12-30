"""Attention itself in the update with kernels of our own (README.md, "The attention block's kernels";
attention.cu): the scores, their softmax and the weighted sum of the values for one head of one sample in a block of
threads, with the head's keys and values in shared memory. The cells x cells table of weights is never stored: the
backward computes it again. The rest of a block (its norms, linear layers and activation) stays PyTorch's: kernels
of ours for those lost to cuBLAS when measured.

The arithmetic is fp32; the results differ from PyTorch's by rounding only, and two passes over the same data give
the same bits. CUDA only. `gthrl.fused.Fused` uses these for the blocks of an `encoders.Staged`."""

from __future__ import annotations

import math

import torch
from torch.autograd.function import once_differentiable

from . import nvrtc
from .encoders import Block

MAX_THREADS = 1024
"""Threads a block on every CUDA card."""


def _name(kind, cells, *numbers):
    return "%s_%d_%s" % (kind, cells, "_".join(str(n) for n in numbers))


_made = {}


def _kernel(name, defines, **sizes):
    """A kernel of attention.cu, compiled once a process: blocks of the same sizes share it."""
    if name not in _made:
        limit = nvrtc.shared_per_block()
        if sizes["shared"] > limit:
            raise RuntimeError('the attention kernels can\'t run here: %s needs %d bytes of shared memory a block, this card allows %d. encoder_kernels="torch" can' % (name, sizes["shared"], limit))
        _made[name] = nvrtc.Kernel(nvrtc.source("attention.cu"), name, {**defines, "NAME": name}, file="attention.cu", **sizes)
    return _made[name]


def _whole(t):
    """``t`` as the kernels read it: fp32, contiguous, at a multiple of 16 bytes."""
    t = t.detach().contiguous()
    return t.clone() if t.data_ptr() % 16 else t


class _Attention:
    """attention.cu's `attend` and `attend_back` for ``heads`` heads of ``d`` channels over ``cells`` cells."""

    def __init__(self, cells, heads, d):
        self.cells, self.width = cells, heads * d
        defines = {"CELLS": cells, "HEADS": heads, "D": d, "SCALE": "%rf" % (1.0 / math.sqrt(d))}
        threads = min(nvrtc.up(cells, 32) * 32, MAX_THREADS)
        self.forward = _kernel(_name("attend", cells, heads, d), {**defines, "KERNEL_ATTEND": 1}, blocks=heads, threads=threads, shared=16 * (2 * cells * d // 4))
        self.back = _kernel(_name("attend_back", cells, heads, d), {**defines, "KERNEL_ATTEND_BACK": 1}, blocks=heads, threads=threads, shared=16 * (4 * cells * d // 4 + nvrtc.up(3 * cells, 4)))


class _Attend(torch.autograd.Function):
    """``qkv`` [N, cells, 3 * width], as `encoders.Block.qkv` gives it -> attention's output [N, cells, width]."""

    @staticmethod
    def forward(ctx, qkv, kernels):
        qkv = _whole(qkv)
        out = torch.empty((len(qkv), kernels.cells, kernels.width), device=qkv.device)
        kernels.forward(len(qkv), qkv, out)
        ctx.kernels = kernels
        ctx.save_for_backward(qkv, out)
        return out

    @staticmethod
    @once_differentiable
    def backward(ctx, g):
        qkv, out = ctx.saved_tensors
        d = torch.empty_like(qkv)
        ctx.kernels.back(len(qkv), qkv, out, _whole(g), d)
        return d, None


class Kernels:
    """The kernels for ``block`` (an `encoders.Block`), compiled here (seconds). Calling it with the block's input
    gives what the block gives, but for rounding. Raises where they can't run."""

    def __init__(self, block, device):
        if torch.device(device).type != "cuda":
            raise ValueError("the attention kernels are for CUDA, not %s" % device)
        if not isinstance(block, Block):
            raise ValueError("the attention kernels are for an encoders.Block, not %s" % type(block).__name__)
        self.block = block
        s = block.spec
        if (s.width // s.heads) % 4:
            raise ValueError("the attention kernels need a head's channels in fours, not %d" % (s.width // s.heads))
        self.attention = _Attention(block.cells, s.heads, s.width // s.heads)

    def attended(self, x):
        """`Block.attended` of ``x`` [N, cells, width]."""
        b, s = self.block, self.block.spec
        if x.dtype != torch.float32 or tuple(x.shape[1:]) != (b.cells, s.width):
            raise ValueError("the attention kernels were made for float32 cells %s, not %s %s" % ((b.cells, s.width), x.dtype, tuple(x.shape[1:])))
        x = x + b.out(_Attend.apply(b.qkv(b.n0(x)), self.attention))
        return x + b.fc1(b.activation(b.fc0(b.n1(x))))

    def __call__(self, x):
        return self.attended(self.block.placed(x))
