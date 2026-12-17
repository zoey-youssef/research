"""The IMPALA encoder's forward and backward in the update with kernels of our own (README.md, "The encoder's
kernels"; fused.cu). PyTorch runs each small step over whole feature maps as its own kernel: convolution, bias,
ReLU, pooling, residual sum, and the same again backward. Here one kernel does a layer's steps together, and the
backward of the pooling's convolution visits only the pixels the pooling chose.

The arithmetic is fp32 throughout, as PyTorch's without TF32; the results differ from it by rounding only, and
two passes over the same data give the same bits. CUDA only. Acting keeps PyTorch's kernels."""

from __future__ import annotations

import contextlib
import os

import torch
from torch.autograd.function import once_differentiable

from . import nvrtc
from .encoders import ImpalaCNN

KERNELS = ("torch", "fused")
"""What a trainer's ``encoder_kernels`` may be."""

# (TH, TW) of each kernel by stage: the fastest first on an RTX 3080 with Gunbird's frames and 512 images, then smaller
# ones for a card with less shared memory. They change the speed, not the results.
TILES = {
    ("entry", 1): ((8, 7), (4, 7)),
    ("entry", 2): ((8, 14), (5, 14), (4, 7), (2, 7)),
    ("entry", 3): ((5, 14), (4, 7), (2, 7)),
    ("entry_input", 2): ((16, 14), (10, 14)),
    ("entry_input", 3): ((8, 28), (8, 14)),
    ("conv", 1): ((20, 14), (16, 14)),
    ("conv", 2): ((20, 7), (10, 7)),
    ("conv", 3): ((20, 7), (10, 7)),
}
# (TH, TW, S, GT) of the weight gradients. They decide the order of the sums, so a card gets these or an error.
ENTRY_SUMS = {1: (4, 28, 8, 1), 2: (8, 7, 2, 2), 3: (5, 7, 1, 1)}
CONV_SUMS = {1: (10, 14, 2, None), 2: (10, 7, 1, None), 3: (10, 7, 1, None)}


def _source():
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "fused.cu"), encoding="utf-8") as f:
        return f.read()


