"""An attention block's forward and backward in the update with kernels of our own (README.md, "The attention
block's kernels"; attention.cu). PyTorch runs a block as some dozens of kernels, each a pass over all the cells.
Here a layer's steps are one kernel (`_Dense`: the norm or activation of its input, the product, the bias and the
sum with the block's input), and attention keeps a head's keys and values in shared memory and never stores the
cells x cells table of weights: the backward computes them again (`_Attention`).

The arithmetic is fp32; the results differ from PyTorch's by rounding only, and two passes over the same data give
the same bits. CUDA only. `gthrl.fused.Fused` uses these for the blocks of an `encoders.Staged`.

NOT YET RUN ON A CARD: checked so far on the CPU only (README.md says how)."""

from __future__ import annotations

import math

import torch
import torch.nn.functional as F
from torch.autograd.function import once_differentiable

from . import nvrtc
from .encoders import NORM_EPS, Block

PARTS = ("dense", "attend")
"""What of a block our kernels can compute: its four linear layers with what surrounds them, and attention itself.
`Kernels` takes the ones to use, the rest stays PyTorch's: for measuring one against the other."""

INPUTS = {"none": 0, "gelu": 1, "relu": 2, "layer": 3, "rms": 4}
"""attention.cu's F: what a layer does to its input before the product."""
TILE = 32
"""Cells a block of the dense kernels (attention.cu's TT). A multiple of a warp's 32 threads, so that a warp reads
each weight once. The norms' gain and shift gradients are summed in these blocks, so it is the same on every card."""
CONSTANT_FLOATS = 65536 // 4
"""A CUDA program has 64 KB of constant memory, where the dense kernels keep their weights: a layer with more runs as
several launches, each over a range of its outputs."""
MAX_THREADS = 1024
"""Threads a block on every CUDA card."""


def _per_thread(outputs):
    """How many of ``outputs`` (in fours) a thread of a product takes."""
    return next(n for n in (16, 8, 4) if outputs % n == 0)