def _up(a, b):
    return -(-a // b)


class _Layer:
    """One kernel of fused.cu for ``ci`` channels in and ``co`` out at a convolution over ``h`` x ``w``."""

    def __init__(self, kind, stage, ci, co, h, w, *, frames=False, relu=False, back=False):
        self.ci, self.co, self.back = ci, co, back or kind == "entry_input"
        self.convolves = kind in ("entry", "entry_input", "conv")
        if co % 4 or (not frames and ci % 4):
            raise ValueError("the fused kernels need channels in fours, not %d to %d" % (ci, co))
        v = 4 if ci % 4 == 0 else 1
        sums = {"entry_weights": ENTRY_SUMS, "conv_weights": CONV_SUMS}.get(kind)
        shared_limit, why = nvrtc.shared_per_block(), None
        for th, tw, s, gt in [sums[stage]] if sums else [(*t, None, None) for t in TILES[kind, stage]]:
            rows, cols = (2 * th + 1, 2 * tw + 1) if kind in ("entry", "entry_weights") else (th, tw)
            first = _up((rows + 2) * (cols + 2) * ci, 4)
            second = {"entry": rows * cols * co // 4, "conv_weights": th * tw * co // 4}.get(kind, 0)
            over = (_up(h, 2), _up(w, 2)) if kind == "entry" else (h, w)
            if sums:
                blocks, threads = 1, co * s * (ci // v // gt) if kind == "entry_weights" else (ci // 4) * (co // 4) * 3 * s
            else:
                blocks, threads = _up(over[0], th) * _up(over[1], tw), rows * cols
            self.shares = s
            shared = 16 * (first + second)
            if shared > shared_limit:
                why = "needs %d bytes of shared memory a block, this card allows %d" % (shared, shared_limit)
                continue
            name = "%s%s_%dx%d_%dto%d" % (kind, "_back" if back else "", h, w, ci, co)
            defines = {"KERNEL_" + kind.upper(): 1, "NAME": name, "CI": ci, "CO": co, "H": h, "W": w, "TH": th, "TW": tw, "SAT": first, "FRAMES": int(frames), "RELU": int(relu), "CONVOLVES": int(self.convolves)}
            defines.update({k: n for k, n in (("S", s), ("GT", gt)) if n is not None})
            self.kernel = nvrtc.Kernel(_source(), name, defines, blocks=blocks, threads=threads, shared=shared)
            return
        raise RuntimeError("the fused kernels can't run here: stage %d's %s %s. encoder_kernels=\"torch\" can" % (stage, kind, why))

    def run(self, weight, images, *args):
        """Runs a kernel that convolves with ``weight`` [co, ci, 3, 3], or with ``back`` its transpose's."""
        w = weight.detach()
        if self.back:
            w = w.transpose(0, 1).flip(2, 3)
        v = 4 if self.ci % 4 == 0 else 1
        self.kernel.use_constants("weights", w.reshape(self.co, self.ci // v, v, 9).permute(1, 3, 0, 2).contiguous())
        self.kernel(images, *args)

    def sums(self, images, *args):
        """(the weights' gradient, the bias's) from a kernel that writes them in parts."""
        part = torch.empty((images * self.shares, self.co * self.ci * 9 + self.co), device="cuda")
        self.kernel(images, *args, part)
        total = part.sum(0)
        return total[: -self.co].reshape(self.co, self.ci, 3, 3), total[-self.co :].clone()


class _Stage:
    def __init__(self, k, ci, co, h, w):
        self.first = k == 1
        self.entry = _Layer("entry", k, ci, co, h, w, frames=self.first)
        self.entry_weights = _Layer("entry_weights", k, ci, co, h, w, frames=self.first)
        self.entry_input = None if self.first else _Layer("entry_input", k, co, ci, h, w)
        self.shape = h, w, _ = _up(h, 2), _up(w, 2), co
        self.conv = _Layer("conv", k, co, co, h, w, relu=True)
        self.conv_back = _Layer("conv", k, co, co, h, w, back=True)
        self.conv_weights = _Layer("conv_weights", k, co, co, h, w, relu=True)


class _Trunk(torch.autograd.Function):
    """The three stages: frames [N, C, H, W] of bytes -> [N, C', H', W']. ``parameters``: `_parameters`'."""

    @staticmethod
    def forward(ctx, frames, stages, *parameters):
        n, x, p, saved = len(frames), frames, iter(parameters), []
        none = torch.empty(0, device=x.device)  # a null pointer
        for s in stages:
            y = torch.empty((n, *s.shape), device=x.device)
            won = torch.empty((n, *s.shape), dtype=torch.uint8, device=x.device)
            s.entry.run(next(p), n, x, next(p), y, won)
            saved += [x, won]
            for _ in range(2):  # y = x + conv1(relu(conv0(relu(x))))
                x, middle, y = y, torch.empty_like(y), torch.empty_like(y)
                s.conv.run(next(p), n, x, next(p), none, none, middle)
                s.conv.run(next(p), n, middle, next(p), none, x, y)
                saved += [x, middle]
            x = y
        ctx.stages, ctx.saved = stages, len(saved)
        ctx.save_for_backward(*saved, *parameters)
        return x.permute(0, 3, 1, 2).contiguous()

    @staticmethod
    @once_differentiable
    def backward(ctx, g):
        saved, p = list(ctx.saved_tensors[: ctx.saved]), list(ctx.saved_tensors[ctx.saved :])
        g = g.permute(0, 2, 3, 1).contiguous()
        n, grads, none = len(g), [], torch.empty(0, device=g.device)

        def weight():
            p.pop()  # its bias, which no gradient depends on
            return p.pop()

        for s in reversed(ctx.stages):
            for _ in range(2):
                middle, x = saved.pop(), saved.pop()
                grads += reversed(s.conv_weights.sums(n, middle, g))
                inner = torch.empty_like(x)
                s.conv_back.run(weight(), n, g, none, middle, none, inner)
                grads += reversed(s.conv_weights.sums(n, x, inner))
                out = torch.empty_like(x)
                s.conv_back.run(weight(), n, inner, none, x, g, out)
                g = out
                del inner, out  # a map less at the peak: the next ones are made before these names are used again
            won, x = saved.pop(), saved.pop()
            grads += reversed(s.entry_weights.sums(n, x, g, won))
            w = weight()
            if not s.first:
                out = torch.empty_like(x)
                s.entry_input.run(w, n, g, won, out)
                g = out
        return (None, None, *reversed(grads))


def _parameters(stages):
    for s in stages:
        for conv in (s.conv, s.res0.conv0, s.res0.conv1, s.res1.conv0, s.res1.conv1):
            yield conv.weight
            yield conv.bias


class Fused:
    """The kernels for ``encoder`` on frames of ``obs_chw``, compiled here (seconds). `used` puts them in its
    place for passes with gradients. Raises where they can't run, so a run that asks for them never goes on
    with others."""

    def __init__(self, encoder, obs_chw, device):
        if torch.device(device).type != "cuda":
            raise ValueError("the fused kernels are for CUDA, not %s" % device)
        if not isinstance(encoder, ImpalaCNN):
            raise ValueError("the fused kernels are for the impala encoder, not %s" % type(encoder).__name__)
        self.encoder, self.obs_chw = encoder, tuple(obs_chw)
        _, h, w = self.obs_chw
        stages = list(encoder.trunk)[:-2]
        if len(stages) != 3:
            raise ValueError("the fused kernels are for three stages, not %d" % len(stages))
        self.stages = []
        for k, s in enumerate(stages, 1):
            self.stages.append(_Stage(k, s.conv.in_channels, s.conv.out_channels, h, w))
            h, w, _ = self.stages[-1].shape

    @contextlib.contextmanager
    def used(self):
        self.encoder.in_update = self._features
        try:
            yield
        finally:
            self.encoder.in_update = None

    def _features(self, x):
        if x.dtype != torch.uint8 or tuple(x.shape[1:]) != self.obs_chw:
            raise ValueError("the fused kernels were made for uint8 %s frames, not %s %s" % (self.obs_chw, x.dtype, tuple(x.shape[1:])))
        t = self.encoder.trunk
        return self.encoder.head(t[4](t[3](_Trunk.apply(x.contiguous(), self.stages, *_parameters(t[:3])))))


def made(kernels, policy, obs_chw, device):
    """What a trainer keeps for its ``encoder_kernels``: a `Fused`, or None for PyTorch's."""
    if kernels not in KERNELS:
        raise ValueError("encoder_kernels must be one of %s, not %r" % (KERNELS, kernels))
    return Fused(policy.encoder, obs_chw, device) if kernels == "fused" else None


def used(fused):
    return contextlib.nullcontext() if fused is None else fused.used()