def _range(outputs, fits, what):
    """The largest number of a layer's ``outputs`` that one launch can take: an even share of them, in fours."""
    for launches in range(1, outputs // 4 + 1):
        if outputs % launches == 0 and (outputs // launches) % 4 == 0 and fits(outputs // launches):
            return outputs // launches
    raise RuntimeError('the attention kernels can\'t run here: %s. encoder_kernels="torch" can' % what)


def _name(kind, cells, *numbers):
    return "%s_%d_%s" % (kind, cells, "_".join(str(n) for n in numbers))


_made = {}


def _kernel(name, defines, **sizes):
    """A kernel of attention.cu, compiled once a process: layers of the same sizes share it, since each launch
    brings its own weights."""
    if name not in _made:
        limit = nvrtc.shared_per_block()
        if sizes["shared"] > limit:
            raise RuntimeError('the attention kernels can\'t run here: %s needs %d bytes of shared memory a block, this card allows %d. encoder_kernels="torch" can' % (name, sizes["shared"], limit))
        _made[name] = nvrtc.Kernel(nvrtc.source("attention.cu"), name, {**defines, "NAME": name, "TT": TILE, "EPS": "%rf" % NORM_EPS}, file="attention.cu", **sizes)
    return _made[name]


def _fitting(make):
    """``make(most)``: a kernel laid out for at most ``most`` threads a block. A kernel's own limit can be below
    the card's (`nvrtc.TooManyThreads`), and is known only once it is compiled: then it is laid out again for that."""
    most = MAX_THREADS
    while True:
        try:
            return make(most)
        except nvrtc.TooManyThreads as e:
            if e.most >= most:
                raise
            most = e.most


def _null(like):
    return torch.empty(0, device=like.device)  # a null pointer


def _whole(t):
    """``t`` as the kernels read it: fp32, contiguous, at a multiple of 16 bytes."""
    t = t.detach().contiguous()
    return t.clone() if t.data_ptr() % 16 else t


class _Product:
    """``out = bias + weight @ f(x)``, plus a skip: attention.cu's `dense`, for ``ci`` channels to ``co`` over
    ``cells`` cells a sample."""

    def __init__(self, cells, ci, co, f):
        self.cells, self.ci, self.co = cells, ci, co

        def make(most):
            self.range = _range(co, lambda c: ci * c <= CONSTANT_FLOATS and TILE * c // _per_thread(c) <= most, "a layer of %d to %d has no range of outputs that fits" % (ci, co))
            ot = _per_thread(self.range)
            defines = {"KERNEL_DENSE": 1, "CELLS": cells, "CI": ci, "CO": self.range, "CT": co, "OT": ot, "F": INPUTS[f]}
            return _kernel(_name("dense", cells, ci, co, self.range, INPUTS[f]), defines, blocks=nvrtc.up(cells, TILE), threads=TILE * self.range // ot, shared=16 * (TILE * ci // 4))

        self.kernel = _fitting(make)

    def __call__(self, x, weight, bias, gain, shift, skip):
        """``weight`` [co, ci]; ``bias``, ``gain``, ``shift`` and ``skip`` may be null."""
        n = len(x)
        out = torch.empty((n, self.cells, self.co), device=x.device)
        for o0 in range(0, self.co, self.range):
            self.kernel.use_constants("weights", weight[o0 : o0 + self.range].reshape(self.range, self.ci // 4, 4).permute(1, 0, 2).contiguous())
            self.kernel(n, x, gain, shift, bias, skip, out, o0)
        return out


class _Dense:
    """One linear layer of a block with what our kernels do around it: ``f`` to its input (a key of `INPUTS`), the
    product, the bias, and a skip. Forward, and the three gradients."""

    def __init__(self, cells, ci, co, f):
        self.cells, self.ci, self.co, self.f = cells, ci, co, f
        self.blocks = nvrtc.up(cells, TILE)
        self.forward = _Product(cells, ci, co, f)

        def make(most):  # the weights' gradient: a thread takes 4 x 4 of them, a launch a range of the outputs
            self.sum_range = _range(co, lambda c: (ci // 4) * (c // 4) <= most, "a layer of %d inputs has too many for one block's threads" % ci)
            defines = {"KERNEL_DENSE_WEIGHTS": 1, "CELLS": cells, "CI": ci, "CO": self.sum_range, "CT": co, "F": INPUTS[f]}
            return _kernel(_name("dense_weights", cells, ci, co, self.sum_range, INPUTS[f]), defines, blocks=1, threads=(ci // 4) * (self.sum_range // 4), shared=16 * (TILE * (ci + self.sum_range) // 4))

        self.weights = _fitting(make)
        # The input's gradient: the transposed product in the same kernel where its weights fit, else before it.
        ot = _per_thread(ci)
        self.matvec = co * ci <= CONSTANT_FLOATS and TILE * ci // ot <= MAX_THREADS
        self.transposed = None if self.matvec else _Product(cells, co, ci, "none")
        defines = {"KERNEL_DENSE_BACK": 1, "CELLS": cells, "CI": co, "CO": ci, "OT": ot, "F": INPUTS[f], "MATVEC": int(self.matvec), "BLOCKS": self.blocks}
        threads = TILE * ci // ot if self.matvec else 4 * TILE
        shared = 16 * (2 * TILE * ci // 4 + (TILE * co // 4 if self.matvec else 0))
        self.back = _kernel(_name("dense_back", cells, ci, co, INPUTS[f], int(self.matvec)), defines, blocks=self.blocks, threads=threads, shared=shared)

    def sums(self, x, gain, shift, dy):
        """(the weights' gradient, the bias's) from the output's ``dy``."""
        n = len(x)
        part = torch.empty((n, self.co * self.ci + self.co), device=x.device)
        for o0 in range(0, self.co, self.sum_range):
            self.weights(n, x, gain, shift, dy, part, o0)
        total = part.sum(0)
        return total[: self.co * self.ci].reshape(self.co, self.ci), total[self.co * self.ci :].clone()

    def input(self, dy, weight, x, gain):
        """(the input's gradient, the gain's, the shift's) from the output's ``dy``; the last two None where the
        layer has none."""
        n, none = len(dy), _null(dy)
        out = torch.empty((n, self.cells, self.ci), device=dy.device)
        norm = self.f in ("layer", "rms")
        part = torch.empty((n * self.blocks, self.ci * (2 if self.f == "layer" else 1)), device=dy.device) if norm else none
        if self.matvec:
            self.back.use_constants("weights", weight.reshape(self.co // 4, 4, self.ci).permute(0, 2, 1).contiguous())
        else:
            dy = self.transposed(dy, weight.t(), none, none, none, none)
        self.back(n, dy, x, gain, none, out, part)
        if not norm:
            return out, None, None
        total = part.sum(0)
        return out, total[: self.ci].clone(), total[self.ci :].clone() if self.f == "layer" else None


class _Linear(torch.autograd.Function):
    """``layer`` (a `_Dense`) of ``x`` [N, cells, ci], plus ``skip`` where it isn't None. ``gain`` and ``shift`` are the
    layer's norm's, or None."""

    @staticmethod
    def forward(ctx, x, skip, weight, bias, gain, shift, layer):
        none = _null(x)
        x = _whole(x)
        ctx.layer, ctx.norms, ctx.skipped = layer, (gain is not None, shift is not None), skip is not None
        ctx.save_for_backward(x, weight, *(t for t in (gain, shift) if t is not None))
        return layer.forward(x, weight, bias, none if gain is None else gain, none if shift is None else shift, none if skip is None else _whole(skip))

    @staticmethod
    @once_differentiable
    def backward(ctx, g):
        x, weight, *norms = ctx.saved_tensors
        none, norms = _null(g), iter(norms)
        gain, shift = (next(norms) if has else none for has in ctx.norms)
        g = _whole(g)
        d_weight, d_bias = ctx.layer.sums(x, gain, shift, g)
        d_x, d_gain, d_shift = ctx.layer.input(g, weight, x, gain)
        return d_x, g if ctx.skipped else None, d_weight, d_bias, d_gain, d_shift, None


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
    gives what the block gives, but for rounding. Raises where they can't run.

    parts: which of `PARTS` our kernels compute; the rest is PyTorch's, as in `Block.attended`."""

    def __init__(self, block, device, *, parts):
        if torch.device(device).type != "cuda":
            raise ValueError("the attention kernels are for CUDA, not %s" % device)
        if not isinstance(block, Block):
            raise ValueError("the attention kernels are for an encoders.Block, not %s" % type(block).__name__)
        if not parts or set(parts) - set(PARTS):
            raise ValueError("parts must be some of %s, not %r" % (PARTS, parts))
        self.block, self.parts = block, tuple(parts)
        s, cells = block.spec, block.cells
        for ci, co in ((s.width, 3 * s.width), (s.width, s.mlp)):  # before anything is compiled
            if ci % 4 or co % 4:
                raise ValueError("the attention kernels need channels in fours, not %d to %d" % (ci, co))
        if (s.width // s.heads) % 4:
            raise ValueError("the attention kernels need a head's channels in fours, not %d" % (s.width // s.heads))
        if "dense" in parts:
            self.qkv, self.out = _Dense(cells, s.width, 3 * s.width, s.norm), _Dense(cells, s.width, s.width, "none")
            self.fc0, self.fc1 = _Dense(cells, s.width, s.mlp, s.norm), _Dense(cells, s.mlp, s.width, s.activation)
        if "attend" in parts:
            self.attention = _Attention(cells, s.heads, s.width // s.heads)

    def attended(self, x):
        """`Block.attended` of ``x`` [N, cells, width]."""
        b, s = self.block, self.block.spec
        if x.dtype != torch.float32 or tuple(x.shape[1:]) != (b.cells, s.width):
            raise ValueError("the attention kernels were made for float32 cells %s, not %s %s" % ((b.cells, s.width), x.dtype, tuple(x.shape[1:])))
        ours = "dense" in self.parts

        def shift(norm):
            return getattr(norm, "bias", None)

        qkv = _Linear.apply(x, None, b.qkv.weight, b.qkv.bias, b.n0.weight, shift(b.n0), self.qkv) if ours else b.qkv(b.n0(x))
        if "attend" in self.parts:
            a = _Attend.apply(qkv, self.attention)
        else:
            n, cells, w = x.shape
            q, k, v = qkv.view(n, cells, 3, s.heads, w // s.heads).permute(2, 0, 3, 1, 4)
            a = F.scaled_dot_product_attention(q, k, v).transpose(1, 2).reshape(n, cells, w)
        if not ours:
            x = x + b.out(a)
            return x + b.fc1(b.activation(b.fc0(b.n1(x))))
        x = _Linear.apply(a, x, b.out.weight, b.out.bias, None, None, self.out)
        u = _Linear.apply(x, None, b.fc0.weight, b.fc0.bias, b.n1.weight, shift(b.n1), self.fc0)
        return _Linear.apply(u, x, b.fc1.weight, b.fc1.bias, None, None, self.fc1)

    def __call__(self, x):
        return self.attended(self.block.placed(x))
